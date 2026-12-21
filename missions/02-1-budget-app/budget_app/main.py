"""용돈 기입장 콘솔 프로그램 진입점.

실행 방법:
    cd budget_app && python main.py
    또는 미션 폴더에서 python -m budget_app.main
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Callable, TypeVar

# budget_app 폴더 안에서 `python main.py`로 실행해도 패키지 임포트가 되도록 보정
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from budget_app.models import Transaction
    from budget_app.services import BudgetService
    from budget_app.storage import Storage
    from budget_app.utils import (
        current_month,
        format_amount,
        format_change_rate,
        format_signed_amount,
        parse_amount,
        parse_tags,
        today_str,
        validate_date_str,
        validate_month_str,
    )
else:
    from .models import Transaction
    from .services import BudgetService
    from .storage import Storage
    from .utils import (
        current_month,
        format_amount,
        format_change_rate,
        format_signed_amount,
        parse_amount,
        parse_tags,
        today_str,
        validate_date_str,
        validate_month_str,
    )

T = TypeVar("T")
MAX_ATTEMPTS = 3

MENU = """
========================================
        💰 나만의 용돈 기입장
========================================
  1. 거래 추가
  2. 거래 목록
  3. 거래 검색
  4. 거래 수정
  5. 거래 삭제
  6. 월별 요약
  7. 카테고리 관리
  8. 예산 관리
  9. 백업 / 복원 / CSV 내보내기
  0. 종료
========================================"""


# ---------- 입력 헬퍼 ----------
def prompt_with_retry(label: str, validator: Callable[[str], T], attempts: int = MAX_ATTEMPTS) -> T | None:
    """검증에 통과할 때까지 최대 attempts회 다시 묻는다. 실패하면 None(메뉴 복귀)."""
    for attempt in range(1, attempts + 1):
        raw = input(label).strip()
        try:
            return validator(raw)
        except ValueError as exc:
            print(f"  ⚠️  {exc} ({attempt}/{attempts}회 시도)")
    print("  입력에 3회 실패해 메뉴로 돌아갑니다.")
    return None


def prompt_optional(label: str, validator: Callable[[str], T]) -> T | None:
    """Enter면 조건 없음(None), 입력하면 검증한다. 검색 조건용."""
    raw = input(label).strip()
    if not raw:
        return None
    return validator(raw)


def ask_type(label: str = "타입 (1: 수입, 2: 지출): ") -> str | None:
    def validate(raw: str) -> str:
        if raw == "1":
            return "income"
        if raw == "2":
            return "expense"
        raise ValueError("1(수입) 또는 2(지출)를 입력해 주세요.")

    return prompt_with_retry(label, validate)


def ask_category(service: BudgetService) -> str | None:
    names = service.category_names()
    print(f"  카테고리 목록: {', '.join(names) if names else '(없음 - 먼저 카테고리를 추가하세요)'}")

    def validate(raw: str) -> str:
        if raw not in names:
            raise ValueError(f"없는 카테고리입니다: {raw}")
        return raw

    return prompt_with_retry("카테고리: ", validate)


def print_transactions(transactions: list[Transaction]) -> None:
    """거래 목록을 표 형태로 출력한다."""
    if not transactions:
        print("  표시할 거래가 없습니다.")
        return
    print(f"  {'ID':>4}  {'날짜':<10}  {'타입':<4}  {'금액':>12}  {'카테고리':<8}  메모 [태그]")
    print("  " + "-" * 76)
    for t in transactions:
        type_label = "수입" if t.type == "income" else "지출"
        tags = f" [{', '.join(t.tags)}]" if t.tags else ""
        print(
            f"  {t.id:>4}  {t.date:<10}  {type_label:<4}  "
            f"{format_signed_amount(t.amount, t.type):>12}  {t.category:<8}  {t.memo}{tags}"
        )


def print_totals(transactions: list[Transaction]) -> None:
    income, expense = BudgetService.totals(transactions)
    print(
        f"  합계: 수입 {format_amount(income)} / 지출 {format_amount(expense)} "
        f"/ 잔액 {format_amount(income - expense)} (총 {len(transactions)}건)"
    )


# ---------- 메뉴 동작 ----------
def menu_add(service: BudgetService) -> None:
    print("\n[거래 추가]")
    type_ = ask_type()
    if type_ is None:
        return
    date = prompt_with_retry(
        f"날짜 YYYY-MM-DD (Enter: 오늘 {today_str()}): ",
        lambda raw: today_str() if not raw else validate_date_str(raw),
    )
    if date is None:
        return
    amount = prompt_with_retry("금액 (원): ", parse_amount)
    if amount is None:
        return
    category = ask_category(service)
    if category is None:
        return
    memo = input("메모 (선택): ").strip()
    tags = parse_tags(input("태그 (쉼표로 구분, 선택): "))
    try:
        transaction = service.add_transaction(type_, date, amount, category, memo, tags)
    except ValueError as exc:
        print(f"  ⚠️  {exc}")
        return
    print(f"  ✅ 추가 완료: id {transaction.id} / {transaction.date} / "
          f"{format_signed_amount(transaction.amount, transaction.type)} / {transaction.category}")


def menu_list(service: BudgetService) -> None:
    print("\n[거래 목록] (최신순)")
    transactions = service.list_transactions()
    print_transactions(transactions)
    print_totals(transactions)


def menu_search(service: BudgetService) -> None:
    print("\n[거래 검색] 조건은 Enter로 건너뛸 수 있고, 입력한 조건끼리 AND로 조합됩니다.")
    try:
        start = prompt_optional("시작 날짜 YYYY-MM-DD: ", validate_date_str)
        end = prompt_optional("종료 날짜 YYYY-MM-DD: ", validate_date_str)
        type_raw = input("타입 (1: 수입, 2: 지출, Enter: 전체): ").strip()
        type_ = {"1": "income", "2": "expense"}.get(type_raw)
        if type_raw and type_ is None:
            print("  ⚠️  타입은 1 또는 2로 입력해 주세요. 메뉴로 돌아갑니다.")
            return
        category = input("카테고리: ").strip() or None
        keyword = input("키워드 (메모/카테고리 검색): ").strip() or None
        min_amount = prompt_optional("최소 금액: ", parse_amount)
        max_amount = prompt_optional("최대 금액: ", parse_amount)
        tag = input("태그: ").strip() or None
    except ValueError as exc:
        print(f"  ⚠️  {exc} 메뉴로 돌아갑니다.")
        return
    results = service.search(
        start_date=start, end_date=end, type_=type_, category=category,
        keyword=keyword, min_amount=min_amount, max_amount=max_amount, tag=tag,
    )
    print(f"\n  검색 결과 {len(results)}건 (최신순)")
    print_transactions(results)
    print_totals(results)


def menu_update(service: BudgetService) -> None:
    print("\n[거래 수정] Enter를 누르면 기존 값을 유지합니다.")
    transaction_id = prompt_with_retry("수정할 거래 id: ", lambda raw: int(raw) if raw.isdigit() else (_ for _ in ()).throw(ValueError("id는 숫자로 입력해 주세요.")))
    if transaction_id is None:
        return
    try:
        current = service.get_transaction(transaction_id)
    except ValueError as exc:
        print(f"  ⚠️  {exc}")
        return
    print_transactions([current])

    fields: dict[str, object] = {}
    type_raw = input(f"타입 (1: 수입, 2: 지출, Enter: {current.type} 유지): ").strip()
    if type_raw:
        if type_raw not in ("1", "2"):
            print("  ⚠️  타입은 1 또는 2로 입력해 주세요. 메뉴로 돌아갑니다.")
            return
        fields["type"] = "income" if type_raw == "1" else "expense"

    date_raw = input(f"날짜 YYYY-MM-DD (Enter: {current.date} 유지): ").strip()
    if date_raw:
        try:
            fields["date"] = validate_date_str(date_raw)
        except ValueError as exc:
            print(f"  ⚠️  {exc} 메뉴로 돌아갑니다.")
            return

    amount_raw = input(f"금액 (Enter: {format_amount(current.amount)} 유지): ").strip()
    if amount_raw:
        try:
            fields["amount"] = parse_amount(amount_raw)
        except ValueError as exc:
            print(f"  ⚠️  {exc} 메뉴로 돌아갑니다.")
            return

    print(f"  카테고리 목록: {', '.join(service.category_names())}")
    category_raw = input(f"카테고리 (Enter: {current.category} 유지): ").strip()
    if category_raw:
        fields["category"] = category_raw

    memo_raw = input(f"메모 (Enter: '{current.memo}' 유지): ").strip()
    if memo_raw:
        fields["memo"] = memo_raw

    tags_raw = input(f"태그 쉼표 구분 (Enter: {', '.join(current.tags) or '없음'} 유지): ").strip()
    if tags_raw:
        fields["tags"] = parse_tags(tags_raw)

    try:
        updated = service.update_transaction(transaction_id, **fields)
    except ValueError as exc:
        print(f"  ⚠️  {exc}")
        return
    print(f"  ✅ 수정 완료: id {updated.id} / {updated.date} / "
          f"{format_signed_amount(updated.amount, updated.type)} / {updated.category} / {updated.memo}")


def menu_delete(service: BudgetService) -> None:
    print("\n[거래 삭제]")
    transaction_id = prompt_with_retry("삭제할 거래 id: ", lambda raw: int(raw) if raw.isdigit() else (_ for _ in ()).throw(ValueError("id는 숫자로 입력해 주세요.")))
    if transaction_id is None:
        return
    try:
        current = service.get_transaction(transaction_id)
    except ValueError as exc:
        print(f"  ⚠️  {exc}")
        return
    print_transactions([current])
    confirm = input("  정말 삭제할까요? (y/N): ").strip().lower()
    if confirm != "y":
        print("  삭제를 취소했습니다.")
        return
    service.delete_transaction(transaction_id)
    print(f"  ✅ id {transaction_id} 거래를 삭제했습니다.")


def menu_summary(service: BudgetService) -> None:
    print("\n[월별 요약]")
    month = prompt_with_retry(
        f"조회할 월 YYYY-MM (Enter: 이번 달 {current_month()}): ",
        lambda raw: current_month() if not raw else validate_month_str(raw),
    )
    if month is None:
        return
    summary = service.monthly_summary(month)
    print(f"\n  ===== {summary['month']} 요약 =====")
    print(f"  총수입: {format_amount(summary['total_income'])}  "
          f"({format_change_rate(summary['total_income'], summary['prev_income'])})")
    print(f"  총지출: {format_amount(summary['total_expense'])}  "
          f"({format_change_rate(summary['total_expense'], summary['prev_expense'])})")
    print(f"  잔액  : {format_amount(summary['balance'])}")

    print("\n  카테고리별 지출")
    for row in summary["by_category"]:
        print(f"    - {row['category']}: {format_amount(row['amount'])} ({row['ratio']:.1f}%)")
    print("\n  " + service.ascii_chart(summary["by_category"]).replace("\n", "\n  "))

    if summary["budget"] is not None:
        print(f"\n  월 예산: {format_amount(summary['budget'])} / "
              f"사용률 {summary['budget_usage_rate']:.1f}%")
        if summary["over_budget"]:
            over = summary["total_expense"] - summary["budget"]
            print(f"  ⚠️  예산 초과! {format_amount(over)}만큼 더 썼습니다.")
        elif summary["budget_usage_rate"] >= 80:
            print("  ⚠️  예산의 80% 이상을 사용했습니다. 지출에 주의하세요.")
    else:
        print("\n  이 달의 예산이 설정되지 않았습니다. (8. 예산 관리에서 설정)")


def menu_categories(service: BudgetService) -> None:
    while True:
        print("\n[카테고리 관리]  1. 목록  2. 추가  3. 삭제  0. 돌아가기")
        choice = input("선택: ").strip()
        if choice == "0":
            return
        if choice == "1":
            categories = service.list_categories()
            if not categories:
                print("  카테고리가 없습니다.")
            for c in categories:
                print(f"  - {c.name} ({c.kind})")
        elif choice == "2":
            name = input("새 카테고리 이름: ").strip()
            kind_raw = input("종류 (1: 수입, 2: 지출, 3: 둘 다, Enter: 둘 다): ").strip()
            kind = {"1": "income", "2": "expense", "3": "both", "": "both"}.get(kind_raw)
            if kind is None:
                print("  ⚠️  종류는 1/2/3 중 하나로 입력해 주세요.")
                continue
            try:
                service.add_category(name, kind)
                print(f"  ✅ 카테고리 '{name}' 추가 완료")
            except ValueError as exc:
                print(f"  ⚠️  {exc}")
        elif choice == "3":
            name = input("삭제할 카테고리 이름: ").strip()
            try:
                service.delete_category(name)
                print(f"  ✅ 카테고리 '{name}' 삭제 완료")
            except ValueError as exc:
                print(f"  ⚠️  {exc}")
        else:
            print("  ⚠️  0~3 중 하나를 입력해 주세요.")


def menu_budgets(service: BudgetService) -> None:
    while True:
        print("\n[예산 관리]  1. 예산 설정  2. 예산 목록  0. 돌아가기")
        choice = input("선택: ").strip()
        if choice == "0":
            return
        if choice == "1":
            month = prompt_with_retry(
                f"예산 월 YYYY-MM (Enter: 이번 달 {current_month()}): ",
                lambda raw: current_month() if not raw else validate_month_str(raw),
            )
            if month is None:
                continue
            amount = prompt_with_retry("예산 금액 (원): ", parse_amount)
            if amount is None:
                continue
            service.set_budget(month, amount)
            print(f"  ✅ {month} 예산 {format_amount(amount)} 설정 완료")
        elif choice == "2":
            budgets = service.list_budgets()
            if not budgets:
                print("  설정된 예산이 없습니다.")
            for b in budgets:
                print(f"  - {b.month}: {format_amount(b.amount)}")
        else:
            print("  ⚠️  0~2 중 하나를 입력해 주세요.")


def menu_backup(service: BudgetService) -> None:
    while True:
        print("\n[백업/복원]  1. 백업 만들기  2. 백업에서 복원  3. CSV 내보내기  0. 돌아가기")
        choice = input("선택: ").strip()
        if choice == "0":
            return
        if choice == "1":
            path = service.backup()
            print(f"  ✅ 백업 완료: {path.name}")
        elif choice == "2":
            backups = service.storage.list_backups()
            if not backups:
                print("  백업 파일이 없습니다.")
                continue
            for index, path in enumerate(backups, start=1):
                print(f"  {index}. {path.name}")
            raw = input("복원할 백업 번호: ").strip()
            if not raw.isdigit() or not (1 <= int(raw) <= len(backups)):
                print("  ⚠️  올바른 번호를 입력해 주세요.")
                continue
            print("  ⚠️  복원하면 현재 데이터가 백업 시점 내용으로 덮어써집니다!")
            confirm = input("  정말 복원할까요? (y/N): ").strip().lower()
            if confirm != "y":
                print("  복원을 취소했습니다.")
                continue
            restored = service.restore(backups[int(raw) - 1])
            print(f"  ✅ 복원 완료: {', '.join(restored)}")
        elif choice == "3":
            path = service.export_csv()
            print(f"  ✅ CSV 내보내기 완료: {path}")
        else:
            print("  ⚠️  0~3 중 하나를 입력해 주세요.")


def main() -> None:
    """메뉴 루프 진입점."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    service = BudgetService(Storage())
    actions: dict[str, Callable[[BudgetService], None]] = {
        "1": menu_add,
        "2": menu_list,
        "3": menu_search,
        "4": menu_update,
        "5": menu_delete,
        "6": menu_summary,
        "7": menu_categories,
        "8": menu_budgets,
        "9": menu_backup,
    }
    print("용돈 기입장에 오신 것을 환영합니다!")
    while True:
        print(MENU)
        try:
            choice = input("메뉴를 선택하세요 (0~9): ").strip()
            if choice == "0":
                print("프로그램을 종료합니다. 안녕히 가세요! 👋")
                return
            action = actions.get(choice)
            if action is None:
                print("  ⚠️  잘못된 입력입니다. 0~9 중 하나를 입력해 주세요.")
                continue
            action(service)
        except (EOFError, KeyboardInterrupt):
            print("\n프로그램을 종료합니다. 안녕히 가세요! 👋")
            return


if __name__ == "__main__":
    main()
