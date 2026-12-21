"""TCP 소켓 서버 + CLI 대화형 모드.

실행 방법
---------
서버:   python -m mini_redis.server serve --port 6390 --snapshot data/snapshot.json
대화형: python -m mini_redis.server repl            (프로세스 내부 저장소 사용)
클라이언트: python -m mini_redis.server client --port 6390

동시성 구조
-----------
* 전역 상태는 MiniRedisStore 인스턴스 하나뿐이며 모든 클라이언트
  스레드가 공유한다. 저장소 내부 락이 명령 단위 원자성을 보장한다.
* 연결마다 CommandExecutor를 따로 만들어 MULTI 큐 같은 세션 상태가
  섞이지 않는다.
* 백그라운드 스레드 2개: 만료 키 주기 정리, 스냅샷 주기 저장(변경 시에만).
"""

from __future__ import annotations

import argparse
import socket
import socketserver
import sys
import threading
from pathlib import Path
from typing import Optional

from .persistence import load_snapshot, save_snapshot
from .protocol import CommandExecutor
from .store import MiniRedisStore

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 6390  # 실제 Redis(6379)와 겹치지 않게


class _Handler(socketserver.StreamRequestHandler):
    # server.store / server.snapshot_path 등은 MiniRedisTCPServer가 주입한다.
    def handle(self) -> None:
        executor = CommandExecutor(self.server.store)  # type: ignore[attr-defined]
        while True:
            raw = self.rfile.readline()
            if not raw:
                break  # 클라이언트 종료
            line = raw.decode("utf-8", errors="replace")
            response = executor.execute_line(line)
            if response is not None:
                self.wfile.write((response + "\n").encode("utf-8"))
                self.wfile.flush()
            if executor.should_quit:
                break


class MiniRedisTCPServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, store: MiniRedisStore) -> None:
        self.store = store  # 모든 핸들러 스레드가 공유하는 전역 상태
        super().__init__(address, _Handler)


def _background_loop(
    store: MiniRedisStore,
    snapshot_path: Optional[Path],
    snapshot_interval: float,
    stop: threading.Event,
) -> None:
    """1초마다 만료 키를 정리하고, 간격마다 변경분이 있으면 스냅샷 저장."""
    elapsed = 0.0
    while not stop.wait(1.0):
        store.purge_expired()
        elapsed += 1.0
        if (
            snapshot_path is not None
            and elapsed >= snapshot_interval
            and store.dirty
        ):
            save_snapshot(store, snapshot_path)
            elapsed = 0.0


def serve(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    max_items: int = 1000,
    snapshot_path: Optional[str] = None,
    snapshot_interval: float = 10.0,
) -> None:
    store = MiniRedisStore(max_items=max_items)
    snap = Path(snapshot_path) if snapshot_path else None
    if snap is not None:
        restored = load_snapshot(store, snap)
        print(f"스냅샷 복원: {restored}개 항목 ({snap})")
    server = MiniRedisTCPServer((host, port), store)
    stop = threading.Event()
    bg = threading.Thread(
        target=_background_loop,
        args=(store, snap, snapshot_interval, stop),
        daemon=True,
        name="mini-redis-background",
    )
    bg.start()
    print(f"mini-redis 서버 시작: {host}:{port} (max_items={max_items})")
    print("종료하려면 Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n종료 중...")
    finally:
        stop.set()
        server.shutdown()
        server.server_close()
        if snap is not None:
            save_snapshot(store, snap)
            print(f"스냅샷 저장 완료: {snap}")


def repl(max_items: int = 1000, snapshot_path: Optional[str] = None) -> None:
    """서버 없이 프로세스 내부 저장소로 명령을 실행하는 대화형 모드."""
    store = MiniRedisStore(max_items=max_items)
    snap = Path(snapshot_path) if snapshot_path else None
    if snap is not None:
        print(f"스냅샷 복원: {load_snapshot(store, snap)}개 항목")
    executor = CommandExecutor(store)
    print("mini-redis CLI. 종료: QUIT 또는 Ctrl+D")
    while True:
        try:
            line = input("mini-redis> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        response = executor.execute_line(line)
        if response is not None:
            print(response)
        if executor.should_quit:
            break
    if snap is not None:
        save_snapshot(store, snap)
        print(f"스냅샷 저장 완료: {snap}")


def client(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
    """실행 중인 서버에 접속하는 대화형 클라이언트."""
    with socket.create_connection((host, port)) as sock:
        rfile = sock.makefile("r", encoding="utf-8")
        print(f"{host}:{port} 접속. 종료: QUIT 또는 Ctrl+D")
        print("주의: 목록 응답은 여러 줄이라, 다음 프롬프트 전에 모두 출력됩니다.")
        while True:
            try:
                line = input("mini-redis> ")
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not line.strip():
                continue
            sock.sendall((line + "\n").encode("utf-8"))
            # 단순 프로토콜이라 응답 줄 수를 알 수 없다. 짧은 타임아웃으로
            # 도착한 줄을 모두 읽는 방식으로 처리한다.
            sock.settimeout(0.3)
            try:
                while True:
                    resp = rfile.readline()
                    if not resp:
                        print("(서버 연결 종료)")
                        return
                    print(resp, end="")
            except (TimeoutError, socket.timeout):
                pass
            finally:
                sock.settimeout(None)
            if line.strip().upper() == "QUIT":
                break


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="mini-redis", description="mini-Redis 저장소")
    sub = parser.add_subparsers(dest="mode")

    p_serve = sub.add_parser("serve", help="TCP 서버 실행")
    p_serve.add_argument("--host", default=DEFAULT_HOST)
    p_serve.add_argument("--port", type=int, default=DEFAULT_PORT)
    p_serve.add_argument("--max-items", type=int, default=1000)
    p_serve.add_argument("--snapshot", default=None, help="스냅샷 JSON 경로")
    p_serve.add_argument("--snapshot-interval", type=float, default=10.0)

    p_repl = sub.add_parser("repl", help="대화형 CLI (내부 저장소)")
    p_repl.add_argument("--max-items", type=int, default=1000)
    p_repl.add_argument("--snapshot", default=None)

    p_client = sub.add_parser("client", help="서버 접속 클라이언트")
    p_client.add_argument("--host", default=DEFAULT_HOST)
    p_client.add_argument("--port", type=int, default=DEFAULT_PORT)

    args = parser.parse_args(argv)
    if args.mode == "repl":
        repl(max_items=args.max_items, snapshot_path=args.snapshot)
    elif args.mode == "client":
        client(host=args.host, port=args.port)
    else:  # 기본값 serve
        serve(
            host=getattr(args, "host", DEFAULT_HOST),
            port=getattr(args, "port", DEFAULT_PORT),
            max_items=getattr(args, "max_items", 1000),
            snapshot_path=getattr(args, "snapshot", None),
            snapshot_interval=getattr(args, "snapshot_interval", 10.0),
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
