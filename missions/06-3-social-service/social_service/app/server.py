"""HTTP 서버와 라우팅 (표준 라이브러리 http.server).

보안 적용 사항
- 세션 쿠키: HttpOnly(JS 접근 차단), SameSite=Lax(CSRF 완화), Path=/
- CSRF: 로그인 시 발급한 CSRF 토큰을 상태 변경 요청의
  X-CSRF-Token 헤더로 요구한다 (SameSite와 이중 방어).
- 인증이 필요한 API는 세션 없으면 401, 타인 글 수정/삭제는 403.
"""
from __future__ import annotations

import json
import os
import re
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from . import auth, posts, users
from .db import ApiError, connect, default_db_path, init_db
from .pages import PAGE

SESSION_COOKIE = "session"


def make_handler(db_path: str):
    class Handler(BaseHTTPRequestHandler):
        server_version = "SocialService/1.0"

        # ---------- 공통 유틸 ----------
        def log_message(self, fmt, *args):  # 테스트 출력 오염 방지
            if os.environ.get("SOCIAL_DEBUG"):
                super().log_message(fmt, *args)

        def _send_json(self, status: int, payload: dict, extra_headers=None):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            for key, value in (extra_headers or []):
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def _send_page(self):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if length == 0:
                return {}
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                raise ApiError(400, "JSON 형식이 올바르지 않습니다.")
            if not isinstance(data, dict):
                raise ApiError(400, "JSON 객체를 보내 주세요.")
            return data

        def _session_token(self) -> str | None:
            jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
            morsel = jar.get(SESSION_COOKIE)
            return morsel.value if morsel else None

        def _require_auth(self, conn, check_csrf: bool = False):
            user_row, csrf_token = auth.authenticate(conn, self._session_token())
            if check_csrf:
                sent = self.headers.get("X-CSRF-Token", "")
                import hmac

                if not hmac.compare_digest(sent, csrf_token):
                    raise ApiError(403, "CSRF 토큰이 유효하지 않습니다.")
            return user_row, csrf_token

        def _optional_user_id(self, conn) -> int | None:
            try:
                row, _ = auth.authenticate(conn, self._session_token())
                return row["id"]
            except ApiError:
                return None

        # ---------- 라우팅 ----------
        def do_GET(self):
            self._dispatch("GET")

        def do_POST(self):
            self._dispatch("POST")

        def do_PUT(self):
            self._dispatch("PUT")

        def do_DELETE(self):
            self._dispatch("DELETE")

        def _dispatch(self, method: str):
            path = urlparse(self.path).path
            conn = connect(db_path)
            try:
                self._route(conn, method, path)
            except ApiError as exc:
                self._send_json(exc.status, {"error": exc.message})
            except Exception:  # 내부 오류 상세는 노출하지 않는다.
                self._send_json(500, {"error": "서버 오류가 발생했습니다."})
            finally:
                conn.close()

        def _route(self, conn, method: str, path: str):
            if method == "GET" and path in ("/", "/login", "/feed", "/profile"):
                return self._send_page()

            # ----- 인증 -----
            if method == "POST" and path == "/api/auth/signup":
                user = auth.signup(conn, self._read_json())
                return self._send_json(201, user)
            if method == "POST" and path == "/api/auth/login":
                user, token, csrf_token = auth.login(conn, self._read_json())
                cookie = (
                    f"{SESSION_COOKIE}={token}; HttpOnly; SameSite=Lax; Path=/; "
                    f"Max-Age={auth.SESSION_DAYS * 24 * 3600}"
                )
                return self._send_json(
                    200, {**user, "csrf_token": csrf_token},
                    [("Set-Cookie", cookie)],
                )
            if method == "POST" and path == "/api/auth/logout":
                self._require_auth(conn, check_csrf=True)
                auth.logout(conn, self._session_token())
                clear = f"{SESSION_COOKIE}=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"
                return self._send_json(200, {"ok": True}, [("Set-Cookie", clear)])
            if method == "GET" and path == "/api/auth/me":
                row, csrf_token = self._require_auth(conn)
                return self._send_json(200, {**auth.public_user(row), "csrf_token": csrf_token})

            # ----- 게시글 -----
            if method == "GET" and path == "/api/posts":
                return self._send_json(200, {"posts": posts.list_posts(conn)})
            if method == "POST" and path == "/api/posts":
                row, _ = self._require_auth(conn, check_csrf=True)
                post = posts.create_post(conn, row["id"], self._read_json())
                return self._send_json(201, post)
            if method == "GET" and path == "/api/feed":
                row, _ = self._require_auth(conn)
                return self._send_json(200, {"posts": posts.feed(conn, row["id"])})

            m = re.fullmatch(r"/api/posts/(\d+)", path)
            if m:
                post_id = int(m.group(1))
                if method == "GET":
                    return self._send_json(200, posts.get_post(conn, post_id))
                if method == "PUT":
                    row, _ = self._require_auth(conn, check_csrf=True)
                    return self._send_json(
                        200, posts.update_post(conn, post_id, row["id"], self._read_json())
                    )
                if method == "DELETE":
                    row, _ = self._require_auth(conn, check_csrf=True)
                    return self._send_json(200, posts.delete_post(conn, post_id, row["id"]))

            # ----- 사용자/팔로우 -----
            if method == "PUT" and path == "/api/users/me":
                row, _ = self._require_auth(conn, check_csrf=True)
                return self._send_json(
                    200, users.update_profile(conn, row["id"], self._read_json())
                )

            m = re.fullmatch(r"/api/users/([^/]+)(?:/(follow|followers|following))?", path)
            if m:
                username = unquote(m.group(1))
                action = m.group(2)
                if method == "GET" and action is None:
                    viewer_id = self._optional_user_id(conn)
                    return self._send_json(200, users.profile(conn, username, viewer_id))
                if method == "GET" and action == "followers":
                    return self._send_json(200, {"followers": users.followers(conn, username)})
                if method == "GET" and action == "following":
                    return self._send_json(200, {"following": users.following(conn, username)})
                if method == "POST" and action == "follow":
                    row, _ = self._require_auth(conn, check_csrf=True)
                    self._read_json()
                    return self._send_json(201, users.follow(conn, row["id"], username))
                if method == "DELETE" and action == "follow":
                    row, _ = self._require_auth(conn, check_csrf=True)
                    return self._send_json(200, users.unfollow(conn, row["id"], username))

            raise ApiError(404, "요청한 경로를 찾을 수 없습니다.")

    return Handler


def create_server(host: str = "127.0.0.1", port: int = 8000, db_path: str | None = None):
    db_path = db_path or default_db_path()
    init_db(db_path)
    return ThreadingHTTPServer((host, port), make_handler(db_path))


def main() -> None:
    host = os.environ.get("SOCIAL_HOST", "127.0.0.1")
    port = int(os.environ.get("SOCIAL_PORT", "8000"))
    server = create_server(host, port)
    print(f"소셜 서비스 실행 중: http://{host}:{port} (종료: Ctrl+C)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n종료합니다.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
