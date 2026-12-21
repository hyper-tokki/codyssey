# 미션 5-1. 엑셀 자동화로 가계부 리포트 뚝딱 완성하기

> **상태:** ✅ 완료 · 테스트 6개 통과
>
> [← 저장소 메인으로](../../README.md)

거래 CSV를 읽어 월별·카테고리별 집계와 차트, 예산 사용률까지 담은
엑셀 리포트를 자동으로 생성하는 Python 프로그램입니다.

## 실행 방법

```bash
pip install -r requirements.txt

# 기본 샘플 데이터로 실행 (data/sample_transactions.csv → output/budget_report.xlsx)
python -m excel_report.main

# 입력/출력 경로를 직접 지정
python excel_report/main.py --input data/sample_transactions.csv --output output/budget_report.xlsx
```

## 입력 형식

CSV 파일에 아래 열이 있어야 합니다. 원본 파일은 읽기만 하며 수정하지 않습니다.

| 열 | 형식 | 예시 |
| --- | --- | --- |
| 날짜 | `YYYY-MM-DD` | `2026-12-01` |
| 구분 | `수입` 또는 `지출` | `지출` |
| 카테고리 | 문자열 | `식비` |
| 금액 | 양수 숫자 (원) | `86400` |
| 메모 | 문자열 | `마트 장보기` |

날짜 형식이 다르거나 금액이 숫자가 아닌 행은 건너뛰고,
건너뛴 행 수를 실행 결과에 출력합니다. 샘플 데이터
(`data/sample_transactions.csv`, 2026-10~12, 정상 36건)에는
검증용으로 잘못된 행 2건이 포함되어 있습니다.

## 출력 시트 설명

생성 파일: `output/budget_report.xlsx`

| 시트 | 내용 |
| --- | --- |
| 요약 | 월별 총수입/총지출/잔액, 전월 대비 지출 증감액·증감률, 합계 행 |
| 카테고리 | 카테고리별 지출 합계와 비율 표, 막대 차트, 원형 차트. 조건부 서식으로 지출 상위 3개 카테고리 강조 |
| 예산 | (보너스) 카테고리별 월 예산 대비 최신 월 사용률, 초과 시 경고 표시와 조건부 서식 강조 |
| 원본데이터 | 검증을 통과한 거래 목록 (필터 적용) |

모든 시트에 금액 천 단위/통화 서식(`#,##0"원"`), 제목 행 굵게+배경색,
열 너비 자동 조정, 틀 고정(freeze panes)을 적용했습니다.

## 실행 예시

```text
$ python -m excel_report.main
읽은 거래: 36건, 건너뛴 행: 2건
2026-10  수입 2,950,000원  지출 1,136,000원  잔액 1,814,000원
2026-11  수입 2,880,000원  지출 1,201,900원  잔액 1,678,100원
2026-12  수입 3,100,000원  지출 1,333,900원  잔액 1,766,100원
리포트 생성 완료: .../output/budget_report.xlsx
```

## 테스트

```bash
python -m unittest discover -s tests
```

집계 계산, 잘못된 행 건너뛰기, 워크북 시트/셀 값을 검증하는
테스트 6개가 들어 있습니다.

## 스크린샷

- [ ] 요약 시트 화면
- [ ] 카테고리 시트 차트 화면

## 폴더 구조

```text
05-1-excel-report/
├── excel_report/
│   ├── __init__.py
│   └── main.py          # CSV 파싱, 집계, 엑셀 생성, CLI
├── data/
│   └── sample_transactions.csv
├── output/
│   └── budget_report.xlsx
├── docs/
│   └── learning-notes.md
├── tests/
│   └── test_report.py
├── requirements.txt
└── README.md
```
