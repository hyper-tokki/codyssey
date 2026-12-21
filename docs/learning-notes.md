# 미션 1-1 학습 노트

나를 소개하는 웹페이지 처음부터 만들기 — 만들면서 배운 개념 정리

이 문서는 평가나 질의응답에서 내 코드의 선택 이유를 설명할 수 있도록 정리한 학습 기록입니다.

---

## 1. 시맨틱 HTML을 쓰는 이유와 내 구조

### 왜 시맨틱 태그인가

`div`만으로 만들면 브라우저와 사람 모두 "이 영역이 무엇인지" 알 수 없습니다.
시맨틱 태그는 태그 이름 자체가 의미를 담고 있어서 다음 이점이 있습니다.

- **접근성**: 스크린 리더가 `nav`, `main`, `footer` 같은 랜드마크를 기준으로
  페이지를 탐색할 수 있습니다. 시각 장애 사용자에게 목차 역할을 합니다.
- **SEO**: 검색 엔진이 제목(`h1`~`h3`)과 본문 구조를 더 정확히 파악합니다.
- **유지보수**: 코드를 읽는 사람이 클래스명을 해석하지 않아도 구조를 이해할 수 있습니다.
- **기본 동작**: `button`, `a`, `label` 같은 태그는 키보드 포커스와 클릭 동작이
  기본으로 들어 있어, `div`로 흉내 내는 것보다 안전합니다.

### 내가 선택한 구조

```text
body
├── header.site-header        ← 고정 헤더
│   └── nav                   ← 로고 + 메뉴 + 테마 버튼 (Flexbox)
├── main
│   ├── section#hero          ← 첫인상, 타이핑 효과, 일러스트
│   ├── section#about         ← article 카드 3개
│   ├── section#skills        ← article 카드 4개
│   ├── section#projects      ← GitHub API 카드 목록
│   └── section#contact       ← form (label + input 쌍)
├── footer                    ← 저작권, 링크
└── button.scroll-top         ← 맨 위로 버튼
```

- 페이지의 주인공 제목은 `h1` 하나만 두고, 섹션 제목은 `h2`, 카드 제목은 `h3`로
  위계를 지켰습니다. 제목 순서가 곧 문서 목차이기 때문입니다.
- 반복되는 카드(소개, 기술, 프로젝트)는 독립적인 콘텐츠 덩어리라서 `article`을 썼습니다.
- 이미지는 `figure`로 감싸고 `alt`에 의미를 적었습니다. 장식용 요소에는
  `aria-hidden="true"`를 붙여 스크린 리더가 읽지 않게 했습니다.
- 폼은 `label`의 `for`와 `input`의 `id`를 맞춰, 라벨을 눌러도 입력칸이
  선택되고 스크린 리더가 필드 이름을 읽어 줍니다.

---

## 2. Flexbox와 Grid, 언제 무엇을 쓰는가

둘 다 레이아웃 도구지만 방향성이 다릅니다.

| | Flexbox | Grid |
| --- | --- | --- |
| 차원 | 1차원 (가로 또는 세로 한 줄) | 2차원 (행과 열 동시) |
| 기준 | 콘텐츠 크기에 따라 유연하게 | 컨테이너가 칸 크기를 먼저 정함 |
| 잘 맞는 곳 | 내비게이션, 버튼 묶음, 카드 내부 정렬 | 카드 목록, 갤러리, 전체 페이지 골격 |

### 내 코드에서의 선택

- **내비게이션 바 (Flexbox)**: 로고는 왼쪽, 메뉴는 오른쪽으로 밀어내는
  `justify-content: space-between` 한 줄이면 충분합니다. 항목 수가 적고
  한 줄 배치라서 Flexbox가 자연스럽습니다.
- **Hero 영역 (Flexbox)**: 모바일에서는 세로(`flex-direction: column`),
  데스크톱에서는 가로(`row`)로 방향만 바꾸면 됩니다.
- **카드 목록 (Grid)**: 소개/기술/프로젝트 카드는 행과 열이 모두 필요하고,
  카드 너비가 고르게 맞아야 보기 좋습니다. 특히 프로젝트 카드는
  `grid-template-columns: repeat(auto-fit, minmax(16.5rem, 1fr))`를 써서
  화면 너비에 따라 열 수가 자동으로 바뀌게 했습니다. 미디어 쿼리를
  일일이 쓰지 않아도 반응형이 되는 것이 Grid의 강점입니다.

정리하면, **한 줄 정렬은 Flexbox, 격자 배치는 Grid**입니다.

### 반응형 설계

모바일 우선(mobile-first)으로 기본 스타일을 모바일 기준으로 쓰고,
`min-width: 768px`(태블릿), `min-width: 1024px`(데스크톱) 미디어 쿼리로
점점 확장했습니다. 모바일에서는 햄버거 버튼으로 메뉴를 접고,
데스크톱에서는 메뉴를 가로로 펼칩니다.

### CSS 변수와 다크 모드

색상, 폰트, 간격을 `:root`에 변수로 정의하고, `[data-theme="dark"]`에서
변수 값만 바꿉니다. 컴포넌트 CSS는 건드리지 않고 테마 전체가 전환되므로
유지보수가 쉽습니다. 테마 선택은 `localStorage`에 저장해 새로고침해도 유지되고,
첫 방문 때는 `prefers-color-scheme`으로 운영체제 설정을 따릅니다.

---

## 3. querySelector와 addEventListener

### DOM 선택: querySelector

```js
const hamburger = document.querySelector("#hamburger");
const navLinks = document.querySelectorAll(".nav-link");
```

- `querySelector`는 CSS 선택자 문법을 그대로 쓸 수 있어 직관적이고,
  조건에 맞는 첫 번째 요소를 반환합니다.
- `querySelectorAll`은 맞는 요소 전부를 NodeList로 반환합니다.
  NodeList는 `forEach`를 바로 쓸 수 있어 반복 처리가 편합니다.
- 자주 쓰는 요소는 스크립트 위쪽에서 한 번만 선택해 변수에 담아 두었습니다.
  매번 다시 찾지 않으니 코드가 짧아지고 성능도 좋습니다.

### 이벤트 연결: addEventListener

HTML에 `onclick` 속성을 쓰는 방식은 구조(HTML)와 동작(JS)이 섞이고,
한 요소에 핸들러를 하나만 붙일 수 있습니다. `addEventListener`는

- HTML과 JS를 분리할 수 있고,
- 같은 이벤트에 여러 핸들러를 붙일 수 있고,
- `passive`, 캡처 단계 같은 옵션을 줄 수 있습니다. (스크롤 리스너에
  `{ passive: true }`를 줘서 스크롤 성능을 방해하지 않게 했습니다.)

동적으로 생성되는 요소(언어 필터 버튼, 다시 시도 버튼)는 생성 시점마다
리스너를 붙이는 대신 **이벤트 위임**을 썼습니다. 부모 요소에 리스너를 하나
붙이고 `event.target.closest(".filter-btn")`로 실제 눌린 버튼을 찾는 방식이라,
버튼이 새로 그려져도 리스너가 사라지지 않습니다.

자주 쓴 DOM 조작 메서드:

- `textContent`: 텍스트만 안전하게 교체 (타이핑 효과, 에러 메시지)
- `innerHTML`: HTML 문자열로 한 번에 렌더링 (프로젝트 카드 목록)
- `classList.toggle/add/remove`: 상태에 따라 CSS 클래스를 켜고 끄기
  (메뉴 열기, 스크롤 버튼 표시, 입력 에러 표시)
- `setAttribute`: `aria-expanded`, `aria-pressed` 같은 접근성 속성 갱신

---

## 4. 화살표 함수, 구조 분해, map/filter

### 화살표 함수

```js
const handleScroll = () => { ... };
navLinks.forEach((link) => { ... });
```

짧게 쓸 수 있고, 콜백으로 넘길 때 특히 읽기 좋습니다.
이 프로젝트의 모든 함수는 화살표 함수로 통일했고, 변수 선언은
`const`/`let`만 쓰고 `var`는 쓰지 않았습니다. `var`는 함수 스코프라
예상 밖에서 값이 바뀌기 쉽고, `const`/`let`은 블록 스코프라 안전합니다.

### 구조 분해 할당

```js
const { theme } = state;

const {
  name,
  description,
  html_url: htmlUrl,        // 이름을 바꿔서 받기
  stargazers_count: starCount,
} = repo;
```

객체에서 필요한 값만 꺼내 이름 있는 변수로 쓰면, 이후 코드에서
`repo.html_url`처럼 길게 쓰지 않아도 되고 어떤 값을 쓰는지 한눈에 보입니다.
API 응답처럼 필드가 많은 객체를 다룰 때 특히 유용합니다.

### 배열 메서드: map / filter / forEach

- `map`: 배열의 각 원소를 새 값으로 변환해 **새 배열**을 만듭니다.
  저장소 데이터 배열을 카드 HTML 문자열 배열로 바꿀 때 썼습니다.

  ```js
  projectsGrid.innerHTML = visibleProjects.map(projectCardTemplate).join("");
  ```

- `filter`: 조건을 만족하는 원소만 골라 새 배열을 만듭니다.
  언어 필터 버튼을 누르면 선택한 언어의 프로젝트만 남깁니다.

  ```js
  const visibleProjects = state.projects.filter(
    (repo) => (repo.language || "기타") === state.languageFilter
  );
  ```

- `forEach`: 변환 없이 각 원소에 대해 동작만 수행합니다.
  메뉴 링크에 리스너를 붙이거나 폼 필드를 검증할 때 썼습니다.

`for` 반복문보다 "무엇을 하는지"가 코드에 드러나고, 원본 배열을
건드리지 않아 상태 관리가 예측 가능해집니다.

### 템플릿 리터럴

백틱 문자열 안에 `${변수}`로 값을 끼워 넣어 카드 HTML을 만들었습니다.
문자열 연결(`+`)보다 구조가 눈에 잘 들어옵니다. 단, API에서 온 문자열을
그대로 넣으면 XSS 위험이 있어 `escapeHtml` 함수로 먼저 이스케이프했습니다.

---

## 5. fetch와 async/await, 상태별 UI

### 비동기 호출

```js
const loadProjects = async () => {
  state.projectStatus = "loading";
  renderProjects();

  try {
    const response = await fetch(GITHUB_API_URL);
    if (!response.ok) {
      throw new Error(`GitHub API 응답 오류: ${response.status}`);
    }
    const repos = await response.json();
    state.projects = repos;
    state.projectStatus = "success";
  } catch (error) {
    state.projectStatus = "error";
  }

  renderProjects();
};
```

- `fetch`는 Promise를 반환합니다. `await`를 붙이면 응답이 올 때까지
  기다렸다가 다음 줄로 넘어가므로, 비동기 코드를 동기 코드처럼 읽을 수 있습니다.
- 네트워크 실패는 `catch`로, HTTP 오류 상태(404, 403 등)는
  `response.ok` 검사로 잡습니다. `fetch`는 HTTP 오류여도 Promise가
  거부되지 않기 때문에 이 검사가 꼭 필요합니다.
- GitHub API는 인증 없이 시간당 60회까지만 호출할 수 있어,
  제한에 걸리면 403이 옵니다. 이때도 에러 UI가 보이도록 처리했습니다.

### 로딩 / 성공 / 에러 / 비어 있음, 네 가지 상태

API 호출은 항상 네 가지 상태 중 하나입니다. 각 상태를 화면으로 표현해야
사용자가 "멈춘 건지, 없는 건지, 실패한 건지" 알 수 있습니다.

| 상태 | 화면 |
| --- | --- |
| 로딩 중 | 스피너 + "로딩 중..." 문구 |
| 성공 | 프로젝트 카드 목록 |
| 에러 | "프로젝트를 불러올 수 없습니다" + 다시 시도 버튼 |
| 비어 있음 | "표시할 프로젝트가 없습니다" |

상태를 `state.projectStatus`라는 하나의 값으로 관리하고,
`renderProjects()`가 그 값을 보고 화면을 결정합니다.
상태가 바뀌면 렌더링 함수를 다시 부르는 것이 전부라서,
화면과 데이터가 어긋날 일이 없습니다.

---

## 6. 이벤트 → 상태 → 렌더링 흐름

이 프로젝트의 모든 인터랙션은 같은 패턴을 따릅니다.

```text
사용자 이벤트 (클릭, 입력, 스크롤)
        ↓
상태(state) 값 변경
        ↓
렌더링 함수가 상태를 보고 DOM 갱신
```

화면을 직접 여기저기서 고치는 대신, **상태를 바꾸고 다시 그리는** 방식이라
코드의 흐름을 추적하기 쉽습니다. 이것이 React에서
"상태가 바뀌면 컴포넌트가 다시 렌더링된다"는 개념의 원형입니다.

구현한 흐름은 네 가지입니다.

### 흐름 1: 다크 모드 토글

```text
테마 버튼 클릭
  → state.theme를 "light" ↔ "dark"로 변경, localStorage에 저장
  → renderTheme()가 html의 data-theme 속성과 버튼 아이콘/라벨 갱신
  → CSS 변수가 바뀌어 전체 색상이 전환됨
```

### 흐름 2: 햄버거 메뉴

```text
햄버거 버튼 클릭
  → state.menuOpen을 true ↔ false로 변경
  → renderMenu()가 메뉴와 버튼에 active 클래스를 토글
  → CSS가 메뉴를 펼치거나 접고, 버튼을 X 모양으로 변형
```

### 흐름 3: GitHub 프로젝트 목록

```text
페이지 로드 / 다시 시도 클릭 / 언어 필터 클릭
  → state.projectStatus와 state.languageFilter, state.projects 변경
  → renderProjects()가 상태에 맞는 화면(로딩/카드/에러/비어 있음)을 그림
```

### 흐름 4: 연락 폼 검증

```text
입력(input) 또는 제출(submit) 이벤트
  → 각 필드 값을 검증해 에러 메시지 상태를 결정
  → renderFieldError()가 에러 문구와 invalid 클래스를 갱신
  → 모두 통과하면 성공 메시지 표시, 실패하면 첫 에러 필드로 포커스 이동
```

폼 제출에서는 `event.preventDefault()`로 브라우저의 기본 동작
(페이지 새로고침)을 막고, JavaScript가 검증과 메시지 표시를 담당합니다.

---

## 7. 그 밖의 구현 메모

- **스크롤 애니메이션**: `IntersectionObserver`에 threshold 0.2를 줘서
  요소가 20% 이상 보일 때 `visible` 클래스를 붙입니다. 스크롤 이벤트로
  위치를 계산하는 것보다 성능이 좋고 코드도 단순합니다.
- **스크롤 임계값**: 내비게이션 배경은 60px, 맨 위로 버튼은 300px을
  넘으면 바뀝니다. 상수(`NAV_SCROLL_THRESHOLD`,
  `SCROLL_TOP_THRESHOLD`)로 분리해 조정하기 쉽게 했습니다.
- **접근성**: 토글 버튼에 `aria-label`, `aria-expanded`, `aria-pressed`를
  붙이고, 상태 변화 영역에는 `aria-live="polite"`를 줘서 스크린 리더가
  변화를 읽어 줍니다. `prefers-reduced-motion` 사용자에게는
  애니메이션과 타이핑 효과를 줄였습니다.
- **보안**: API 응답 문자열은 `escapeHtml`로 이스케이프한 뒤
  `innerHTML`에 넣습니다.
