"""실행 로그와 시간 측정 데코레이터.

데코레이터는 원래 함수 코드를 건드리지 않고 앞뒤에 공통 동작을 끼워 넣는다.
여기서는 logging 모듈로 기록하므로, main에서 logging 설정을 켜면 콘솔에
보이고 테스트에서는 조용히 지나간다.
"""

from __future__ import annotations

import functools
import logging
import time
from typing import Any, Callable, TypeVar

logger = logging.getLogger("budget_app")

F = TypeVar("F", bound=Callable[..., Any])


def log_execution(func: F) -> F:
    """함수 시작/종료와 예외를 로그로 남기는 데코레이터."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger.info("[실행] %s 시작", func.__name__)
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            logger.warning("[실행] %s 실패: %s", func.__name__, exc)
            raise
        logger.info("[실행] %s 완료", func.__name__)
        return result

    return wrapper  # type: ignore[return-value]


def measure_time(func: F) -> F:
    """함수 실행 시간을 측정해 로그로 남기는 데코레이터."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("[시간] %s %.2fms", func.__name__, elapsed_ms)

    return wrapper  # type: ignore[return-value]
