# 학습 노트 · 미션 6-2 게시판 웹 서비스

## REST API 설계

REST는 "자원(명사) + HTTP 메서드(동사)"로 API를 설계하는 방식이다.

| 동작 | 메서드 | 경로 |
| --- | --- | --- |
| 목록 조회 | GET | `/api/posts` |
| 작성 | POST | `/api/posts` |
| 상세 조회 | GET | `/api/posts/{id}` |
| 수정 | PUT | `/api/posts/{id}` |
| 삭제 | DELETE | `/api/posts/{id}` |

- 경로는 동사가 아니라 자원 이름(`posts`, `comments`)으로 짓는다.
- 상태 코드로 결과를 표현한다: 작성 성공 `201`, 검증 실패 `400`, 없음 `404`.
- 에러 응답 형식을 `{"error": {"code", "message", "details"}}`로 통일하면
  프론트엔드가 에러 종류마다 다른 코드를 짜지 않아도 된다.
- 프레임워크 없이 `http.server`로 구현하면서, 라우팅이 결국
  "메서드 + 경로 패턴 매칭"이라는 것을 직접 확인했다.

## 페이지네이션

전체 글을 한 번에 내려주면 글이 많아질수록 느려진다.
`LIMIT ? OFFSET ?`으로 필요한 페이지만 가져온다.

```sql
SELECT ... FROM posts ORDER BY id DESC LIMIT 10 OFFSET 20  -- 3페이지
```

- 프론트가 페이지 버튼을 그릴 수 있도록 `total`, `total_pages`,
  `has_prev`, `has_next`를 함께 내려준다.
- 정렬 기준이 흔들리면 페이지 경계에서 글이 중복/누락될 수 있어
  `ORDER BY id DESC`처럼 유일한 값으로 정렬을 확정한다.
  조회수순 정렬도 `views DESC, id DESC`로 동점을 해소했다.

## XSS 방지

게시글 제목에 `<script>alert(1)</script>`를 넣고 다른 사람이 열면
스크립트가 실행되는 공격이 XSS(Cross-Site Scripting)다.

- 프론트엔드에서 사용자 입력을 `innerHTML`에 넣지 않고
  `textContent`로만 렌더링하면 브라우저가 태그로 해석하지 않는다.
- 이 프로젝트의 `app.js`는 DOM을 `createElement` + `textContent`로만 만든다.
- 서버 쪽에서는 SQL 인젝션을 막기 위해 모든 쿼리에 파라미터 바인딩(`?`)을 쓴다.
  검색 필드명처럼 바인딩할 수 없는 부분은 화이트리스트(`title/content/author`)로 제한했다.

## 계층 분리

- `models.py`: 데이터 모양과 검증 규칙 (제목 필수, 길이 제한)
- `services.py`: SQLite CRUD/검색/페이지네이션 (HTTP를 모름)
- `routes.py`: HTTP 요청 해석, 상태 코드, JSON 변환

덕분에 테스트에서 임시 DB로 실제 서버를 띄워 API 전체를 검증할 수 있고,
나중에 저장 방식을 바꿔도 라우트는 그대로 둘 수 있다.

## 조회수 증가와 동시성

상세 조회 시 `UPDATE posts SET views = views + 1`을 먼저 실행하고 읽는다.
읽고-더하고-쓰는 방식은 동시 요청에서 증가분이 유실될 수 있지만,
DB 안에서 더하면 원자적으로 처리된다. 수정 화면처럼 조회수를 올리면 안 되는
경우를 위해 `?increment=false` 옵션을 뒀다.
