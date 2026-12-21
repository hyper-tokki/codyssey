"""비밀번호 해싱과 토큰 유틸리티.

비밀번호는 PBKDF2-HMAC-SHA256으로 해싱한다.
- 솔트: 사용자마다 secrets 모듈로 생성한 16바이트 난수
- 반복 횟수: 600,000회 (OWASP Password Storage Cheat Sheet의
  PBKDF2-HMAC-SHA256 권장값)
- 저장 형식: pbkdf2_sha256$<반복횟수>$<솔트 base64>$<해시 base64>

bcrypt/argon2를 쓰지 않은 이유: 이 미션은 Python 표준 라이브러리만으로
구현하는 제약이 있어 외부 패키지를 설치할 수 없다. hashlib.pbkdf2_hmac는
표준 라이브러리에 포함되어 있고, 솔트와 충분한 반복 횟수를 적용하면
오프라인 무차별 대입 공격 비용을 크게 높일 수 있다. 실제 운영 환경에서는
argon2id 또는 bcrypt 사용을 권장한다.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets

PBKDF2_ITERATIONS = 600_000
SALT_BYTES = 16
SESSION_TOKEN_BYTES = 32
CSRF_TOKEN_BYTES = 32


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ITERATIONS,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_b64, digest_b64 = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
    except (ValueError, TypeError):
        return False
    # 타이밍 공격을 피하기 위해 상수 시간 비교를 사용한다.
    return hmac.compare_digest(actual, expected)


def new_token(nbytes: int = SESSION_TOKEN_BYTES) -> str:
    return secrets.token_urlsafe(nbytes)


def secret_key() -> str:
    """세션 토큰 해시에 쓰는 비밀 키. 환경변수로 주입한다."""
    return os.environ.get("SOCIAL_SECRET_KEY", "dev-only-change-me")


def hash_session_token(token: str) -> str:
    """세션 토큰 원본은 DB에 저장하지 않고 HMAC 해시만 저장한다.

    DB가 유출되어도 해시만으로는 쿠키를 위조할 수 없다.
    비밀 키가 바뀌면 기존 세션이 모두 무효화된다.
    """
    return hmac.new(
        secret_key().encode("utf-8"), token.encode("utf-8"), hashlib.sha256
    ).hexdigest()
