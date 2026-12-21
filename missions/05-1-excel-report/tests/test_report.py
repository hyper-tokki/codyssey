"""집계 계산과 잘못된 행 처리 테스트."""

import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from excel_report.main import (  # noqa: E402
    aggregate_categories,
    aggregate_monthly,
    build_workbook,
    parse_transactions,
)

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample_transactions.csv"


class TestParseTransactions(unittest.TestCase):
    def test_skips_invalid_rows(self):
        transactions, skipped = parse_transactions(SAMPLE)
        self.assertEqual(skipped, 2)  # 날짜 형식 오류 1건 + 금액 오류 1건
        self.assertEqual(len(transactions), 36)

    def test_skips_bad_kind_and_nonpositive_amount(self):
        csv_text = (
            "날짜,구분,카테고리,금액,메모\n"
            "2026-12-01,수입,급여,1000000,정상\n"
            "2026-12-02,기타,식비,5000,구분 오류\n"
            "2026-12-03,지출,식비,-5000,음수 금액\n"
            "2026-12-04,지출,,5000,카테고리 없음\n"
        )
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", encoding="utf-8", delete=False
        ) as f:
            f.write(csv_text)
            path = Path(f.name)
        try:
            transactions, skipped = parse_transactions(path)
        finally:
            path.unlink()
        self.assertEqual(len(transactions), 1)
        self.assertEqual(skipped, 3)


class TestAggregation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.transactions, _ = parse_transactions(SAMPLE)

    def test_monthly_totals(self):
        monthly = {m["month"]: m for m in aggregate_monthly(self.transactions)}
        self.assertEqual(set(monthly), {"2026-10", "2026-11", "2026-12"})
        self.assertEqual(monthly["2026-10"]["income"], Decimal(2_950_000))
        self.assertEqual(monthly["2026-10"]["expense"], Decimal(1_136_000))
        self.assertEqual(monthly["2026-10"]["balance"], Decimal(1_814_000))
        self.assertEqual(monthly["2026-12"]["income"], Decimal(3_100_000))
        self.assertEqual(monthly["2026-12"]["expense"], Decimal(1_333_900))

    def test_month_over_month_change(self):
        monthly = aggregate_monthly(self.transactions)
        self.assertIsNone(monthly[0]["expense_change"])  # 첫 달은 비교 대상 없음
        self.assertEqual(monthly[1]["expense_change"], Decimal(1_201_900 - 1_136_000))
        self.assertAlmostEqual(
            monthly[1]["expense_change_rate"], 65_900 / 1_136_000, places=6
        )

    def test_category_totals_and_ratio(self):
        categories = aggregate_categories(self.transactions)
        self.assertEqual(categories[0]["category"], "주거")  # 월세 55만 × 3개월
        self.assertEqual(categories[0]["total"], Decimal(1_650_000))
        self.assertAlmostEqual(sum(c["ratio"] for c in categories), 1.0, places=6)
        totals = [c["total"] for c in categories]
        self.assertEqual(totals, sorted(totals, reverse=True))


class TestWorkbook(unittest.TestCase):
    def test_sheets_and_cells(self):
        transactions, _ = parse_transactions(SAMPLE)
        wb = build_workbook(transactions)
        self.assertEqual(wb.sheetnames, ["요약", "카테고리", "예산", "원본데이터"])
        summary = wb["요약"]
        self.assertEqual(summary["A3"].value, "2026-10")
        self.assertEqual(summary["B3"].value, 2_950_000)
        self.assertEqual(wb["카테고리"]["A3"].value, "주거")
        self.assertEqual(wb["원본데이터"].max_row, 37)  # 제목 행 + 거래 36건
        self.assertGreaterEqual(len(wb["카테고리"]._charts), 1)


if __name__ == "__main__":
    unittest.main()
