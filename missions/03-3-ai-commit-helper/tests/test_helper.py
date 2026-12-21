"""ai_commit_helper 단위 테스트.

실행: python -m unittest discover -s tests -v
API 호출은 mock으로 대체하므로 네트워크와 API 키가 필요 없습니다.
"""

import io
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_commit_helper.ai_client import (  # noqa: E402
    MissingAPIKeyError,
    RateLimitError,
    call_chat_completion,
    offline_draft,
)
from ai_commit_helper.config import Config, load_config, parse_env_text  # noqa: E402
from ai_commit_helper.git_utils import (  # noqa: E402
    detect_sensitive,
    get_diff,
    summarize_diff,
)
from ai_commit_helper.main import main, validate_message  # noqa: E402
from ai_commit_helper.prompt import build_messages  # noqa: E402


class ConfigTest(unittest.TestCase):
    def test_parse_env_text(self):
        values = parse_env_text(
            "# 주석\n"
            "OPENAI_API_KEY=sk-test123\n"
            'export OPENAI_MODEL="gpt-4o-mini"\n'
            "EMPTY=\n"
            "잘못된 줄\n"
            "WITH_EQUALS=a=b=c\n"
        )
        self.assertEqual(values["OPENAI_API_KEY"], "sk-test123")
        self.assertEqual(values["OPENAI_MODEL"], "gpt-4o-mini")
        self.assertEqual(values["WITH_EQUALS"], "a=b=c")

    def test_env_var_takes_precedence_over_dotenv(self):
        with tempfile.TemporaryDirectory() as tmp:
            dotenv = Path(tmp) / ".env"
            dotenv.write_text(
                "OPENAI_API_KEY=file-key\nOPENAI_MODEL=file-model\n",
                encoding="utf-8",
            )
            config = load_config(
                environ={"OPENAI_API_KEY": "env-key"}, dotenv_path=dotenv
            )
        self.assertEqual(config.api_key, "env-key")  # 환경변수 우선
        self.assertEqual(config.model, "file-model")  # 없으면 .env 값

    def test_missing_key_is_none(self):
        config = load_config(environ={}, dotenv_path="/nonexistent/.env")
        self.assertFalse(config.has_api_key)


class PromptTest(unittest.TestCase):
    def test_commit_prompt_ko(self):
        messages = build_messages("diff 내용", "commit", "ko", ["app.py"])
        system, user = messages[0]["content"], messages[1]["content"]
        self.assertIn("type: 제목", system)
        self.assertIn("50자", system)
        self.assertIn("변경 이유", system)
        self.assertIn("app.py", user)
        self.assertIn("diff 내용", user)

    def test_pr_prompt_en(self):
        messages = build_messages("some diff", "pr", "en", ["app.py"])
        self.assertIn("## Summary", messages[0]["content"])
        self.assertIn("Changed files", messages[1]["content"])

    def test_invalid_options_raise(self):
        with self.assertRaises(ValueError):
            build_messages("diff", "issue", "ko")
        with self.assertRaises(ValueError):
            build_messages("diff", "commit", "ja")


class GitUtilsTest(unittest.TestCase):
    def test_summarize_diff_truncates_long_diff(self):
        block = "diff --git a/big.py b/big.py\n" + "\n".join(
            f"+line {i}" for i in range(3000)
        )
        summarized = summarize_diff(block, max_chars=1000)
        self.assertLessEqual(len(summarized), 1100)
        self.assertIn("diff --git a/big.py", summarized)  # 파일 헤더 유지
        self.assertIn("생략", summarized)

    def test_summarize_diff_keeps_short_diff(self):
        diff = "diff --git a/a.py b/a.py\n+hello\n"
        self.assertEqual(summarize_diff(diff), diff)

    def test_detect_sensitive_masks_values(self):
        diff = (
            "diff --git a/config.py b/config.py\n"
            "+password = 'super-secret-value'\n"
            "+api_key = 'sk-1234567890abcdefghij'\n"
            "-password = 'old-value'\n"
            "+print('hello')\n"
        )
        warnings = detect_sensitive(diff)
        self.assertEqual(len(warnings), 2)  # 삭제 줄은 제외
        joined = "\n".join(warnings)
        self.assertNotIn("super-secret-value", joined)  # 값은 가려짐
        self.assertNotIn("sk-1234567890abcdefghij", joined)

    def test_get_diff_prefers_staged(self):
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                subprocess.run(
                    ["git", *args], cwd=tmp, check=True, capture_output=True
                )

            git("init", "-q")
            git("config", "user.email", "test@example.com")
            git("config", "user.name", "Tester")
            Path(tmp, "a.txt").write_text("one\n", encoding="utf-8")
            git("add", "a.txt")
            git("commit", "-qm", "init")
            Path(tmp, "a.txt").write_text("two\n", encoding="utf-8")
            git("add", "a.txt")  # staged
            Path(tmp, "a.txt").write_text("three\n", encoding="utf-8")  # unstaged 추가

            diff = get_diff(cwd=tmp)
            self.assertEqual(diff.source, "staged")
            self.assertIn("+two", diff.text)
            self.assertEqual(diff.files, ["a.txt"])


class AIClientTest(unittest.TestCase):
    def _fake_response(self, payload: dict):
        response = MagicMock()
        response.read.return_value = json.dumps(payload).encode("utf-8")
        response.__enter__ = MagicMock(return_value=response)
        response.__exit__ = MagicMock(return_value=False)
        return response

    def test_call_chat_completion_with_mock(self):
        config = Config(api_key="sk-test")
        payload = {
            "model": "gpt-4o-mini",
            "choices": [
                {"message": {"content": "feat: 로그인 기능 추가\n\n- 폼 추가\n\n변경 이유: 필요해서"}}
            ],
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 30,
                "total_tokens": 130,
            },
        }
        with patch(
            "ai_commit_helper.ai_client.urllib.request.urlopen",
            return_value=self._fake_response(payload),
        ) as mock_open:
            result = call_chat_completion(
                config, [{"role": "user", "content": "diff"}]
            )
        self.assertTrue(result.text.startswith("feat:"))
        self.assertEqual(result.usage["total_tokens"], 130)
        # Authorization 헤더에 키가 들어갔는지 확인
        request = mock_open.call_args[0][0]
        self.assertEqual(request.headers["Authorization"], "Bearer sk-test")

    def test_missing_api_key_raises(self):
        with self.assertRaises(MissingAPIKeyError):
            call_chat_completion(Config(api_key=None), [])

    def test_rate_limit_raises(self):
        config = Config(api_key="sk-test")
        error = urllib.error.HTTPError(
            url="https://api.openai.com/v1/chat/completions",
            code=429,
            msg="Too Many Requests",
            hdrs=None,
            fp=io.BytesIO(b"rate limited"),
        )
        with patch(
            "ai_commit_helper.ai_client.urllib.request.urlopen", side_effect=error
        ):
            with self.assertRaises(RateLimitError):
                call_chat_completion(config, [{"role": "user", "content": "diff"}])

    def test_offline_draft_format(self):
        draft = offline_draft(["README.md"], "diff --git a/README.md b/README.md\n+hi")
        self.assertTrue(draft.startswith("docs:"))
        self.assertLessEqual(len(draft.splitlines()[0]), 50)
        self.assertEqual(validate_message(draft, "commit"), [])

    def test_offline_pr_draft_en(self):
        draft = offline_draft(["app.py"], "+code", output_type="pr", lang="en")
        self.assertIn("## Summary", draft)
        self.assertIn("## Changes", draft)


class ValidateMessageTest(unittest.TestCase):
    def test_valid_message_has_no_warnings(self):
        message = "fix: 로그인 오류 수정\n\n- 세션 만료 처리\n\n변경 이유: 사용자가 튕기는 문제 해결"
        self.assertEqual(validate_message(message), [])

    def test_bad_format_and_long_subject_warn(self):
        message = "그냥 쓴 제목 " + "가" * 60
        warnings = validate_message(message)
        self.assertTrue(any("형식" in w for w in warnings))
        self.assertTrue(any("50자" in w for w in warnings))


class MainDryRunTest(unittest.TestCase):
    def test_dry_run_in_temp_repo_without_api_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                subprocess.run(
                    ["git", *args], cwd=tmp, check=True, capture_output=True
                )

            git("init", "-q")
            git("config", "user.email", "test@example.com")
            git("config", "user.name", "Tester")
            Path(tmp, "app.py").write_text("print('hi')\n", encoding="utf-8")
            git("add", "app.py")
            git("commit", "-qm", "init")
            Path(tmp, "app.py").write_text(
                "print('hello')\n", encoding="utf-8"
            )
            git("add", "app.py")

            stdout, stderr = io.StringIO(), io.StringIO()
            with patch.dict("os.environ", {}, clear=True):
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    exit_code = main(["--dry-run", "--repo", tmp])

            self.assertEqual(exit_code, 0)
            self.assertIn("app.py", stdout.getvalue())  # 초안 출력
            self.assertIn("dry-run", stderr.getvalue())

    def test_not_a_git_repo_returns_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                exit_code = main(["--dry-run", "--repo", tmp])
            self.assertEqual(exit_code, 1)
            self.assertIn("git 저장소가 아닙니다", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
