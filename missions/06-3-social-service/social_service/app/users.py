"""프로필 조회/수정, 팔로우/언팔로우, 팔로워/팔로잉 목록."""
from __future__ import annotations

import sqlite3

from .auth import public_user
from .db import ApiError


def get_user_by_username(conn: sqlite3.Connection, username: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if row is None:
        raise ApiError(404, "사용자를 찾을 수 없습니다.")
    return row


def profile(conn: sqlite3.Connection, username: str, viewer_id: int | None = None) -> dict:
    row = get_user_by_username(conn, username)
    result = public_user(row)
    result.pop("email", None)  # 타인 프로필에는 이메일을 노출하지 않는다.
    result["follower_count"] = conn.execute(
        "SELECT COUNT(*) AS c FROM follows WHERE following_id = ?", (row["id"],)
    ).fetchone()["c"]
    result["following_count"] = conn.execute(
        "SELECT COUNT(*) AS c FROM follows WHERE follower_id = ?", (row["id"],)
    ).fetchone()["c"]
    result["is_following"] = bool(
        viewer_id
        and conn.execute(
            "SELECT 1 FROM follows WHERE follower_id = ? AND following_id = ?",
            (viewer_id, row["id"]),
        ).fetchone()
    )
    from .posts import list_posts_by_author

    result["posts"] = list_posts_by_author(conn, row["id"])
    return result


def update_profile(conn: sqlite3.Connection, user_id: int, data: dict) -> dict:
    nickname = str(data.get("nickname", "")).strip()
    bio = str(data.get("bio", "")).strip()
    if not nickname:
        raise ApiError(400, "닉네임을 입력해 주세요.")
    if len(nickname) > 30:
        raise ApiError(400, "닉네임은 30자 이하여야 합니다.")
    if len(bio) > 200:
        raise ApiError(400, "소개는 200자 이하여야 합니다.")
    conn.execute(
        "UPDATE users SET nickname = ?, bio = ? WHERE id = ?", (nickname, bio, user_id)
    )
    conn.commit()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return public_user(row)


def follow(conn: sqlite3.Connection, follower_id: int, username: str) -> dict:
    target = get_user_by_username(conn, username)
    if target["id"] == follower_id:
        raise ApiError(400, "자기 자신을 팔로우할 수 없습니다.")
    try:
        conn.execute(
            "INSERT INTO follows (follower_id, following_id) VALUES (?, ?)",
            (follower_id, target["id"]),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        raise ApiError(409, "이미 팔로우 중입니다.")
    return {"following": target["username"]}


def unfollow(conn: sqlite3.Connection, follower_id: int, username: str) -> dict:
    target = get_user_by_username(conn, username)
    cur = conn.execute(
        "DELETE FROM follows WHERE follower_id = ? AND following_id = ?",
        (follower_id, target["id"]),
    )
    conn.commit()
    if cur.rowcount == 0:
        raise ApiError(404, "팔로우 중이 아닙니다.")
    return {"unfollowed": target["username"]}


def _user_list(conn: sqlite3.Connection, query: str, user_id: int) -> list[dict]:
    rows = conn.execute(query, (user_id,)).fetchall()
    return [
        {"username": r["username"], "nickname": r["nickname"], "bio": r["bio"]}
        for r in rows
    ]


def followers(conn: sqlite3.Connection, username: str) -> list[dict]:
    target = get_user_by_username(conn, username)
    return _user_list(
        conn,
        """
        SELECT u.username, u.nickname, u.bio FROM follows f
        JOIN users u ON u.id = f.follower_id
        WHERE f.following_id = ? ORDER BY f.created_at DESC
        """,
        target["id"],
    )


def following(conn: sqlite3.Connection, username: str) -> list[dict]:
    target = get_user_by_username(conn, username)
    return _user_list(
        conn,
        """
        SELECT u.username, u.nickname, u.bio FROM follows f
        JOIN users u ON u.id = f.following_id
        WHERE f.follower_id = ? ORDER BY f.created_at DESC
        """,
        target["id"],
    )
