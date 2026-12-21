# 인덱스와 EXPLAIN 전/후 비교 (실제 실행 결과, 2026-12-21)

책 20,000행, 저자 500명을 넣은 임시 테이블에서
`SELECT * FROM books WHERE author_id = 7` 실행 계획을 비교했다.

## 인덱스 전

```
EXPLAIN QUERY PLAN SELECT * FROM books WHERE author_id = 7;
(2, 0, 0, 'SCAN books')
```

`SCAN`은 테이블 전체를 훑는다는 뜻이다. 행이 늘수록 느려진다.

## 인덱스 후

```sql
CREATE INDEX idx_books_author ON books(author_id);
```

```
EXPLAIN QUERY PLAN SELECT * FROM books WHERE author_id = 7;
(3, 0, 0, 'SEARCH books USING INDEX idx_books_author (author_id=?)')
```

`SEARCH ... USING INDEX`로 바뀌어, 인덱스에서 해당 저자의 행만 바로 찾는다.

## 이 프로젝트에 만든 인덱스

| 인덱스 | 대상 조회 |
| --- | --- |
| `idx_books_author` | 저자별 책 조회, JOIN |
| `idx_books_title` | 제목 검색/정렬 |
| `idx_loans_member` | 회원별 대출 이력 (미반납 포함) |
| `idx_loans_book` | 책별 대출 이력, 인기 도서 집계 |
| `idx_book_tags_tag` | 태그로 책 찾기 (N:M 역방향) |

인덱스는 조회를 빠르게 하지만 쓰기(INSERT/UPDATE) 때 함께 갱신되므로,
자주 조회하는 컬럼에만 만든다.
