"""보너스: SQLite 온라인 백업/복원 스크립트.

사용법:
    python3 scripts/backup_restore.py backup drawer.db drawer-backup.db
    python3 scripts/backup_restore.py restore drawer-backup.db drawer.db
"""
import sqlite3
import sys
from pathlib import Path


def copy_db(source: str, dest: str) -> None:
    if not Path(source).exists():
        raise SystemExit(f"원본 파일이 없습니다: {source}")
    src = sqlite3.connect(source)
    dst = sqlite3.connect(dest)
    try:
        with dst:
            src.backup(dst)
    finally:
        src.close()
        dst.close()
    print(f"{source} -> {dest} 복사 완료")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("backup", "restore"):
        raise SystemExit(__doc__)
    copy_db(sys.argv[2], sys.argv[3])
