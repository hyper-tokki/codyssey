#!/usr/bin/env python3
"""환경변수 API 키로 AI API를 호출하는 최소 예시.

표준 라이브러리(urllib)만 사용합니다. OpenAI 호환 Chat Completions
엔드포인트를 호출하므로, AI_API_BASE_URL을 바꾸면 다른 제공자에도
응용할 수 있습니다.

사용법:
    export AI_API_KEY="발급받은 키"
    python3 ai_chat.py "질문 내용"

환경변수:
    AI_API_KEY      (필수) API 키. 코드에 직접 넣지 마세요.
    AI_API_BASE_URL (선택) 기본값 https://api.openai.com/v1
    AI_MODEL        (선택) 기본값 gpt-4o-mini

종료 코드:
    0  성공
    2  API 키 없음 또는 사용법 오류
    1  API 호출 실패
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"


def build_request(prompt: str, api_key: str, base_url: str, model: str) -> urllib.request.Request:
    """Chat Completions 요청 객체를 만듭니다."""
    payload = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")
    return urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )


def ask_ai(prompt: str, env: dict[str, str] | None = None) -> str:
    """AI에게 질문하고 응답 텍스트를 반환합니다.

    API 키가 없으면 ValueError를 발생시킵니다.
    """
    env = os.environ if env is None else env
    api_key = env.get("AI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "AI_API_KEY 환경변수가 설정되지 않았습니다.\n"
            '먼저 키를 발급받아 환경변수로 설정하세요: export AI_API_KEY="발급받은 키"\n'
            "키는 코드나 저장소에 넣지 마세요."
        )
    base_url = env.get("AI_API_BASE_URL", DEFAULT_BASE_URL)
    model = env.get("AI_MODEL", DEFAULT_MODEL)
    request = build_request(prompt, api_key, base_url, model)
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print('사용법: python3 ai_chat.py "질문 내용"', file=sys.stderr)
        return 2
    prompt = " ".join(argv)
    try:
        answer = ask_ai(prompt)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except urllib.error.HTTPError as exc:
        print(f"API 호출 실패: HTTP {exc.code} {exc.reason}", file=sys.stderr)
        print("키가 유효한지, 사용량 한도를 넘지 않았는지 확인하세요.", file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"네트워크 오류: {exc.reason}", file=sys.stderr)
        return 1
    print(answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
