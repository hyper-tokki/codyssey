"""HTTP 라우팅 계층 (http.server 기반).

REST API와 정적 프론트엔드 파일을 제공한다. 모든 에러는
{"error": {"code": ..., "message": ..., "details": {...}}} 형식으로 통일한다.
"""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .models import NotFoundError, ValidationError
from .services import BoardService

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}

POST_RE = re.compile(r"^/api/posts/(\d+)$")
COMMENTS_RE = re.compile(r"^/api/posts/(\d+)/comments$")
COMMENT_RE = re.compile(r"^/api/comments/(\d+)$")


def make_handler(service: BoardService):
    class BoardHandler(BaseHTTPRequestHandler):
        server_version = "BoardService/1.0"

        # ---- 공통 응답 ------------------------------------------------

        def _send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_error(self, status: int, code: str, message: str, details=None):
            self._send_json(
                status,
                {"error": {"code": code, "message": message, "details": details or {}}},
            )

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            if not raw:
                return {}
            try:
                data = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                raise ValidationError({"body": "JSON 형식이 올바르지 않습니다."})
            if not isinstance(data, dict):
                raise ValidationError({"body": "JSON 객체를 보내주세요."})
            return data

        def log_message(self, format, *args):  # noqa: A002 - 표준 시그니처
            pass  # 테스트/실행 로그를 깔끔하게 유지

        # ---- 라우팅 ---------------------------------------------------

        def do_GET(self):
            self._dispatch("GET")

        def do_POST(self):
            self._dispatch("POST")

        def do_PUT(self):
            self._dispatch("PUT")

        def do_DELETE(self):
            self._dispatch("DELETE")

        def _dispatch(self, method: str) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            params = {
                k: v[0]
                for k, v in parse_qs(parsed.query, keep_blank_values=True).items()
            }
            try:
                self._route(method, path, params)
            except ValidationError as exc:
                self._send_error(400, "validation_error", str(exc), exc.details)
            except NotFoundError as exc:
                self._send_error(404, "not_found", str(exc))
            except Exception:  # 예상 못 한 오류도 같은 형식으로
                self._send_error(500, "server_error", "서버 오류가 발생했습니다.")

        def _route(self, method: str, path: str, params: dict) -> None:
            if path in STATIC_FILES and method == "GET":
                return self._serve_static(path)

            if path == "/api/health" and method == "GET":
                return self._send_json(200, {"status": "ok"})

            if path == "/api/posts":
                if method == "GET":
                    return self._list_posts(params)
                if method == "POST":
                    post = service.create_post(self._read_json())
                    return self._send_json(201, {"post": post})

            match = COMMENTS_RE.match(path)
            if match:
                post_id = int(match.group(1))
                if method == "GET":
                    return self._send_json(
                        200, {"comments": service.list_comments(post_id)}
                    )
                if method == "POST":
                    comment = service.create_comment(post_id, self._read_json())
                    return self._send_json(201, {"comment": comment})

            match = COMMENT_RE.match(path)
            if match and method == "DELETE":
                service.delete_comment(int(match.group(1)))
                return self._send_json(200, {"deleted": True})

            match = POST_RE.match(path)
            if match:
                post_id = int(match.group(1))
                if method == "GET":
                    increment = params.get("increment", "true") != "false"
                    post = service.get_post(post_id, increment_views=increment)
                    return self._send_json(200, {"post": post})
                if method == "PUT":
                    post = service.update_post(post_id, self._read_json())
                    return self._send_json(200, {"post": post})
                if method == "DELETE":
                    service.delete_post(post_id)
                    return self._send_json(200, {"deleted": True})

            self._send_error(404, "not_found", "요청한 경로를 찾을 수 없습니다.")

        def _list_posts(self, params: dict) -> None:
            def _int(name: str, default: int) -> int:
                try:
                    return int(params.get(name, default))
                except ValueError:
                    return default

            result = service.list_posts(
                page=_int("page", 1),
                per_page=_int("per_page", 10),
                query=params.get("q", ""),
                field=params.get("field", "all"),
                sort=params.get("sort", "latest"),
            )
            # 검색어를 보냈는데 비어 있는 경우를 일반 목록과 구분해 안내한다.
            if "q" in params and not params["q"].strip():
                result["notice"] = "검색어가 비어 있어 전체 목록을 표시합니다."
            self._send_json(200, result)

        def _serve_static(self, path: str) -> None:
            filename, content_type = STATIC_FILES[path]
            file_path = FRONTEND_DIR / filename
            if not file_path.exists():
                return self._send_error(404, "not_found", "파일을 찾을 수 없습니다.")
            body = file_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return BoardHandler


def create_server(host: str, port: int, service: BoardService) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(service))
