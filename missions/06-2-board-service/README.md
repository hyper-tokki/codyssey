# 미션 6-2 · 글을 쓰고·보고·고치고·지울 수 있는 게시판형 웹 서비스 만들기

> **상태:** ✅ 완료 · 테스트 12개 통과
>
> [← 저장소 메인으로](../../README.md)

글을 쓰고, 보고, 고치고, 지울 수 있는 게시판 웹 서비스입니다.
게시글 CRUD, 검색, 페이지네이션, 댓글, 조회수 정렬을 제공합니다.

## 기술 선택 이유

**Python 표준 라이브러리만**(`http.server` + `sqlite3`)으로 구현했습니다.

- 설치할 의존성이 없어 `python3 run.py` 한 줄로 어디서든 실행됩니다.
- 프레임워크가 숨겨 주는 라우팅/요청 처리/DB 연동을 직접 구현하면서
  HTTP와 REST의 동작 원리를 익히는 것이 이 미션의 목적에 맞습니다.
- SQLite는 파일 하나로 동작해 별도 DB 서버 없이 데이터가 재시작 후에도 유지됩니다.

## 실행 방법

```bash
cd missions/06-2-board-service
python3 run.py
# 브라우저에서 http://127.0.0.1:8000 접속
```

환경변수로 설정을 바꿀 수 있습니다 (`.env.example` 참고).

```bash
PORT=9000 BOARD_DB_PATH=data/my-board.db python3 run.py
```

| 환경변수 | 기본값 | 설명 |
| --- | --- | --- |
| `HOST` | `127.0.0.1` | 바인딩 주소 |
| `PORT` | `8000` | 포트 |
| `BOARD_DB_PATH` | `data/board.db` | SQLite DB 경로 (상대 경로는 프로젝트 루트 기준) |

## 프로젝트 구조

```text
06-2-board-service/
├── run.py                      # 진입점
├── .env.example
├── board_service/
│   ├── app/
│   │   ├── models.py           # Post/Comment 모델, 입력 검증
│   │   ├── services.py         # SQLite CRUD/검색/페이지네이션 로직
│   │   └── routes.py           # HTTP 라우팅, JSON 응답/에러 형식
│   └── frontend/
│       ├── index.html          # 목록/상세/작성/수정 (해시 라우팅 SPA)
│       ├── app.js              # textContent 렌더링으로 XSS 방지
│       └── style.css
├── tests/test_board.py         # 실제 HTTP 호출 통합 테스트 12개
└── docs/learning-notes.md
```

## API 목록

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/api/health` | 상태 확인 |
| GET | `/api/posts` | 목록 (최신순, 페이지네이션) |
| GET | `/api/posts?page=2&per_page=10` | 페이지 지정 (기본 10개) |
| GET | `/api/posts?q=검색어&field=title\|content\|author\|all` | 검색 |
| GET | `/api/posts?sort=views` | 조회수순 정렬 (보너스) |
| POST | `/api/posts` | 작성 `{title, content, author}` |
| GET | `/api/posts/{id}` | 상세 (조회수 +1, `?increment=false`면 증가 없음) |
| PUT | `/api/posts/{id}` | 수정 |
| DELETE | `/api/posts/{id}` | 삭제 (댓글도 함께 삭제) |
| GET | `/api/posts/{id}/comments` | 댓글 목록 (보너스) |
| POST | `/api/posts/{id}/comments` | 댓글 작성 `{author, content}` |
| DELETE | `/api/comments/{id}` | 댓글 삭제 |

목록 응답에는 `items`, `page`, `per_page`, `total`, `total_pages`,
`has_prev`, `has_next`가 포함됩니다. 빈 검색어(`q=`)를 보내면
`notice` 필드로 "검색어가 비어 있어 전체 목록을 표시합니다"를 구분해 안내합니다.

에러는 항상 같은 형식입니다.

```json
{"error": {"code": "validation_error", "message": "입력값이 올바르지 않습니다.",
           "details": {"title": "제목은 필수입니다."}}}
```

- 빈 제목/내용, 길이 초과(제목 100자, 내용 5000자, 작성자 30자): `400`
- 없는 게시글/댓글: `404`

## DB 스키마

```sql
CREATE TABLE posts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    content    TEXT NOT NULL,
    author     TEXT NOT NULL,
    created_at TEXT NOT NULL,   -- ISO 8601
    updated_at TEXT NOT NULL,
    views      INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author     TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL
);
```

## 테스트

```bash
python3 -m unittest discover -s tests -v
```

임시 DB로 실제 HTTP 서버를 띄워 작성/조회(조회수 증가)/수정/삭제,
검증 실패 400, 없는 글 404, 검색(제목/내용/작성자), 빈 검색어 안내,
페이지네이션, 조회수 정렬, 댓글, 재시작 후 데이터 유지를 검증합니다.

## 스크린샷

로컬 서버에 샘플 글을 작성해 캡처했습니다.

![게시글 목록 화면](screenshots/list.svg)

![게시글 상세 + 댓글 화면](screenshots/detail.svg)
