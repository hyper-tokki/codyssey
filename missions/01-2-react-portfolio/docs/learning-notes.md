# 미션 1-2 학습 노트

React + Vite SPA로 포트폴리오를 다시 만들면서 배운 내용을 정리합니다.

## SPA vs MPA

- **MPA(Multi Page Application)**: 페이지마다 HTML 파일이 따로 있고,
  이동할 때마다 서버에서 새 HTML을 받아 전체를 다시 그립니다.
  미션 1-1이 한 페이지짜리였지만, 여러 페이지였다면 이 방식이었을 거예요.
- **SPA(Single Page Application)**: HTML은 하나(`index.html`)뿐이고,
  JavaScript가 URL에 맞는 화면을 그립니다. 페이지 이동 시 새로고침이 없어
  앱처럼 부드럽게 느껴집니다. 이 프로젝트가 SPA입니다.
- SPA의 단점도 있습니다. 첫 로딩 때 JS 번들을 받아야 하고, 서버는 어떤
  경로로 들어와도 같은 `index.html`을 줘야 합니다. GitHub Pages처럼 정적
  호스팅에서는 이 부분이 문제라서, 아래 SPA fallback 기법이 필요했습니다.

## 컴포넌트 분리 기준

이번 프로젝트에서는 이렇게 나눴습니다.

- **pages**: 라우트 하나에 대응하는 화면 단위 (`Home`, `Projects` 등).
  데이터 호출(`useGitHubRepos`)은 주로 여기서 합니다.
- **components**: 여러 페이지에서 재사용되거나, 한 가지 역할이 분명한 UI
  조각 (`Header`, `ProjectCard`, `ContactForm`, `LoadingSpinner` 등).
- **hooks**: 화면이 아닌 "로직"의 재사용 단위 (`useGitHubRepos`,
  `useScrollY`). 상태와 부수효과를 캡슐화합니다.
- **context**: 앱 전역에서 공유하는 값 (테마). props를 깊이 내려보내지
  않아도 됩니다.
- **data**: 변하지 않는 정적 데이터(프로필, 기술 목록)를 코드와 분리했습니다.

기준은 "이 조각을 다른 곳에서도 쓸 수 있는가", "역할을 한 문장으로
설명할 수 있는가"였습니다. 너무 잘게 쪼개면 파일만 늘고, 너무 크게
두면 재사용과 수정이 어려워집니다.

## Props vs State

- **Props**: 부모가 자식에게 내려 주는 읽기 전용 값입니다.
  `ProjectCard`가 받는 `repo`, `About`이 받는 `cards`가 props입니다.
  자식은 props를 직접 바꾸지 않습니다.
- **State**: 컴포넌트 내부에서 바뀌는 값입니다. 다크 모드 테마, 모바일
  메뉴 열림, 폼 입력값, API 로딩/에러/데이터, 스크롤 위치가 state입니다.
  state가 바뀌면 React가 그 컴포넌트를 다시 렌더링합니다.
- state를 바꿀 때는 **불변성**을 지킵니다. 객체는
  `setValues(prev => ({ ...prev, [name]: value }))`처럼 spread로 새 객체를
  만들고, 배열 정렬도 복사본(`[...filtered].sort(...)`)으로 합니다.
  원본을 직접 바꾸면 React가 변화를 알아채지 못할 수 있습니다.
- 목록을 그릴 때 `key`에는 인덱스가 아니라 저장소 `id` 같은 고유값을
  써야, 순서가 바뀌어도 React가 항목을 정확히 추적합니다.

## useEffect 의존성 배열과 cleanup

`useEffect`는 렌더링 이후의 부수효과(API 호출, 이벤트 등록, 저장소
동기화)를 담당합니다.

- **의존성 배열**: 배열 안의 값이 바뀔 때만 효과가 다시 실행됩니다.
  - `useGitHubRepos`: `[username, reloadCount]` — 아이디가 바뀌거나
    다시 시도 버튼을 누를 때만 재요청합니다.
  - 테마 동기화: `[theme]` — 테마가 바뀔 때만 `data-theme`과
    `localStorage`를 갱신합니다.
  - 라우트 변경 감지: `[location.pathname]` — 페이지가 바뀔 때 메뉴를
    닫고 스크롤을 맨 위로 올립니다.
- **cleanup**: 효과가 반환하는 함수는 다음 효과 실행 전과 언마운트 시
  호출됩니다. 등록한 것은 여기서 해제합니다.
  - scroll 이벤트: `addEventListener` ↔ `removeEventListener`
  - `IntersectionObserver`: `observe` ↔ `disconnect`
  - fetch: `AbortController.abort()`로 진행 중 요청 취소
  - 타이핑 효과: `setTimeout` ↔ `clearTimeout`
- cleanup을 빼먹으면 리스너가 쌓이거나, 사라진 컴포넌트의 state를
  업데이트하려는 문제가 생깁니다.

## Router basename과 SPA fallback

이 앱은 도메인 루트가 아니라
`/codyssey/missions/01-2-react-portfolio/dist/` 하위 경로에서 서빙됩니다.

- **basename**: `BrowserRouter`에 `basename`을 주면 라우터가 그 접두사를
  떼고 경로를 해석합니다. 코드에서는 `/projects`라고 쓰지만 실제 URL은
  `/codyssey/missions/01-2-react-portfolio/dist/projects`가 됩니다.
  Vite의 `base`(자산 경로)와 짝을 맞춰야 합니다.
- **fallback**: SPA 내부 이동은 브라우저 안에서 처리되지만,
  `/dist/projects/123`에서 새로고침하면 서버(GitHub Pages)에 그 파일이
  없어 404가 됩니다. 그래서 저장소 루트 `404.html`이 이 앱 접두사일 때만
  경로를 쿼리로 인코딩해(`/dist/?/projects/123`) `dist/index.html`로
  보내고, 진입 시 복원 스크립트가 `history.replaceState`로 원래 경로를
  되돌립니다. 사용자는 새로고침해도 같은 화면을 봅니다.
- 접두사가 아닌 경로는 건드리지 않아 미션 1-1 사이트의 404 동작을
  깨지 않습니다.

## 그 밖에 적용한 것

- **CSS Modules**: `*.module.css`로 클래스 이름 충돌을 막고, 테마 색상은
  전역 CSS 변수(`:root`, `[data-theme='dark']`)로 공유했습니다.
- **React.memo / useMemo / useCallback**: `ProjectCard` 메모이제이션,
  언어 목록·필터/정렬 결과 `useMemo`, `refetch`·`toggleTheme`
  `useCallback`으로 불필요한 재계산을 줄였습니다.
- **controlled component**: 폼 입력값을 state와 연결해 검증과 에러 표시를
  선언적으로 처리했습니다.
