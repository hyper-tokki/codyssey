"""명령 파싱과 응답 형식.

프로토콜은 한 줄에 명령 하나인 단순한 인라인 방식이다.
공백으로 토큰을 나누되, 큰따옴표로 감싼 값은 하나로 취급한다
(예: ``SET greeting "hello world"``).

응답 형식은 redis-cli와 비슷하게 통일한다.
* 단순 문자열: ``OK``, ``PONG``
* 없는 값: ``(nil)``
* 정수: ``(integer) 3``
* 문자열 값: ``"value"``
* 목록: ``1) "a"`` 형태의 번호 목록, 비어 있으면 ``(empty list)``
* 해시: 필드/값을 번갈아 번호 목록으로
* 오류: ``(error) ERR ...``
"""

from __future__ import annotations

import shlex
from typing import Any, Optional

from .store import MiniRedisStore, WrongTypeError


class CommandError(Exception):
    """사용자에게 (error) 응답으로 돌려줄 명령 오류."""


class SimpleString(str):
    """따옴표 없이 그대로 출력하는 응답(OK, PONG 등)."""


def parse_command(line: str) -> list[str]:
    line = line.strip()
    if not line:
        return []
    try:
        return shlex.split(line)
    except ValueError as exc:
        raise CommandError(f"ERR Protocol error: {exc}") from exc


def format_response(value: Any) -> str:
    if value is None:
        return "(nil)"
    if isinstance(value, SimpleString):
        return str(value)
    if isinstance(value, bool):  # int보다 먼저 검사
        return f"(integer) {int(value)}"
    if isinstance(value, int):
        return f"(integer) {value}"
    if isinstance(value, str):
        return f'"{value}"'
    if isinstance(value, dict):
        if not value:
            return "(empty hash)"
        lines = []
        for i, (k, v) in enumerate(value.items(), 1):
            lines.append(f'{i}) "{k}"')
            lines.append(f'   "{v}"')
        return "\n".join(lines)
    if isinstance(value, (list, tuple)):
        if not value:
            return "(empty list)"
        return "\n".join(f'{i}) "{v}"' for i, v in enumerate(value, 1))
    return str(value)


def _arity(cmd: str, tokens: list[str], min_args: int, max_args: Optional[int] = None) -> None:
    n = len(tokens) - 1
    if n < min_args or (max_args is not None and n > max_args):
        raise CommandError(f"ERR wrong number of arguments for '{cmd.lower()}' command")


def _to_int(text: str, what: str = "value") -> int:
    try:
        return int(text)
    except ValueError:
        raise CommandError(f"ERR {what} is not an integer or out of range") from None


def _to_float(text: str, what: str = "value") -> float:
    try:
        return float(text)
    except ValueError:
        raise CommandError(f"ERR {what} is not a valid float") from None


class CommandExecutor:
    """연결(세션) 하나당 하나씩 존재하는 명령 실행기.

    MULTI/EXEC 큐는 연결별 상태라 저장소가 아닌 여기에 둔다.
    저장소 자체는 모든 연결이 공유한다.
    """

    def __init__(self, store: MiniRedisStore) -> None:
        self.store = store
        self.in_multi = False
        self.queue: list[list[str]] = []
        self.should_quit = False

    def execute_line(self, line: str) -> Optional[str]:
        """한 줄을 실행해 응답 문자열을 반환한다. 빈 줄이면 None."""
        try:
            tokens = parse_command(line)
        except CommandError as exc:
            return f"(error) {exc}"
        if not tokens:
            return None
        return self.execute(tokens)

    def execute(self, tokens: list[str]) -> str:
        cmd = tokens[0].upper()
        self.store.note_command()
        try:
            if cmd == "MULTI":
                _arity(cmd, tokens, 0, 0)
                if self.in_multi:
                    raise CommandError("ERR MULTI calls can not be nested")
                self.in_multi = True
                self.queue = []
                return format_response(SimpleString("OK"))
            if cmd == "EXEC":
                _arity(cmd, tokens, 0, 0)
                if not self.in_multi:
                    raise CommandError("ERR EXEC without MULTI")
                queued, self.queue = self.queue, []
                self.in_multi = False
                results = [self._dispatch(t) for t in queued]
                if not results:
                    return "(empty list)"
                return "\n".join(
                    f"{i}) {r}" for i, r in enumerate(results, 1)
                )
            if cmd == "DISCARD":
                _arity(cmd, tokens, 0, 0)
                if not self.in_multi:
                    raise CommandError("ERR DISCARD without MULTI")
                self.in_multi = False
                self.queue = []
                return format_response(SimpleString("OK"))
            if self.in_multi:
                self.queue.append(tokens)
                return format_response(SimpleString("QUEUED"))
            return self._dispatch(tokens)
        except CommandError as exc:
            return f"(error) {exc}"

    def _dispatch(self, tokens: list[str]) -> str:
        cmd = tokens[0].upper()
        store = self.store
        try:
            if cmd == "PING":
                _arity(cmd, tokens, 0, 1)
                return format_response(
                    SimpleString("PONG") if len(tokens) == 1 else tokens[1]
                )
            if cmd == "QUIT":
                self.should_quit = True
                return format_response(SimpleString("OK"))
            if cmd == "SET":
                _arity(cmd, tokens, 2)
                ex = None
                rest = tokens[3:]
                while rest:
                    option = rest[0].upper()
                    if option == "EX" and len(rest) >= 2:
                        ex = _to_float(rest[1], "EX")
                        if ex <= 0:
                            raise CommandError("ERR invalid expire time in 'set' command")
                        rest = rest[2:]
                    else:
                        raise CommandError("ERR syntax error")
                store.set(tokens[1], tokens[2], ex_seconds=ex)
                return format_response(SimpleString("OK"))
            if cmd == "GET":
                _arity(cmd, tokens, 1, 1)
                return format_response(store.get(tokens[1]))
            if cmd == "DEL":
                _arity(cmd, tokens, 1)
                return format_response(store.delete(*tokens[1:]))
            if cmd == "EXISTS":
                _arity(cmd, tokens, 1)
                return format_response(store.exists(*tokens[1:]))
            if cmd == "KEYS":
                _arity(cmd, tokens, 1, 1)
                return format_response(store.keys(tokens[1]))
            if cmd == "FLUSHALL":
                _arity(cmd, tokens, 0, 0)
                store.flushall()
                return format_response(SimpleString("OK"))
            if cmd == "TTL":
                _arity(cmd, tokens, 1, 1)
                return format_response(store.ttl(tokens[1]))
            if cmd == "EXPIRE":
                _arity(cmd, tokens, 2, 2)
                return format_response(
                    store.expire(tokens[1], _to_float(tokens[2], "expire"))
                )
            if cmd == "TYPE":
                _arity(cmd, tokens, 1, 1)
                return format_response(SimpleString(store.type_of(tokens[1])))
            if cmd == "LPUSH":
                _arity(cmd, tokens, 2)
                return format_response(store.lpush(tokens[1], *tokens[2:]))
            if cmd == "RPOP":
                _arity(cmd, tokens, 1, 1)
                return format_response(store.rpop(tokens[1]))
            if cmd == "LRANGE":
                _arity(cmd, tokens, 3, 3)
                return format_response(
                    store.lrange(
                        tokens[1], _to_int(tokens[2], "start"), _to_int(tokens[3], "stop")
                    )
                )
            if cmd == "HSET":
                _arity(cmd, tokens, 3)
                if len(tokens) % 2 != 0:
                    raise CommandError(
                        "ERR wrong number of arguments for 'hset' command"
                    )
                return format_response(store.hset(tokens[1], *tokens[2:]))
            if cmd == "HGET":
                _arity(cmd, tokens, 2, 2)
                return format_response(store.hget(tokens[1], tokens[2]))
            if cmd == "HGETALL":
                _arity(cmd, tokens, 1, 1)
                return format_response(store.hgetall(tokens[1]))
            if cmd == "INFO":
                _arity(cmd, tokens, 0, 0)
                info = store.info()
                lines = ["# Stats"] + [f"{k}:{v}" for k, v in info.items()]
                return format_response(SimpleString("\n".join(lines)))
            raise CommandError(f"ERR unknown command '{tokens[0]}'")
        except WrongTypeError as exc:
            return f"(error) {exc}"
        except CommandError as exc:
            return f"(error) {exc}"
        except ValueError as exc:
            return f"(error) ERR {exc}"
