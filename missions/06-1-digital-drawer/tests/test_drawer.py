import sqlite3
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from digital_drawer import app


class DrawerTest(unittest.TestCase):
    def setUp(self):
        self.conn = app.connect(":memory:")
        app.init_db(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_schema_and_seed(self):
        for table in ("authors", "books", "members", "tags", "loans"):
            count = self.conn.execute(
                f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            self.assertGreaterEqual(count, 10, table)
        # 뷰 동작 확인
        self.assertGreater(
            self.conn.execute(
                "SELECT COUNT(*) FROM v_available_books").fetchone()[0], 0)

    def test_crud_book(self):
        book_id = app.add_book(self.conn, "테스트 책", 1, "9780000000001",
                               genre="소설", published_year=2026, copies=2)
        self.assertEqual(len(app.search_books(self.conn, "테스트")), 1)
        app.update_book(self.conn, book_id, genre="에세이")
        row = self.conn.execute(
            "SELECT genre FROM books WHERE id = ?", (book_id,)).fetchone()
        self.assertEqual(row[0], "에세이")
        app.delete_book(self.conn, book_id)
        self.assertEqual(len(app.search_books(self.conn, "테스트")), 0)

    def test_foreign_key_constraint(self):
        with self.assertRaises(sqlite3.IntegrityError):
            app.add_book(self.conn, "없는 저자 책", 9999, "9780000000002")
        self.conn.rollback()
        # 대출 이력이 있는 책은 RESTRICT로 삭제 불가
        with self.assertRaises(app.DrawerError):
            app.delete_book(self.conn, 1)

    def test_unique_and_check_constraints(self):
        with self.assertRaises(sqlite3.IntegrityError):  # ISBN 중복
            app.add_book(self.conn, "복제본", 1, "9788936433598")
        self.conn.rollback()
        with self.assertRaises(sqlite3.IntegrityError):  # 음수 재고 CHECK
            self.conn.execute(
                "UPDATE books SET available_copies = -1 WHERE id = 1")
        self.conn.rollback()

    def test_loan_and_return_transaction(self):
        before = self.conn.execute(
            "SELECT available_copies FROM books WHERE id = 2").fetchone()[0]
        loan_id = app.loan_book(self.conn, 2, 1, today=date(2026, 12, 21))
        after = self.conn.execute(
            "SELECT available_copies FROM books WHERE id = 2").fetchone()[0]
        self.assertEqual(after, before - 1)
        app.return_book(self.conn, loan_id, today=date(2026, 12, 25))
        restored = self.conn.execute(
            "SELECT available_copies FROM books WHERE id = 2").fetchone()[0]
        self.assertEqual(restored, before)

    def test_loan_rollback_when_no_stock(self):
        # 재고를 0으로 만든 뒤 대출 시도 -> 실패하고 대출 기록도 남지 않아야 한다
        self.conn.execute(
            "UPDATE books SET available_copies = 0 WHERE id = 2")
        self.conn.commit()
        loans_before = self.conn.execute(
            "SELECT COUNT(*) FROM loans").fetchone()[0]
        with self.assertRaises(app.DrawerError):
            app.loan_book(self.conn, 2, 1)
        loans_after = self.conn.execute(
            "SELECT COUNT(*) FROM loans").fetchone()[0]
        self.assertEqual(loans_before, loans_after)
        stock = self.conn.execute(
            "SELECT available_copies FROM books WHERE id = 2").fetchone()[0]
        self.assertEqual(stock, 0)

    def test_suspended_member_cannot_loan(self):
        with self.assertRaises(app.DrawerError):
            app.loan_book(self.conn, 2, 5)  # 5번 회원은 suspended

    def test_aggregate_query(self):
        rows = self.conn.execute(
            """SELECT genre, COUNT(*) FROM books
               GROUP BY genre ORDER BY genre""").fetchall()
        total = sum(r[1] for r in rows)
        self.assertEqual(total, 12)
        popular = self.conn.execute(
            """SELECT b.title, COUNT(l.id) AS c FROM books b
               JOIN loans l ON l.book_id = b.id
               GROUP BY b.id HAVING c >= 2""").fetchall()
        self.assertGreaterEqual(len(popular), 1)


if __name__ == "__main__":
    unittest.main()
