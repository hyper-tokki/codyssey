"""날짜/금액 포맷과 입력 검증 유틸리티."""

from __future__ import annotations

from datetime import date, datetime


def today_str() -> str:
    """오늘 날짜를 YYYY-MM-DD 문자열로 반환한다."""
    return date.today().isoformat()


def current_month() -> str:
    """이번 달을 YYYY-MM 문자열로 반환한다."""
    return date.today().strftime("%Y-%m")


def parse_date(value: str) -> date:
    """YYYY-MM-DD 문자열을 date로 변환한다. 형식이 틀리면 ValueError."""
    try:
        parsed = datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        raise ValueError(f"날짜 형식이 올바르지 않습니다: {value!r} (예: 2026-12-21)") from None
    if parsed.isoformat() != value.strip():
        raise ValueError(f"날짜 형식이 올바르지 않습니다: {value!r} (예: 2026-12-21)")
    return parsed


def validate_date_str(value: str) -> str:
    """날짜 문자열을 검증하고 정규화된 값을 반환한다."""
    return parse_date(value).isoformat()


def validate_month_str(value: str) -> str:
    """YYYY-MM 월 문자열을 검증하고 반환한다."""
    value = value.strip()
    try:
        parsed = datetime.strptime(value, "%Y-%m")
    except ValueError:
        raise ValueError(f"월 형식이 올바르지 않습니다: {value!r} (예: 2026-12)") from None
    if parsed.strftime("%Y-%m") != value:
        raise ValueError(f"월 형식이 올바르지 않습니다: {value!r} (예: 2026-12)")
    return value


def previous_month(month: str) -> str:
    """YYYY-MM의 전월을 반환한다. 1월이면 전년 12월."""
    month = validate_month_str(month)
    year, mon = int(month[:4]), int(month[5:7])
    if mon == 1:
        return f"{year - 1:04d}-12"
    return f"{year:04d}-{mon - 1:02d}"


def parse_amount(value: str) -> int:
    """금액 문자열을 양의 정수로 변환한다. 쉼표는 허용한다."""
    text = value.strip().replace(",", "").replace("원", "").strip()
    try:
        amount = int(text)
    except ValueError:
        raise ValueError(f"금액은 숫자로 입력해 주세요: {value!r}") from None
    if amount <= 0:
        raise ValueError("금액은 0보다 커야 합니다.")
    return amount


def format_amount(amount: int) -> str:
    """금액을 천 단위 쉼표 + '원'으로 포맷한다. 예: 12,000원"""
    return f"{amount:,}원"


def format_signed_amount(amount: int, type_: str) -> str:
    """수입은 +금액, 지출은 -금액으로 포맷한다."""
    sign = "+" if type_ == "income" else "-"
    return f"{sign}{format_amount(amount)}"


def parse_tags(value: str) -> list[str]:
    """쉼표로 구분한 태그 문자열을 리스트로 변환한다."""
    return [tag.strip() for tag in value.split(",") if tag.strip()]


def format_change_rate(current: int, previous: int) -> str:
    """전월 대비 증감률을 문자열로 만든다. 전월이 0이면 계산 불가 표시."""
    if previous == 0:
        return "전월 데이터 없음" if current == 0 else "전월 0원 → 신규 발생"
    rate = (current - previous) / previous * 100
    arrow = "▲" if rate > 0 else ("▼" if rate < 0 else "―")
    return f"{arrow} {abs(rate):.1f}% (전월 {format_amount(previous)})"
