"""소셜 서비스 통합 테스트 (실제 HTTP 서버를 띄워 검증).

실행: python3 -m unittest discover -s tests -v
테스트 계정만 사용하며 실제 개인정보는 포함하지 않는다.
"""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["SOCIAL_SECRET_KEY"] = "test-secret-key"

from social_service.app.server import create_server  # noqa: E402


class Client:
    """쿠키와 CSRF 토큰을 유지하는 테스트용 HTTP 클라이언트."""

    def __init__(self, base):
        self.base = base
        self.cookie = None
        self.csrf = None

    def request(self, method, path, body=None, csrf=True, cookie=True):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        if cookie and self.cookie:
            req.add_header("Cookie", self.cookie)
        if csrf and self.csrf and method != "GET":
            req.add_header("X-CSRF-Token", self.csrf)
        try:
            with urllib.request.urlopen(req) as res:
                status, headers, raw = res.status, res.headers, res.read()
        except urllib.error.HTTPError as e:
            status, headers, raw = e.code, e.headers, e.read()
        set_cookie = headers.get("Set-Cookie")
        if set_cookie and set_cookie.startswith("session=") and "Max-Age=0" not in set_cookie:
            self.cookie = set_cookie.split(";")[0]
        payload = json.loads(raw.decode() or "{}")
        if isinstance(payload, dict) and payload.get("csrf_token"):
            self.csrf = payload["csrf_token"]
        return status, payload, headers

    def signup_and_login(self, email, username, password="password123"):
        status, _, _ = self.request(
            "POST", "/api/auth/signup",
            {"email": email, "username": username, "nickname": username, "password": password},
        )
        assert status == 201, status
        status, payload, _ = self.request(
            "POST", "/api/auth/login", {"email": email, "password": password}
        )
        assert status == 200, payload
        return payload


class SocialServiceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = create_server("127.0.0.1", 0, db_path)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def setUp(self):
        # 테스트마다 고유한 계정을 만들어 서로 영향을 주지 않게 한다.
        suffix = self.id().split(".")[-1].replace("test_", "")
        self.alice = Client(self.base)
        self.bob = Client(self.base)
        self.alice_name = f"alice_{suffix}"[:20]
        self.bob_name = f"bob_{suffix}"[:20]
        self.alice.signup_and_login(f"{self.alice_name}@example.com", self.alice_name)
        self.bob.signup_and_login(f"{self.bob_name}@example.com", self.bob_name)

    def test_signup_duplicate_email_and_username(self):
        c = Client(self.base)
        status, payload, _ = c.request(
            "POST", "/api/auth/signup",
            {"email": f"{self.alice_name}@example.com", "username": "someone_new",
             "password": "password123"},
        )
        self.assertEqual(status, 409)
        status, _, _ = c.request(
            "POST", "/api/auth/signup",
            {"email": "brand_new@example.com", "username": self.alice_name,
             "password": "password123"},
        )
        self.assertEqual(status, 409)

    def test_signup_password_policy(self):
        c = Client(self.base)
        status, _, _ = c.request(
            "POST", "/api/auth/signup",
            {"email": "weak@example.com", "username": "weak_user", "password": "short1"},
        )
        self.assertEqual(status, 400)
        status, _, _ = c.request(
            "POST", "/api/auth/signup",
            {"email": "weak2@example.com", "username": "weak_user2", "password": "onlyletters"},
        )
        self.assertEqual(status, 400)

    def test_login_success_sets_httponly_cookie(self):
        c = Client(self.base)
        status, payload, headers = c.request(
            "POST", "/api/auth/login",
            {"email": f"{self.alice_name}@example.com", "password": "password123"},
        )
        self.assertEqual(status, 200)
        cookie = headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        status, me, _ = c.request("GET", "/api/auth/me")
        self.assertEqual(status, 200)
        self.assertEqual(me["username"], self.alice_name)

    def test_login_failure_hides_account_existence(self):
        c = Client(self.base)
        s1, p1, _ = c.request(
            "POST", "/api/auth/login",
            {"email": f"{self.alice_name}@example.com", "password": "wrongpass123"},
        )
        s2, p2, _ = c.request(
            "POST", "/api/auth/login",
            {"email": "no_such_user@example.com", "password": "wrongpass123"},
        )
        self.assertEqual((s1, p1["error"]), (401, p2["error"]))
        self.assertEqual(s2, 401)

    def test_logout_invalidates_session(self):
        status, _, _ = self.alice.request("POST", "/api/auth/logout", {})
        self.assertEqual(status, 200)
        status, _, _ = self.alice.request("GET", "/api/auth/me")
        self.assertEqual(status, 401)

    def test_unauthenticated_write_blocked(self):
        anon = Client(self.base)
        for method, path, body in [
            ("POST", "/api/posts", {"title": "t", "body": "b"}),
            ("PUT", "/api/posts/1", {"title": "t", "body": "b"}),
            ("DELETE", "/api/posts/1", None),
            ("POST", f"/api/users/{self.bob_name}/follow", {}),
            ("GET", "/api/feed", None),
        ]:
            status, _, _ = anon.request(method, path, body)
            self.assertEqual(status, 401, (method, path))

    def test_post_crud_and_author_auto_assigned(self):
        status, post, _ = self.alice.request(
            "POST", "/api/posts", {"title": "안녕", "body": "첫 글입니다."}
        )
        self.assertEqual(status, 201)
        self.assertEqual(post["author"]["username"], self.alice_name)
        post_id = post["id"]

        status, fetched, _ = Client(self.base).request("GET", f"/api/posts/{post_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["title"], "안녕")

        status, updated, _ = self.alice.request(
            "PUT", f"/api/posts/{post_id}", {"title": "수정됨", "body": "바뀐 본문"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["title"], "수정됨")

        status, _, _ = self.alice.request("DELETE", f"/api/posts/{post_id}")
        self.assertEqual(status, 200)
        status, _, _ = self.alice.request("GET", f"/api/posts/{post_id}")
        self.assertEqual(status, 404)

    def test_other_user_cannot_modify_or_delete(self):
        _, post, _ = self.alice.request("POST", "/api/posts", {"title": "내 글", "body": "본문"})
        status, _, _ = self.bob.request(
            "PUT", f"/api/posts/{post['id']}", {"title": "탈취", "body": "탈취"}
        )
        self.assertEqual(status, 403)
        status, _, _ = self.bob.request("DELETE", f"/api/posts/{post['id']}")
        self.assertEqual(status, 403)

    def test_profile_update_and_own_posts(self):
        self.alice.request("POST", "/api/posts", {"title": "프로필 글", "body": "본문"})
        status, me, _ = self.alice.request(
            "PUT", "/api/users/me", {"nickname": "토끼", "bio": "저를 찾아보세요"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(me["nickname"], "토끼")
        status, profile, _ = Client(self.base).request(
            "GET", f"/api/users/{self.alice_name}"
        )
        self.assertEqual(status, 200)
        self.assertNotIn("email", profile)
        self.assertEqual(len(profile["posts"]), 1)

    def test_follow_unfollow_and_lists(self):
        status, _, _ = self.alice.request(
            "POST", f"/api/users/{self.bob_name}/follow", {}
        )
        self.assertEqual(status, 201)
        # 중복 팔로우 방지
        status, _, _ = self.alice.request(
            "POST", f"/api/users/{self.bob_name}/follow", {}
        )
        self.assertEqual(status, 409)
        _, followers, _ = Client(self.base).request(
            "GET", f"/api/users/{self.bob_name}/followers"
        )
        self.assertEqual([f["username"] for f in followers["followers"]], [self.alice_name])
        _, following, _ = Client(self.base).request(
            "GET", f"/api/users/{self.alice_name}/following"
        )
        self.assertEqual([f["username"] for f in following["following"]], [self.bob_name])

        status, _, _ = self.alice.request("DELETE", f"/api/users/{self.bob_name}/follow")
        self.assertEqual(status, 200)
        _, followers, _ = Client(self.base).request(
            "GET", f"/api/users/{self.bob_name}/followers"
        )
        self.assertEqual(followers["followers"], [])

    def test_self_follow_forbidden(self):
        status, _, _ = self.alice.request(
            "POST", f"/api/users/{self.alice_name}/follow", {}
        )
        self.assertEqual(status, 400)

    def test_follow_feed_only_followed(self):
        self.bob.request("POST", "/api/posts", {"title": "밥의 글", "body": "본문"})
        self.alice.request("POST", "/api/posts", {"title": "앨리스 글", "body": "본문"})
        _, feed, _ = self.alice.request("GET", "/api/feed")
        self.assertEqual(feed["posts"], [])  # 팔로우 전에는 비어 있다
        self.alice.request("POST", f"/api/users/{self.bob_name}/follow", {})
        _, feed, _ = self.alice.request("GET", "/api/feed")
        titles = [p["title"] for p in feed["posts"]]
        self.assertEqual(titles, ["밥의 글"])

    def test_csrf_token_required(self):
        status, _, _ = self.alice.request(
            "POST", "/api/posts", {"title": "CSRF", "body": "본문"}, csrf=False
        )
        self.assertEqual(status, 403)

    def test_sql_injection_attempt_is_safe(self):
        c = Client(self.base)
        status, _, _ = c.request(
            "POST", "/api/auth/login",
            {"email": "' OR '1'='1", "password": "whatever123"},
        )
        self.assertEqual(status, 401)
        status, _, _ = c.request("GET", "/api/users/%27%20OR%201%3D1--")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
