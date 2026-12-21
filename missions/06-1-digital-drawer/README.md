# 미션 6-1. 정보를 깔끔하게 정리하는 디지털 서랍장 만들기

> **상태:** ✅ 완료 · 테스트 8개 통과
>
> [← 저장소 메인으로](../../README.md)

SQLite(표준 라이브러리 `sqlite3`)로 만든 도서 관리 데이터베이스입니다.
저자·책·회원·대출·태그 5개 엔터티와 책-태그 N:M 관계를 정규화해 설계했습니다.

## 구조

```
06-1-digital-drawer/
├── digital_drawer/
│   ├── schema.sql    # 테이블/제약/인덱스/뷰 정의
│   ├── seed.sql      # 테이블당 10행 이상 샘플 데이터
│   ├── queries.sql   # 조회 쿼리 10개 (목적 주석 포함)
│   └── app.py        # CLI CRUD + 대출/반납 트랜잭션
├── scripts/
│   └── backup_restore.py  # 백업/복원 (보너스)
├── tests/test_drawer.py   # unittest 8개
└── docs/
    ├── erd.md             # ERD, 3NF 근거, ON DELETE 정책
    ├── index-explain.md   # EXPLAIN 전/후 비교
    ├── transaction.md     # 대출 트랜잭션/롤백 실행 기록
    └── learning-notes.md  # 정규화/외래키/인덱스/트랜잭션
```

## 실행 방법

```bash
cd missions/06-1-digital-drawer
python3 -m digital_drawer.app --db drawer.db init        # 스키마+샘플 초기화
python3 -m digital_drawer.app --db drawer.db list-books  # 도서 목록
python3 -m digital_drawer.app --db drawer.db search 한강  # 제목/저자 검색
python3 -m digital_drawer.app --db drawer.db loan --book-id 1 --member-id 2
python3 -m digital_drawer.app --db drawer.db return-book --loan-id 13
python3 -m digital_drawer.app --db drawer.db stats
python3 -m unittest discover -s tests -v                 # 테스트
python3 scripts/backup_restore.py backup drawer.db drawer-backup.db
```

## 주요 쿼리 실행 결과 예시 (2026-12-21 실제 실행)

`queries.sql` 10개 쿼리를 샘플 DB에 실행한 결과 요약:

| 쿼리 | 내용 | 결과 |
| --- | --- | --- |
| Q1 | 대출 가능 책 제목순 5권 | 5행, 첫 행 `1984` |
| Q3 | 미반납 대출 목록 (JOIN 3개) | 4행 |
| Q4 | 장르별 책 수 (GROUP BY) | 소설 9권 등 3행 |
| Q6 | 대출 2회 이상 인기 도서 (HAVING) | 4행 |
| Q7 | 한 번도 대출 안 된 책 (서브쿼리) | 4행 |
| Q8 | '한국문학' 태그 책 (N:M JOIN) | 4행 |

통계 명령 결과: `{'books': 12, 'members': 10, 'open_loans': 4}`

## 설계 포인트

- 기본키, NOT NULL, UNIQUE(ISBN/이메일/태그), CHECK(재고 범위, 날짜 순서 등)
- 외래키 ON DELETE 정책: 기록 보존은 RESTRICT, 회원 탈퇴·관계 행은 CASCADE
  (이유는 [docs/erd.md](docs/erd.md))
- 인덱스 5개 + EXPLAIN 비교 ([docs/index-explain.md](docs/index-explain.md))
- 대출/반납 트랜잭션과 롤백 검증 ([docs/transaction.md](docs/transaction.md))
- 보너스: 뷰 2개(`v_available_books`, `v_open_loans`), 백업/복원 스크립트
- 비밀번호는 저장하지 않으며, 필요 시 솔트+해시 원칙을 문서화

## 스크린샷

CLI 실행 화면 (초기화, 도서 목록, 검색, 대출, 통계):

![CLI 실행 화면](screenshots/app.svg)

쿼리 실행 결과 화면 (Q1 대출 가능 도서, Q3 미반납 대출, Q4 장르별 집계,
Q8 '한국문학' 태그):

![쿼리 실행 결과 화면](screenshots/queries.svg)
