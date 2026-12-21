# ERD와 설계 근거

## ERD (텍스트 다이어그램)

```
authors (id PK, name, country, birth_year)
   │ 1
   │        N
books (id PK, title, author_id FK, isbn UNIQUE, genre,
       published_year, total_copies, available_copies)
   │ 1                          │ 1
   │        N                   │        N
loans (id PK, book_id FK,       book_tags (book_id FK, tag_id FK, PK 복합)
       member_id FK,                │ N
       loan_date, due_date,         │        1
       returned_at)             tags (id PK, name UNIQUE)
   │ N
   │        1
members (id PK, name, email UNIQUE, joined_at, status)
```

관계 요약:
- 저자 1 : 책 N (한 저자가 여러 책)
- 책 1 : 대출 N, 회원 1 : 대출 N
- 책 N : 태그 M → `book_tags` 관계 테이블로 해소

## 제3정규형(3NF) 근거

- **1NF**: 모든 컬럼이 원자값이다. 태그를 `books.tags = '고전,베스트셀러'` 같은
  쉼표 문자열로 넣지 않고 별도 테이블로 분리했다.
- **2NF**: 복합키를 쓰는 `book_tags`에는 키 전체에 종속되는 컬럼만 있고,
  부분 종속이 없다.
- **3NF**: 이행 종속을 제거했다. 예) `books`에 저자 이름/국적을 복사해 두면
  저자 정보가 바뀔 때 모든 책 행을 고쳐야 한다. 그래서 저자 속성은
  `authors`에만 두고 `author_id`로 참조한다.

### 중복 제거 사례

| 중복이 생기는 설계 | 이 설계 |
| --- | --- |
| 책마다 저자 이름·국적 반복 저장 | `authors` 분리, `author_id` 참조 |
| 대출마다 책 제목·회원 이름 복사 | `loans`에는 id만, 조회 시 JOIN |
| 태그 문자열을 책 행에 반복 | `tags` + `book_tags`로 한 번만 저장 |

## ON DELETE 정책과 이유

| 외래키 | 정책 | 이유 |
| --- | --- | --- |
| `books.author_id → authors` | RESTRICT | 책이 남아 있는 저자를 지우면 책의 출처가 사라진다. 먼저 책을 정리해야 삭제 가능 |
| `loans.book_id → books` | RESTRICT | 대출 이력은 도서관 운영 기록이라, 이력이 있는 책은 함부로 삭제 불가 |
| `loans.member_id → members` | CASCADE | 회원 탈퇴 시 개인정보 보호를 위해 대출 이력도 함께 삭제 |
| `book_tags.book_id/tag_id` | CASCADE | 관계 행은 양쪽 엔터티가 사라지면 의미가 없으므로 함께 삭제 |

## 비밀번호 저장 원칙

- 이 스키마에는 비밀번호 컬럼이 없다. 회원 인증이 필요해지면 비밀번호를
  평문으로 저장하지 않고, 솔트를 붙인 단방향 해시(bcrypt, argon2 등)로만
  저장하며 인증 전용 테이블/시스템으로 분리한다.
- 이메일 같은 개인정보도 최소한만 수집한다.
