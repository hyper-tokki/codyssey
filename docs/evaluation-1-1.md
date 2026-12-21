# 미션 1-1 평가 요청 설명 (제출용 초안)

## 미션 개요

순수 HTML/CSS/JavaScript만으로 개인 포트폴리오 웹사이트를 처음부터 만들었습니다.
외부 라이브러리(React, Vue, jQuery, Bootstrap, Tailwind 등)는 사용하지 않았습니다.

- 저장소: https://github.com/hyper-tokki/codyssey
- 배포 주소: https://hyper-tokki.github.io/codyssey/

## 구현한 기능

- Hero / About / Skills / Projects / Contact / Footer 섹션과 시맨틱 마크업
  (header, nav, main, section, article, footer), 앵커 내비게이션
- CSS 변수(`:root`, `[data-theme="dark"]`) 기반 다크 모드, `localStorage`에 테마 저장,
  첫 방문 시 `prefers-color-scheme` 반영
- Flexbox 내비게이션, Grid 프로젝트 카드(`auto-fit`/`minmax`),
  모바일 우선 반응형(768px, 1024px), 모바일 햄버거 메뉴
- 부드러운 스크롤, 300px 이후 맨 위로 버튼, 60px 이후 내비게이션 배경 변경
- `IntersectionObserver`(threshold 0.2) 스크롤 등장 애니메이션
- Hero 타이핑 효과
- 연락 폼 필수 입력/이메일 형식 검증, 필드별 인라인 에러 메시지, 성공 메시지
- GitHub API(`fetch` + async/await)로 본인 저장소를 불러와 카드로 렌더링,
  로딩/성공/에러(다시 시도 버튼)/비어 있음 상태 처리, 언어별 필터(`filter()`)

## 상태 → 렌더링 흐름

1. 다크 모드 토글: 클릭 이벤트 → 테마 상태 변경 → `data-theme` 속성 변경으로 전체 색상 렌더링, `localStorage` 저장
2. 프로젝트 목록: API 요청 상태(로딩/성공/에러/빈 결과) → 상태에 맞는 UI 렌더링
3. 폼 검증: 입력/제출 이벤트 → 필드별 유효성 상태 → 에러 메시지 표시/숨김 렌더링
4. 햄버거 메뉴: 클릭 → 열림 상태 토글 → 메뉴 표시/숨김 렌더링

## 배운 점

- 시맨틱 태그를 쓰면 문서 구조의 의미가 드러나고 접근성과 유지보수에 도움이 됩니다.
- Flexbox는 한 방향 정렬(내비게이션)에, Grid는 2차원 카드 배치에 적합합니다.
- `querySelector`로 DOM을 선택하고 `addEventListener`로 이벤트를 연결하는 흐름,
  화살표 함수/구조 분해/`map`·`filter` 같은 ES6+ 문법을 실제 코드에 적용했습니다.
- 비동기 요청은 로딩/성공/실패 상태를 화면에 어떻게 보여줄지까지 설계해야 한다는 것을 배웠습니다.

## 스크린샷

데스크톱/모바일/다크 모드 화면 캡처를 준비했습니다.
