"""게시글 CRUD와 팔로우 피드. 작성자는 로그인 사용자로 자동 지정된다."""
from __future__ import annotations

import sqlite3

from .db import ApiError

_POST_SELECT = """
SELECT p.id, p.title, p.body, p.created_at, p.updated_at,
       u.id AS author_id, u.username AS author_username, u.nickname AS author_nickname
FROM posts p JOIN users u ON u.id = p.author_id
"""


def _to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "body": row["body"],
        "author": {
            "id": row["author_id"],
            "username": row["author_username"],
            "nickname": row["author_nickname"],
        },
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _validate(data: dict) -> tuple[str, str]:
    title = str(data.get("title", "")).strip()
    body = str(data.get("body", "")).strip()
    if not title or len(title) > 100:
        raise ApiError(400, "제목은 1~100자로 입력해 주세요.")
    if not body or len(body) > 5000:
        raise ApiError(400, "본문은 1~5000자로 입력해 주세요.")
    return title, body


def create_post(conn: sqlite3.Connection, author_id: int, data: dict) -> dict:
    title, body = _validate(data)
    cur = conn.execute(
        "INSERT INTO posts (author_id, title, body) VALUES (?, ?, ?)",
        (author_id, title, body),
    )
    conn.commit()
    return get_post(conn, cur.lastrowid)


def get_post(conn: sqlite3.Connection, post_id: int) -> dict:
    row = conn.execute(_POST_SELECT + " WHERE p.id = ?", (post_id,)).fetchone()
    if row is None:
        raise ApiError(404, "게시글을 찾을 수 없습니다.")
    return _to_dict(row)


def list_posts(conn: sqlite3.Connection, limit: int = 50) -> list[dict]:
    rows = conn.execute(
        _POST_SELECT + " ORDER BY p.id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [_to_dict(r) for r in rows]


def list_posts_by_author(conn: sqlite3.Connection, author_id: int) -> list[dict]:
    rows = conn.execute(
        _POST_SELECT + " WHERE p.author_id = ? ORDER BY p.id DESC", (author_id,)
    ).fetchall()
    return [_to_dict(r) for r in rows]


def feed(conn: sqlite3.Connection, user_id: int, limit: int = 50) -> list[dict]:
    """내가 팔로우한 사람들의 게시글만 최신순으로 반환한다."""
    rows = conn.execute(
        _POST_SELECT
        + """
        WHERE p.author_id IN (SELECT following_id FROM follows WHERE follower_id = ?)
        ORDER BY p.id DESC LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()
    return [_to_dict(r) for r in rows]


def _owned_post(conn: sqlite3.Connection, post_id: int, user_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if row is None:
        raise ApiError(404, "게시글을 찾을 수 없습니다.")
    if row["author_id"] != user_id:
        raise ApiError(403, "본인이 작성한 게시글만 수정/삭제할 수 있습니다.")
    return row


def update_post(conn: sqlite3.Connection, post_id: int, user_id: int, data: dict) -> dict:
    _owned_post(conn, post_id, user_id)
    title, body = _validate(data)
    conn.execute(
        "UPDATE posts SET title = ?, body = ?, updated_at = datetime('now') WHERE id = ?",
        (title, body, post_id),
    )
    conn.commit()
    return get_post(conn, post_id)


def delete_post(conn: sqlite3.Connection, post_id: int, user_id: int) -> dict:
    _owned_post(conn, post_id, user_id)
    conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    return {"deleted": post_id}
