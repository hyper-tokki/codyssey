#!/usr/bin/env python3
"""정리 도구 실습용 샘플 데이터를 생성한다.

오래된 파일(보관 기간 30일 초과)과 새 파일을 섞어 만들고, ``os.utime`` 으로
수정 시각(mtime)을 과거로 조작한다. 숨김 파일과 심볼릭 링크도 함께 만들어
기본 정책(둘 다 제외)을 눈으로 확인할 수 있게 한다.

샘플 데이터 자체는 저장소에 남기지 않는다(.gitignore 처리). 이 스크립트만
남겨 두면 언제든 같은 샘플을 다시 만들 수 있다.

사용법:
    python3 make_samples.py [--output DIR]
"""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path
from typing import Optional, Sequence

DEFAULT_OUTPUT = Path(__file__).resolve().parent / "sample_data"

# (상대 경로, 내용 반복 횟수, 며칠 전 수정으로 만들지)
SAMPLE_FILES: tuple[tuple[str, int, float], ...] = (
    ("old_report.txt", 200, 90),        # 오래됨 -> 대상
    ("old_logs/app.log", 500, 60),      # 오래됨(하위 디렉터리) -> 대상
    ("data/old_data.csv", 300, 45),     # 오래됨(하위 디렉터리) -> 대상
    ("recent.txt", 100, 1),             # 새 파일 -> 대상 아님
    ("today.txt", 50, 0),               # 오늘 파일 -> 대상 아님
    (".hidden_old.txt", 100, 90),       # 오래됐지만 숨김 -> 기본 제외
)


def make_samples(output_dir: Path) -> list[Path]:
    """샘플 파일들을 만들고 생성한 경로 목록을 반환한다."""
    output_dir.mkdir(parents=True, exist_ok=True)
    now = time.time()
    created: list[Path] = []

    for relative, repeat, age_days in SAMPLE_FILES:
        path = output_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"샘플 파일: {relative}\n" * repeat, encoding="utf-8")
        mtime = now - age_days * 86400
        os.utime(path, (mtime, mtime))
        created.append(path)

    # 심볼릭 링크: 오래된 파일을 가리키지만 정책상 대상에서 제외돼야 한다.
    link = output_dir / "link_to_old_report.txt"
    if link.is_symlink() or link.exists():
        link.unlink()
    try:
        link.symlink_to("old_report.txt")
        created.append(link)
    except OSError:
        pass  # 링크를 만들 수 없는 환경이면 건너뛴다
    return created


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI 진입점."""
    parser = argparse.ArgumentParser(description="오래된/새 파일 혼합 샘플을 생성합니다.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="샘플을 만들 디렉터리 (기본: ./sample_data)")
    args = parser.parse_args(argv)

    created = make_samples(args.output)
    print(f"샘플 생성 위치: {args.output}")
    for path in created:
        kind = "심볼릭 링크" if path.is_symlink() else "파일"
        mtime = time.strftime("%Y-%m-%d", time.localtime(path.lstat().st_mtime))
        print(f"  - {path.relative_to(args.output)} ({kind}, 수정 {mtime})")
    print("보관 기간 30일 기준 예상 대상: old_report.txt, old_logs/app.log, "
          "data/old_data.csv (숨김 파일과 심볼릭 링크는 기본 제외)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
