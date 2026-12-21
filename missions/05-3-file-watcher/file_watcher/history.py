"""파일 변경 이력의 저장과 조회를 담당하는 모듈.

이력은 JSONL(JSON Lines) 형식으로 저장한다. 한 줄이 이벤트 하나이며,
파일 내용은 저장하지 않고 시각·종류·경로·크기·해시 같은 메타데이터만 남긴다.
append 방식이라 감시 중 프로그램이 종료되어도 이미 쓴 줄은 그대로 남고,
재시작 후에도 같은 파일을 읽어 조회할 수 있다.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, time, timezone
from pathlib import Path
from typing import Iterable, Optional

EVENT_TYPES = ("created", "modified", "deleted", "renamed")

# 기본 이력 파일: file_watcher/data/history.jsonl
DEFAULT_HISTORY_FILE = Path(__file__).resolve().parent / "data" / "history.jsonl"


def now_iso() -> str:
    """현재 시각을 로컬 시간대 포함 ISO 8601 문자열로 반환한다."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


@dataclass
class Event:
    """파일 변경 이벤트 하나.

    Attributes:
        timestamp: 이벤트 시각(ISO 8601).
        type: created / modified / deleted / renamed 중 하나.
        path: 감시 폴더 기준 상대 경로(renamed면 새 경로).
        size: 이벤트 시점 파일 크기(바이트). deleted면 삭제 전 크기.
        old_path: renamed일 때 이전 경로, 그 외 None.
        hash_before: 변경 전 sha256 해시(--hash 사용 시), 그 외 None.
        hash_after: 변경 후 sha256 해시(--hash 사용 시), 그 외 None.
        note: 부가 설명(예: "내용 동일"). 없으면 None.
    """

    timestamp: str
    type: str
    path: str
    size: Optional[int] = None
    old_path: Optional[str] = None
    hash_before: Optional[str] = None
    hash_after: Optional[str] = None
    note: Optional[str] = None

    def to_dict(self) -> dict:
        """JSON 직렬화용 dict로 변환한다(None인 선택 필드는 생략)."""
        return {k: v for k, v in asdict(self).items() if v is not None}

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        """dict에서 Event를 복원한다(모르는 키는 무시)."""
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})


def _parse_bound(value: str, *, is_until: bool) -> datetime:
    """--since/--until 인자를 datetime으로 파싱한다.

    날짜만 주면(YYYY-MM-DD) since는 그날 00:00, until은 그날 23:59:59로 본다.
    시간대 정보가 없으면 로컬 시간대로 간주한다.
    """
    value = value.strip()
    try:
        parsed_date = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        parsed_date = None
    if parsed_date is not None:
        bound_time = time.max if is_until else time.min
        return datetime.combine(parsed_date, bound_time).astimezone()
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.astimezone()
    return dt


def _event_time(event: Event) -> Optional[datetime]:
    """이벤트 시각을 datetime으로 파싱한다. 실패하면 None."""
    try:
        dt = datetime.fromisoformat(event.timestamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc).astimezone()
    return dt


class HistoryStore:
    """JSONL 파일에 이벤트를 append하고 필터로 조회하는 저장소."""

    def __init__(self, path: Path | str = DEFAULT_HISTORY_FILE) -> None:
        """저장소 경로를 지정한다(파일은 첫 기록 때 생성)."""
        self.path = Path(path)

    def append(self, event: Event) -> None:
        """이벤트 하나를 한 줄 JSON으로 덧붙인다."""
        self.append_many([event])

    def append_many(self, events: Iterable[Event]) -> int:
        """이벤트 여러 개를 덧붙이고 기록한 개수를 반환한다."""
        events = list(events)
        if not events:
            return 0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            for event in events:
                fh.write(json.dumps(event.to_dict(), ensure_ascii=False) + "\n")
            fh.flush()
        return len(events)

    def load_all(self) -> list[Event]:
        """저장된 모든 이벤트를 기록 순서대로 읽는다(깨진 줄은 건너뜀)."""
        if not self.path.exists():
            return []
        events: list[Event] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                events.append(Event.from_dict(json.loads(line)))
            except (json.JSONDecodeError, TypeError):
                continue
        return events

    def query(
        self,
        *,
        file: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        event_type: Optional[str] = None,
    ) -> list[Event]:
        """파일/기간/종류 필터로 이력을 조회한다(필터끼리는 AND).

        Args:
            file: 경로에 이 문자열이 포함된 이벤트만(renamed는 이전 경로도 검사).
            since: 이 시각 이후(ISO 날짜 또는 날짜+시각).
            until: 이 시각 이전(ISO 날짜 또는 날짜+시각).
            event_type: created/modified/deleted/renamed 중 하나.
        """
        if event_type is not None and event_type not in EVENT_TYPES:
            raise ValueError(
                f"알 수 없는 이벤트 종류: {event_type} (가능: {', '.join(EVENT_TYPES)})"
            )
        since_dt = _parse_bound(since, is_until=False) if since else None
        until_dt = _parse_bound(until, is_until=True) if until else None
        if since_dt and until_dt and since_dt > until_dt:
            raise ValueError("--since가 --until보다 늦습니다.")

        result: list[Event] = []
        for event in self.load_all():
            if event_type and event.type != event_type:
                continue
            if file and file not in event.path and file not in (event.old_path or ""):
                continue
            if since_dt or until_dt:
                event_dt = _event_time(event)
                if event_dt is None:
                    continue
                if since_dt and event_dt < since_dt:
                    continue
                if until_dt and event_dt > until_dt:
                    continue
            result.append(event)
        return result


def format_event(event: Event) -> str:
    """이벤트를 사람이 읽기 좋은 한 줄로 만든다."""
    path_part = (
        f"{event.old_path} -> {event.path}" if event.type == "renamed" else event.path
    )
    size_part = f"{event.size}B" if event.size is not None else "-"
    line = f"{event.timestamp}  {event.type:<8}  {path_part}  ({size_part})"
    if event.hash_before or event.hash_after:
        before = (event.hash_before or "-")[:12]
        after = (event.hash_after or "-")[:12]
        line += f"  sha256:{before} -> {after}"
    if event.note:
        line += f"  [{event.note}]"
    return line
