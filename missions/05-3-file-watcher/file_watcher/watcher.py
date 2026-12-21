"""폴링 방식으로 폴더를 감시해 파일 변경 이력을 기록하는 진입점.

외부 라이브러리 없이 표준 라이브러리만 사용한다. 일정 간격(--interval)으로
폴더 스냅샷(경로·크기·수정시각·inode·선택적 sha256 해시)을 찍고 이전
스냅샷과 비교해 생성/수정/삭제/이름변경 이벤트를 만든다. 짧은 시간에
반복되는 수정은 디바운스(--debounce)로 하나로 묶는다.

사용 예:
    python3 -m file_watcher.watcher watch ~/Documents --recursive --hash
    python3 -m file_watcher.watcher history --type modified --file memo.txt
"""

from __future__ import annotations

import argparse
import hashlib
import json
import signal
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

if __package__ in (None, ""):  # 파일로 직접 실행한 경우 import 경로 보정
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from file_watcher.history import (  # type: ignore[no-redef]
        DEFAULT_HISTORY_FILE,
        EVENT_TYPES,
        Event,
        HistoryStore,
        format_event,
        now_iso,
    )
else:
    from .history import (
        DEFAULT_HISTORY_FILE,
        EVENT_TYPES,
        Event,
        HistoryStore,
        format_event,
        now_iso,
    )

# 감시를 거부하는 시스템 폴더(하위 폴더 포함). 실수로 시스템 전체를
# 스캔하거나 민감한 경로의 메타데이터를 기록하는 일을 막는다.
FORBIDDEN_ROOTS = (
    Path("/etc"),
    Path("/usr"),
    Path("/bin"),
    Path("/sbin"),
    Path("/proc"),
    Path("/sys"),
    Path("/dev"),
    Path("/boot"),
    Path("/var"),
    Path("/lib"),
    Path("/lib64"),
)


@dataclass(frozen=True)
class FileState:
    """스냅샷에 담기는 파일 하나의 메타데이터(내용은 담지 않음)."""

    path: str  # 감시 폴더 기준 상대 경로(posix 표기)
    size: int
    mtime_ns: int
    inode: int
    sha256: Optional[str] = None


Snapshot = dict[str, FileState]


def validate_watch_dir(path: Path | str) -> Path:
    """감시 대상 폴더를 검증하고 절대 경로로 반환한다.

    존재하지 않거나 폴더가 아니거나 시스템 폴더(/etc, /usr 등) 안이면
    ValueError를 던진다.
    """
    resolved = Path(path).expanduser().resolve()
    if resolved == Path(resolved.anchor):
        raise ValueError(f"루트 폴더 전체는 감시할 수 없습니다: {resolved}")
    for forbidden in FORBIDDEN_ROOTS:
        if resolved == forbidden or forbidden in resolved.parents:
            raise ValueError(f"시스템 폴더는 감시할 수 없습니다: {resolved}")
    if not resolved.exists():
        raise ValueError(f"폴더가 존재하지 않습니다: {resolved}")
    if not resolved.is_dir():
        raise ValueError(f"폴더가 아닙니다: {resolved}")
    return resolved


def hash_file(path: Path) -> Optional[str]:
    """파일의 sha256 해시를 계산한다. 읽을 수 없으면 None."""
    digest = hashlib.sha256()
    try:
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(64 * 1024), b""):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()


def take_snapshot(root: Path, *, recursive: bool = True, use_hash: bool = False) -> Snapshot:
    """폴더의 현재 파일 목록을 스냅샷으로 찍는다.

    심볼릭 링크는 따라가지 않고, 읽을 수 없는 항목은 건너뛴다.
    use_hash가 True면 각 파일의 sha256도 계산한다(파일이 크면 느려짐).
    """
    snapshot: Snapshot = {}
    candidates = root.rglob("*") if recursive else root.glob("*")
    for entry in candidates:
        try:
            if entry.is_symlink() or not entry.is_file():
                continue
            stat = entry.stat()
        except OSError:
            continue
        rel = entry.relative_to(root).as_posix()
        snapshot[rel] = FileState(
            path=rel,
            size=stat.st_size,
            mtime_ns=stat.st_mtime_ns,
            inode=stat.st_ino,
            sha256=hash_file(entry) if use_hash else None,
        )
    return snapshot


def _is_same_file(old: FileState, new: FileState) -> bool:
    """삭제된 파일과 새로 생긴 파일이 같은 파일(이름변경)인지 판단한다.

    inode가 같으면 확실하고, 그다음 (크기, 해시), 해시가 없으면
    (크기, 수정시각)이 같을 때 이름변경으로 본다.
    """
    if old.inode and old.inode == new.inode:
        return True
    if old.size != new.size:
        return False
    if old.sha256 and new.sha256:
        return old.sha256 == new.sha256
    return old.mtime_ns == new.mtime_ns


def diff_snapshots(
    old: Snapshot,
    new: Snapshot,
    *,
    timestamp: Optional[str] = None,
) -> list[Event]:
    """두 스냅샷을 비교해 변경 이벤트 목록을 만든다(감시 루프 없이 테스트 가능).

    - 양쪽에 있는 파일: 크기/수정시각/해시가 바뀌면 modified.
      단, 해시가 양쪽 다 있고 같으면 내용이 그대로이므로 이벤트를 만들지 않는다.
    - 사라진 파일과 새로 생긴 파일 쌍이 같은 파일로 보이면 renamed,
      나머지는 deleted / created로 기록한다.
    """
    ts = timestamp or now_iso()
    events: list[Event] = []

    for path in sorted(old.keys() & new.keys()):
        before, after = old[path], new[path]
        hash_known = before.sha256 is not None and after.sha256 is not None
        if hash_known:
            if before.sha256 == after.sha256:
                continue  # mtime만 바뀐 경우 등: 내용 동일 -> 기록하지 않음
            changed = True
        else:
            changed = before.size != after.size or before.mtime_ns != after.mtime_ns
        if changed:
            events.append(
                Event(
                    timestamp=ts,
                    type="modified",
                    path=path,
                    size=after.size,
                    hash_before=before.sha256,
                    hash_after=after.sha256,
                )
            )

    deleted = [old[p] for p in sorted(old.keys() - new.keys())]
    created = [new[p] for p in sorted(new.keys() - old.keys())]

    # 이름변경 매칭: 삭제 후보와 생성 후보를 같은 파일끼리 짝짓는다.
    unmatched_created = list(created)
    for gone in deleted:
        match = next((c for c in unmatched_created if _is_same_file(gone, c)), None)
        if match is not None:
            unmatched_created.remove(match)
            events.append(
                Event(
                    timestamp=ts,
                    type="renamed",
                    path=match.path,
                    old_path=gone.path,
                    size=match.size,
                    hash_before=gone.sha256,
                    hash_after=match.sha256,
                )
            )
        else:
            events.append(
                Event(
                    timestamp=ts,
                    type="deleted",
                    path=gone.path,
                    size=gone.size,
                    hash_before=gone.sha256,
                )
            )
    for born in unmatched_created:
        events.append(
            Event(
                timestamp=ts,
                type="created",
                path=born.path,
                size=born.size,
                hash_after=born.sha256,
            )
        )
    return events


class Debouncer:
    """짧은 시간 안에 반복되는 같은 파일 이벤트를 하나로 묶는다.

    에디터 저장처럼 수정이 연달아 일어날 때 이력이 도배되지 않게 한다.
    같은 (종류, 경로) 이벤트가 debounce 초 안에 다시 오면 마지막 상태로
    갱신하고(최초 hash_before는 유지), 조용해진 뒤에야 내보낸다.
    created 뒤의 modified는 created 하나로, created 뒤의 deleted는
    서로 상쇄해 아무것도 남기지 않는다.
    """

    def __init__(self, debounce_seconds: float) -> None:
        """디바운스 시간(초)을 지정한다. 0이면 사실상 즉시 내보낸다."""
        if debounce_seconds < 0:
            raise ValueError("디바운스 시간은 0 이상이어야 합니다.")
        self.debounce_seconds = debounce_seconds
        self._pending: dict[str, Event] = {}  # 경로 -> 대기 중 이벤트
        self._last_seen: dict[str, float] = {}  # 경로 -> 마지막 이벤트 시각(monotonic)

    def add(self, event: Event, *, now: Optional[float] = None) -> None:
        """이벤트를 대기열에 넣거나 기존 대기 이벤트와 합친다."""
        now = time.monotonic() if now is None else now
        key = event.path
        existing = self._pending.get(key)
        if existing is None:
            self._pending[key] = event
        elif existing.type == "created" and event.type == "modified":
            existing.timestamp = event.timestamp
            existing.size = event.size
            existing.hash_after = event.hash_after
        elif existing.type == "created" and event.type == "deleted":
            del self._pending[key]
            self._last_seen.pop(key, None)
            return
        elif existing.type == event.type:
            # 반복 수정 등: 최초 hash_before는 유지하고 마지막 상태로 갱신
            event.hash_before = existing.hash_before
            if existing.type == "renamed":
                event.old_path = existing.old_path
            self._pending[key] = event
        else:
            # 종류가 바뀐 경우(예: modified -> deleted)는 최신 이벤트로 교체
            self._pending[key] = event
        self._last_seen[key] = now

    def add_many(self, events: list[Event], *, now: Optional[float] = None) -> None:
        """이벤트 여러 개를 한 번에 넣는다."""
        for event in events:
            self.add(event, now=now)

    def flush_ready(self, *, now: Optional[float] = None) -> list[Event]:
        """디바운스 시간만큼 조용해진 이벤트만 꺼낸다."""
        now = time.monotonic() if now is None else now
        ready = [
            path
            for path, seen in self._last_seen.items()
            if now - seen >= self.debounce_seconds
        ]
        return [self._pending.pop(p) for p in ready if self._last_seen.pop(p, None) is not None]

    def flush_all(self) -> list[Event]:
        """대기 중인 이벤트를 전부 꺼낸다(종료 시 안전 저장용)."""
        events = list(self._pending.values())
        self._pending.clear()
        self._last_seen.clear()
        return events

    def __len__(self) -> int:
        """대기 중인 이벤트 개수."""
        return len(self._pending)


def watch(
    root: Path,
    *,
    recursive: bool = True,
    interval: float = 1.0,
    debounce: float = 0.5,
    use_hash: bool = False,
    store: Optional[HistoryStore] = None,
    duration: Optional[float] = None,
) -> int:
    """폴더를 폴링 감시하며 이벤트를 이력에 기록한다. 기록 건수를 반환.

    Ctrl+C(SIGINT)를 받으면 대기 중인 이벤트까지 저장한 뒤 정상 종료한다.
    duration(초)을 주면 그만큼만 감시하고 끝난다(데모/테스트용).
    시작 시점의 기존 파일은 기준 스냅샷으로만 삼고 이벤트로 기록하지 않는다.
    """
    if interval <= 0:
        raise ValueError("폴링 간격은 0보다 커야 합니다.")
    root = validate_watch_dir(root)
    store = store or HistoryStore()
    debouncer = Debouncer(debounce)
    recorded = 0
    stopped = False

    def _handle_sigint(signum: int, frame: object) -> None:
        nonlocal stopped
        stopped = True

    previous_handler = signal.signal(signal.SIGINT, _handle_sigint)
    snapshot = take_snapshot(root, recursive=recursive, use_hash=use_hash)
    print(
        f"감시 시작: {root} (하위 폴더 {'포함' if recursive else '제외'}, "
        f"간격 {interval}초, 디바운스 {debounce}초, 해시 {'사용' if use_hash else '미사용'})",
        flush=True,
    )
    print(f"이력 파일: {store.path} / 종료: Ctrl+C", flush=True)
    deadline = time.monotonic() + duration if duration else None
    next_poll = time.monotonic() + interval
    try:
        while not stopped:
            now = time.monotonic()
            if deadline is not None and now >= deadline:
                break
            # 짧게 자면서 SIGINT/종료 시각을 자주 확인하고, 폴링은 간격대로만 한다.
            wait = min(0.05, max(0.0, next_poll - now))
            if deadline is not None:
                wait = min(wait, max(0.0, deadline - now))
            time.sleep(wait)
            if stopped or time.monotonic() < next_poll:
                continue
            next_poll = time.monotonic() + interval
            new_snapshot = take_snapshot(root, recursive=recursive, use_hash=use_hash)
            debouncer.add_many(diff_snapshots(snapshot, new_snapshot))
            snapshot = new_snapshot
            ready = debouncer.flush_ready()
            if ready:
                recorded += store.append_many(ready)
                for event in ready:
                    print(format_event(event), flush=True)
    finally:
        # SIGINT/정상 종료 모두 대기 중 이벤트를 잃지 않게 저장한다.
        remaining = debouncer.flush_all()
        if remaining:
            recorded += store.append_many(remaining)
            for event in remaining:
                print(format_event(event), flush=True)
        signal.signal(signal.SIGINT, previous_handler)
    print(f"감시 종료: 총 {recorded}건 기록 ({store.path})", flush=True)
    return recorded


def _build_parser() -> argparse.ArgumentParser:
    """CLI 파서를 만든다(watch / history 서브커맨드)."""
    parser = argparse.ArgumentParser(
        prog="file_watcher",
        description="폴더의 파일 변경(생성/수정/삭제/이름변경)을 기록하고 조회합니다.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    watch_parser = sub.add_parser("watch", help="폴더 감시 시작")
    watch_parser.add_argument("path", help="감시할 폴더 경로")
    watch_parser.add_argument(
        "--recursive",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="하위 폴더 포함 여부 (기본: 포함, --no-recursive로 제외)",
    )
    watch_parser.add_argument(
        "--interval", type=float, default=1.0, help="폴링 간격(초, 기본 1.0)"
    )
    watch_parser.add_argument(
        "--debounce",
        type=float,
        default=0.5,
        help="반복 수정을 하나로 묶는 디바운스 시간(초, 기본 0.5)",
    )
    watch_parser.add_argument(
        "--hash",
        action="store_true",
        help="sha256 해시로 실제 내용 변경 여부까지 구분",
    )
    watch_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_HISTORY_FILE),
        help=f"이력 JSONL 파일 경로 (기본: {DEFAULT_HISTORY_FILE})",
    )
    watch_parser.add_argument(
        "--duration",
        type=float,
        default=None,
        help="지정한 초만큼만 감시하고 종료 (데모/테스트용)",
    )

    history_parser = sub.add_parser("history", help="기록된 이력 조회")
    history_parser.add_argument("--file", help="경로에 이 문자열이 포함된 이벤트만")
    history_parser.add_argument("--since", help="이 날짜/시각 이후 (예: 2026-12-21)")
    history_parser.add_argument("--until", help="이 날짜/시각 이전 (예: 2026-12-21)")
    history_parser.add_argument(
        "--type", choices=EVENT_TYPES, help="이벤트 종류로 필터"
    )
    history_parser.add_argument(
        "--history-file",
        default=str(DEFAULT_HISTORY_FILE),
        help=f"이력 JSONL 파일 경로 (기본: {DEFAULT_HISTORY_FILE})",
    )
    history_parser.add_argument(
        "--json", action="store_true", help="JSON 배열로 출력"
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """CLI 진입점. 종료 코드를 반환한다."""
    args = _build_parser().parse_args(argv)
    store = HistoryStore(args.history_file)
    try:
        if args.command == "watch":
            watch(
                Path(args.path),
                recursive=args.recursive,
                interval=args.interval,
                debounce=args.debounce,
                use_hash=args.hash,
                store=store,
                duration=args.duration,
            )
            return 0
        events = store.query(
            file=args.file, since=args.since, until=args.until, event_type=args.type
        )
    except ValueError as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps([e.to_dict() for e in events], ensure_ascii=False, indent=2))
    else:
        for event in events:
            print(format_event(event))
        print(f"총 {len(events)}건")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
