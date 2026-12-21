"""SQLite 기반 게시판 서비스 계층.

라우트(HTTP)와 저장 방식(SQLite)을 분리해, 테스트에서는 임시 DB로
서비스만 검증하거나 실제 HTTP 호출로 전체를 검증할 수 있게 했다.
모든 쿼리는 파라미터 바인딩(?)을 사용해 SQL 인젝션을 막는다.
"""

from __future__ import annotations

import math
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .models import (
    Comment,
    NotFoundError,
    Post,
    validate_comment_input,
    validate_post_input,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "board.db"

SEARCH_FIELDS = {"all", "title", "content", "author"}
SORT_OPTIONS = {"latest", "views"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    content    TEXT NOT NULL,
    author     TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    views      INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author     TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_comments_post_id ON comments(post_id);
"""


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """인자 > BOARD_DB_PATH 환경변수 > 기본 경로 순으로 DB 경로를 정한다."""
    raw = db_path or os.environ.get("BOARD_DB_PATH") or DEFAULT_DB_PATH
    path = Path(raw)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path


class BoardService:
    def __init__(self, db_path: str | Path | None = None):
        self.db_path = resolve_db_path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @staticmethod
    def _to_post(row: sqlite3.Row) -> Post:
        return Post(
            id=row["id"],
            title=row["title"],
            content=row["content"],
            author=row["author"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            views=row["views"],
            comment_count=row["comment_count"],
        )

    # ---- 게시글 -------------------------------------------------------

    def list_posts(
        self,
        page: int = 1,
        per_page: int = 10,
        query: str = "",
        field: str = "all",
        sort: str = "latest",
    ) -> dict:
        page = max(1, page)
        per_page = min(50, max(1, per_page))
        field = field if field in SEARCH_FIELDS else "all"
        sort = sort if sort in SORT_OPTIONS else "latest"
        query = query.strip()

        where, params = "", []
        if query:
            like = f"%{query}%"
            if field == "all":
                where = "WHERE (p.title LIKE ? OR p.content LIKE ? OR p.author LIKE ?)"
                params = [like, like, like]
            else:
                where = f"WHERE p.{field} LIKE ?"  # field는 화이트리스트로 검증됨
                params = [like]

        order = "p.views DESC, p.id DESC" if sort == "views" else "p.id DESC"

        with self._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) AS c FROM posts p {where}", params
            ).fetchone()["c"]
            rows = conn.execute(
                f"""
                SELECT p.*, COUNT(c.id) AS comment_count
                FROM posts p
                LEFT JOIN comments c ON c.post_id = p.id
                {where}
                GROUP BY p.id
                ORDER BY {order}
                LIMIT ? OFFSET ?
                """,
                [*params, per_page, (page - 1) * per_page],
            ).fetchall()

        total_pages = math.ceil(total / per_page) if total else 0
        return {
            "items": [self._to_post(r).to_dict() for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
            "has_prev": page > 1,
            "has_next": page < total_pages,
            "query": query,
            "field": field,
            "sort": sort,
        }

    def get_post(self, post_id: int, increment_views: bool = True) -> dict:
        with self._lock, self._connect() as conn:
            if increment_views:
                conn.execute(
                    "UPDATE posts SET views = views + 1 WHERE id = ?", (post_id,)
                )
            row = conn.execute(
                """
                SELECT p.*, COUNT(c.id) AS comment_count
                FROM posts p
                LEFT JOIN comments c ON c.post_id = p.id
                WHERE p.id = ?
                GROUP BY p.id
                """,
                (post_id,),
            ).fetchone()
            conn.commit()
        if row is None:
            raise NotFoundError("게시글을 찾을 수 없습니다.")
        return self._to_post(row).to_dict()

    def create_post(self, data: dict) -> dict:
        values = validate_post_input(data)
        now = _now()
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO posts (title, content, author, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (values["title"], values["content"], values["author"], now, now),
            )
            conn.commit()
            post_id = cur.lastrowid
        return self.get_post(post_id, increment_views=False)

    def update_post(self, post_id: int, data: dict) -> dict:
        values = validate_post_input(data)
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "UPDATE posts SET title = ?, content = ?, author = ?, updated_at = ?"
                " WHERE id = ?",
                (values["title"], values["content"], values["author"], _now(), post_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise NotFoundError("게시글을 찾을 수 없습니다.")
        return self.get_post(post_id, increment_views=False)

    def delete_post(self, post_id: int) -> None:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
            conn.commit()
            if cur.rowcount == 0:
                raise NotFoundError("게시글을 찾을 수 없습니다.")

    # ---- 댓글 (보너스) -------------------------------------------------

    def list_comments(self, post_id: int) -> list[dict]:
        self.get_post(post_id, increment_views=False)  # 없으면 404
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM comments WHERE post_id = ? ORDER BY id ASC",
                (post_id,),
            ).fetchall()
        return [
            Comment(
                id=r["id"],
                post_id=r["post_id"],
                author=r["author"],
                content=r["content"],
                created_at=r["created_at"],
            ).to_dict()
            for r in rows
        ]

    def create_comment(self, post_id: int, data: dict) -> dict:
        self.get_post(post_id, increment_views=False)  # 없으면 404
        values = validate_comment_input(data)
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO comments (post_id, author, content, created_at)"
                " VALUES (?, ?, ?, ?)",
                (post_id, values["author"], values["content"], _now()),
            )
            conn.commit()
            comment_id = cur.lastrowid
            row = conn.execute(
                "SELECT * FROM comments WHERE id = ?", (comment_id,)
            ).fetchone()
        return Comment(
            id=row["id"],
            post_id=row["post_id"],
            author=row["author"],
            content=row["content"],
            created_at=row["created_at"],
        ).to_dict()

    def delete_comment(self, comment_id: int) -> None:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
            conn.commit()
            if cur.rowcount == 0:
                raise NotFoundError("댓글을 찾을 수 없습니다.")
