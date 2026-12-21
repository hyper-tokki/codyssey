# 미션 6-3. 로그인이 되고 회원끼리 연결되는 웹 서비스 만들기

> **상태:** ✅ 완료 · 테스트 14개 통과
>
> [← 저장소 메인으로](../../README.md)

회원가입/로그인, 프로필, 게시글 CRUD, 팔로우/언팔로우, 팔로우 피드를 갖춘
작은 소셜 웹 서비스입니다. **Python 표준 라이브러리만** 사용합니다
(`http.server` + `sqlite3` + `hashlib.pbkdf2_hmac` + `secrets`).

## 실행 방법

```bash
cd missions/06-3-social-service
cp .env.example .env   # SOCIAL_SECRET_KEY를 길고 무작위한 값으로 교체
export SOCIAL_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 run.py
# 브라우저에서 http://127.0.0.1:8000 접속 (/, /login, /feed, /profile)
```

환경변수: `SOCIAL_HOST`(기본 127.0.0.1), `SOCIAL_PORT`(기본 8000),
`SOCIAL_DB_PATH`(기본 `data/social.db`), `SOCIAL_SECRET_KEY`(세션 토큰 해시용 비밀 키).

테스트:

```bash
python3 -m unittest discover -s tests -v   # 14개 테스트
```

## 인증 방식

서버 세션 + 쿠키 방식을 선택했습니다.

- 로그인 성공 시 `secrets.token_urlsafe(32)` 난수 토큰을 발급해
  `HttpOnly; SameSite=Lax` 쿠키로 내려줍니다. JS가 쿠키를 읽을 수 없습니다.
- DB에는 토큰 원본이 아니라 비밀 키로 HMAC-SHA256 해시한 값만 저장합니다.
  DB가 유출되어도 쿠키를 위조할 수 없고, 비밀 키를 바꾸면 전 세션이 무효화됩니다.
- 세션 유효기간 7일, 로그아웃 시 서버에서 세션을 즉시 삭제합니다.
- JWT 대신 세션을 고른 이유: 로그아웃/강제 만료를 서버에서 즉시 처리할 수 있고,
  토큰에 사용자 정보를 담지 않으며, 표준 라이브러리만으로 안전하게 구현할 수
  있습니다. 자세한 비교는 [docs/learning-notes.md](docs/learning-notes.md).

### 비밀번호 저장

PBKDF2-HMAC-SHA256, 사용자별 16바이트 솔트(`secrets`), 반복 600,000회
(OWASP 권장값). 저장 형식은 `pbkdf2_sha256$반복횟수$솔트$해시`입니다.
bcrypt/argon2를 쓰지 않은 이유는 표준 라이브러리만 사용해야 하는 제약
때문이며, 실제 운영에서는 argon2id/bcrypt를 권장합니다.
비밀번호 정책: 8자 이상 + 영문자·숫자 포함. 로그인 실패 메시지는
계정 존재 여부를 노출하지 않으며, 없는 계정도 더미 해시로 검증해
응답 시간 차이를 줄입니다.

## API 목록

| 메서드 | 경로 | 설명 | 인증 |
| --- | --- | --- | --- |
| POST | `/api/auth/signup` | 회원가입 (이메일/아이디 중복 검사) | - |
| POST | `/api/auth/login` | 로그인, 세션 쿠키 + CSRF 토큰 발급 | - |
| POST | `/api/auth/logout` | 로그아웃, 세션 폐기 | 필요 |
| GET | `/api/auth/me` | 내 정보 + CSRF 토큰 | 필요 |
| GET | `/api/posts` | 전체 게시글 목록 | - |
| POST | `/api/posts` | 게시글 작성 (작성자 자동 지정) | 필요 |
| GET | `/api/posts/{id}` | 게시글 상세 | - |
| PUT | `/api/posts/{id}` | 게시글 수정 (본인만, 타인 403) | 필요 |
| DELETE | `/api/posts/{id}` | 게시글 삭제 (본인만, 타인 403) | 필요 |
| GET | `/api/feed` | 팔로우한 사람들의 게시글 피드 | 필요 |
| GET | `/api/users/{username}` | 프로필 + 본인 게시글 목록 (이메일 비노출) | - |
| PUT | `/api/users/me` | 닉네임/소개 수정 | 필요 |
| POST | `/api/users/{username}/follow` | 팔로우 (자기 팔로우 400, 중복 409) | 필요 |
| DELETE | `/api/users/{username}/follow` | 언팔로우 | 필요 |
| GET | `/api/users/{username}/followers` | 팔로워 목록 | - |
| GET | `/api/users/{username}/following` | 팔로잉 목록 | - |

상태 변경 요청(POST/PUT/DELETE, 로그인/가입 제외)은 로그인 시 발급된
CSRF 토큰을 `X-CSRF-Token` 헤더로 보내야 합니다.
비로그인 상태로 작성/수정/삭제/팔로우/피드 요청 시 401을 반환합니다.

## DB 스키마 / ERD

```text
users ──< sessions        (사용자 1 : 세션 N)
users ──< posts           (작성자 1 : 게시글 N)
users ──< follows >── users (팔로워 N : 팔로잉 N, 자기 팔로우 CHECK 금지)
```

| 테이블 | 주요 컬럼 |
| --- | --- |
| `users` | id, email(UNIQUE), username(UNIQUE), nickname, bio, password_hash, created_at |
| `sessions` | id, user_id(FK), token_hash(UNIQUE), csrf_token, expires_at, created_at |
| `posts` | id, author_id(FK), title, body, created_at, updated_at |
| `follows` | follower_id(FK), following_id(FK), created_at, PK(follower_id, following_id) |

## 보안 점검 결과

| 항목 | 적용 내용 | 확인 방법 |
| --- | --- | --- |
| 비밀번호 해싱 | PBKDF2-HMAC-SHA256 + 솔트 16B + 600,000회, 단방향 저장 | 코드 리뷰, 가입 후 DB 값 확인 |
| SQL 인젝션 | 모든 쿼리 파라미터 바인딩(`?`) | 테스트 `test_sql_injection_attempt_is_safe` |
| XSS | 프론트엔드에서 `textContent`로만 렌더링, innerHTML 미사용 | 코드 리뷰 |
| CSRF | SameSite=Lax 쿠키 + `X-CSRF-Token` 헤더 토큰 이중 방어 | 테스트 `test_csrf_token_required` |
| 세션 쿠키 | HttpOnly, SameSite=Lax, DB에는 토큰 해시만 저장 | 테스트 `test_login_success_sets_httponly_cookie` |
| 권한 검사 | 비로그인 401, 타인 글 수정/삭제 403, 자기 팔로우 400 | 관련 테스트 4개 |
| 계정 열거 방지 | 로그인 실패 메시지 통일 + 더미 해시 검증 | 테스트 `test_login_failure_hides_account_existence` |
| 비밀 키 | `SOCIAL_SECRET_KEY` 환경변수, `.env`는 `.gitignore` 제외 | `.env.example` 참고 |
| 정보 노출 | 타인 프로필 응답에서 이메일 제외, 내부 오류 상세 비노출 | 테스트 `test_profile_update_and_own_posts` |

한계: HTTPS 종료(TLS)는 배포 환경의 리버스 프록시가 담당해야 하며,
운영 시 쿠키에 `Secure` 속성을 추가해야 합니다. 로그인 시도 횟수 제한
(rate limiting)도 운영 환경에서는 추가가 필요합니다.

## 파일 구조

```text
06-3-social-service/
├── run.py                  # 실행 진입점
├── social_service/app/
│   ├── auth.py             # 회원가입/로그인/로그아웃/세션 인증
│   ├── users.py            # 프로필, 팔로우/언팔로우, 팔로워/팔로잉
│   ├── posts.py            # 게시글 CRUD, 팔로우 피드
│   ├── security.py         # PBKDF2 해싱, 토큰 생성/해시
│   ├── db.py               # SQLite 스키마와 연결
│   ├── server.py           # HTTP 서버와 라우팅
│   └── pages.py            # 프론트엔드 페이지 (로그인/피드/프로필)
├── tests/test_social.py    # 통합 테스트 14개
├── docs/learning-notes.md
├── .env.example
└── .gitignore
```

## 스크린샷

로컬 서버에 테스트 계정 2개를 가입시켜 글쓰기/팔로우 후 캡처했습니다.
실제 개인정보는 사용하지 않으며, 테스트 계정(`@example.com`)만 사용합니다.

![로그인/회원가입 화면](screenshots/login.svg)

![팔로우 피드 화면](screenshots/feed.svg)

![프로필 화면](screenshots/profile.svg)
