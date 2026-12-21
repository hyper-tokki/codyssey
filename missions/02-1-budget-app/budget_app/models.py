"""용돈 기입장의 데이터 모델.

dataclass로 거래(Transaction), 카테고리(Category), 예산(Budget)을 정의하고,
``__post_init__``에서 생성 시점에 값 검증을 수행한다. 잘못된 값으로
객체가 만들어지는 것 자체를 막기 때문에, 이후 로직은 모델을 믿고 쓸 수 있다.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

TRANSACTION_TYPES = ("income", "expense")
CATEGORY_KINDS = ("income", "expense", "both")


def _validate_date(value: str) -> str:
    """YYYY-MM-DD 형식의 실제 존재하는 날짜인지 검증한다."""
    if not isinstance(value, str):
        raise ValueError("날짜는 YYYY-MM-DD 형식의 문자열이어야 합니다.")
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"날짜 형식이 올바르지 않습니다: {value!r} (예: 2026-12-21)") from None
    if parsed.strftime("%Y-%m-%d") != value:
        raise ValueError(f"날짜 형식이 올바르지 않습니다: {value!r} (예: 2026-12-21)")
    return value


def _validate_month(value: str) -> str:
    """YYYY-MM 형식의 월인지 검증한다."""
    if not isinstance(value, str):
        raise ValueError("월은 YYYY-MM 형식의 문자열이어야 합니다.")
    try:
        parsed = datetime.strptime(value, "%Y-%m")
    except ValueError:
        raise ValueError(f"월 형식이 올바르지 않습니다: {value!r} (예: 2026-12)") from None
    if parsed.strftime("%Y-%m") != value:
        raise ValueError(f"월 형식이 올바르지 않습니다: {value!r} (예: 2026-12)")
    return value


def _validate_amount(value: int) -> int:
    """금액이 양의 정수인지 검증한다. bool은 int의 하위형이라 따로 막는다."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("금액은 정수여야 합니다.")
    if value <= 0:
        raise ValueError("금액은 0보다 커야 합니다.")
    return value


@dataclass
class Transaction:
    """수입 또는 지출 거래 한 건."""

    id: int
    type: str  # "income" 또는 "expense"
    date: str  # YYYY-MM-DD
    amount: int  # 양의 정수 (원)
    category: str
    memo: str = ""
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if isinstance(self.id, bool) or not isinstance(self.id, int) or self.id <= 0:
            raise ValueError("거래 id는 양의 정수여야 합니다.")
        if self.type not in TRANSACTION_TYPES:
            raise ValueError(f"거래 타입은 income/expense 중 하나여야 합니다: {self.type!r}")
        self.date = _validate_date(self.date)
        self.amount = _validate_amount(self.amount)
        if not isinstance(self.category, str) or not self.category.strip():
            raise ValueError("카테고리는 비어 있을 수 없습니다.")
        self.category = self.category.strip()
        if not isinstance(self.memo, str):
            raise ValueError("메모는 문자열이어야 합니다.")
        self.memo = self.memo.strip()
        if not isinstance(self.tags, list) or not all(isinstance(t, str) for t in self.tags):
            raise ValueError("태그는 문자열 리스트여야 합니다.")
        # 공백 태그 제거 + 중복 제거(순서 유지)
        seen: set[str] = set()
        cleaned: list[str] = []
        for tag in self.tags:
            tag = tag.strip()
            if tag and tag not in seen:
                seen.add(tag)
                cleaned.append(tag)
        self.tags = cleaned

    @property
    def month(self) -> str:
        """거래가 속한 월(YYYY-MM)."""
        return self.date[:7]

    def to_dict(self) -> dict[str, Any]:
        """JSON 저장용 dict로 변환한다."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Transaction":
        """dict에서 거래를 복원한다. 검증은 __post_init__이 수행한다."""
        return cls(
            id=data["id"],
            type=data["type"],
            date=data["date"],
            amount=data["amount"],
            category=data["category"],
            memo=data.get("memo", ""),
            tags=list(data.get("tags", [])),
        )


@dataclass
class Category:
    """거래 분류 카테고리. kind는 income/expense/both 중 하나."""

    name: str
    kind: str = "both"

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("카테고리 이름은 비어 있을 수 없습니다.")
        self.name = self.name.strip()
        if self.kind not in CATEGORY_KINDS:
            raise ValueError(f"카테고리 종류는 income/expense/both 중 하나여야 합니다: {self.kind!r}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Category":
        return cls(name=data["name"], kind=data.get("kind", "both"))


@dataclass
class Budget:
    """특정 월(YYYY-MM)의 지출 예산."""

    month: str
    amount: int

    def __post_init__(self) -> None:
        self.month = _validate_month(self.month)
        self.amount = _validate_amount(self.amount)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Budget":
        return cls(month=data["month"], amount=data["amount"])
