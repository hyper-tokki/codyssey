"""ai_chat.py 테스트: API 키 없음 처리와 요청 구성 검증 (실제 호출 없음)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "example"))

import ai_chat  # noqa: E402


class TestMissingApiKey(unittest.TestCase):
    def test_ask_ai_without_key_raises(self):
        with self.assertRaises(ValueError) as ctx:
            ai_chat.ask_ai("안녕", env={})
        self.assertIn("AI_API_KEY", str(ctx.exception))

    def test_ask_ai_with_blank_key_raises(self):
        with self.assertRaises(ValueError):
            ai_chat.ask_ai("안녕", env={"AI_API_KEY": "   "})

    def test_main_without_key_returns_2(self):
        import os
        from unittest import mock

        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ai_chat.main(["안녕"]), 2)

    def test_main_without_prompt_returns_2(self):
        self.assertEqual(ai_chat.main([]), 2)


class TestBuildRequest(unittest.TestCase):
    def test_request_url_and_headers(self):
        req = ai_chat.build_request("질문", "test-key", "https://api.example.com/v1/", "m1")
        self.assertEqual(req.full_url, "https://api.example.com/v1/chat/completions")
        self.assertEqual(req.headers["Authorization"], "Bearer test-key")
        self.assertEqual(req.get_method(), "POST")


if __name__ == "__main__":
    unittest.main()
