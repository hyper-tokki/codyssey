"""동화책 PDF(storybook.pdf) 생성 스크립트.

사용법:
    pip install -r requirements.txt
    python3 build_pdf.py

- story.md에서 제목/저자/페이지별 본문/삽화 경로를 읽는다.
- illustrations.py로 SVG 삽화를 먼저 재생성하고, cairosvg로 PNG 렌더링해 넣는다.
- 한글 폰트 Noto Sans CJK KR을 임베딩한다 (시스템 폰트에서 탐색,
  환경 변수 STORYBOOK_FONT / STORYBOOK_FONT_BOLD 로 경로 지정 가능).
  TTC 폰트 컬렉션은 fontTools로 KR 페이스만 추출해 사용한다.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import illustrations  # noqa: E402

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "C:/Windows/Fonts/malgun.ttf",
]
FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "C:/Windows/Fonts/malgunbd.ttf",
]


def find_font(env_key: str, candidates: list[str]) -> Path:
    env = os.environ.get(env_key)
    if env and Path(env).exists():
        return Path(env)
    for cand in candidates:
        if Path(cand).exists():
            return Path(cand)
    raise FileNotFoundError(
        f"한글 폰트를 찾지 못했습니다. {env_key} 환경 변수로 폰트 경로를 지정하세요. "
        f"탐색한 경로: {candidates}"
    )


def prepare_font(path: Path, tmp_dir: Path) -> Path:
    """TTC 컬렉션이면 KR 페이스(인덱스 1)를 단일 폰트 파일로 추출한다."""
    if path.suffix.lower() != ".ttc":
        return path
    from fontTools.ttLib import TTCollection

    collection = TTCollection(str(path))
    # Noto Sans CJK TTC의 페이스 순서: JP, KR, SC, TC, HK, ...
    kr_index = 1 if len(collection.fonts) > 1 else 0
    out = tmp_dir / f"{path.stem}-kr.otf"
    collection.fonts[kr_index].save(str(out))
    return out


def parse_story(path: Path) -> dict:
    """story.md를 파싱해 제목/저자/페이지 목록을 돌려준다."""
    text = path.read_text(encoding="utf-8")
    title = re.search(r"^#\s+(.+)$", text, re.M).group(1).strip()
    author = re.search(r"^저자:\s*(.+)$", text, re.M).group(1).strip()

    pages = []
    sections = re.split(r"^##\s+", text, flags=re.M)[1:]
    for section in sections:
        heading, _, body = section.partition("\n")
        heading = heading.strip()
        image = re.search(r"`(images/[^`]+)`", body).group(1)
        # 본문은 목록(- 삽화 ...) 앞부분의 문단
        paragraphs = [
            p.strip().replace("\n", " ")
            for p in re.split(r"\n\s*\n", body)
            if p.strip() and not p.strip().startswith("-")
        ]
        pages.append(
            {
                "heading": heading,
                "image": image,
                "text": " ".join(paragraphs),
                "is_cover": heading == "표지",
            }
        )
    return {"title": title, "author": author, "pages": pages}


def build() -> Path:
    try:
        import cairosvg
        from fpdf import FPDF
    except ImportError as exc:  # pragma: no cover
        raise SystemExit(
            "필요한 패키지가 없습니다. `pip install -r requirements.txt` 후 다시 실행하세요."
        ) from exc

    illustrations.generate(BASE / "images")
    story = parse_story(BASE / "story.md")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        regular = prepare_font(find_font("STORYBOOK_FONT", FONT_CANDIDATES), tmp_dir)
        bold = prepare_font(find_font("STORYBOOK_FONT_BOLD", FONT_BOLD_CANDIDATES), tmp_dir)

        pdf = FPDF(orientation="L", unit="mm", format="A5")  # 210 x 148 mm
        pdf.set_auto_page_break(False)
        pdf.set_title(story["title"])
        pdf.set_author(story["author"])
        pdf.add_font("noto", "", str(regular))
        pdf.add_font("noto", "B", str(bold))

        page_w, page_h = pdf.w, pdf.h
        margin = 10

        for index, page in enumerate(story["pages"]):
            pdf.add_page()
            # 종이 배경
            pdf.set_fill_color(255, 250, 240)
            pdf.rect(0, 0, page_w, page_h, style="F")

            png_path = tmp_dir / f"page-{index}.png"
            cairosvg.svg2png(
                url=str(BASE / page["image"]),
                write_to=str(png_path),
                output_width=1600,
            )

            if page["is_cover"]:
                img_w = 146
                img_h = img_w * 0.75
                pdf.image(str(png_path), x=(page_w - img_w) / 2, y=6, w=img_w, h=img_h)
                pdf.set_text_color(45, 42, 69)
                pdf.set_font("noto", "B", 26)
                pdf.set_xy(margin, 6 + img_h + 3)
                pdf.cell(page_w - margin * 2, 12, story["title"], align="C")
                pdf.set_text_color(107, 103, 133)
                pdf.set_font("noto", "", 13)
                pdf.set_xy(margin, 6 + img_h + 17)
                pdf.cell(page_w - margin * 2, 8, f"글·그림  {story['author']}", align="C")
            else:
                img_w = 136
                img_h = img_w * 0.75
                pdf.image(str(png_path), x=(page_w - img_w) / 2, y=6, w=img_w, h=img_h)
                pdf.set_text_color(45, 42, 69)
                pdf.set_font("noto", "", 13.5)
                pdf.set_xy(margin + 8, 6 + img_h + 4)
                pdf.multi_cell(page_w - (margin + 8) * 2, 7.6, page["text"], align="C")
                # 페이지 번호 (표지 제외, 본문 1부터)
                pdf.set_text_color(107, 103, 133)
                pdf.set_font("noto", "", 10.5)
                pdf.set_xy(margin, page_h - 11)
                pdf.cell(page_w - margin * 2, 6, f"- {index} -", align="C")

        out_path = BASE / "storybook.pdf"
        pdf.output(str(out_path))
    return out_path


if __name__ == "__main__":
    result = build()
    print(f"생성 완료: {result} ({result.stat().st_size:,} bytes)")
