// 사이트 전반에서 쓰는 정적 데이터. 컴포넌트는 props로 받아 렌더링한다.
export const profile = {
  name: 'hypertokki',
  tagline: '저를 찾아보세요',
  course: '코디세이 경남 AI/SW 도구학습',
  githubUsername: 'hyper-tokki',
  githubUrl: 'https://github.com/hyper-tokki',
  repoUrl: 'https://github.com/hyper-tokki/codyssey',
};

export const typingPhrases = [
  'React로 화면을 선언적으로 그리는 중이에요',
  '컴포넌트를 나누고 props로 대화해요',
  '상태가 바뀌면 화면이 스르륵 바뀌어요',
  '미션을 하나씩 저장소에 쌓고 있어요',
];

export const aboutCards = [
  {
    id: 'start',
    icon: '🌱',
    title: '학습의 시작',
    body: '코디세이 경남에서 AI/SW 도구학습 과정을 시작했어요. 미션 1-1에서는 순수 HTML/CSS/JavaScript로, 이번 1-2에서는 같은 포트폴리오를 React SPA로 다시 만들었습니다.',
  },
  {
    id: 'way',
    icon: '🧭',
    title: '배우는 방식',
    body: '미션을 하나씩 수행하면서 결과물을 GitHub 저장소에 차곡차곡 쌓고 있어요. 코드만 남기지 않고 왜 그렇게 만들었는지도 학습 노트로 기록합니다.',
  },
  {
    id: 'goal',
    icon: '🎯',
    title: '목표',
    body: '이벤트 → 상태 변화 → 화면 렌더링 흐름을 React의 선언형 방식으로 확실히 익혀서, 다음 미션들도 같은 방식으로 풀어 가는 것이 목표예요.',
  },
];

export const skills = [
  {
    id: 'html',
    name: 'HTML5',
    level: '학습 중',
    percent: 60,
    description: '시맨틱 태그로 문서 구조를 의미 있게 나누는 연습을 하고 있어요.',
  },
  {
    id: 'css',
    name: 'CSS3',
    level: '학습 중',
    percent: 55,
    description: 'Flexbox와 Grid, CSS 변수, CSS Modules로 반응형 레이아웃을 익히고 있어요.',
  },
  {
    id: 'javascript',
    name: 'JavaScript',
    level: '학습 중',
    percent: 55,
    description: 'ES6+ 문법과 fetch/async·await로 API 데이터를 다루고 있어요.',
  },
  {
    id: 'react',
    name: 'React',
    level: '입문',
    percent: 40,
    description: '컴포넌트, props/state, Hooks, React Router로 SPA를 만들고 있어요.',
  },
  {
    id: 'git',
    name: 'Git & GitHub',
    level: '입문',
    percent: 45,
    description: '버전 관리와 GitHub Pages 배포로 미션 결과물을 쌓고 있어요.',
  },
  {
    id: 'vite',
    name: 'Vite',
    level: '입문',
    percent: 35,
    description: '개발 서버와 빌드, base 경로 설정으로 하위 경로 배포를 경험했어요.',
  },
];

export const timeline = [
  {
    id: 'mission-1-1',
    period: '미션 1-1',
    title: '나를 소개하는 웹페이지 처음부터 만들기',
    body: '프레임워크 없이 HTML/CSS/JavaScript만으로 포트폴리오를 만들고 GitHub Pages에 배포했습니다. DOM을 직접 조작하는 명령형 방식을 익혔어요.',
  },
  {
    id: 'mission-1-2',
    period: '미션 1-2',
    title: '버튼 누르면 화면이 스르륵 바뀌는 요즘 웹사이트 만들기',
    body: '같은 포트폴리오를 React + Vite SPA로 재구현했습니다. 컴포넌트 분리, Hooks, React Router, CSS Modules를 적용했어요.',
  },
  {
    id: 'next',
    period: '다음 미션들',
    title: '계속 쌓아 가기',
    body: '용돈 기입장, 숫자야구게임 등 남은 미션들도 하나씩 수행해 같은 저장소에 정리할 예정입니다.',
  },
];
