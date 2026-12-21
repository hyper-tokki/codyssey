"""회원가입, 로그인, 로그아웃, 세션 인증.

인증 방식: 서버 세션 + 쿠키.
- 로그인 성공 시 난수 세션 토큰을 발급해 HttpOnly 쿠키로 내려주고,
  서버 DB에는 토큰의 HMAC 해시만 저장한다.
- JWT 대신 세션을 선택한 이유: 로그아웃/강제 만료 시 서버에서 즉시
  세션을 폐기할 수 있고, 토큰에 사용자 정보를 담지 않아 정보 노출이
  적으며, 표준 라이브러리만으로 안전하게 구현할 수 있다.
  (자세한 비교는 docs/learning-notes.md)
"""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timedelta, timezone

from . import security
from .db import ApiError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,20}$")
SESSION_DAYS = 7

# 존재하지 않는 계정으로 로그인 시도할 때도 해싱 시간을 비슷하게 맞추기 위한 더미 해시.
_DUMMY_HASH = security.hash_password("dummy-password-for-timing")


def public_user(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "email": row["email"],
        "username": row["username"],
        "nickname": row["nickname"],
        "bio": row["bio"],
        "created_at": row["created_at"],
    }


def validate_password(password: str) -> None:
    if len(password) < 8:
        raise ApiError(400, "비밀번호는 8자 이상이어야 합니다.")
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ApiError(400, "비밀번호에는 영문자와 숫자가 모두 포함되어야 합니다.")


def signup(conn: sqlite3.Connection, data: dict) -> dict:
    email = str(data.get("email", "")).strip().lower()
    username = str(data.get("username", "")).strip()
    nickname = str(data.get("nickname", "")).strip() or username
    password = str(data.get("password", ""))

    if not EMAIL_RE.match(email):
        raise ApiError(400, "올바른 이메일 형식이 아닙니다.")
    if not USERNAME_RE.match(username):
        raise ApiError(400, "아이디는 영문자, 숫자, 밑줄(_) 3~20자로 입력해 주세요.")
    if len(nickname) > 30:
        raise ApiError(400, "닉네임은 30자 이하여야 합니다.")
    validate_password(password)

    if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
        raise ApiError(409, "이미 사용 중인 이메일입니다.")
    if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
        raise ApiError(409, "이미 사용 중인 아이디입니다.")

    try:
        cur = conn.execute(
            "INSERT INTO users (email, username, nickname, password_hash) VALUES (?, ?, ?, ?)",
            (email, username, nickname, security.hash_password(password)),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        raise ApiError(409, "이미 사용 중인 이메일 또는 아이디입니다.")
    row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    return public_user(row)


def login(conn: sqlite3.Connection, data: dict) -> tuple[dict, str, str]:
    """(사용자, 세션 토큰, CSRF 토큰) 반환. 실패 메시지는 계정 존재 여부를 노출하지 않는다."""
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    stored = row["password_hash"] if row else _DUMMY_HASH
    ok = security.verify_password(password, stored)
    if row is None or not ok:
        raise ApiError(401, "이메일 또는 비밀번호가 올바르지 않습니다.")

    token = security.new_token()
    csrf_token = security.new_token(security.CSRF_TOKEN_BYTES)
    expires_at = (datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    conn.execute(
        "INSERT INTO sessions (user_id, token_hash, csrf_token, expires_at) VALUES (?, ?, ?, ?)",
        (row["id"], security.hash_session_token(token), csrf_token, expires_at),
    )
    conn.commit()
    return public_user(row), token, csrf_token


def authenticate(conn: sqlite3.Connection, token: str | None) -> tuple[sqlite3.Row, str]:
    """세션 토큰으로 (사용자 행, CSRF 토큰)을 반환한다. 실패 시 401."""
    if not token:
        raise ApiError(401, "로그인이 필요합니다.")
    row = conn.execute(
        """
        SELECT u.*, s.csrf_token AS session_csrf
        FROM sessions s JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = ? AND s.expires_at > datetime('now')
        """,
        (security.hash_session_token(token),),
    ).fetchone()
    if row is None:
        raise ApiError(401, "세션이 만료되었거나 유효하지 않습니다. 다시 로그인해 주세요.")
    return row, row["session_csrf"]


def logout(conn: sqlite3.Connection, token: str | None) -> None:
    if token:
        conn.execute(
            "DELETE FROM sessions WHERE token_hash = ?",
            (security.hash_session_token(token),),
        )
        conn.commit()
