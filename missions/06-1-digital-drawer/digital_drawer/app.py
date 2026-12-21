"""디지털 서랍장 CLI: SQLite 도서 관리 (CRUD + 대출/반납 트랜잭션).

사용 예:
    python3 -m digital_drawer.app --db drawer.db init
    python3 -m digital_drawer.app --db drawer.db list-books
    python3 -m digital_drawer.app --db drawer.db loan --book-id 1 --member-id 2
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent


class DrawerError(Exception):
    """사용자에게 보여줄 도메인 오류."""


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection, with_seed: bool = True) -> None:
    conn.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    if with_seed:
        conn.executescript((HERE / "seed.sql").read_text(encoding="utf-8"))
    conn.commit()


def add_author(conn, name, country=None, birth_year=None) -> int:
    cur = conn.execute(
        "INSERT INTO authors(name, country, birth_year) VALUES (?, ?, ?)",
        (name, country, birth_year),
    )
    conn.commit()
    return cur.lastrowid


def add_book(conn, title, author_id, isbn, genre="미분류",
             published_year=None, copies=1) -> int:
    cur = conn.execute(
        """INSERT INTO books(title, author_id, isbn, genre, published_year,
                             total_copies, available_copies)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (title, author_id, isbn, genre, published_year, copies, copies),
    )
    conn.commit()
    return cur.lastrowid


def list_books(conn, only_available=False) -> list[sqlite3.Row]:
    sql = """SELECT b.id, b.title, a.name AS author, b.genre,
                    b.available_copies, b.total_copies
             FROM books b JOIN authors a ON a.id = b.author_id"""
    if only_available:
        sql += " WHERE b.available_copies > 0"
    sql += " ORDER BY b.title"
    return conn.execute(sql).fetchall()


def search_books(conn, keyword) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT b.id, b.title, a.name AS author, b.available_copies
           FROM books b JOIN authors a ON a.id = b.author_id
           WHERE b.title LIKE ? OR a.name LIKE ?
           ORDER BY b.title""",
        (f"%{keyword}%", f"%{keyword}%"),
    ).fetchall()


def update_book(conn, book_id, *, title=None, genre=None,
                published_year=None) -> None:
    fields, values = [], []
    for column, value in (("title", title), ("genre", genre),
                          ("published_year", published_year)):
        if value is not None:
            fields.append(f"{column} = ?")
            values.append(value)
    if not fields:
        raise DrawerError("수정할 값이 없습니다.")
    values.append(book_id)
    cur = conn.execute(
        f"UPDATE books SET {', '.join(fields)} WHERE id = ?", values)
    if cur.rowcount == 0:
        raise DrawerError(f"책 id={book_id}를 찾을 수 없습니다.")
    conn.commit()


def delete_book(conn, book_id) -> None:
    try:
        cur = conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise DrawerError(
            "대출 이력이 있는 책은 삭제할 수 없습니다(ON DELETE RESTRICT)."
        ) from exc
    if cur.rowcount == 0:
        raise DrawerError(f"책 id={book_id}를 찾을 수 없습니다.")
    conn.commit()


def loan_book(conn, book_id, member_id, loan_days=14,
              today: date | None = None) -> int:
    """대출 트랜잭션: 재고 감소 + 대출 기록을 원자적으로 처리한다.

    재고가 없거나 회원이 정지 상태면 예외를 던지고 전체를 롤백한다.
    """
    today = today or date.today()
    try:
        conn.execute("BEGIN IMMEDIATE")
        member = conn.execute(
            "SELECT status FROM members WHERE id = ?", (member_id,)
        ).fetchone()
        if member is None:
            raise DrawerError(f"회원 id={member_id}를 찾을 수 없습니다.")
        if member["status"] != "active":
            raise DrawerError("정지된 회원은 대출할 수 없습니다.")
        cur = conn.execute(
            """UPDATE books SET available_copies = available_copies - 1
               WHERE id = ? AND available_copies > 0""",
            (book_id,),
        )
        if cur.rowcount == 0:
            raise DrawerError("대출 가능한 재고가 없습니다.")
        cur = conn.execute(
            """INSERT INTO loans(book_id, member_id, loan_date, due_date)
               VALUES (?, ?, ?, ?)""",
            (book_id, member_id, today.isoformat(),
             (today + timedelta(days=loan_days)).isoformat()),
        )
        loan_id = cur.lastrowid
        conn.commit()
        return loan_id
    except BaseException:
        conn.rollback()
        raise


def return_book(conn, loan_id, today: date | None = None) -> None:
    """반납 트랜잭션: 반납 시각 기록 + 재고 복원을 원자적으로 처리한다."""
    today = today or date.today()
    try:
        conn.execute("BEGIN IMMEDIATE")
        loan = conn.execute(
            "SELECT book_id, returned_at FROM loans WHERE id = ?", (loan_id,)
        ).fetchone()
        if loan is None:
            raise DrawerError(f"대출 id={loan_id}를 찾을 수 없습니다.")
        if loan["returned_at"] is not None:
            raise DrawerError("이미 반납된 대출입니다.")
        conn.execute(
            "UPDATE loans SET returned_at = ? WHERE id = ?",
            (today.isoformat(), loan_id),
        )
        conn.execute(
            """UPDATE books
               SET available_copies = MIN(available_copies + 1, total_copies)
               WHERE id = ?""",
            (loan["book_id"],),
        )
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def stats(conn) -> dict:
    row = conn.execute(
        """SELECT (SELECT COUNT(*) FROM books)   AS books,
                  (SELECT COUNT(*) FROM members) AS members,
                  (SELECT COUNT(*) FROM loans WHERE returned_at IS NULL)
                      AS open_loans"""
    ).fetchone()
    return dict(row)


def _print_rows(rows) -> None:
    for row in rows:
        print(" | ".join(str(v) for v in tuple(row)))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="디지털 서랍장 (도서 관리)")
    parser.add_argument("--db", default="drawer.db", help="SQLite 파일 경로")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="스키마+샘플 데이터로 초기화")
    sub.add_parser("list-books", help="도서 목록")
    p = sub.add_parser("search", help="제목/저자 검색")
    p.add_argument("keyword")
    p = sub.add_parser("add-book", help="도서 추가")
    p.add_argument("--title", required=True)
    p.add_argument("--author-id", type=int, required=True)
    p.add_argument("--isbn", required=True)
    p.add_argument("--genre", default="미분류")
    p.add_argument("--year", type=int)
    p.add_argument("--copies", type=int, default=1)
    p = sub.add_parser("update-book", help="도서 수정")
    p.add_argument("--book-id", type=int, required=True)
    p.add_argument("--title")
    p.add_argument("--genre")
    p.add_argument("--year", type=int)
    p = sub.add_parser("delete-book", help="도서 삭제")
    p.add_argument("--book-id", type=int, required=True)
    p = sub.add_parser("loan", help="대출 (트랜잭션)")
    p.add_argument("--book-id", type=int, required=True)
    p.add_argument("--member-id", type=int, required=True)
    p = sub.add_parser("return-book", help="반납 (트랜잭션)")
    p.add_argument("--loan-id", type=int, required=True)
    sub.add_parser("stats", help="통계")

    args = parser.parse_args(argv)
    conn = connect(args.db)
    try:
        if args.command == "init":
            init_db(conn)
            print(f"초기화 완료: {args.db}")
        elif args.command == "list-books":
            _print_rows(list_books(conn))
        elif args.command == "search":
            _print_rows(search_books(conn, args.keyword))
        elif args.command == "add-book":
            book_id = add_book(conn, args.title, args.author_id, args.isbn,
                               args.genre, args.year, args.copies)
            print(f"추가된 책 id={book_id}")
        elif args.command == "update-book":
            update_book(conn, args.book_id, title=args.title,
                        genre=args.genre, published_year=args.year)
            print("수정 완료")
        elif args.command == "delete-book":
            delete_book(conn, args.book_id)
            print("삭제 완료")
        elif args.command == "loan":
            print(f"대출 완료 loan_id={loan_book(conn, args.book_id, args.member_id)}")
        elif args.command == "return-book":
            return_book(conn, args.loan_id)
            print("반납 완료")
        elif args.command == "stats":
            print(stats(conn))
    except (DrawerError, sqlite3.IntegrityError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
