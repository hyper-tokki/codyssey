"""OpenAI 호환 API 호출(urllib)과 오프라인 규칙 기반 초안 생성을 담당합니다.

외부 SDK를 쓰지 않고 표준 라이브러리만으로 동작합니다.
API 키가 없거나 호출이 실패하면 오프라인 초안으로 폴백할 수 있습니다.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from .config import Config


class AIClientError(Exception):
    """AI API 호출 관련 오류의 기본 클래스."""


class MissingAPIKeyError(AIClientError):
    """API 키가 설정되지 않았을 때."""


class NetworkError(AIClientError):
    """네트워크 연결 실패."""


class RateLimitError(AIClientError):
    """요청 한도 초과(HTTP 429)."""


class APIError(AIClientError):
    """그 밖의 API 오류 응답."""


@dataclass
class AIResponse:
    text: str
    # {"prompt_tokens": int, "completion_tokens": int, "total_tokens": int}
    usage: dict[str, int] = field(default_factory=dict)
    model: str = ""


def call_chat_completion(
    config: Config,
    messages: list[dict[str, str]],
    opener=None,
) -> AIResponse:
    """OpenAI 호환 `/chat/completions` 엔드포인트를 호출합니다.

    opener를 주입하면 테스트에서 실제 네트워크 없이 검증할 수 있습니다.
    """
    if not config.has_api_key:
        raise MissingAPIKeyError(
            "API 키가 없습니다. .env 파일에 OPENAI_API_KEY를 설정하거나 "
            "환경변수로 지정하세요. (.env.example 참고)"
        )

    url = f"{config.base_url}/chat/completions"
    payload = json.dumps(
        {"model": config.model, "messages": messages, "temperature": 0.2}
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.api_key}",
        },
        method="POST",
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(request, timeout=config.timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        if exc.code == 429:
            raise RateLimitError(
                "API 요청 한도를 초과했습니다(HTTP 429). 잠시 후 다시 시도하거나 "
                "계정 사용량/결제 상태를 확인하세요."
            ) from exc
        if exc.code in (401, 403):
            raise APIError(
                f"API 인증에 실패했습니다(HTTP {exc.code}). OPENAI_API_KEY가 올바른지 확인하세요."
            ) from exc
        raise APIError(f"API 오류 응답(HTTP {exc.code}): {detail}") from exc
    except urllib.error.URLError as exc:
        raise NetworkError(
            f"네트워크 연결에 실패했습니다: {exc.reason}. 인터넷 연결과 "
            "OPENAI_BASE_URL 설정을 확인하세요."
        ) from exc

    try:
        data = json.loads(body)
        text = data["choices"][0]["message"]["content"].strip()
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
        raise APIError("API 응답 형식을 해석할 수 없습니다.") from exc

    usage = data.get("usage") or {}
    return AIResponse(
        text=text,
        usage={
            "prompt_tokens": int(usage.get("prompt_tokens", 0)),
            "completion_tokens": int(usage.get("completion_tokens", 0)),
            "total_tokens": int(usage.get("total_tokens", 0)),
        },
        model=data.get("model", config.model),
    )


def estimate_tokens(text: str) -> int:
    """오프라인 모드에서 쓰는 대략적인 토큰 수 추정 (문자 수 / 4)."""
    return max(1, len(text) // 4)


def _infer_type(files: list[str], diff_text: str) -> str:
    """파일 종류와 diff 내용으로 커밋 type을 규칙 기반으로 추정합니다."""
    if not files:
        return "chore"
    names = [Path(name).name.lower() for name in files]
    suffixes = [Path(name).suffix.lower() for name in files]

    if all(suffix in (".md", ".rst", ".txt") for suffix in suffixes):
        return "docs"
    if all(
        name.startswith("test_") or name.endswith("_test.py") or "/tests/" in f"/{f}"
        for name, f in zip(names, files)
    ):
        return "test"
    if all(suffix in (".css", ".scss", ".sass") for suffix in suffixes):
        return "style"
    if all(
        suffix in (".toml", ".yml", ".yaml", ".json", ".ini", ".cfg")
        or name in (".gitignore", "dockerfile", "makefile")
        for name, suffix in zip(names, suffixes)
    ):
        return "chore"

    added_lines = [
        line[1:].lower()
        for line in diff_text.splitlines()
        if line.startswith("+") and not line.startswith("+++")
    ]
    if any("fix" in line or "bug" in line or "버그" in line for line in added_lines):
        return "fix"
    if "new file mode" in diff_text:
        return "feat"
    return "feat"


def _subject(commit_type: str, files: list[str], lang: str) -> str:
    if not files:
        base = "변경 사항 반영" if lang == "ko" else "apply changes"
        return f"{commit_type}: {base}"
    first = Path(files[0]).name
    if lang == "en":
        if len(files) == 1:
            subject = f"{commit_type}: update {first}"
        else:
            subject = f"{commit_type}: update {first} and {len(files) - 1} more files"
    else:
        if len(files) == 1:
            subject = f"{commit_type}: {first} 변경 반영"
        else:
            subject = f"{commit_type}: {first} 외 {len(files) - 1}개 파일 변경"
    if len(subject) > 50:
        subject = subject[:47].rstrip() + "..."
    return subject


def offline_draft(
    files: list[str],
    diff_text: str,
    output_type: str = "commit",
    lang: str = "ko",
) -> str:
    """API 없이 규칙 기반으로 만드는 초안입니다.

    완성본이 아니라 출발점이므로, 변경 이유는 직접 채워 넣어야 합니다.
    """
    commit_type = _infer_type(files, diff_text)
    subject = _subject(commit_type, files, lang)
    shown_files = files[:5]
    extra = len(files) - len(shown_files)

    if lang == "en":
        bullets = [f"- Update {name}" for name in shown_files]
        if extra > 0:
            bullets.append(f"- And {extra} more files")
        reason = "(Offline draft: please fill in the actual reason for this change.)"
        if output_type == "pr":
            return (
                f"{subject}\n\n"
                f"## Summary\n{reason}\n\n"
                f"## Changes\n" + "\n".join(bullets) + "\n\n"
                f"## Reason\n{reason}\n\n"
                f"## Test\nNot verified yet"
            )
        return f"{subject}\n\n" + "\n".join(bullets) + f"\n\nReason: {reason}"

    bullets = [f"- {name} 수정" for name in shown_files]
    if extra > 0:
        bullets.append(f"- 그 외 {extra}개 파일 수정")
    reason = "(오프라인 초안입니다. 실제 변경 이유를 직접 적어 주세요.)"
    if output_type == "pr":
        return (
            f"{subject}\n\n"
            f"## 요약\n{reason}\n\n"
            f"## 변경 사항\n" + "\n".join(bullets) + "\n\n"
            f"## 변경 이유\n{reason}\n\n"
            f"## 테스트\n아직 검증하지 않음"
        )
    return f"{subject}\n\n" + "\n".join(bullets) + f"\n\n변경 이유: {reason}"
