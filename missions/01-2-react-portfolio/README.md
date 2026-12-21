# 미션 1-2 · 버튼 누르면 화면이 스르륵 바뀌는 요즘 웹사이트 만들기

> **상태:** ✅ 완료 · GitHub Pages 배포됨
>
> [← 저장소 메인으로](../../README.md)

코디세이 경남 AI/SW 도구학습 미션 1-2 결과물입니다.
미션 1-1에서 순수 HTML/CSS/JavaScript로 만든 포트폴리오를 **React + Vite SPA**로
다시 구현했습니다. 표시 이름은 **hypertokki**, 태그라인은 "저를 찾아보세요"입니다.

- 배포 주소: https://hyper-tokki.github.io/codyssey/missions/01-2-react-portfolio/dist/
- 저장소: https://github.com/hyper-tokki/codyssey
- GitHub: https://github.com/hyper-tokki
- 미션 1-1 버전: https://hyper-tokki.github.io/codyssey/

## 기술 스택

| 구분 | 사용 기술 |
| --- | --- |
| 프레임워크 | React 19 (함수형 컴포넌트 + Hooks) |
| 빌드 도구 | Vite 6 |
| 라우팅 | React Router 7 (`BrowserRouter`) |
| 스타일 | CSS Modules + CSS 변수 (라이트/다크 테마) |
| 데이터 | GitHub REST API (`/users/hyper-tokki/repos`) |

Tailwind 등 CSS 프레임워크와 Vue/Angular/Svelte/Next/jQuery/Bootstrap은
사용하지 않았습니다.

## 실행 방법

```bash
npm install
npm run dev     # 개발 서버
npm run build   # dist/ 에 프로덕션 빌드
npm run preview # 빌드 결과 미리보기
```

배포 경로(`base`)가 GitHub Pages 하위 경로로 고정되어 있어, 개발 서버 주소도
`/codyssey/missions/01-2-react-portfolio/dist/` 아래에서 열립니다.

## 주요 기능

- **페이지 라우팅**: 홈(`/`), 프로젝트(`/projects`), 프로젝트 상세
  (`/projects/:id`, `useParams`), 소개(`/about`), 연락(`/contact`), 404(`*`)
  - 내부 이동은 `Link`/`NavLink`만 사용하고, `NavLink` 활성 스타일 적용
  - `useNavigate`로 코드에서 이동(히어로 버튼, 상세 페이지 뒤로 가기)
  - 라우트 변경 시 스크롤 맨 위로(`ScrollToTop`)
- **다크 모드**: `ThemeContext` + `localStorage`(`portfolio-theme`) 저장,
  첫 방문 시 `prefers-color-scheme` 반영, `[data-theme='dark']` CSS 변수 전환
- **GitHub 프로젝트**: 커스텀 훅 `useGitHubRepos(username)`가
  `{ data, loading, error, refetch }` 반환
  - 로딩 스피너, 에러(403 요청 한도 포함)+다시 시도, 빈 데이터 UI
  - 언어 필터링 + 정렬(최근 업데이트/별/이름), `useMemo`로 계산 캐싱
  - `ProjectCard`에 `React.memo` 적용, 목록 `key`는 저장소 고유 `id`
- **인터랙션**: 모바일 햄버거 메뉴, 60px 스크롤 시 헤더 배경 변경,
  300px 이후 맨 위로 버튼, `IntersectionObserver` 스크롤 등장 애니메이션,
  히어로 타이핑 효과
- **연락 폼**: controlled component, 필수/이메일 형식/최소 길이 검증,
  필드별 인라인 에러와 성공 메시지 (데모 폼이라 실제 전송은 하지 않음,
  공개 이메일 없음)

## 폴더 구조

```text
01-2-react-portfolio/
├── index.html              # 진입점 + SPA fallback 복원 스크립트
├── vite.config.js          # base: GitHub Pages 하위 경로
├── public/
│   └── favicon.svg
├── src/
│   ├── main.jsx            # createRoot, BrowserRouter(basename), ThemeProvider
│   ├── App.jsx             # 라우트 정의, Header/Footer, 맨 위로 버튼
│   ├── components/         # Header, Footer, Hero, About, Skills,
│   │                       # ProjectCard, ProjectList, ContactForm,
│   │                       # ThemeToggle, LoadingSpinner, Reveal, ScrollToTop
│   ├── pages/              # Home, Projects, ProjectDetail,
│   │                       # AboutPage, ContactPage, NotFound
│   ├── hooks/              # useGitHubRepos, useScrollY
│   ├── context/            # ThemeContext
│   ├── data/               # profile.js (정적 데이터)
│   └── styles/             # global.css (CSS 변수, 공통 스타일)
├── docs/
│   └── learning-notes.md   # 학습 노트
└── dist/                   # 빌드 산출물 (GitHub Pages 배포용으로 커밋)
```

컴포넌트별 스타일은 같은 폴더의 `*.module.css`로 분리했습니다.

## 1-1 대비 개선점 (명령형 DOM → 선언형 UI)

| 구분 | 미션 1-1 (Vanilla) | 미션 1-2 (React) |
| --- | --- | --- |
| 화면 갱신 | `querySelector`로 요소를 찾아 `classList`/`textContent`를 직접 조작 | 상태(state)만 바꾸면 React가 화면을 다시 그림 |
| 페이지 이동 | 한 페이지 앵커 스크롤 | React Router로 새로고침 없이 페이지 전환(SPA) |
| 재사용 | HTML 마크업 복사 | `ProjectCard` 등 컴포넌트 + props로 재사용 |
| 데이터 상태 | 로딩/에러/성공 DOM을 손으로 토글 | `useGitHubRepos` 훅이 상태로 관리, 상태별 UI 선언 |
| 스타일 충돌 | 전역 클래스 이름 관리 | CSS Modules로 컴포넌트 단위 스코프 |
| 이벤트 정리 | 리스너 해제 수동 관리 | `useEffect` cleanup으로 등록/해제를 한곳에서 |

핵심 변화는 "어떻게 바꿀지(명령형)"에서 "어떤 상태일 때 어떤 화면인지
(선언형)"로 사고방식이 바뀐 것입니다.

## 배포와 SPA fallback

같은 저장소의 GitHub Pages 하위 경로로 배포합니다.

- `vite.config.js`의 `base`와 `BrowserRouter`의 `basename`을 모두
  `/codyssey/missions/01-2-react-portfolio/dist`로 맞춰 자산 경로와
  라우팅 경로가 어긋나지 않게 했습니다.
- 빌드 산출물 `dist/`를 저장소에 커밋해 Pages가 그대로 서빙합니다.
  (`node_modules`는 `.gitignore`로 제외)
- **새로고침 문제**: `/dist/projects/123` 같은 경로에서 새로고침하면
  실제 파일이 없어 GitHub Pages가 저장소 루트 `404.html`을 줍니다.
  루트 `404.html`은 이 앱의 접두사일 때만 경로를
  `/dist/?/projects/123` 형태로 쿼리에 인코딩해 `dist/index.html`로
  리다이렉트하고, `index.html`의 복원 스크립트가 진입 시 원래 경로로
  되돌립니다(spa-github-pages 기법). 그 외 경로에서는 일반 404 화면을
  보여 주므로 미션 1-1 사이트 동작에는 영향이 없습니다.

## 스크린샷

제출용 스크린샷 자리입니다. 배포 후 캡처해 아래에 연결하세요.

- [ ] 홈 화면 (데스크톱)
- [ ] 프로젝트 목록 + 언어 필터
- [ ] 모바일 화면 (햄버거 메뉴)
- [ ] 다크 모드 화면

<!-- 스크린샷 파일을 넣고 아래처럼 연결하세요.
![홈 화면](screenshots/home.png)
![프로젝트 목록](screenshots/projects.png)
![모바일 화면](screenshots/mobile.png)
![다크 모드](screenshots/dark-mode.png)
-->

## 테스트 방법

별도 테스트 스위트는 없고, 빌드 성공과 배포 확인으로 검증합니다.

```bash
npm install
npm run build   # 빌드 성공 확인
npm run dev     # 로컬에서 라우팅/다크 모드/프로젝트 카드 확인
```
