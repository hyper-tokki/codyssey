# 미션 1-2 평가 요청 설명 (제출용 초안)

## 미션 개요
미션 1-1의 순수 HTML/CSS/JavaScript 포트폴리오를 React 19 + Vite 6 SPA로 다시 구현했습니다. 폴더: `missions/01-2-react-portfolio/`, 배포: https://hyper-tokki.github.io/codyssey/missions/01-2-react-portfolio/dist/

## 구현 내용
- React Router 7 라우팅: 홈, 프로젝트, 프로젝트 상세(/projects/:id, useParams), 소개, 연락, 404. 내부 이동은 Link/NavLink만 사용, NavLink 활성 스타일, useNavigate, ScrollToTop 적용
- ThemeContext 다크 모드: localStorage 저장, 첫 방문 시 prefers-color-scheme 반영, CSS 변수 전환
- 커스텀 훅 useGitHubRepos가 {data, loading, error, refetch} 반환. 로딩 스피너, 403 포함 에러+다시 시도, 빈 데이터 UI, 언어 필터·정렬(useMemo), ProjectCard React.memo
- CSS Modules + CSS 변수, 햄버거 메뉴, 스크롤 헤더/맨 위로 버튼, IntersectionObserver 등장 애니메이션, 타이핑 효과
- 연락 폼 controlled component 검증과 인라인 에러(데모라 실제 전송 없음)
- GitHub Pages 하위 경로 배포: vite base와 BrowserRouter basename 일치, 루트 404.html 쿼리 인코딩 리다이렉트로 새로고침·직접 URL 접근 복원

## 실행/검증
`npm install`, `npm run dev`, `npm run build`. 배포 URL에서 홈/프로젝트/소개/연락 이동, 프로젝트 직접 URL 새로고침, 다크 모드 동작을 확인했습니다.

## 배운 점
명령형 DOM 조작에서 상태 기반 선언형 UI로 사고방식이 바뀌었고, useEffect cleanup과 SPA fallback(basename) 문제를 직접 해결했습니다.

## 남은 것
제출용 스크린샷(홈/프로젝트/모바일/다크 모드) 캡처가 남아 있습니다.
