# 미션 6-1 평가 요청 설명 (제출용 초안)

## 미션 개요
SQLite(표준 라이브러리 sqlite3)로 만든 도서 관리 데이터베이스 "디지털 서랍장"입니다. 폴더: `missions/06-1-digital-drawer/`. 저자·책·회원·대출·태그 5개 엔터티와 책-태그 N:M 관계를 정규화해 설계했습니다.

## 구현 내용
- schema.sql(테이블/제약/인덱스/뷰), seed.sql(테이블당 10행 이상 샘플), queries.sql(조회 쿼리 10개, 목적 주석 포함), app.py(CLI CRUD + 대출/반납 트랜잭션)
- 제약: 기본키, NOT NULL, UNIQUE(ISBN/이메일/태그), CHECK(재고 범위, 날짜 순서)
- 외래키 ON DELETE 정책: 기록 보존은 RESTRICT, 회원 탈퇴·관계 행은 CASCADE로 구분하고 이유를 docs/erd.md에 기록
- 인덱스 5개와 EXPLAIN 전/후 비교, 대출/반납 트랜잭션과 롤백 검증 기록
- 보너스: 뷰 2개(v_available_books, v_open_loans), 백업/복원 스크립트
- 비밀번호는 저장하지 않으며 필요 시 솔트+해시 원칙 문서화

## 실행/검증
`python3 -m digital_drawer.app --db drawer.db init`, `list-books`, `search 한강`, `loan`, `return-book`, `stats`. 실제 쿼리 결과 예시: 미반납 대출 4행, 장르별 소설 9권, 대출 2회 이상 인기 도서 4행, 통계 books 12·members 10·open_loans 4. `python3 -m unittest discover -s tests -v` 테스트 8개가 있습니다.

## 배운 점
3NF 정규화 근거, ON DELETE 정책 선택, 인덱스가 실행 계획을 어떻게 바꾸는지, 트랜잭션 롤백의 필요성을 배웠습니다.

## 남은 것
CLI 실행 화면과 쿼리 결과 스크린샷 캡처가 남아 있습니다.
