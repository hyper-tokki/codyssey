# 미션 6-2 평가 요청 설명 (제출용 초안)

## 미션 개요
게시글 CRUD, 검색, 페이지네이션, 댓글, 조회수 정렬을 제공하는 게시판 웹 서비스입니다. 폴더: `missions/06-2-board-service/`. Python 표준 라이브러리만(http.server + sqlite3)으로 구현해 `python3 run.py` 한 줄로 실행됩니다.

## 구현 내용
- API: GET/POST /api/posts, GET/PUT/DELETE /api/posts/{id}, 검색(q, field=title|content|author|all), 페이지네이션(page/per_page, 기본 10개), 조회수순 정렬(sort=views), 댓글 목록/작성/삭제
- 목록 응답에 items, page, total, total_pages, has_prev/has_next 포함. 빈 검색어는 notice 필드로 구분 안내
- 에러 형식 통일: {error: {code, message, details}}. 빈 제목/내용·길이 초과(제목 100자, 내용 5000자, 작성자 30자)는 400, 없는 글/댓글은 404
- 상세 조회 시 조회수 +1(?increment=false면 증가 없음), 게시글 삭제 시 댓글도 함께 삭제(ON DELETE CASCADE)
- 프론트엔드는 해시 라우팅 SPA(목록/상세/작성/수정), textContent 렌더링으로 XSS 방지
- SQLite 파일 하나로 재시작 후에도 데이터 유지, HOST/PORT/BOARD_DB_PATH 환경변수 설정

## 실행/검증
`python3 run.py` 후 http://127.0.0.1:8000 접속. `python3 -m unittest discover -s tests -v` 실제 HTTP 호출 통합 테스트 12개(작성/조회수/수정/삭제, 400/404, 검색, 페이지네이션, 조회수 정렬, 댓글, 재시작 후 데이터 유지)가 있습니다.

## 배운 점
프레임워크 없이 라우팅과 요청 처리를 직접 구현하며 HTTP와 REST 동작 원리, 에러 응답 설계의 중요성을 배웠습니다.

## 남은 것
목록/상세+댓글/글쓰기 화면 스크린샷 캡처가 남아 있습니다. 로컬 실행용이라 공개 배포는 하지 않았습니다.
