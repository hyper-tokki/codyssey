-- 디지털 서랍장: 도서 관리 스키마 (SQLite)
-- 외래키 검사는 연결마다 켜야 한다: PRAGMA foreign_keys = ON;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS authors (
    id         INTEGER PRIMARY KEY,
    name       TEXT    NOT NULL,
    country    TEXT,
    birth_year INTEGER CHECK (birth_year IS NULL OR birth_year BETWEEN 1000 AND 2100),
    UNIQUE (name, birth_year)
);

CREATE TABLE IF NOT EXISTS books (
    id               INTEGER PRIMARY KEY,
    title            TEXT    NOT NULL,
    author_id        INTEGER NOT NULL
                     REFERENCES authors(id) ON DELETE RESTRICT,
    isbn             TEXT    NOT NULL UNIQUE
                     CHECK (length(isbn) IN (10, 13)),
    genre            TEXT    NOT NULL DEFAULT '미분류',
    published_year   INTEGER CHECK (published_year IS NULL
                                    OR published_year BETWEEN 1000 AND 2100),
    total_copies     INTEGER NOT NULL DEFAULT 1 CHECK (total_copies >= 0),
    available_copies INTEGER NOT NULL DEFAULT 1
                     CHECK (available_copies >= 0
                            AND available_copies <= total_copies)
);

CREATE TABLE IF NOT EXISTS members (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL,
    -- 비밀번호는 이 스키마에 저장하지 않는다. 인증이 필요하면
    -- 별도 인증 시스템에서 솔트+해시(bcrypt/argon2)로만 보관한다.
    email     TEXT NOT NULL UNIQUE CHECK (email LIKE '%@%.%'),
    joined_at TEXT NOT NULL DEFAULT (date('now')),
    status    TEXT NOT NULL DEFAULT 'active'
              CHECK (status IN ('active', 'suspended'))
);

CREATE TABLE IF NOT EXISTS loans (
    id          INTEGER PRIMARY KEY,
    book_id     INTEGER NOT NULL
                REFERENCES books(id) ON DELETE RESTRICT,
    member_id   INTEGER NOT NULL
                REFERENCES members(id) ON DELETE CASCADE,
    loan_date   TEXT NOT NULL DEFAULT (date('now')),
    due_date    TEXT NOT NULL,
    returned_at TEXT,
    CHECK (due_date >= loan_date),
    CHECK (returned_at IS NULL OR returned_at >= loan_date)
);

CREATE TABLE IF NOT EXISTS tags (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

-- 책-태그 N:M 관계 테이블
CREATE TABLE IF NOT EXISTS book_tags (
    book_id INTEGER NOT NULL
            REFERENCES books(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL
            REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (book_id, tag_id)
);

-- 인덱스: 자주 조회하는 조건에 맞춘다 (docs/index-explain.md 참고)
CREATE INDEX IF NOT EXISTS idx_books_author   ON books(author_id);
CREATE INDEX IF NOT EXISTS idx_books_title    ON books(title);
CREATE INDEX IF NOT EXISTS idx_loans_member   ON loans(member_id, returned_at);
CREATE INDEX IF NOT EXISTS idx_loans_book     ON loans(book_id);
CREATE INDEX IF NOT EXISTS idx_book_tags_tag  ON book_tags(tag_id);

-- 보너스: 뷰 — 대출 가능한 책과 저자 정보를 한 번에 조회
CREATE VIEW IF NOT EXISTS v_available_books AS
SELECT b.id, b.title, a.name AS author_name, b.genre,
       b.available_copies, b.total_copies
FROM books b
JOIN authors a ON a.id = b.author_id
WHERE b.available_copies > 0;

-- 보너스: 뷰 — 아직 반납하지 않은 대출 (연체 여부 포함)
CREATE VIEW IF NOT EXISTS v_open_loans AS
SELECT l.id AS loan_id, b.title, m.name AS member_name,
       l.loan_date, l.due_date,
       CASE WHEN l.due_date < date('now') THEN 1 ELSE 0 END AS is_overdue
FROM loans l
JOIN books b   ON b.id = l.book_id
JOIN members m ON m.id = l.member_id
WHERE l.returned_at IS NULL;
