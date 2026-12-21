# 미션 3-2 · 내 웹사이트를 인터넷에 공개하고, 사람들이 접속하는지 확인하기

> **상태:** ✅ 공개 점검 완료 · Analytics/UptimeRobot/Search Console 계정 필요
>
> [← 저장소 메인으로](../../README.md)

미션 1-1에서 만든 포트폴리오 웹사이트를 인터넷에 공개하고, 접속이 잘 되는지,
검색·공유 설정은 되어 있는지, 사람들이 방문하는지 확인할 준비를 정리한 문서입니다.

> 변형 제목 "내가 만든 웹사이트를 인터넷에 올려 누구나 쓰게 하기"로 교체되어도 같은 결과물(공개 URL·HTTPS·SEO 설정·점검 체크리스트)로 대응됩니다.

- 공개 URL: https://hyper-tokki.github.io/codyssey/
- 저장소: https://github.com/hyper-tokki/codyssey
- 확인 날짜: 2026-12-21
- 항목별 점검 결과: [docs/launch-checklist.md](docs/launch-checklist.md)

## 1. 플랫폼 선택: GitHub Pages

| 후보 | 장점 | 단점 |
| --- | --- | --- |
| **GitHub Pages (선택)** | 무료, 저장소와 바로 연결, HTTPS 자동 제공, 푸시하면 자동 배포 | 정적 사이트만 가능, 서버 코드·DB 불가 |
| Netlify / Vercel | 빌드 자동화, 프리뷰 배포, 폼 기능 | 별도 계정·연동 필요, 무료 한도 정책 변경 가능 |
| 직접 서버 (VPS 등) | 자유도 최대 | 비용, HTTPS 인증서·보안 패치·장애 대응을 직접 해야 함 |

선택 이유: 이 사이트는 순수 HTML/CSS/JavaScript 정적 사이트라 서버가 필요 없고,
이미 GitHub 저장소에 코드가 있어 Pages를 켜는 것만으로 공개할 수 있었습니다.
HTTPS 인증서도 GitHub이 자동으로 발급·갱신해 줍니다.
설정: 저장소 **Settings → Pages → Branch: `main` / (root)**.

## 2. 공개 URL과 HTTPS 확인

- 공개 URL: https://hyper-tokki.github.io/codyssey/
- 2026-12-21 확인 결과: HTTPS 접속 시 HTTP 200 응답.
- `http://`로 접속하면 `https://`로 301 리다이렉트됨 (강제 HTTPS 동작 확인).
- 브라우저에서 확인할 때는 주소창 자물쇠 아이콘 → 인증서가 `*.github.io`에 대해
  유효한지, 혼합 콘텐츠(mixed content) 경고가 없는지 봅니다.
  이 사이트는 외부 리소스를 불러오지 않아 혼합 콘텐츠가 없습니다.

## 3. SEO / 공유 설정 내역

루트 `index.html`의 `<head>`에 아래 메타 태그를 넣었습니다.

- `meta description`: 검색 결과에 표시될 페이지 설명
- Open Graph: `og:title`, `og:description`, `og:type=website`,
  `og:url=https://hyper-tokki.github.io/codyssey/`,
  `og:image`(배포된 `images/profile.svg` 절대 URL), `og:locale=ko_KR`
- Twitter Card: `twitter:card=summary_large_image`, 제목/설명/이미지
- 파비콘: `images/favicon.svg` (기존 유지)
- 저장소 루트에 `sitemap.xml`(공개 URL 1개 등록)과 `robots.txt`
  (전체 허용 + Sitemap 위치 명시) 추가

알아둘 한계:

- `og:image`가 SVG라서 일부 플랫폼(카카오톡, 페이스북 등)은 미리보기 이미지를
  표시하지 못할 수 있습니다. PNG(권장 1200×630)로 교체하면 더 안정적입니다.
- GitHub Pages 프로젝트 사이트는 도메인이 `hyper-tokki.github.io`라서
  `robots.txt`/`sitemap.xml`은 `/codyssey/` 하위에 위치합니다.
  검색엔진은 도메인 루트의 robots.txt를 먼저 보므로, 확실히 알리려면
  Google Search Console에 sitemap을 직접 제출하는 편이 좋습니다 (계정 필요, 아래 참고).

## 4. 분석 도구 연동 계획 (Google Analytics) — 미연동

현재 상태: **연동하지 않았습니다.** Google 계정으로 Analytics 속성을 만들어야
측정 ID(`G-XXXXXXXXXX`)를 받을 수 있어서, 계정 소유자가 직접 해야 하는 단계입니다.

연동 절차:

1. https://analytics.google.com 에서 Google 계정으로 로그인
2. 계정/속성 만들기 → 웹 데이터 스트림 추가, URL에
   `https://hyper-tokki.github.io/codyssey/` 입력
3. 발급된 측정 ID가 들어간 gtag.js 스니펫을 `index.html`의 `<head>`에 삽입
4. 배포 후 Analytics 실시간 보고서에서 내 접속이 잡히는지 확인

개인정보/쿠키 검토:

- GA는 방문자 브라우저에 쿠키를 저장하고 접속 정보를 Google로 전송합니다.
  연동하면 사이트에 개인정보 처리 안내(어떤 데이터를, 왜, 어디로 보내는지)를
  적어 두는 것이 좋습니다.
- 방문자 수가 적은 개인 포트폴리오라면, 쿠키를 쓰지 않는 가벼운 대안
  (예: GoatCounter, Plausible)도 검토할 만합니다. 이쪽도 계정은 필요합니다.
- 연동 전까지는 방문자 수를 알 수 없습니다. GitHub 저장소의
  Insights → Traffic은 저장소 페이지 방문 통계일 뿐, Pages 사이트 방문 통계가 아닙니다.

## 5. 업타임 모니터링 계획 (UptimeRobot) — 미연동

현재 상태: **연동하지 않았습니다.** UptimeRobot 계정이 필요합니다.

설정 절차:

1. https://uptimerobot.com 에서 계정 생성 (무료 플랜은 5분 간격 체크)
2. Add New Monitor → Monitor Type: HTTP(s)
3. URL에 `https://hyper-tokki.github.io/codyssey/` 입력
4. 알림 받을 이메일 등록 후 저장
5. 일부러 틀린 URL 모니터를 하나 만들어 알림이 실제로 오는지 테스트

모니터링이 있으면 사이트가 내려갔을 때(예: Pages 설정 실수, 저장소 이름 변경)
내가 먼저 알 수 있습니다. 연동 전까지는 수동으로 가끔 접속해 보는 수밖에 없습니다.

## 6. 성능 점검 (2026-12-21 실측)

Lighthouse는 실행 환경에 쓸 수 있는 Chrome이 없어 돌리지 못했습니다
(점수를 지어내지 않고, 아래 curl 실측값만 기록합니다).

`curl`로 배포 URL을 3회 측정한 결과 (측정 위치의 네트워크 상태에 따라 달라질 수 있음):

| 회차 | TTFB | 전체 응답 시간 | HTML 크기 |
| --- | --- | --- | --- |
| 1 | 0.727초 | 0.803초 | 11,209B |
| 2 | 0.350초 | 0.382초 | 11,209B |
| 3 | 0.231초 | 0.282초 | 11,209B |

자산별 크기: HTML 11,209B, CSS 20,573B, JS 14,831B, profile.svg 3,092B,
favicon.svg 828B — 전부 합쳐 약 50KB로 가벼운 편입니다.
외부 폰트·라이브러리를 불러오지 않아 추가 요청이 없습니다.

참고: 위 측정은 Open Graph 메타 태그를 추가하기 전 배포본 기준입니다.
메타 태그 추가분은 1KB 미만이라 체감 차이는 없습니다.
다음에 Chrome이 있는 환경에서 Lighthouse(성능/접근성/SEO)를 한 번 돌려
점수를 기록하면 좋습니다.

## 7. 롤백 방법

배포 후 문제가 생기면:

1. **가장 빠른 방법**: GitHub 저장소에서 문제가 된 커밋을 되돌립니다.
   - 웹에서: 커밋 페이지 → `...` → Revert (새 커밋으로 되돌리기)
   - 또는 로컬에서 `git revert <커밋>` 후 푸시
   푸시하면 Pages가 자동으로 다시 배포합니다 (보통 1~2분).
2. **Pages 자체를 끄기**: Settings → Pages에서 배포를 비활성화하면
   사이트가 즉시 내려갑니다. 치명적인 문제가 있을 때의 비상 조치입니다.
3. 롤백 후에는 공개 URL에 접속해 이전 버전이 보이는지,
   브라우저 캐시 때문에 옛 화면이 보이는 건 아닌지(강력 새로고침) 확인합니다.

주의: 아이디/저장소 이름을 바꾸면 공개 URL 자체가 바뀝니다.
실제로 2026-12-21에 아이디를 `masan-goguma`에서 `hyper-tokki`로 바꿨을 때
배포 URL도 함께 바뀌었고, 코드 안의 링크를 전부 수정해야 했습니다.

## 실행/확인 방법

실행할 코드는 없고, 배포된 사이트를 직접 열어 확인합니다.

- 공개 URL: https://hyper-tokki.github.io/codyssey/
- 점검 결과: [docs/launch-checklist.md](docs/launch-checklist.md)
