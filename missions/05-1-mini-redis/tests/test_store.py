"""mini-Redis 테스트.

실행: python -m unittest discover -s tests -v
"""

from __future__ import annotations

import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mini_redis.persistence import load_snapshot, save_snapshot
from mini_redis.protocol import CommandExecutor
from mini_redis.server import MiniRedisTCPServer
from mini_redis.store import MiniRedisStore, WrongTypeError


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class TestBasicCommands(unittest.TestCase):
    def setUp(self) -> None:
        self.store = MiniRedisStore()
        self.ex = CommandExecutor(self.store)

    def test_set_get_and_missing_nil(self):
        self.assertEqual(self.ex.execute_line("SET name hypertokki"), "OK")
        self.assertEqual(self.ex.execute_line("GET name"), '"hypertokki"')
        self.assertEqual(self.ex.execute_line("GET nope"), "(nil)")

    def test_set_overwrites_and_quoted_value(self):
        self.ex.execute_line('SET greeting "hello world"')
        self.assertEqual(self.store.get("greeting"), "hello world")
        self.ex.execute_line("SET greeting bye")
        self.assertEqual(self.store.get("greeting"), "bye")

    def test_del_exists_keys_flushall(self):
        for k in ("user:1", "user:2", "post:1"):
            self.store.set(k, "v")
        self.assertEqual(self.store.exists("user:1", "user:9"), 1)
        self.assertEqual(sorted(self.store.keys("user:*")), ["user:1", "user:2"])
        self.assertEqual(self.store.delete("user:1", "user:9"), 1)
        self.assertEqual(self.ex.execute_line("FLUSHALL"), "OK")
        self.assertEqual(self.store.keys("*"), [])

    def test_unknown_command_and_arity_errors(self):
        self.assertTrue(self.ex.execute_line("BOGUS x").startswith("(error)"))
        self.assertTrue(self.ex.execute_line("GET").startswith("(error)"))
        self.assertTrue(self.ex.execute_line("SET k v EX -1").startswith("(error)"))


class TestTTL(unittest.TestCase):
    def test_ttl_values_and_lazy_expiration(self):
        clock = FakeClock()
        store = MiniRedisStore(clock=clock)
        self.assertEqual(store.ttl("nope"), -2)
        store.set("forever", "v")
        self.assertEqual(store.ttl("forever"), -1)
        store.set("temp", "v", ex_seconds=10)
        self.assertEqual(store.ttl("temp"), 10)
        clock.advance(11)
        # 조회 시 검사로 만료 삭제된다
        self.assertIsNone(store.get("temp"))
        self.assertEqual(store.ttl("temp"), -2)
        self.assertEqual(store.info()["expirations"], 1)

    def test_purge_expired_periodic_cleanup(self):
        clock = FakeClock()
        store = MiniRedisStore(clock=clock)
        store.set("a", "1", ex_seconds=5)
        store.set("b", "2", ex_seconds=50)
        store.set("c", "3")
        clock.advance(6)
        self.assertEqual(store.purge_expired(), 1)
        self.assertEqual(sorted(store.keys("*")), ["b", "c"])

    def test_expire_command(self):
        clock = FakeClock()
        store = MiniRedisStore(clock=clock)
        store.set("k", "v")
        self.assertEqual(store.expire("k", 30), 1)
        self.assertEqual(store.ttl("k"), 30)
        self.assertEqual(store.expire("nope", 30), 0)


class TestLRU(unittest.TestCase):
    def test_lru_eviction_order_with_get_refresh(self):
        store = MiniRedisStore(max_items=3)
        store.set("a", "1")
        store.set("b", "2")
        store.set("c", "3")
        # a를 조회하면 최근 사용이 되어 b가 가장 오래된 항목이 된다
        self.assertEqual(store.get("a"), "1")
        store.set("d", "4")  # b 제거
        self.assertIsNone(store.get("b"))
        self.assertEqual(store.get("a"), "1")
        self.assertEqual(store.get("c"), "3")
        self.assertEqual(store.get("d"), "4")
        self.assertEqual(store.info()["evictions"], 1)

    def test_expired_items_evicted_before_lru(self):
        clock = FakeClock()
        store = MiniRedisStore(max_items=2, clock=clock)
        store.set("old", "1", ex_seconds=5)
        store.set("keep", "2")
        clock.advance(6)
        store.set("new", "3")  # 만료된 old가 먼저 정리되어 keep이 살아남는다
        self.assertEqual(store.get("keep"), "2")
        self.assertEqual(store.get("new"), "3")


class TestListAndHash(unittest.TestCase):
    def setUp(self) -> None:
        self.store = MiniRedisStore()

    def test_list_push_pop_range(self):
        self.assertEqual(self.store.lpush("q", "a", "b", "c"), 3)
        self.assertEqual(self.store.lrange("q", 0, -1), ["c", "b", "a"])
        self.assertEqual(self.store.lrange("q", 0, 1), ["c", "b"])
        self.assertEqual(self.store.lrange("q", -2, -1), ["b", "a"])
        self.assertEqual(self.store.rpop("q"), "a")
        self.assertEqual(self.store.rpop("q"), "b")
        self.assertEqual(self.store.rpop("q"), "c")
        self.assertIsNone(self.store.rpop("q"))
        self.assertEqual(self.store.exists("q"), 0)  # 빈 리스트는 키 제거

    def test_hash_set_get_all(self):
        self.assertEqual(self.store.hset("user:1", "name", "tokki", "age", "3"), 2)
        self.assertEqual(self.store.hset("user:1", "age", "4"), 0)  # 기존 필드 갱신
        self.assertEqual(self.store.hget("user:1", "name"), "tokki")
        self.assertIsNone(self.store.hget("user:1", "nope"))
        self.assertEqual(
            self.store.hgetall("user:1"), {"name": "tokki", "age": "4"}
        )
        self.assertEqual(self.store.hgetall("nope"), {})

    def test_wrong_type_errors(self):
        self.store.set("s", "v")
        with self.assertRaises(WrongTypeError):
            self.store.lpush("s", "x")
        ex = CommandExecutor(self.store)
        self.assertIn("WRONGTYPE", ex.execute_line("HGET s f"))


class TestPersistence(unittest.TestCase):
    def test_snapshot_roundtrip_with_ttl_list_hash(self):
        clock = FakeClock()
        store = MiniRedisStore(clock=clock)
        store.set("name", "hypertokki")
        store.set("temp", "v", ex_seconds=100)
        store.lpush("q", "a", "b")
        store.hset("user:1", "name", "tokki")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snapshot.json"
            save_snapshot(store, path)
            self.assertTrue(path.exists())
            # 임시 파일이 남지 않았는지 확인
            self.assertEqual(list(Path(tmp).glob("*.tmp")), [])

            restored = MiniRedisStore(clock=clock)
            self.assertEqual(load_snapshot(restored, path), 4)
            self.assertEqual(restored.get("name"), "hypertokki")
            self.assertEqual(restored.ttl("temp"), 100)
            self.assertEqual(restored.lrange("q", 0, -1), ["b", "a"])
            self.assertEqual(restored.hget("user:1", "name"), "tokki")

    def test_load_missing_snapshot_returns_zero(self):
        store = MiniRedisStore()
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_snapshot(store, Path(tmp) / "none.json"), 0)


class TestConcurrencyAndServer(unittest.TestCase):
    def test_concurrent_access_no_lost_updates(self):
        store = MiniRedisStore(max_items=100_000)

        def worker(n: int) -> None:
            for i in range(500):
                store.set(f"k{n}:{i}", "v")
                store.get(f"k{n}:{i}")
                store.lpush("shared", str(n))

        threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(store.keys("k*:*")), 8 * 500)
        self.assertEqual(len(store.lrange("shared", 0, -1)), 8 * 500)

    def test_tcp_server_two_clients_share_state(self):
        store = MiniRedisStore()
        server = MiniRedisTCPServer(("127.0.0.1", 0), store)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=5) as a, \
                 socket.create_connection(("127.0.0.1", port), timeout=5) as b:
                fa = a.makefile("r", encoding="utf-8")
                fb = b.makefile("r", encoding="utf-8")
                a.sendall(b"SET shared from-a\n")
                self.assertEqual(fa.readline().strip(), "OK")
                # 다른 클라이언트에서 같은 데이터가 보인다
                b.sendall(b"GET shared\n")
                self.assertEqual(fb.readline().strip(), '"from-a"')
                b.sendall(b"GET missing\n")
                self.assertEqual(fb.readline().strip(), "(nil)")
        finally:
            server.shutdown()
            server.server_close()


class TestBonusCommands(unittest.TestCase):
    def setUp(self) -> None:
        self.store = MiniRedisStore()
        self.ex = CommandExecutor(self.store)

    def test_info_stats(self):
        self.ex.execute_line("SET a 1")
        self.ex.execute_line("GET a")
        self.ex.execute_line("GET nope")
        info = self.ex.execute_line("INFO")
        self.assertIn("keys:1", info)
        self.assertIn("hits:1", info)
        self.assertIn("misses:1", info)

    def test_multi_exec_queue(self):
        self.assertEqual(self.ex.execute_line("MULTI"), "OK")
        self.assertEqual(self.ex.execute_line("SET a 1"), "QUEUED")
        self.assertEqual(self.ex.execute_line("SET b 2"), "QUEUED")
        # EXEC 전에는 아직 반영되지 않는다
        self.assertIsNone(self.store.get("a"))
        result = self.ex.execute_line("EXEC")
        self.assertIn("1) OK", result)
        self.assertIn("2) OK", result)
        self.assertEqual(self.store.get("a"), "1")
        self.assertEqual(self.store.get("b"), "2")
        self.assertTrue(self.ex.execute_line("EXEC").startswith("(error)"))


if __name__ == "__main__":
    unittest.main()
