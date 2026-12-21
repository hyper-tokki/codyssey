"""용돈 기입장 단위 테스트.

실행: 미션 폴더에서 python3 -m unittest discover -s tests -v
또는   python3 -m unittest tests.test_budget -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from budget_app.models import Budget, Category, Transaction
from budget_app.services import BudgetService
from budget_app.storage import CorruptDataError, Storage


class BudgetAppTestCase(unittest.TestCase):
    """임시 디렉터리에 빈 저장소를 만들어 쓰는 공통 준비."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.storage = Storage(Path(self.tmp.name) / "data", corrupt_policy="raise")
        self.service = BudgetService(self.storage)
        self.service.add_category("용돈", "income")
        self.service.add_category("식비", "expense")
        self.service.add_category("교통", "expense")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def add_sample(self) -> None:
        self.service.add_transaction("income", "2026-11-25", 300000, "용돈", "11월 용돈", ["정기"])
        self.service.add_transaction("expense", "2026-11-26", 12000, "식비", "점심", ["외식"])
        self.service.add_transaction("income", "2026-12-01", 300000, "용돈", "12월 용돈", ["정기"])
        self.service.add_transaction("expense", "2026-12-02", 15000, "식비", "치킨 배달", ["외식"])
        self.service.add_transaction("expense", "2026-12-05", 8000, "식비", "카페", ["커피"])
        self.service.add_transaction("expense", "2026-12-10", 10000, "교통", "버스", [])


class TestModels(unittest.TestCase):
    def test_transaction_validation(self) -> None:
        ok = Transaction(id=1, type="expense", date="2026-12-21", amount=5000,
                         category="식비", memo="점심", tags=["외식", "외식", " "])
        self.assertEqual(ok.tags, ["외식"])  # 중복/공백 태그 정리
        self.assertEqual(ok.month, "2026-12")
        with self.assertRaises(ValueError):
            Transaction(id=2, type="spend", date="2026-12-21", amount=5000, category="식비")
        with self.assertRaises(ValueError):
            Transaction(id=2, type="expense", date="2026-02-30", amount=5000, category="식비")
        with self.assertRaises(ValueError):
            Transaction(id=2, type="expense", date="2026-12-21", amount=0, category="식비")
        with self.assertRaises(ValueError):
            Transaction(id=2, type="expense", date="2026-12-21", amount=-100, category="식비")

    def test_category_and_budget_validation(self) -> None:
        self.assertEqual(Category(name=" 식비 ").name, "식비")
        with self.assertRaises(ValueError):
            Category(name="  ")
        self.assertEqual(Budget(month="2026-12", amount=80000).amount, 80000)
        with self.assertRaises(ValueError):
            Budget(month="2026-13", amount=80000)


class TestTransactions(BudgetAppTestCase):
    def test_add_and_reject_unknown_category(self) -> None:
        t = self.service.add_transaction("expense", "2026-12-21", 9000, "식비", "저녁")
        self.assertEqual(t.id, 1)
        with self.assertRaises(ValueError):
            self.service.add_transaction("expense", "2026-12-21", 9000, "없는카테고리")
        self.assertEqual(len(self.service.list_transactions()), 1)

    def test_id_not_reused_after_delete(self) -> None:
        first = self.service.add_transaction("expense", "2026-12-21", 1000, "식비")
        self.service.delete_transaction(first.id)
        second = self.service.add_transaction("expense", "2026-12-21", 2000, "식비")
        self.assertGreater(second.id, first.id)  # last_id 덕분에 중복 없음

    def test_update_keeps_unspecified_fields(self) -> None:
        t = self.service.add_transaction("expense", "2026-12-21", 9000, "식비", "저녁", ["외식"])
        updated = self.service.update_transaction(t.id, amount=11000)
        self.assertEqual(updated.amount, 11000)
        self.assertEqual(updated.memo, "저녁")
        self.assertEqual(updated.tags, ["외식"])
        with self.assertRaises(ValueError):
            self.service.update_transaction(9999, amount=1)

    def test_search_combines_conditions(self) -> None:
        self.add_sample()
        results = self.service.search(
            start_date="2026-12-01", end_date="2026-12-31",
            type_="expense", category="식비", min_amount=10000,
        )
        self.assertEqual([t.memo for t in results], ["치킨 배달"])
        by_tag = self.service.search(tag="정기")
        self.assertEqual(len(by_tag), 2)
        self.assertEqual(by_tag[0].date, "2026-12-01")  # 최신순
        income, expense = self.service.totals(by_tag)
        self.assertEqual((income, expense), (600000, 0))

    def test_generator_streaming(self) -> None:
        self.add_sample()
        gen = self.service.iter_transactions()
        first = next(gen)  # 한 건씩 꺼낼 수 있다
        self.assertIsInstance(first, Transaction)
        self.assertEqual(1 + len(list(gen)), 6)


class TestCategoriesAndSummary(BudgetAppTestCase):
    def test_delete_category_blocked_when_in_use(self) -> None:
        self.service.add_transaction("expense", "2026-12-21", 9000, "식비")
        with self.assertRaises(ValueError):
            self.service.delete_category("식비")  # 거래가 있으면 차단 정책
        self.service.delete_category("교통")  # 안 쓰는 카테고리는 삭제 가능
        self.assertNotIn("교통", self.service.category_names())

    def test_monthly_summary_and_budget(self) -> None:
        self.add_sample()
        self.service.set_budget("2026-12", 30000)
        summary = self.service.monthly_summary("2026-12")
        self.assertEqual(summary["total_income"], 300000)
        self.assertEqual(summary["total_expense"], 33000)
        self.assertEqual(summary["balance"], 267000)
        self.assertEqual(summary["prev_expense"], 12000)
        food = next(r for r in summary["by_category"] if r["category"] == "식비")
        self.assertEqual(food["amount"], 23000)
        self.assertAlmostEqual(food["ratio"], 23000 / 33000 * 100, places=5)
        self.assertTrue(summary["over_budget"])
        self.assertAlmostEqual(summary["budget_usage_rate"], 110.0)

    def test_ascii_chart(self) -> None:
        chart = self.service.ascii_chart(
            [{"category": "식비", "amount": 23000, "ratio": 69.7},
             {"category": "교통", "amount": 10000, "ratio": 30.3}]
        )
        self.assertIn("█", chart)
        self.assertIn("식비", chart)


class TestStorage(BudgetAppTestCase):
    def test_missing_files_start_empty(self) -> None:
        fresh = Storage(Path(self.tmp.name) / "empty", corrupt_policy="raise")
        self.assertEqual(fresh.load_transactions(), [])
        self.assertEqual(fresh.load_settings()["last_id"], 0)

    def test_corrupt_json_raises_with_raise_policy(self) -> None:
        self.storage.transactions_path.write_text("{깨진 json", encoding="utf-8")
        with self.assertRaises(CorruptDataError):
            self.storage.load_transactions()

    def test_backup_and_restore(self) -> None:
        self.add_sample()
        backup_path = self.service.backup()
        self.assertTrue(backup_path.exists())
        self.assertRegex(backup_path.name, r"backup_\d{8}_\d{6}\.zip")
        # 데이터를 지운 뒤 복원하면 돌아온다
        for t in list(self.service.list_transactions()):
            self.service.delete_transaction(t.id)
        self.assertEqual(self.service.list_transactions(), [])
        restored = self.service.restore(backup_path)
        self.assertIn("transactions.json", restored)
        self.assertEqual(len(self.service.list_transactions()), 6)

    def test_export_csv(self) -> None:
        self.add_sample()
        csv_path = self.service.export_csv()
        text = csv_path.read_text(encoding="utf-8-sig")
        self.assertIn("id,type,date,amount,category,memo,tags", text)
        self.assertIn("치킨 배달", text)


if __name__ == "__main__":
    unittest.main()
