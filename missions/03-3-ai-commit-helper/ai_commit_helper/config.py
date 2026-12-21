"""환경변수와 .env 파일에서 설정을 불러옵니다.

API 키는 코드에 하드코딩하지 않습니다. 우선순위는
실제 환경변수 > .env 파일 > 기본값 입니다.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_TIMEOUT = 30.0


@dataclass
class Config:
    """AI API 호출에 필요한 설정."""

    api_key: str | None = None
    model: str = DEFAULT_MODEL
    base_url: str = DEFAULT_BASE_URL
    timeout: float = DEFAULT_TIMEOUT

    @property
    def has_api_key(self) -> bool:
        return bool(self.api_key and self.api_key.strip())


def parse_env_text(text: str) -> dict[str, str]:
    """`.env` 파일 내용을 dict로 파싱합니다.

    - `KEY=VALUE` 형식, 빈 줄과 `#` 주석은 무시
    - `export KEY=VALUE` 접두사 허용
    - 값 양쪽의 작은따옴표/큰따옴표 제거
    - 값 안의 `=`는 그대로 유지 (첫 번째 `=`만 구분자)
    """
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def load_env_file(path: str | Path = ".env") -> dict[str, str]:
    """`.env` 파일이 있으면 읽어 dict로 반환하고, 없으면 빈 dict를 반환합니다."""
    env_path = Path(path)
    if not env_path.is_file():
        return {}
    return parse_env_text(env_path.read_text(encoding="utf-8"))


def load_config(
    environ: dict[str, str] | None = None,
    dotenv_path: str | Path = ".env",
) -> Config:
    """환경변수와 .env 파일을 합쳐 Config를 만듭니다.

    인식하는 변수:
    - OPENAI_API_KEY: API 키 (없으면 오프라인 초안 생성으로 폴백)
    - OPENAI_MODEL: 모델 이름 (기본값 gpt-4o-mini)
    - OPENAI_BASE_URL: OpenAI 호환 API 주소 (기본값 https://api.openai.com/v1)
    """
    env = dict(os.environ if environ is None else environ)
    file_values = load_env_file(dotenv_path)

    def pick(name: str, default: str | None = None) -> str | None:
        # 실제 환경변수가 .env 파일보다 우선합니다.
        if env.get(name):
            return env[name]
        if file_values.get(name):
            return file_values[name]
        return default

    api_key = pick("OPENAI_API_KEY")
    return Config(
        api_key=api_key.strip() if api_key else None,
        model=pick("OPENAI_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL,
        base_url=(pick("OPENAI_BASE_URL", DEFAULT_BASE_URL) or DEFAULT_BASE_URL).rstrip("/"),
    )
