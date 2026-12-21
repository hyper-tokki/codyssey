"""AI 커밋/PR 설명 도우미 CLI.

사용 예:
    python -m ai_commit_helper.main                 # 커밋 메시지 초안 출력
    python -m ai_commit_helper.main --type pr       # PR 설명 초안 출력
    python -m ai_commit_helper.main --lang en       # 영어 초안
    python -m ai_commit_helper.main --dry-run       # API 호출 없이 오프라인 초안+프롬프트 미리보기
    python -m ai_commit_helper.main --apply         # 확인 후 실제 커밋

기본 동작은 초안을 출력만 합니다. 실제 커밋은 --apply를 붙이고
확인 프롬프트에서 승인했을 때만 일어납니다.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

try:  # 패키지로 실행할 때 (python -m ai_commit_helper.main)
    from .ai_client import (
        AIClientError,
        call_chat_completion,
        estimate_tokens,
        offline_draft,
    )
    from .config import load_config
    from .git_utils import (
        GitError,
        NotGitRepositoryError,
        commit,
        detect_sensitive,
        get_diff,
        stage_all,
        summarize_diff,
    )
    from .prompt import COMMIT_TYPES, build_messages
except ImportError:  # 파일로 직접 실행할 때 (python ai_commit_helper/main.py)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from ai_commit_helper.ai_client import (  # noqa: E402
        AIClientError,
        call_chat_completion,
        estimate_tokens,
        offline_draft,
    )
    from ai_commit_helper.config import load_config  # noqa: E402
    from ai_commit_helper.git_utils import (  # noqa: E402
        GitError,
        NotGitRepositoryError,
        commit,
        detect_sensitive,
        get_diff,
        stage_all,
        summarize_diff,
    )
    from ai_commit_helper.prompt import COMMIT_TYPES, build_messages  # noqa: E402

SUBJECT_MAX_LENGTH = 50
_SUBJECT_RE = re.compile(
    r"^(" + "|".join(COMMIT_TYPES) + r")(\([^)]+\))?:\s+\S.*$"
)


def validate_message(text: str, output_type: str = "commit") -> list[str]:
    """생성된 초안이 형식을 지켰는지 검사해 경고 목록을 반환합니다."""
    warnings: list[str] = []
    lines = [line for line in text.strip().splitlines()]
    if not lines:
        return ["초안이 비어 있습니다."]

    subject = lines[0].strip()
    if not _SUBJECT_RE.match(subject):
        warnings.append(
            "제목이 'type: 제목' 형식이 아닙니다. "
            f"type은 {', '.join(COMMIT_TYPES)} 중 하나여야 합니다."
        )
    if len(subject) > SUBJECT_MAX_LENGTH:
        warnings.append(
            f"제목이 {len(subject)}자로 {SUBJECT_MAX_LENGTH}자 제한을 넘었습니다."
        )
    if subject.endswith(".") or subject.endswith("。"):
        warnings.append("제목 끝에 마침표가 있습니다. 빼는 것을 권장합니다.")

    body = "\n".join(lines[1:])
    if output_type == "pr":
        for section in ("## 요약", "## Summary"):
            if section in body:
                break
        else:
            warnings.append("PR 설명에 '## 요약'(또는 '## Summary') 섹션이 없습니다.")
        if "## 변경 사항" not in body and "## Changes" not in body:
            warnings.append("PR 설명에 '## 변경 사항'(또는 '## Changes') 섹션이 없습니다.")
    else:
        if not body.strip():
            warnings.append("본문이 없습니다. 변경 내용을 불릿으로 적는 것을 권장합니다.")
        if "변경 이유" not in body and "Reason:" not in body:
            warnings.append("'변경 이유' 항목이 없습니다.")
    return warnings


def _clean_draft(text: str) -> str:
    """AI가 코드 펜스로 감싸 보낸 경우 펜스를 제거합니다."""
    stripped = text.strip()
    if stripped.startswith("```") and stripped.endswith("```"):
        inner = stripped[3:-3].strip()
        # ```text 처럼 언어 표시가 있으면 첫 줄 제거
        first, _, rest = inner.partition("\n")
        if rest and " " not in first.strip() and ":" not in first:
            inner = rest.strip()
        return inner
    return stripped


def _edit_message(message: str, input_fn) -> str:
    """$EDITOR가 있으면 편집기로, 없으면 수동 입력으로 메시지를 고칩니다."""
    editor = os.environ.get("EDITOR")
    if editor:
        with tempfile.NamedTemporaryFile(
            "w+", suffix=".txt", encoding="utf-8", delete=False
        ) as tmp:
            tmp.write(message + "\n")
            tmp_path = tmp.name
        try:
            subprocess.run([editor, tmp_path], check=False)
            edited = Path(tmp_path).read_text(encoding="utf-8").strip()
            return edited or message
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    print("새 메시지를 입력하세요. 마지막 줄에 '.'만 입력하면 끝납니다.", file=sys.stderr)
    collected: list[str] = []
    while True:
        try:
            line = input_fn()
        except EOFError:
            break
        if line.strip() == ".":
            break
        collected.append(line)
    edited = "\n".join(collected).strip()
    return edited or message


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-commit-helper",
        description="git diff를 읽어 AI로 커밋 메시지/PR 설명 초안을 만듭니다.",
    )
    parser.add_argument(
        "--type",
        choices=["commit", "pr"],
        default="commit",
        help="초안 종류: commit(기본) 또는 pr",
    )
    parser.add_argument(
        "--lang",
        choices=["ko", "en"],
        default="ko",
        help="초안 언어: ko(기본) 또는 en",
    )
    parser.add_argument(
        "--staged",
        action="store_true",
        help="staged 변경만 사용 (기본: staged 우선, 없으면 unstaged)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="API를 호출하지 않고 프롬프트 미리보기와 오프라인 초안만 출력",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="확인 프롬프트에서 승인하면 초안으로 실제 커밋 (commit 타입 전용)",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="--apply 확인 프롬프트를 건너뜀 (자동화용, 주의해서 사용)",
    )
    parser.add_argument(
        "--repo",
        default=".",
        help="git 저장소 경로 (기본: 현재 폴더)",
    )
    parser.add_argument(
        "--max-diff-chars",
        type=int,
        default=12000,
        help="프롬프트에 넣을 diff 최대 길이 (기본: 12000)",
    )
    return parser


def main(argv: list[str] | None = None, input_fn=input, opener=None) -> int:
    args = build_parser().parse_args(argv)
    repo = Path(args.repo)

    # 1. diff 수집
    try:
        diff = get_diff(cwd=repo, staged_only=args.staged)
    except NotGitRepositoryError as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1
    except GitError as exc:
        print(f"오류: git 명령 실행에 실패했습니다. {exc}", file=sys.stderr)
        return 1

    if diff.is_empty:
        if args.staged:
            print(
                "staged 변경이 없습니다. `git add`로 파일을 스테이징한 뒤 다시 실행하세요.",
                file=sys.stderr,
            )
        else:
            print(
                "변경 사항이 없습니다. 파일을 수정하거나 `git add`한 뒤 다시 실행하세요.",
                file=sys.stderr,
            )
        return 1

    print(
        f"[정보] {diff.source} 변경 {len(diff.files)}개 파일에서 diff를 가져왔습니다.",
        file=sys.stderr,
    )

    # 2. 민감정보 검사 (API로 보내기 전에)
    sensitive_warnings = detect_sensitive(diff.text)
    for warning in sensitive_warnings:
        print(f"[경고] 민감정보: {warning}", file=sys.stderr)
    if sensitive_warnings:
        print(
            "[경고] 비밀값이 커밋에 포함되지 않았는지 확인하세요. "
            "민감정보가 감지되어 API 전송은 차단하고 오프라인 초안을 만듭니다.",
            file=sys.stderr,
        )

    # 3. 설정 로드 (.env는 저장소 폴더 우선, 없으면 현재 폴더)
    dotenv_path = repo / ".env"
    if not dotenv_path.is_file():
        dotenv_path = Path(".env")
    config = load_config(dotenv_path=dotenv_path)

    diff_summary = summarize_diff(diff.text, max_chars=args.max_diff_chars)
    messages = build_messages(
        diff_summary, output_type=args.type, lang=args.lang, files=diff.files
    )

    # 4. 초안 생성 (API 또는 오프라인 폴백)
    draft: str
    usage_line: str
    if args.dry_run:
        print("[dry-run] API를 호출하지 않습니다. 프롬프트 미리보기:", file=sys.stderr)
        for message in messages:
            print(f"--- {message['role']} ---\n{message['content']}", file=sys.stderr)
        draft = offline_draft(diff.files, diff.text, args.type, args.lang)
        estimated = estimate_tokens(messages[0]["content"] + messages[1]["content"])
        usage_line = f"[토큰 사용량] 오프라인 모드, 프롬프트 약 {estimated}토큰 (추정)"
    elif sensitive_warnings:
        draft = offline_draft(diff.files, diff.text, args.type, args.lang)
        usage_line = "[토큰 사용량] 오프라인 모드 (민감정보 감지로 API 미사용)"
    elif not config.has_api_key:
        print(
            "[안내] API 키가 없어 오프라인 규칙 기반 초안을 만듭니다. "
            "AI 초안을 쓰려면 .env에 OPENAI_API_KEY를 설정하세요. (.env.example 참고)",
            file=sys.stderr,
        )
        draft = offline_draft(diff.files, diff.text, args.type, args.lang)
        usage_line = "[토큰 사용량] 오프라인 모드 (API 키 없음)"
    else:
        try:
            response = call_chat_completion(config, messages, opener=opener)
            draft = _clean_draft(response.text)
            usage = response.usage
            usage_line = (
                f"[토큰 사용량] 모델 {response.model}, "
                f"프롬프트 {usage['prompt_tokens']} + "
                f"응답 {usage['completion_tokens']} = "
                f"총 {usage['total_tokens']}토큰"
            )
        except AIClientError as exc:
            # 키 없음/네트워크/한도 초과 등 원인별 안내 후 오프라인 초안으로 전환
            print(f"[경고] AI 호출 실패: {exc}", file=sys.stderr)
            print(
                "[안내] 오프라인 규칙 기반 초안으로 대신 만듭니다. "
                "--apply 실행 시 편집 단계에서 수동으로 고칠 수도 있습니다.",
                file=sys.stderr,
            )
            draft = offline_draft(diff.files, diff.text, args.type, args.lang)
            usage_line = "[토큰 사용량] 오프라인 모드 (API 호출 실패로 폴백)"

    # 5. 결과 검증과 출력
    for warning in validate_message(draft, args.type):
        print(f"[검증 경고] {warning}", file=sys.stderr)
    print(draft)
    print(usage_line, file=sys.stderr)

    # 6. 실제 커밋 (--apply + 확인 단계)
    if not args.apply:
        return 0
    if args.type == "pr":
        print(
            "[안내] PR 설명은 자동으로 적용할 수 없습니다. 위 초안을 복사해 PR에 붙여넣으세요.",
            file=sys.stderr,
        )
        return 0

    message = draft
    while not args.yes:
        try:
            answer = input_fn(
                "이 메시지로 커밋할까요? [y]예 [e]편집 [n]취소: "
            ).strip().lower()
        except EOFError:
            answer = "n"
        if answer in ("y", "yes"):
            break
        if answer in ("e", "edit"):
            message = _edit_message(message, input_fn)
            for warning in validate_message(message, args.type):
                print(f"[검증 경고] {warning}", file=sys.stderr)
            print("--- 편집된 메시지 ---", file=sys.stderr)
            print(message, file=sys.stderr)
            continue
        print("커밋을 취소했습니다.", file=sys.stderr)
        return 0

    try:
        if diff.source == "unstaged":
            if not args.yes:
                try:
                    answer = input_fn(
                        "unstaged 변경을 모두 스테이징(git add -A)하고 커밋할까요? [y/N]: "
                    ).strip().lower()
                except EOFError:
                    answer = "n"
                if answer not in ("y", "yes"):
                    print("커밋을 취소했습니다.", file=sys.stderr)
                    return 0
            stage_all(cwd=repo)
        output = commit(message, cwd=repo)
    except GitError as exc:
        print(f"오류: 커밋에 실패했습니다. {exc}", file=sys.stderr)
        return 1

    print(output.strip(), file=sys.stderr)
    print("[완료] 커밋했습니다.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
