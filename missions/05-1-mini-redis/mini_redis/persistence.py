"""JSON 스냅샷 저장/복원.

저장은 임시 파일에 먼저 쓰고 ``os.replace``로 교체하는 원자적 방식이라,
쓰는 도중에 프로세스가 죽어도 기존 스냅샷이 깨지지 않는다.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Union

from .store import MiniRedisStore

PathLike = Union[str, os.PathLike]


def save_snapshot(store: MiniRedisStore, path: PathLike) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    state = store.export_state()
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=path.name + ".", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)  # 같은 파일시스템 안에서 원자적 교체
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return path


def load_snapshot(store: MiniRedisStore, path: PathLike) -> int:
    """스냅샷을 복원하고 항목 수를 반환한다. 파일이 없으면 0."""
    path = Path(path)
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as f:
        state = json.load(f)
    return store.import_state(state)
