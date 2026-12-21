"""엑셀 자동화 가계부 리포트 생성기.

거래 CSV를 읽어 월별/카테고리별 집계를 계산하고,
openpyxl로 서식과 차트가 적용된 엑셀 리포트를 생성한다.
원본 CSV는 읽기만 하며 수정하지 않는다.
"""

from __future__ import annotations

import argparse
import csv
import sys
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# 카테고리별 월 예산 (원). '예산' 시트에서 최신 월 지출과 비교한다.
MONTHLY_BUDGETS: dict[str, int] = {
    "주거": 600_000,
    "식비": 400_000,
    "교통": 80_000,
    "통신": 60_000,
    "여가": 100_000,
    "쇼핑": 150_000,
    "의료": 50_000,
    "교육": 100_000,
}

HEADER_FILL = PatternFill("solid", fgColor="6C5CE7")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=14, color="2D2A45")
MONEY_FORMAT = '#,##0"원"'
PERCENT_FORMAT = "0.0%"
HIGHLIGHT_FILL = PatternFill("solid", fgColor="FFE3EC")


@dataclass(frozen=True)
class Transaction:
    """검증을 통과한 거래 한 건."""

    date: datetime
    kind: str  # "수입" 또는 "지출"
    category: str
    amount: Decimal
    memo: str

    @property
    def month(self) -> str:
        return self.date.strftime("%Y-%m")


def parse_transactions(csv_path: Path) -> tuple[list[Transaction], int]:
    """CSV를 읽어 (정상 거래 목록, 건너뛴 행 수)를 반환한다.

    날짜 형식(YYYY-MM-DD)이 아니거나 금액이 숫자가 아니거나
    구분이 수입/지출이 아닌 행은 건너뛴다. 원본 파일은 수정하지 않는다.
    """
    transactions: list[Transaction] = []
    skipped = 0

    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                date = datetime.strptime((row.get("날짜") or "").strip(), "%Y-%m-%d")
                kind = (row.get("구분") or "").strip()
                if kind not in ("수입", "지출"):
                    raise ValueError(f"알 수 없는 구분: {kind!r}")
                amount = Decimal((row.get("금액") or "").strip().replace(",", ""))
                if amount <= 0:
                    raise ValueError("금액은 양수여야 합니다")
                category = (row.get("카테고리") or "").strip()
                if not category:
                    raise ValueError("카테고리가 비어 있습니다")
            except (ValueError, InvalidOperation):
                skipped += 1
                continue
            transactions.append(
                Transaction(
                    date=date,
                    kind=kind,
                    category=category,
                    amount=amount,
                    memo=(row.get("메모") or "").strip(),
                )
            )

    transactions.sort(key=lambda t: t.date)
    return transactions, skipped


def aggregate_monthly(transactions: list[Transaction]) -> list[dict]:
    """월별 총수입/총지출/잔액과 전월 대비 지출 증감을 계산한다."""
    income: dict[str, Decimal] = defaultdict(Decimal)
    expense: dict[str, Decimal] = defaultdict(Decimal)
    for t in transactions:
        if t.kind == "수입":
            income[t.month] += t.amount
        else:
            expense[t.month] += t.amount

    rows: list[dict] = []
    prev_expense: Decimal | None = None
    for month in sorted(set(income) | set(expense)):
        inc, exp = income[month], expense[month]
        if prev_expense is None or prev_expense == 0:
            change, change_rate = None, None
        else:
            change = exp - prev_expense
            change_rate = float(change / prev_expense)
        rows.append(
            {
                "month": month,
                "income": inc,
                "expense": exp,
                "balance": inc - exp,
                "expense_change": change,
                "expense_change_rate": change_rate,
            }
        )
        prev_expense = exp
    return rows


def aggregate_categories(transactions: list[Transaction]) -> list[dict]:
    """카테고리별 지출 합계와 전체 지출 대비 비율을 계산한다 (합계 내림차순)."""
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for t in transactions:
        if t.kind == "지출":
            totals[t.category] += t.amount
    grand_total = sum(totals.values(), Decimal(0))
    return [
        {
            "category": category,
            "total": total,
            "ratio": float(total / grand_total) if grand_total else 0.0,
        }
        for category, total in sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    ]


def _display_width(text: str) -> int:
    """한글 등 전각 문자를 2칸으로 세는 표시 너비."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def _auto_width(ws) -> None:
    """셀 내용 길이에 맞춰 열 너비를 자동 조정한다."""
    widths: dict[int, int] = defaultdict(int)
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is None:
                continue
            text = f"{cell.value:,.0f}" if isinstance(cell.value, (int, float, Decimal)) else str(cell.value)
            widths[cell.column] = max(widths[cell.column], _display_width(text))
    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = min(max(width + 4, 12), 42)


def _write_header(ws, row: int, headers: list[str]) -> None:
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _money(cell) -> None:
    cell.number_format = MONEY_FORMAT
    cell.alignment = Alignment(horizontal="right")


def build_workbook(transactions: list[Transaction]) -> Workbook:
    """요약/카테고리/예산/원본데이터 시트로 구성된 워크북을 만든다."""
    monthly = aggregate_monthly(transactions)
    categories = aggregate_categories(transactions)

    wb = Workbook()

    # --- 요약 시트: 월별 표 ---
    ws = wb.active
    ws.title = "요약"
    ws["A1"] = "월별 가계부 요약"
    ws["A1"].font = TITLE_FONT
    headers = ["월", "총수입", "총지출", "잔액", "전월 대비 지출 증감", "전월 대비 지출 증감률"]
    _write_header(ws, 2, headers)
    row = 3
    for m in monthly:
        ws.cell(row=row, column=1, value=m["month"]).alignment = Alignment(horizontal="center")
        for col, key in ((2, "income"), (3, "expense"), (4, "balance")):
            cell = ws.cell(row=row, column=col, value=float(m[key]))
            _money(cell)
        if m["expense_change"] is None:
            ws.cell(row=row, column=5, value="-").alignment = Alignment(horizontal="center")
            ws.cell(row=row, column=6, value="-").alignment = Alignment(horizontal="center")
        else:
            cell = ws.cell(row=row, column=5, value=float(m["expense_change"]))
            _money(cell)
            cell = ws.cell(row=row, column=6, value=m["expense_change_rate"])
            cell.number_format = PERCENT_FORMAT
            cell.alignment = Alignment(horizontal="right")
        row += 1
    # 합계 행
    ws.cell(row=row, column=1, value="합계").font = Font(bold=True)
    for col, key in ((2, "income"), (3, "expense"), (4, "balance")):
        cell = ws.cell(row=row, column=col, value=float(sum(m[key] for m in monthly)))
        cell.font = Font(bold=True)
        _money(cell)
    ws.freeze_panes = "A3"
    _auto_width(ws)

    # --- 카테고리 시트: 표 + 차트 + 조건부 서식 ---
    ws = wb.create_sheet("카테고리")
    ws["A1"] = "카테고리별 지출 (전체 기간)"
    ws["A1"].font = TITLE_FONT
    _write_header(ws, 2, ["카테고리", "지출 합계", "비율"])
    for i, c in enumerate(categories):
        r = 3 + i
        ws.cell(row=r, column=1, value=c["category"])
        cell = ws.cell(row=r, column=2, value=float(c["total"]))
        _money(cell)
        cell = ws.cell(row=r, column=3, value=c["ratio"])
        cell.number_format = PERCENT_FORMAT
        cell.alignment = Alignment(horizontal="right")
    last = 2 + len(categories)
    if categories:
        # 조건부 서식: 지출 상위 3개 카테고리 행 강조
        top_n = min(3, len(categories))
        ws.conditional_formatting.add(
            f"A3:C{last}",
            FormulaRule(
                formula=[f"$B3>=LARGE($B$3:$B${last},{top_n})"],
                fill=HIGHLIGHT_FILL,
                font=Font(bold=True),
            ),
        )
        # 막대 차트
        bar = BarChart()
        bar.title = "카테고리별 지출 합계"
        bar.y_axis.title = "원"
        bar.x_axis.title = "카테고리"
        bar.add_data(Reference(ws, min_col=2, min_row=2, max_row=last), titles_from_data=True)
        bar.set_categories(Reference(ws, min_col=1, min_row=3, max_row=last))
        bar.legend = None
        bar.width, bar.height = 16, 9
        ws.add_chart(bar, "E2")
        # 원형 차트
        pie = PieChart()
        pie.title = "카테고리별 지출 비율"
        pie.add_data(Reference(ws, min_col=2, min_row=2, max_row=last), titles_from_data=True)
        pie.set_categories(Reference(ws, min_col=1, min_row=3, max_row=last))
        pie.width, pie.height = 14, 9
        ws.add_chart(pie, "E21")
    ws.freeze_panes = "A3"
    _auto_width(ws)

    # --- 예산 시트 (보너스): 최신 월 예산 대비 사용률 ---
    ws = wb.create_sheet("예산")
    latest_month = monthly[-1]["month"] if monthly else "-"
    ws["A1"] = f"예산 대비 사용률 ({latest_month})"
    ws["A1"].font = TITLE_FONT
    _write_header(ws, 2, ["카테고리", "월 예산", f"{latest_month} 지출", "사용률", "상태"])
    spent_latest: dict[str, Decimal] = defaultdict(Decimal)
    for t in transactions:
        if t.kind == "지출" and t.month == latest_month:
            spent_latest[t.category] += t.amount
    r = 3
    for category, budget in MONTHLY_BUDGETS.items():
        spent = spent_latest.get(category, Decimal(0))
        usage = float(spent / budget) if budget else 0.0
        ws.cell(row=r, column=1, value=category)
        cell = ws.cell(row=r, column=2, value=budget)
        _money(cell)
        cell = ws.cell(row=r, column=3, value=float(spent))
        _money(cell)
        cell = ws.cell(row=r, column=4, value=usage)
        cell.number_format = PERCENT_FORMAT
        cell.alignment = Alignment(horizontal="right")
        ws.cell(row=r, column=5, value="⚠️ 초과" if usage > 1 else "정상").alignment = Alignment(
            horizontal="center"
        )
        r += 1
    if r > 3:
        # 사용률 100% 초과 행 강조
        ws.conditional_formatting.add(
            f"A3:E{r - 1}",
            FormulaRule(formula=["$D3>1"], fill=HIGHLIGHT_FILL, font=Font(bold=True, color="C2185B")),
        )
    ws.freeze_panes = "A3"
    _auto_width(ws)

    # --- 원본데이터 시트: 검증을 통과한 거래 ---
    ws = wb.create_sheet("원본데이터")
    _write_header(ws, 1, ["날짜", "구분", "카테고리", "금액", "메모"])
    for i, t in enumerate(transactions):
        r = 2 + i
        ws.cell(row=r, column=1, value=t.date.strftime("%Y-%m-%d")).alignment = Alignment(
            horizontal="center"
        )
        ws.cell(row=r, column=2, value=t.kind).alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=3, value=t.category)
        cell = ws.cell(row=r, column=4, value=float(t.amount))
        _money(cell)
        ws.cell(row=r, column=5, value=t.memo)
    ws.auto_filter.ref = f"A1:E{1 + len(transactions)}"
    ws.freeze_panes = "A2"
    _auto_width(ws)

    return wb


def main(argv: list[str] | None = None) -> int:
    base = Path(__file__).resolve().parent.parent  # missions/05-1-excel-report/
    parser = argparse.ArgumentParser(description="거래 CSV로 가계부 엑셀 리포트를 생성합니다.")
    parser.add_argument(
        "--input",
        type=Path,
        default=base / "data" / "sample_transactions.csv",
        help="입력 CSV 경로 (기본: data/sample_transactions.csv)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=base / "output" / "budget_report.xlsx",
        help="출력 xlsx 경로 (기본: output/budget_report.xlsx)",
    )
    args = parser.parse_args(argv)

    if not args.input.exists():
        print(f"입력 파일을 찾을 수 없습니다: {args.input}", file=sys.stderr)
        return 1

    transactions, skipped = parse_transactions(args.input)
    print(f"읽은 거래: {len(transactions)}건, 건너뛴 행: {skipped}건")
    if not transactions:
        print("정상 거래가 없어 리포트를 만들 수 없습니다.", file=sys.stderr)
        return 1

    for m in aggregate_monthly(transactions):
        print(
            f"{m['month']}  수입 {m['income']:,.0f}원  "
            f"지출 {m['expense']:,.0f}원  잔액 {m['balance']:,.0f}원"
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    build_workbook(transactions).save(args.output)
    print(f"리포트 생성 완료: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
