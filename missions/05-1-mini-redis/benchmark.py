"""SET/GET 벤치마크: 코어(store) 직접 호출 기준.

실행: python benchmark.py [횟수]
"""

from __future__ import annotations

import sys
import time

from mini_redis.store import MiniRedisStore


def main(n: int = 10_000) -> None:
    store = MiniRedisStore(max_items=n * 2)

    start = time.perf_counter()
    for i in range(n):
        store.set(f"key:{i}", f"value:{i}")
    set_elapsed = time.perf_counter() - start

    start = time.perf_counter()
    for i in range(n):
        assert store.get(f"key:{i}") == f"value:{i}"
    get_elapsed = time.perf_counter() - start

    print(f"SET {n:,}회: {set_elapsed:.4f}초 ({n / set_elapsed:,.0f} ops/s)")
    print(f"GET {n:,}회: {get_elapsed:.4f}초 ({n / get_elapsed:,.0f} ops/s)")
    print(f"합계: {set_elapsed + get_elapsed:.4f}초")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10_000)
