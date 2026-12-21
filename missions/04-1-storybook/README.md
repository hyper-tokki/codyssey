# 미션 4-1 — AI로 나만의 동화책 만들기

> **상태:** ✅ 완료 · 동화책 PDF 10페이지
>
> [← 저장소 메인으로](../../README.md)

## 동화책 소개

**하이퍼토끼와 잃어버린 별빛** (글·그림: hypertokki)

![표지](images/cover.svg)

무엇이든 빠르게 해내는 토끼 하이퍼토끼가 사라진 별빛을 찾아 나서는 동화입니다.
느긋한 거북이 느긋이와 반딧불이 반짝이와 함께 천천히 살펴보면서,
"빠르게 달리는 것만이 잘하는 것은 아니다"라는 교훈을 배웁니다.

- 대상 독자: 5~8세 어린이와 읽어 주는 어른
- 구성: 표지 포함 총 10페이지, 페이지당 본문 2~4문장 + 삽화 1장
- 최종 결과물: [`storybook.pdf`](storybook.pdf) (A5 가로, 한글 폰트 임베딩)

## 파일 구조

```text
04-1-storybook/
├── storybook.pdf          # 완성된 동화책 PDF (표지 + 본문 9페이지)
├── story.md               # 페이지별 본문 + 삽화 프롬프트 기록
├── story-en.md            # 영어 번역본 (보너스)
├── build_pdf.py           # PDF 재생성 스크립트
├── illustrations.py       # SVG 삽화 생성 스크립트
├── requirements.txt
├── docs/
│   ├── planning.md        # 기획서 (제목·독자·교훈·줄거리·등장인물)
│   └── process.md         # 제작 과정 (도구·프롬프트·수정 내역·저작권 확인)
└── images/
    ├── cover.svg          # 표지 삽화
    └── page-01.svg ~ page-09.svg
```

## PDF 재생성 방법

```bash
pip install -r requirements.txt
python3 build_pdf.py
```

- `build_pdf.py`는 `story.md`에서 본문을 읽고, `illustrations.py`로 삽화를
  재생성한 뒤 `storybook.pdf`를 만듭니다.
- 한글 폰트는 시스템의 Noto Sans CJK KR을 찾아 임베딩합니다.
  폰트 경로를 직접 지정하려면 환경 변수를 사용하세요.

```bash
STORYBOOK_FONT=/path/to/NotoSansCJK-Regular.ttc \
STORYBOOK_FONT_BOLD=/path/to/NotoSansCJK-Bold.ttc \
python3 build_pdf.py
```

- 삽화만 다시 만들려면 `python3 illustrations.py`를 실행하세요.
  외부 이미지 생성 계정 없이 같은 삽화를 재현할 수 있습니다.

## 제작 방식 요약

1. AI 챗봇으로 줄거리와 본문 초안을 만들고, 결말·장면·말투를 직접 다듬었습니다.
2. 페이지별 삽화 프롬프트를 `story.md`에 기록하고, 스타일 키워드와 캐릭터 묘사를
   통일해 일관성을 유지했습니다.
3. 삽화는 프롬프트와 같은 구도로 SVG를 직접 그려, 계정 없이 재현 가능하게 했습니다.
4. 자세한 과정과 저작권 확인 내용은 [`docs/process.md`](docs/process.md)를 참고하세요.

## 스크린샷

표지:

![표지](images/cover.svg)

본문 첫 페이지 삽화:

![본문 페이지](images/page-01.svg)

완성본은 [storybook.pdf](storybook.pdf)에서 표지 포함 10페이지 전체를
볼 수 있습니다.

## 테스트 방법

```bash
python3 build_pdf.py   # storybook.pdf 재생성
pdfinfo storybook.pdf  # 10페이지, 제목/저자 메타데이터 확인
```
