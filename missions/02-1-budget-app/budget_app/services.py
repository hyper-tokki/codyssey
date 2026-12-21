"""용돈 기입장의 핵심 로직(서비스 계층).

화면(main)과 저장(storage) 사이에서 검증과 계산을 담당한다.
주요 함수에는 실행 로그/시간 측정 데코레이터를 적용했다.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator

try:
    from .decorators import log_execution, measure_time
    from .models import Budget, Category, Transaction
    from .storage import Storage
    from .utils import format_amount, previous_month, validate_month_str
except ImportError:
    from decorators import log_execution, measure_time  # type: ignore[no-redef]
    from models import Budget, Category, Transaction  # type: ignore[no-redef]
    from storage import Storage  # type: ignore[no-redef]
    from utils import format_amount, previous_month, validate_month_str  # type: ignore[no-redef]


class BudgetService:
    """거래/카테고리/예산/요약 로직."""

    def __init__(self, storage: Storage) -> None:
        self.storage = storage

    # ---------- 카테고리 ----------
    def list_categories(self) -> list[Category]:
        return self.storage.load_categories()

    def category_names(self) -> list[str]:
        return [c.name for c in self.list_categories()]

    @log_execution
    def add_category(self, name: str, kind: str = "both") -> Category:
        category = Category(name=name, kind=kind)
        categories = self.list_categories()
        if category.name in {c.name for c in categories}:
            raise ValueError(f"이미 있는 카테고리입니다: {category.name}")
        categories.append(category)
        self.storage.save_categories(categories)
        return category

    @log_execution
    def delete_category(self, name: str) -> None:
        """카테고리 삭제 정책: 사용 중인 거래가 있으면 삭제를 차단한다.

        거래의 카테고리가 사라지면 과거 기록의 의미가 깨지므로,
        먼저 거래를 수정/삭제한 뒤에만 카테고리를 지울 수 있다.
        """
        categories = self.list_categories()
        if name not in {c.name for c in categories}:
            raise ValueError(f"없는 카테고리입니다: {name}")
        used = sum(1 for t in self.storage.iter_transactions() if t.category == name)
        if used:
            raise ValueError(
                f"'{name}' 카테고리를 쓰는 거래가 {used}건 있어 삭제할 수 없습니다. "
                "거래를 먼저 수정하거나 삭제해 주세요."
            )
        self.storage.save_categories([c for c in categories if c.name != name])

    def _require_category(self, name: str) -> None:
        if name not in self.category_names():
            raise ValueError(
                f"없는 카테고리입니다: {name} (먼저 카테고리 관리에서 추가해 주세요)"
            )

    # ---------- 거래 ----------
    def iter_transactions(self) -> Iterator[Transaction]:
        """제너레이터로 거래를 한 건씩 스트리밍한다."""
        yield from self.storage.iter_transactions()

    @measure_time
    def list_transactions(self) -> list[Transaction]:
        """전체 거래를 최신순(날짜, id 내림차순)으로 반환한다."""
        return sorted(self.iter_transactions(), key=lambda t: (t.date, t.id), reverse=True)

    def get_transaction(self, transaction_id: int) -> Transaction:
        for t in self.iter_transactions():
            if t.id == transaction_id:
                return t
        raise ValueError(f"id {transaction_id}인 거래가 없습니다.")

    @log_execution
    @measure_time
    def add_transaction(
        self,
        type_: str,
        date: str,
        amount: int,
        category: str,
        memo: str = "",
        tags: list[str] | None = None,
    ) -> Transaction:
        self._require_category(category.strip())
        transaction = Transaction(
            id=self.storage.next_id(),
            type=type_,
            date=date,
            amount=amount,
            category=category,
            memo=memo,
            tags=tags or [],
        )
        transactions = self.storage.load_transactions()
        transactions.append(transaction)
        self.storage.save_transactions(transactions)
        return transaction

    @log_execution
    def update_transaction(self, transaction_id: int, **fields: Any) -> Transaction:
        """id 기준 수정. fields에 없는 값은 기존 값을 유지한다."""
        transactions = self.storage.load_transactions()
        for index, current in enumerate(transactions):
            if current.id != transaction_id:
                continue
            merged = current.to_dict()
            for key in ("type", "date", "amount", "category", "memo", "tags"):
                if key in fields and fields[key] is not None:
                    merged[key] = fields[key]
            self._require_category(str(merged["category"]).strip())
            updated = Transaction.from_dict(merged)  # __post_init__ 재검증
            transactions[index] = updated
            self.storage.save_transactions(transactions)
            return updated
        raise ValueError(f"id {transaction_id}인 거래가 없습니다.")

    @log_execution
    def delete_transaction(self, transaction_id: int) -> Transaction:
        transactions = self.storage.load_transactions()
        for index, current in enumerate(transactions):
            if current.id == transaction_id:
                removed = transactions.pop(index)
                self.storage.save_transactions(transactions)
                return removed
        raise ValueError(f"id {transaction_id}인 거래가 없습니다.")

    # ---------- 검색 ----------
    @measure_time
    def search(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        type_: str | None = None,
        category: str | None = None,
        keyword: str | None = None,
        min_amount: int | None = None,
        max_amount: int | None = None,
        tag: str | None = None,
    ) -> list[Transaction]:
        """기간/타입/카테고리/키워드/금액범위/태그 조건을 AND로 조합해 검색한다.

        지정하지 않은(None) 조건은 무시하므로, 원하는 조건만 골라 조합할 수 있다.
        결과는 최신순으로 반환한다.
        """
        results: list[Transaction] = []
        for t in self.iter_transactions():  # 제너레이터 스트리밍으로 한 건씩 검사
            if start_date and t.date < start_date:
                continue
            if end_date and t.date > end_date:
                continue
            if type_ and t.type != type_:
                continue
            if category and t.category != category:
                continue
            if keyword and keyword not in t.memo and keyword not in t.category:
                continue
            if min_amount is not None and t.amount < min_amount:
                continue
            if max_amount is not None and t.amount > max_amount:
                continue
            if tag and tag not in t.tags:
                continue
            results.append(t)
        return sorted(results, key=lambda t: (t.date, t.id), reverse=True)

    @staticmethod
    def totals(transactions: list[Transaction]) -> tuple[int, int]:
        """(총수입, 총지출) 합계를 반환한다."""
        income = sum(t.amount for t in transactions if t.type == "income")
        expense = sum(t.amount for t in transactions if t.type == "expense")
        return income, expense

    # ---------- 예산 ----------
    @log_execution
    def set_budget(self, month: str, amount: int) -> Budget:
        budget = Budget(month=validate_month_str(month), amount=amount)
        budgets = [b for b in self.storage.load_budgets() if b.month != budget.month]
        budgets.append(budget)
        budgets.sort(key=lambda b: b.month)
        self.storage.save_budgets(budgets)
        return budget

    def get_budget(self, month: str) -> Budget | None:
        for budget in self.storage.load_budgets():
            if budget.month == month:
                return budget
        return None

    def list_budgets(self) -> list[Budget]:
        return sorted(self.storage.load_budgets(), key=lambda b: b.month)

    # ---------- 월별 요약 ----------
    @measure_time
    def monthly_summary(self, month: str) -> dict[str, Any]:
        """월별 요약: 총수입/지출/잔액, 카테고리별 지출·비율, 전월 대비, 예산 사용률."""
        month = validate_month_str(month)
        prev = previous_month(month)

        income = expense = prev_income = prev_expense = 0
        by_category: dict[str, int] = {}
        for t in self.iter_transactions():
            if t.month == month:
                if t.type == "income":
                    income += t.amount
                else:
                    expense += t.amount
                    by_category[t.category] = by_category.get(t.category, 0) + t.amount
            elif t.month == prev:
                if t.type == "income":
                    prev_income += t.amount
                else:
                    prev_expense += t.amount

        category_rows = [
            {
                "category": name,
                "amount": amount,
                "ratio": (amount / expense * 100) if expense else 0.0,
            }
            for name, amount in sorted(by_category.items(), key=lambda kv: kv[1], reverse=True)
        ]

        budget = self.get_budget(month)
        budget_amount = budget.amount if budget else None
        usage_rate = (expense / budget_amount * 100) if budget_amount else None

        return {
            "month": month,
            "total_income": income,
            "total_expense": expense,
            "balance": income - expense,
            "by_category": category_rows,
            "prev_month": prev,
            "prev_income": prev_income,
            "prev_expense": prev_expense,
            "budget": budget_amount,
            "budget_usage_rate": usage_rate,
            "over_budget": bool(budget_amount is not None and expense > budget_amount),
        }

    @staticmethod
    def ascii_chart(category_rows: list[dict[str, Any]], width: int = 30) -> str:
        """카테고리별 지출을 ASCII 막대 차트로 그린다(보너스)."""
        if not category_rows:
            return "(지출 내역이 없습니다)"
        max_amount = max(row["amount"] for row in category_rows)
        lines: list[str] = []
        for row in category_rows:
            bar_len = int(row["amount"] / max_amount * width) if max_amount else 0
            bar = "█" * max(bar_len, 1)
            lines.append(
                f"{row['category']:<8} {bar:<{width}} {format_amount(row['amount'])} ({row['ratio']:.1f}%)"
            )
        return "\n".join(lines)

    # ---------- 백업/복원/CSV ----------
    @log_execution
    def backup(self) -> Path:
        return self.storage.backup()

    @log_execution
    def restore(self, backup_path: Path | str) -> list[str]:
        return self.storage.restore(backup_path)

    @log_execution
    def export_csv(self, csv_path: Path | str | None = None) -> Path:
        return self.storage.export_csv(self.list_transactions(), csv_path)
