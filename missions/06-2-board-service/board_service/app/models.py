"""게시글/댓글 데이터 모델과 입력 검증.

프레임워크 없이도 검증 규칙을 한곳에서 관리하기 위해 dataclass와
검증 함수를 분리했다. 검증 실패는 ValidationError로 알리고,
라우트 계층이 이를 일관된 에러 JSON(400)으로 변환한다.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

TITLE_MAX = 100
CONTENT_MAX = 5000
AUTHOR_MAX = 30
COMMENT_MAX = 1000


class ValidationError(ValueError):
    """사용자 입력 검증 실패. details에 필드별 메시지를 담는다."""

    def __init__(self, details: dict[str, str]):
        self.details = details
        super().__init__("입력값이 올바르지 않습니다.")


class NotFoundError(LookupError):
    """요청한 리소스가 없을 때 발생한다."""


@dataclass
class Post:
    id: int
    title: str
    content: str
    author: str
    created_at: str
    updated_at: str
    views: int = 0
    comment_count: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Comment:
    id: int
    post_id: int
    author: str
    content: str
    created_at: str

    def to_dict(self) -> dict:
        return asdict(self)


def _clean(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def validate_post_input(data: dict) -> dict[str, str]:
    """게시글 작성/수정 입력을 검증하고 정리된 값을 돌려준다."""
    title = _clean(data.get("title"))
    content = _clean(data.get("content"))
    author = _clean(data.get("author")) or "익명"

    details: dict[str, str] = {}
    if not title:
        details["title"] = "제목은 필수입니다."
    elif len(title) > TITLE_MAX:
        details["title"] = f"제목은 {TITLE_MAX}자 이하여야 합니다."
    if not content:
        details["content"] = "내용은 필수입니다."
    elif len(content) > CONTENT_MAX:
        details["content"] = f"내용은 {CONTENT_MAX}자 이하여야 합니다."
    if len(author) > AUTHOR_MAX:
        details["author"] = f"작성자는 {AUTHOR_MAX}자 이하여야 합니다."
    if details:
        raise ValidationError(details)
    return {"title": title, "content": content, "author": author}


def validate_comment_input(data: dict) -> dict[str, str]:
    """댓글 입력을 검증하고 정리된 값을 돌려준다."""
    content = _clean(data.get("content"))
    author = _clean(data.get("author")) or "익명"

    details: dict[str, str] = {}
    if not content:
        details["content"] = "댓글 내용은 필수입니다."
    elif len(content) > COMMENT_MAX:
        details["content"] = f"댓글은 {COMMENT_MAX}자 이하여야 합니다."
    if len(author) > AUTHOR_MAX:
        details["author"] = f"작성자는 {AUTHOR_MAX}자 이하여야 합니다."
    if details:
        raise ValidationError(details)
    return {"content": content, "author": author}
