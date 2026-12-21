"""게시판 서비스 테스트.

임시 DB로 실제 HTTP 서버를 띄워(임의 포트) API 전체 흐름을 검증한다.
실행: python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from board_service.app.routes import create_server
from board_service.app.services import BoardService


class BoardApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.service = BoardService(Path(cls.tmp.name) / "test.db")
        cls.server = create_server("127.0.0.1", 0, cls.service)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def call(self, method, path, payload=None):
        url = f"http://127.0.0.1:{self.port}" + urllib.parse.quote(
            path, safe="/?=&"
        )
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(
            url, data=data, method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req) as res:
                return res.status, json.loads(res.read().decode())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode())

    def create(self, title="제목", content="내용", author="hypertokki"):
        status, data = self.call(
            "POST", "/api/posts",
            {"title": title, "content": content, "author": author},
        )
        self.assertEqual(status, 201)
        return data["post"]

    def test_create_and_get_increments_views(self):
        post = self.create(title="첫 글")
        self.assertEqual(post["views"], 0)
        status, data = self.call("GET", f"/api/posts/{post['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(data["post"]["title"], "첫 글")
        self.assertEqual(data["post"]["views"], 1)
        _, data = self.call("GET", f"/api/posts/{post['id']}")
        self.assertEqual(data["post"]["views"], 2)

    def test_validation_empty_title_and_content_400(self):
        status, data = self.call(
            "POST", "/api/posts", {"title": "  ", "content": "", "author": "a"}
        )
        self.assertEqual(status, 400)
        self.assertEqual(data["error"]["code"], "validation_error")
        self.assertIn("title", data["error"]["details"])
        self.assertIn("content", data["error"]["details"])

    def test_title_too_long_400(self):
        status, _ = self.call(
            "POST", "/api/posts",
            {"title": "가" * 101, "content": "내용", "author": "a"},
        )
        self.assertEqual(status, 400)

    def test_not_found_404(self):
        status, data = self.call("GET", "/api/posts/999999")
        self.assertEqual(status, 404)
        self.assertEqual(data["error"]["code"], "not_found")

    def test_update_and_delete(self):
        post = self.create(title="수정 전")
        status, data = self.call(
            "PUT", f"/api/posts/{post['id']}",
            {"title": "수정 후", "content": "새 내용", "author": "tokki"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["post"]["title"], "수정 후")

        status, _ = self.call("DELETE", f"/api/posts/{post['id']}")
        self.assertEqual(status, 200)
        status, _ = self.call("GET", f"/api/posts/{post['id']}")
        self.assertEqual(status, 404)

    def test_search_by_title_content_author(self):
        marker = "검색마커"
        self.create(title=f"{marker} 제목", content="본문", author="작성자갑")
        self.create(title="다른 글", content=f"{marker} 본문", author="작성자을")

        _, data = self.call("GET", f"/api/posts?q={marker}&field=title")
        self.assertEqual(data["total"], 1)
        _, data = self.call("GET", f"/api/posts?q={marker}&field=content")
        self.assertEqual(data["total"], 1)
        _, data = self.call("GET", "/api/posts?q=작성자갑&field=author")
        self.assertEqual(data["total"], 1)
        _, data = self.call("GET", f"/api/posts?q={marker}&field=all")
        self.assertEqual(data["total"], 2)

    def test_empty_search_query_notice(self):
        self.create(title="빈 검색어 테스트")
        status, data = self.call("GET", "/api/posts?q=")
        self.assertEqual(status, 200)
        self.assertIn("notice", data)
        self.assertGreaterEqual(data["total"], 1)

    def test_pagination(self):
        for i in range(12):
            self.create(title=f"페이지네이션 {i}")
        _, page1 = self.call("GET", "/api/posts?page=1&per_page=10&q=페이지네이션")
        self.assertEqual(len(page1["items"]), 10)
        self.assertEqual(page1["total"], 12)
        self.assertEqual(page1["total_pages"], 2)
        self.assertTrue(page1["has_next"])
        _, page2 = self.call("GET", "/api/posts?page=2&per_page=10&q=페이지네이션")
        self.assertEqual(len(page2["items"]), 2)
        self.assertTrue(page2["has_prev"])
        # 최신순: 첫 항목이 마지막에 만든 글
        self.assertEqual(page1["items"][0]["title"], "페이지네이션 11")

    def test_sort_by_views(self):
        low = self.create(title="조회수 정렬 낮음")
        high = self.create(title="조회수 정렬 높음")
        for _ in range(3):
            self.call("GET", f"/api/posts/{high['id']}")
        _, data = self.call(
            "GET", "/api/posts?q=조회수 정렬&sort=views"
        )
        self.assertEqual(data["items"][0]["id"], high["id"])
        self.assertEqual(data["items"][1]["id"], low["id"])

    def test_comments_create_list_delete(self):
        post = self.create(title="댓글 테스트")
        status, data = self.call(
            "POST", f"/api/posts/{post['id']}/comments",
            {"author": "댓글러", "content": "좋은 글이에요"},
        )
        self.assertEqual(status, 201)
        comment_id = data["comment"]["id"]

        _, data = self.call("GET", f"/api/posts/{post['id']}/comments")
        self.assertEqual(len(data["comments"]), 1)

        _, data = self.call("GET", f"/api/posts/{post['id']}?increment=false")
        self.assertEqual(data["post"]["comment_count"], 1)

        status, _ = self.call("DELETE", f"/api/comments/{comment_id}")
        self.assertEqual(status, 200)
        _, data = self.call("GET", f"/api/posts/{post['id']}/comments")
        self.assertEqual(len(data["comments"]), 0)

    def test_comment_on_missing_post_404(self):
        status, _ = self.call(
            "POST", "/api/posts/999999/comments",
            {"author": "a", "content": "댓글"},
        )
        self.assertEqual(status, 404)

    def test_persistence_across_service_restart(self):
        post = self.create(title="재시작 유지 테스트")
        reopened = BoardService(self.service.db_path)
        loaded = reopened.get_post(post["id"], increment_views=False)
        self.assertEqual(loaded["title"], "재시작 유지 테스트")


if __name__ == "__main__":
    unittest.main()
