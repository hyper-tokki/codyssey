"""mini-Redis 코어 저장소.

설계 메모
---------
* 전역 상태는 ``MiniRedisStore`` 인스턴스 하나가 전부 소유한다.
  TCP 서버의 클라이언트 스레드들은 이 인스턴스를 공유한다.
* 락 범위: 모든 공개 메서드는 ``self._lock`` (RLock) 안에서
  OrderedDict와 통계 카운터를 만진다. 즉 "명령 1개"가 원자 단위다.
  락을 잡은 채 네트워크 I/O를 하지 않으므로 경합이 짧다.
* LRU: OrderedDict의 순서가 곧 최근 사용 순서다(앞 = 가장 오래 안 씀).
  GET 등 접근 시 ``move_to_end``로 뒤로 보내고, 최대 항목 수를 넘으면
  맨 앞 항목부터 제거한다.
* TTL 만료는 두 겹으로 처리한다.
  1) 조회 시 검사(lazy expiration): 접근한 키가 만료됐으면 그 자리에서 삭제.
     별도 스레드 없이도 정확한 응답을 보장한다.
  2) 주기 정리(active expiration): 서버가 ``purge_expired()``를 주기적으로
     호출해 아무도 조회하지 않는 만료 키가 메모리를 차지하지 않게 한다.
  만료 시각은 벽시계가 아니라 ``time.monotonic`` 기준이라
  시스템 시간 변경에 영향을 받지 않는다. 스냅샷 저장 시에는
  "남은 TTL(초)"로 변환해 기록한다.
"""

from __future__ import annotations

import fnmatch
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


class WrongTypeError(Exception):
    """키에 저장된 타입과 명령이 요구하는 타입이 다를 때."""


@dataclass
class Entry:
    type: str  # "string" | "list" | "hash"
    value: Any  # str | list[str] | dict[str, str]
    expire_at: Optional[float] = None  # monotonic 기준 만료 시각, None이면 무기한


@dataclass
class Stats:
    hits: int = 0
    misses: int = 0
    sets: int = 0
    evictions: int = 0
    expirations: int = 0
    commands: int = 0


class MiniRedisStore:
    """스레드 안전한 인메모리 키-값 저장소."""

    def __init__(
        self,
        max_items: int = 1000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_items <= 0:
            raise ValueError("max_items는 양수여야 합니다")
        self.max_items = max_items
        self._clock = clock
        self._data: "OrderedDict[str, Entry]" = OrderedDict()
        self._lock = threading.RLock()
        self.stats = Stats()
        self._dirty = False  # 스냅샷 저장 필요 여부

    # ------------------------------------------------------------------
    # 내부 헬퍼 (모두 락을 잡은 상태에서만 호출)
    # ------------------------------------------------------------------
    def _is_expired(self, entry: Entry) -> bool:
        return entry.expire_at is not None and self._clock() >= entry.expire_at

    def _get_entry(self, key: str, touch: bool = True) -> Optional[Entry]:
        """만료 검사 + LRU 순서 갱신을 하며 항목을 가져온다."""
        entry = self._data.get(key)
        if entry is None:
            return None
        if self._is_expired(entry):
            del self._data[key]
            self.stats.expirations += 1
            self._dirty = True
            return None
        if touch:
            self._data.move_to_end(key)
        return entry

    def _require(self, key: str, type_: str) -> Optional[Entry]:
        entry = self._get_entry(key)
        if entry is not None and entry.type != type_:
            raise WrongTypeError(
                "WRONGTYPE Operation against a key holding the wrong kind of value"
            )
        return entry

    def _put(self, key: str, entry: Entry) -> None:
        self._data[key] = entry
        self._data.move_to_end(key)
        self._dirty = True
        self._evict_if_needed()

    def _evict_if_needed(self) -> None:
        # 먼저 만료된 항목부터 치우고, 그래도 넘치면 LRU 순서로 제거한다.
        if len(self._data) <= self.max_items:
            return
        self._purge_expired_locked()
        while len(self._data) > self.max_items:
            self._data.popitem(last=False)  # 가장 오래 안 쓴 항목
            self.stats.evictions += 1

    def _purge_expired_locked(self) -> int:
        now = self._clock()
        expired = [
            k
            for k, e in self._data.items()
            if e.expire_at is not None and now >= e.expire_at
        ]
        for k in expired:
            del self._data[k]
        if expired:
            self.stats.expirations += len(expired)
            self._dirty = True
        return len(expired)

    # ------------------------------------------------------------------
    # 문자열 명령
    # ------------------------------------------------------------------
    def set(self, key: str, value: str, ex_seconds: Optional[float] = None) -> None:
        with self._lock:
            expire_at = None
            if ex_seconds is not None:
                if ex_seconds <= 0:
                    raise ValueError("EX 값은 양수여야 합니다")
                expire_at = self._clock() + ex_seconds
            self.stats.sets += 1
            self._put(key, Entry("string", value, expire_at))

    def get(self, key: str) -> Optional[str]:
        with self._lock:
            entry = self._require(key, "string")
            if entry is None:
                self.stats.misses += 1
                return None
            self.stats.hits += 1
            return entry.value

    def delete(self, *keys: str) -> int:
        removed = 0
        with self._lock:
            for key in keys:
                if self._get_entry(key, touch=False) is not None:
                    del self._data[key]
                    removed += 1
                    self._dirty = True
        return removed

    def exists(self, *keys: str) -> int:
        with self._lock:
            return sum(
                1 for k in keys if self._get_entry(k, touch=False) is not None
            )

    def keys(self, pattern: str = "*") -> list[str]:
        with self._lock:
            self._purge_expired_locked()
            return [k for k in self._data if fnmatch.fnmatchcase(k, pattern)]

    def flushall(self) -> None:
        with self._lock:
            self._data.clear()
            self._dirty = True

    def ttl(self, key: str) -> int:
        """남은 TTL(초). 키 없음 -2, 만료 없음 -1 (Redis 규약)."""
        with self._lock:
            entry = self._get_entry(key, touch=False)
            if entry is None:
                return -2
            if entry.expire_at is None:
                return -1
            return max(0, int(entry.expire_at - self._clock()))

    def expire(self, key: str, seconds: float) -> int:
        with self._lock:
            entry = self._get_entry(key, touch=False)
            if entry is None:
                return 0
            if seconds <= 0:
                del self._data[key]
            else:
                entry.expire_at = self._clock() + seconds
            self._dirty = True
            return 1

    def type_of(self, key: str) -> str:
        with self._lock:
            entry = self._get_entry(key, touch=False)
            return entry.type if entry else "none"

    # ------------------------------------------------------------------
    # 리스트 명령
    # ------------------------------------------------------------------
    def lpush(self, key: str, *values: str) -> int:
        if not values:
            raise ValueError("LPUSH에는 값이 하나 이상 필요합니다")
        with self._lock:
            entry = self._require(key, "list")
            if entry is None:
                entry = Entry("list", [])
                self._put(key, entry)
            # Redis LPUSH k a b c -> [c, b, a] (왼쪽에 차례로 삽입)
            for v in values:
                entry.value.insert(0, v)
            self._dirty = True
            return len(entry.value)

    def rpop(self, key: str) -> Optional[str]:
        with self._lock:
            entry = self._require(key, "list")
            if entry is None or not entry.value:
                return None
            value = entry.value.pop()
            if not entry.value:
                del self._data[key]  # 빈 리스트는 키 자체를 제거 (Redis 규약)
            self._dirty = True
            return value

    def lrange(self, key: str, start: int, stop: int) -> list[str]:
        with self._lock:
            entry = self._require(key, "list")
            if entry is None:
                return []
            items = entry.value
            n = len(items)
            if start < 0:
                start = max(0, n + start)
            if stop < 0:
                stop = n + stop
            stop = min(stop, n - 1)
            if start > stop or start >= n:
                return []
            return list(items[start : stop + 1])

    # ------------------------------------------------------------------
    # 해시 명령
    # ------------------------------------------------------------------
    def hset(self, key: str, *field_values: str) -> int:
        if len(field_values) < 2 or len(field_values) % 2 != 0:
            raise ValueError("HSET에는 필드/값 쌍이 필요합니다")
        with self._lock:
            entry = self._require(key, "hash")
            if entry is None:
                entry = Entry("hash", {})
                self._put(key, entry)
            added = 0
            for i in range(0, len(field_values), 2):
                f, v = field_values[i], field_values[i + 1]
                if f not in entry.value:
                    added += 1
                entry.value[f] = v
            self._dirty = True
            return added

    def hget(self, key: str, field_name: str) -> Optional[str]:
        with self._lock:
            entry = self._require(key, "hash")
            if entry is None:
                return None
            return entry.value.get(field_name)

    def hgetall(self, key: str) -> dict[str, str]:
        with self._lock:
            entry = self._require(key, "hash")
            if entry is None:
                return {}
            return dict(entry.value)

    # ------------------------------------------------------------------
    # 운영/영속성
    # ------------------------------------------------------------------
    def purge_expired(self) -> int:
        """주기 정이용. 만료된 키를 모두 지우고 개수를 반환한다."""
        with self._lock:
            return self._purge_expired_locked()

    def info(self) -> dict[str, Any]:
        with self._lock:
            self._purge_expired_locked()
            return {
                "keys": len(self._data),
                "max_items": self.max_items,
                "hits": self.stats.hits,
                "misses": self.stats.misses,
                "sets": self.stats.sets,
                "evictions": self.stats.evictions,
                "expirations": self.stats.expirations,
                "commands": self.stats.commands,
            }

    def note_command(self) -> None:
        with self._lock:
            self.stats.commands += 1

    @property
    def dirty(self) -> bool:
        with self._lock:
            return self._dirty

    def export_state(self) -> dict[str, Any]:
        """스냅샷용 상태. LRU 순서(오래된 것부터)를 유지해 기록한다."""
        with self._lock:
            self._purge_expired_locked()
            now = self._clock()
            entries = []
            for key, entry in self._data.items():
                ttl = None
                if entry.expire_at is not None:
                    ttl = max(0.0, entry.expire_at - now)
                value = entry.value
                if entry.type == "list":
                    value = list(value)
                elif entry.type == "hash":
                    value = dict(value)
                entries.append(
                    {"key": key, "type": entry.type, "value": value, "ttl": ttl}
                )
            self._dirty = False
            return {"version": 1, "entries": entries}

    def import_state(self, state: dict[str, Any]) -> int:
        """스냅샷 복원. 기존 내용을 교체하고 복원한 항목 수를 반환한다."""
        with self._lock:
            self._data.clear()
            now = self._clock()
            count = 0
            for item in state.get("entries", []):
                ttl = item.get("ttl")
                if ttl is not None and ttl <= 0:
                    continue  # 저장 후 만료된 항목은 버린다
                expire_at = now + ttl if ttl is not None else None
                value = item["value"]
                if item["type"] == "list":
                    value = list(value)
                elif item["type"] == "hash":
                    value = dict(value)
                self._data[item["key"]] = Entry(item["type"], value, expire_at)
                count += 1
            self._evict_if_needed()
            self._dirty = False
            return count
