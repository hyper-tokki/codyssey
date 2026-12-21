"""JSON 파일 저장소.

- 파일이 없으면 빈 데이터로 시작한다.
- 깨진 JSON이면 안내 후 사용자가 선택한다(빈 데이터로 시작/종료).
- 쓰기는 atomic write: 임시 파일에 먼저 쓰고 os.replace로 교체해,
  쓰는 도중 프로그램이 죽어도 원본 파일이 반쯤 깨지지 않는다.
- settings.json의 last_id로 거래 id 중복을 방지한다.
- 백업은 data/backup_YYYYMMDD_HHMMSS.zip, 복원은 그 zip에서 되돌린다.
"""

from __future__ import annotations

import csv
import json
import os
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

try:  # 패키지로 실행할 때 (python -m budget_app.main)
    from .models import Budget, Category, Transaction
except ImportError:  # budget_app 폴더 안에서 python main.py로 실행할 때
    from models import Budget, Category, Transaction  # type: ignore[no-redef]

DATA_FILES = ("transactions.json", "categories.json", "budgets.json", "settings.json")


class CorruptDataError(Exception):
    """JSON 파일이 깨져 있어 읽을 수 없을 때 발생한다."""


class Storage:
    """data 디렉터리의 JSON 파일들을 읽고 쓰는 저장소."""

    def __init__(self, data_dir: Path | str | None = None, corrupt_policy: str = "prompt") -> None:
        """
        corrupt_policy: 깨진 JSON을 만났을 때의 동작.
            "prompt" 사용자 선택, "empty" 빈 데이터로 시작, "raise" 예외 발생.
        """
        if data_dir is None:
            data_dir = Path(__file__).resolve().parent / "data"
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.corrupt_policy = corrupt_policy

    # ---------- 경로 ----------
    @property
    def transactions_path(self) -> Path:
        return self.data_dir / "transactions.json"

    @property
    def categories_path(self) -> Path:
        return self.data_dir / "categories.json"

    @property
    def budgets_path(self) -> Path:
        return self.data_dir / "budgets.json"

    @property
    def settings_path(self) -> Path:
        return self.data_dir / "settings.json"

    # ---------- 저수준 JSON 입출력 ----------
    def _read_json(self, path: Path, default: Any) -> Any:
        """JSON 파일을 읽는다. 없으면 default, 깨졌으면 정책에 따라 처리."""
        if not path.exists():
            return default
        try:
            with path.open(encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            return self._handle_corrupt(path, default, exc)

    def _handle_corrupt(self, path: Path, default: Any, exc: Exception) -> Any:
        """깨진 JSON 처리: 안내 후 선택(기본 정책)."""
        if self.corrupt_policy == "raise":
            raise CorruptDataError(f"{path.name} 파일이 깨져 있습니다: {exc}") from exc
        if self.corrupt_policy == "empty":
            self._quarantine(path)
            return default
        # prompt
        print(f"\n⚠️  {path.name} 파일을 읽을 수 없습니다. (깨진 JSON: {exc})")
        print("  1) 깨진 파일을 .broken 으로 보관하고 빈 데이터로 시작")
        print("  2) 프로그램 종료 (파일을 직접 고친 뒤 다시 실행)")
        while True:
            choice = input("선택 (1/2): ").strip()
            if choice == "1":
                self._quarantine(path)
                return default
            if choice == "2":
                raise SystemExit("데이터 파일을 확인한 뒤 다시 실행해 주세요.")
            print("1 또는 2를 입력해 주세요.")

    @staticmethod
    def _quarantine(path: Path) -> None:
        """깨진 파일을 .broken 확장자로 옮겨 보관한다."""
        if path.exists():
            os.replace(path, path.with_suffix(path.suffix + ".broken"))

    @staticmethod
    def atomic_write_json(path: Path, data: Any) -> None:
        """임시 파일에 쓴 뒤 os.replace로 교체하는 atomic write."""
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_name, path)  # 같은 파일시스템이라 원자적 교체
        except BaseException:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    # ---------- 거래 ----------
    def load_transactions(self) -> list[Transaction]:
        raw = self._read_json(self.transactions_path, [])
        return [Transaction.from_dict(item) for item in raw]

    def iter_transactions(self) -> Iterator[Transaction]:
        """거래를 한 건씩 흘려보내는 제너레이터(스트리밍).

        전체 리스트를 한 번에 다루지 않고 yield로 하나씩 넘기므로,
        호출 쪽은 필요한 만큼만 소비할 수 있다.
        """
        for item in self._read_json(self.transactions_path, []):
            yield Transaction.from_dict(item)

    def save_transactions(self, transactions: list[Transaction]) -> None:
        self.atomic_write_json(self.transactions_path, [t.to_dict() for t in transactions])

    # ---------- 카테고리 ----------
    def load_categories(self) -> list[Category]:
        raw = self._read_json(self.categories_path, [])
        return [Category.from_dict(item) for item in raw]

    def save_categories(self, categories: list[Category]) -> None:
        self.atomic_write_json(self.categories_path, [c.to_dict() for c in categories])

    # ---------- 예산 ----------
    def load_budgets(self) -> list[Budget]:
        raw = self._read_json(self.budgets_path, [])
        return [Budget.from_dict(item) for item in raw]

    def save_budgets(self, budgets: list[Budget]) -> None:
        self.atomic_write_json(self.budgets_path, [b.to_dict() for b in budgets])

    # ---------- 설정 / id 발급 ----------
    def load_settings(self) -> dict[str, Any]:
        settings = self._read_json(self.settings_path, {"last_id": 0})
        if not isinstance(settings, dict):
            settings = {"last_id": 0}
        settings.setdefault("last_id", 0)
        return settings

    def save_settings(self, settings: dict[str, Any]) -> None:
        self.atomic_write_json(self.settings_path, settings)

    def next_id(self) -> int:
        """last_id를 1 올려 저장하고 반환한다. 삭제된 id를 재사용하지 않는다."""
        settings = self.load_settings()
        # 혹시 파일이 손으로 편집돼 last_id가 실제 최대 id보다 작아도 중복 방지
        existing_max = max((t.id for t in self.iter_transactions()), default=0)
        new_id = max(int(settings["last_id"]), existing_max) + 1
        settings["last_id"] = new_id
        self.save_settings(settings)
        return new_id

    # ---------- 백업 / 복원 / CSV ----------
    def backup(self) -> Path:
        """데이터 JSON 4종을 data/backup_YYYYMMDD_HHMMSS.zip으로 백업한다."""
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.data_dir / f"backup_{stamp}.zip"
        with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for name in DATA_FILES:
                path = self.data_dir / name
                if path.exists():
                    zf.write(path, arcname=name)
        return backup_path

    def list_backups(self) -> list[Path]:
        """백업 zip 목록을 최신순으로 반환한다."""
        return sorted(self.data_dir.glob("backup_*.zip"), reverse=True)

    def restore(self, backup_path: Path | str) -> list[str]:
        """백업 zip의 JSON으로 현재 데이터를 덮어쓴다. 복원한 파일명 목록 반환."""
        backup_path = Path(backup_path)
        restored: list[str] = []
        with zipfile.ZipFile(backup_path) as zf:
            for name in zf.namelist():
                # 허용된 데이터 파일만 복원 (경로 탈출 방지)
                if Path(name).name not in DATA_FILES:
                    continue
                data = json.loads(zf.read(name).decode("utf-8"))
                self.atomic_write_json(self.data_dir / Path(name).name, data)
                restored.append(Path(name).name)
        return restored

    def export_csv(self, transactions: list[Transaction], csv_path: Path | str | None = None) -> Path:
        """거래 목록을 CSV로 내보낸다(보너스). 기본 위치는 data/transactions.csv."""
        if csv_path is None:
            csv_path = self.data_dir / "transactions.csv"
        csv_path = Path(csv_path)
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "type", "date", "amount", "category", "memo", "tags"])
            for t in transactions:
                writer.writerow([t.id, t.type, t.date, t.amount, t.category, t.memo, ";".join(t.tags)])
        return csv_path
