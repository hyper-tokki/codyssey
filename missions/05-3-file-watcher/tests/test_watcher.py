"""file_watcher 단위 테스트.

감시 루프를 돌리지 않고 스냅샷 비교(diff_snapshots)·디바운서·이력 저장소를
임시 디렉터리에서 직접 검증한다.
실행: python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from file_watcher.history import Event, HistoryStore  # noqa: E402
from file_watcher.watcher import (  # noqa: E402
    Debouncer,
    diff_snapshots,
    take_snapshot,
    validate_watch_dir,
)


class SnapshotDiffTest(unittest.TestCase):
    """임시 폴더에서 스냅샷을 찍고 비교하는 테스트."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def snap(self, *, recursive: bool = True, use_hash: bool = False):
        return take_snapshot(self.root, recursive=recursive, use_hash=use_hash)

    def test_created_detected(self) -> None:
        before = self.snap()
        (self.root / "memo.txt").write_text("hello", encoding="utf-8")
        events = diff_snapshots(before, self.snap())
        self.assertEqual([(e.type, e.path, e.size) for e in events],
                         [("created", "memo.txt", 5)])

    def test_modified_detected(self) -> None:
        target = self.root / "memo.txt"
        target.write_text("hello", encoding="utf-8")
        before = self.snap()
        target.write_text("hello world", encoding="utf-8")
        events = diff_snapshots(before, self.snap())
        self.assertEqual([(e.type, e.path, e.size) for e in events],
                         [("modified", "memo.txt", 11)])

    def test_deleted_detected(self) -> None:
        target = self.root / "memo.txt"
        target.write_text("hello", encoding="utf-8")
        before = self.snap()
        target.unlink()
        events = diff_snapshots(before, self.snap())
        self.assertEqual([(e.type, e.path, e.size) for e in events],
                         [("deleted", "memo.txt", 5)])

    def test_renamed_detected_by_inode_and_hash(self) -> None:
        target = self.root / "old.txt"
        target.write_text("same content", encoding="utf-8")
        before = self.snap(use_hash=True)
        target.rename(self.root / "new.txt")
        events = diff_snapshots(before, self.snap(use_hash=True))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].type, "renamed")
        self.assertEqual(events[0].old_path, "old.txt")
        self.assertEqual(events[0].path, "new.txt")
        self.assertEqual(events[0].hash_before, events[0].hash_after)

    def test_hash_same_means_not_modified(self) -> None:
        """내용은 그대로인데 mtime만 바뀌면( touch ) 수정으로 기록하지 않는다."""
        target = self.root / "memo.txt"
        target.write_text("hello", encoding="utf-8")
        before = self.snap(use_hash=True)
        future = time.time() + 10
        os.utime(target, (future, future))
        self.assertEqual(diff_snapshots(before, self.snap(use_hash=True)), [])

    def test_hash_change_records_before_and_after(self) -> None:
        target = self.root / "memo.txt"
        target.write_text("v1", encoding="utf-8")
        before = self.snap(use_hash=True)
        target.write_text("v2", encoding="utf-8")  # 크기는 같고 내용만 변경
        events = diff_snapshots(before, self.snap(use_hash=True))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].type, "modified")
        self.assertNotEqual(events[0].hash_before, events[0].hash_after)

    def test_recursive_option(self) -> None:
        sub = self.root / "sub"
        sub.mkdir()
        (sub / "deep.txt").write_text("x", encoding="utf-8")
        (self.root / "top.txt").write_text("y", encoding="utf-8")
        self.assertEqual(set(self.snap(recursive=True)), {"top.txt", "sub/deep.txt"})
        self.assertEqual(set(self.snap(recursive=False)), {"top.txt"})


class DebouncerTest(unittest.TestCase):
    """디바운스 묶음 동작 테스트(가짜 시각 주입, 실제 대기 없음)."""

    def _modified(self, size: int, hash_after: str) -> Event:
        return Event(timestamp="2026-12-21T19:00:00+09:00", type="modified",
                     path="memo.txt", size=size,
                     hash_before="aaa", hash_after=hash_after)

    def test_repeated_modifications_merged(self) -> None:
        debouncer = Debouncer(0.5)
        debouncer.add(self._modified(1, "bbb"), now=100.0)
        debouncer.add(self._modified(2, "ccc"), now=100.2)
        debouncer.add(self._modified(3, "ddd"), now=100.4)
        self.assertEqual(debouncer.flush_ready(now=100.6), [])  # 아직 조용하지 않음
        ready = debouncer.flush_ready(now=101.0)
        self.assertEqual(len(ready), 1)
        self.assertEqual(ready[0].size, 3)               # 마지막 상태
        self.assertEqual(ready[0].hash_before, "aaa")    # 최초 해시 유지
        self.assertEqual(ready[0].hash_after, "ddd")

    def test_created_then_deleted_cancels(self) -> None:
        debouncer = Debouncer(0.5)
        debouncer.add(Event(timestamp="2026-12-21T19:00:00+09:00",
                            type="created", path="tmp.txt", size=1), now=0.0)
        debouncer.add(Event(timestamp="2026-12-21T19:00:01+09:00",
                            type="deleted", path="tmp.txt", size=1), now=0.1)
        self.assertEqual(debouncer.flush_all(), [])


class HistoryStoreTest(unittest.TestCase):
    """이력 저장/조회 필터 테스트."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.store = HistoryStore(Path(self._tmp.name) / "history.jsonl")
        self.store.append_many([
            Event(timestamp="2026-12-20T10:00:00+09:00", type="created",
                  path="memo.txt", size=5),
            Event(timestamp="2026-12-21T10:00:00+09:00", type="modified",
                  path="memo.txt", size=11),
            Event(timestamp="2026-12-21T11:00:00+09:00", type="renamed",
                  path="note.txt", old_path="memo.txt", size=11),
            Event(timestamp="2026-12-22T09:00:00+09:00", type="deleted",
                  path="note.txt", size=11),
        ])

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_persistence_across_reopen(self) -> None:
        reopened = HistoryStore(self.store.path)
        self.assertEqual(len(reopened.load_all()), 4)

    def test_query_filters(self) -> None:
        self.assertEqual(len(self.store.query(file="memo.txt")), 3)  # renamed 이전 경로 포함
        self.assertEqual([e.type for e in self.store.query(event_type="modified")],
                         ["modified"])
        self.assertEqual(len(self.store.query(since="2026-12-21", until="2026-12-21")), 2)
        self.assertEqual(len(self.store.query(since="2026-12-21T10:30:00+09:00")), 2)
        # 필터 조합(AND)
        self.assertEqual(
            len(self.store.query(file="note.txt", event_type="deleted")), 1)
        with self.assertRaises(ValueError):
            self.store.query(event_type="unknown")


class ValidateWatchDirTest(unittest.TestCase):
    """시스템 폴더 감시 거부 테스트."""

    def test_system_dirs_rejected(self) -> None:
        for path in ("/etc", "/usr", "/usr/local", "/proc", "/"):
            with self.assertRaises(ValueError, msg=path):
                validate_watch_dir(path)

    def test_missing_and_file_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                validate_watch_dir(Path(tmp) / "nope")
            file_path = Path(tmp) / "a.txt"
            file_path.write_text("x", encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_watch_dir(file_path)
            self.assertEqual(validate_watch_dir(tmp), Path(tmp).resolve())


if __name__ == "__main__":
    unittest.main()
