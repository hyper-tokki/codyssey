"""git diff 수집과 민감정보 검사를 담당합니다."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


class GitError(Exception):
    """git 명령 실행 실패."""


class NotGitRepositoryError(GitError):
    """현재 폴더가 git 저장소가 아닐 때."""


@dataclass
class DiffResult:
    """수집한 diff와 그 출처."""

    text: str = ""
    # "staged" | "unstaged" | None(변경 없음)
    source: str | None = None
    files: list[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not self.text.strip()


def run_git(args: list[str], cwd: str | Path = ".") -> str:
    """git 명령을 실행하고 표준 출력을 반환합니다."""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise GitError("git 명령을 찾을 수 없습니다. git이 설치되어 있는지 확인하세요.") from exc
    if proc.returncode != 0:
        raise GitError(proc.stderr.strip() or f"git {' '.join(args)} 실행에 실패했습니다.")
    return proc.stdout


def ensure_git_repo(cwd: str | Path = ".") -> None:
    """git 저장소인지 확인합니다. 아니면 NotGitRepositoryError."""
    try:
        run_git(["rev-parse", "--is-inside-work-tree"], cwd=cwd)
    except GitError as exc:
        raise NotGitRepositoryError(
            "git 저장소가 아닙니다. 저장소 폴더에서 실행하거나 "
            "`git init`으로 저장소를 먼저 만드세요."
        ) from exc


def _changed_files(cwd: str | Path, staged: bool) -> list[str]:
    args = ["diff", "--name-only"]
    if staged:
        args.append("--cached")
    output = run_git(args, cwd=cwd)
    return [line.strip() for line in output.splitlines() if line.strip()]


def get_diff(cwd: str | Path = ".", staged_only: bool = False) -> DiffResult:
    """diff를 수집합니다.

    기본 동작: staged 변경을 우선 사용하고, 없으면 unstaged 변경을 사용합니다.
    staged_only=True이면 staged 변경만 봅니다.
    변경이 전혀 없으면 source=None인 빈 DiffResult를 반환합니다.
    """
    ensure_git_repo(cwd)

    staged_text = run_git(["diff", "--cached"], cwd=cwd)
    if staged_text.strip():
        return DiffResult(
            text=staged_text,
            source="staged",
            files=_changed_files(cwd, staged=True),
        )
    if staged_only:
        return DiffResult()

    unstaged_text = run_git(["diff"], cwd=cwd)
    if unstaged_text.strip():
        return DiffResult(
            text=unstaged_text,
            source="unstaged",
            files=_changed_files(cwd, staged=False),
        )
    return DiffResult()


def summarize_diff(diff_text: str, max_chars: int = 12000) -> str:
    """긴 diff를 파일별로 잘라 프롬프트에 넣을 수 있는 길이로 줄입니다.

    전략:
    1. diff를 파일 단위(`diff --git` 블록)로 나눕니다.
    2. 전체 길이가 max_chars 이하면 그대로 반환합니다.
    3. 넘으면 파일마다 예산을 균등하게 나눠 앞부분만 남기고,
       생략된 줄 수를 표시합니다. 파일 헤더는 항상 유지되므로
       어떤 파일이 바뀌었는지는 AI가 알 수 있습니다.
    """
    if len(diff_text) <= max_chars:
        return diff_text

    blocks = re.split(r"(?=^diff --git )", diff_text, flags=re.MULTILINE)
    blocks = [block for block in blocks if block.strip()]
    if not blocks:
        return diff_text[:max_chars] + "\n... (이하 생략)\n"

    per_file_budget = max(400, max_chars // len(blocks))
    summarized: list[str] = []
    for block in blocks:
        if len(block) <= per_file_budget:
            summarized.append(block)
            continue
        lines = block.splitlines()
        kept: list[str] = []
        length = 0
        for line in lines:
            if length + len(line) + 1 > per_file_budget and kept:
                break
            kept.append(line)
            length += len(line) + 1
        omitted = len(lines) - len(kept)
        kept.append(f"... (이 파일의 나머지 {omitted}줄 생략)")
        summarized.append("\n".join(kept) + "\n")

    result = "".join(summarized)
    if len(result) > max_chars:
        result = result[:max_chars] + "\n... (전체 길이 제한으로 이하 생략)\n"
    return result


# diff 안에서 찾으면 경고할 민감정보 패턴 (이름, 정규식)
SENSITIVE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("개인 키 블록", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("OpenAI 스타일 API 키", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("AWS 액세스 키", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("비밀번호 대입", re.compile(r"(?i)\b(?:password|passwd|pwd)\s*[:=]\s*\S+")),
    ("API 키/시크릿 대입", re.compile(r"(?i)\b(?:api[_-]?key|secret|access[_-]?token|auth[_-]?token)\s*[:=]\s*\S+")),
    ("Bearer 토큰", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._-]{16,}")),
]


def _mask(line: str) -> str:
    """경고 메시지에 비밀값이 그대로 찍히지 않도록 가립니다."""
    masked = re.sub(r"([:=]\s*)\S+", r"\1********", line.strip())
    masked = re.sub(r"\b(sk-|AKIA)[A-Za-z0-9_-]+", r"\1********", masked)
    return masked[:100]


def detect_sensitive(diff_text: str) -> list[str]:
    """diff에서 민감정보로 보이는 패턴을 찾아 경고 문장 목록을 반환합니다.

    삭제된 줄(`-`로 시작)은 새로 노출되는 내용이 아니므로 검사하지 않습니다.
    """
    warnings: list[str] = []
    for line in diff_text.splitlines():
        if line.startswith("-") and not line.startswith("---"):
            continue
        for name, pattern in SENSITIVE_PATTERNS:
            if pattern.search(line):
                warnings.append(f"{name} 패턴이 감지됐습니다: {_mask(line)}")
                break
    return warnings


def stage_all(cwd: str | Path = ".") -> None:
    run_git(["add", "-A"], cwd=cwd)


def commit(message: str, cwd: str | Path = ".") -> str:
    """staged 변경을 주어진 메시지로 커밋하고 git 출력을 반환합니다."""
    return run_git(["commit", "-m", message], cwd=cwd)
