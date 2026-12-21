"""AI에게 보낼 프롬프트 템플릿을 분리해 둔 모듈입니다.

프롬프트 설계 의도 (자세한 설명은 README와 docs/learning-notes.md 참고):
- 역할 지정: "시니어 개발자"로 두어 변경의 목적을 파악하게 합니다.
- 출력 형식 고정: type: subject / 본문 / 변경 이유 구조를 강제해
  결과를 기계적으로 검증할 수 있게 합니다.
- 길이 제한 명시: 제목 50자, 본문 불릿 3~5개로 제한합니다.
- 추측 금지: diff에 없는 내용은 지어내지 말라고 지시합니다.
"""

from __future__ import annotations

COMMIT_TYPES = ("feat", "fix", "docs", "style", "refactor", "test", "chore")

_TYPE_GUIDE_KO = """type은 다음 중 하나만 사용하세요.
- feat: 새 기능 추가
- fix: 버그 수정
- docs: 문서만 변경
- style: 동작 변화 없는 서식/스타일 변경
- refactor: 동작 변화 없는 코드 구조 개선
- test: 테스트 추가/수정
- chore: 빌드, 설정, 의존성 등 기타 작업"""

_TYPE_GUIDE_EN = """Use exactly one of these types.
- feat: a new feature
- fix: a bug fix
- docs: documentation only
- style: formatting/style with no behavior change
- refactor: code restructuring with no behavior change
- test: adding or fixing tests
- chore: build, config, dependencies, and other chores"""


def _commit_system_prompt(lang: str) -> str:
    if lang == "en":
        return f"""You are a senior developer who writes clear Git commit messages.
Read the given git diff and write a commit message that explains what changed and why.

Output format (follow exactly, no extra explanation, no code fences):
type: subject

- body bullet describing a concrete change
- another bullet if needed (3 to 5 bullets total)

Reason: one or two sentences on why this change was needed.

Rules:
- {_TYPE_GUIDE_EN}
- The subject must be 50 characters or fewer, in English, imperative mood, no trailing period.
- Base everything only on the diff. Do not invent features or reasons not visible in the diff.
- Mention file or module names when they help understanding."""
    return f"""당신은 명확한 Git 커밋 메시지를 쓰는 시니어 개발자입니다.
주어진 git diff를 읽고, 무엇이 왜 바뀌었는지 설명하는 커밋 메시지를 작성하세요.

출력 형식 (정확히 이 형식만 출력하고, 추가 설명이나 코드 펜스는 붙이지 마세요):
type: 제목

- 구체적인 변경 내용을 적은 본문 불릿
- 필요하면 불릿 추가 (전체 3~5개)

변경 이유: 이 변경이 왜 필요했는지 한두 문장으로 설명

규칙:
- {_TYPE_GUIDE_KO}
- 제목은 한국어로 50자 이내, 마침표 없이 간결하게 쓰세요.
- diff에 보이는 내용만 근거로 삼고, 보이지 않는 기능이나 이유를 지어내지 마세요.
- 이해에 도움이 되면 파일명이나 모듈명을 언급하세요."""


def _pr_system_prompt(lang: str) -> str:
    if lang == "en":
        return f"""You are a senior developer who writes clear pull request descriptions.
Read the given git diff and write a PR title and description.

Output format (follow exactly, no extra explanation, no code fences):
type: PR title

## Summary
One or two sentences summarizing the change.

## Changes
- concrete change bullet (3 to 5 bullets)

## Reason
Why this change was needed.

## Test
How the change was or should be verified. If it cannot be inferred from the diff, write "Not verified yet".

Rules:
- {_TYPE_GUIDE_EN}
- The title must be 50 characters or fewer, in English, no trailing period.
- Base everything only on the diff. Do not invent test results."""
    return f"""당신은 명확한 풀 리퀘스트 설명을 쓰는 시니어 개발자입니다.
주어진 git diff를 읽고 PR 제목과 설명을 작성하세요.

출력 형식 (정확히 이 형식만 출력하고, 추가 설명이나 코드 펜스는 붙이지 마세요):
type: PR 제목

## 요약
변경을 한두 문장으로 요약

## 변경 사항
- 구체적인 변경 불릿 (3~5개)

## 변경 이유
이 변경이 왜 필요했는지 설명

## 테스트
어떻게 검증했는지 또는 검증해야 하는지. diff에서 알 수 없으면 "아직 검증하지 않음"이라고 쓰세요.

규칙:
- {_TYPE_GUIDE_KO}
- 제목은 한국어로 50자 이내, 마침표 없이 간결하게 쓰세요.
- diff에 보이는 내용만 근거로 삼고, 테스트 결과를 지어내지 마세요."""


def build_messages(
    diff_summary: str,
    output_type: str = "commit",
    lang: str = "ko",
    files: list[str] | None = None,
) -> list[dict[str, str]]:
    """OpenAI 호환 chat completions 형식의 메시지 목록을 만듭니다."""
    if output_type not in ("commit", "pr"):
        raise ValueError(f"output_type은 'commit' 또는 'pr'이어야 합니다: {output_type}")
    if lang not in ("ko", "en"):
        raise ValueError(f"lang은 'ko' 또는 'en'이어야 합니다: {lang}")

    system = (
        _pr_system_prompt(lang) if output_type == "pr" else _commit_system_prompt(lang)
    )

    file_list = "\n".join(f"- {name}" for name in (files or [])) or "- (알 수 없음)"
    if lang == "en":
        user = (
            f"Changed files:\n{file_list}\n\n"
            f"Git diff:\n```diff\n{diff_summary}\n```"
        )
    else:
        user = (
            f"변경된 파일:\n{file_list}\n\n"
            f"Git diff:\n```diff\n{diff_summary}\n```"
        )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
