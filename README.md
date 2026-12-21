# hypertokki 포트폴리오

코디세이 경남 **AI/SW 도구학습 (AI/SW Basic)** 과정의 미션 결과물을 차곡차곡 쌓는 저장소입니다.
첫 번째 미션으로, 프레임워크나 외부 라이브러리 없이 **순수 HTML / CSS / JavaScript**만으로
개인 포트폴리오 웹사이트를 처음부터 만들었습니다.

- 배포 주소: https://hyper-tokki.github.io/codyssey/
- GitHub: https://github.com/hyper-tokki
- 저장소: https://github.com/hyper-tokki/codyssey

## 프로젝트 소개

AI로 달라지는 세계를 탐험하며 웹의 기초부터 배우는 학습자의 포트폴리오 페이지입니다.
Hero, About, Skills, Projects, Contact, Footer 섹션으로 구성되어 있고,
Projects 섹션은 GitHub API로 실제 저장소 목록을 실시간으로 불러와 카드로 보여줍니다.

이 프로젝트의 핵심 학습 목표는 **이벤트 → 상태 변화 → 화면 렌더링** 흐름을 이해하는 것으로,
다음 단계인 React의 상태-렌더링 개념으로 이어지는 기초를 다지는 것입니다.
자세한 학습 정리는 [docs/learning-notes.md](docs/learning-notes.md)에 기록했습니다.

## 사용 기술

| 구분 | 기술 |
| --- | --- |
| 마크업 | HTML5 (시맨틱 태그) |
| 스타일 | CSS3 (변수, Flexbox, Grid, 반응형, 다크 모드) |
| 스크립트 | JavaScript ES6+ (화살표 함수, 구조 분해, map/filter, fetch + async/await) |
| API | GitHub REST API (`/users/hyper-tokki/repos`) |
| 배포 | GitHub Pages |

외부 라이브러리(React, Vue, jQuery, Bootstrap, Tailwind 등)는 사용하지 않았습니다.

## 주요 기능

- **반응형 레이아웃**: 모바일 우선 설계, 768px(태블릿) / 1024px(데스크톱) 브레이크포인트
- **햄버거 메뉴**: 모바일에서 `classList.toggle('active')`로 메뉴 여닫기
- **다크 모드**: CSS 변수 전환 + `localStorage`에 설정 저장, 첫 방문 시 `prefers-color-scheme` 반영
- **스크롤 인터랙션**: 부드러운 앵커 스크롤, 스크롤 시 내비게이션 배경 변경, 맨 위로 버튼
- **스크롤 애니메이션**: `IntersectionObserver`(threshold 0.2)로 섹션 등장 효과
- **Hero 타이핑 효과**: 문장이 한 글자씩 입력/삭제되는 효과
- **GitHub 프로젝트 연동**: 로딩 / 성공 / 에러(다시 시도 버튼) / 비어 있음 상태 UI
- **언어별 필터**: `Array.prototype.filter()`로 프로젝트를 언어별로 걸러 보기
- **연락 폼 검증**: 필수 입력과 이메일 형식 검증, 필드별 인라인 에러 메시지, 성공 메시지

### 조정 가능한 스크롤 임계값

미션 요구사항에 따라 아래 값은 필요하면 조정할 수 있으며, 현재 값은 다음과 같습니다.

| 항목 | 현재 값 | 위치 |
| --- | --- | --- |
| 내비게이션 배경 변경 | 스크롤 60px 초과 | `js/main.js`의 `NAV_SCROLL_THRESHOLD` |
| 맨 위로 버튼 표시 | 스크롤 300px 초과 | `js/main.js`의 `SCROLL_TOP_THRESHOLD` |

## 폴더 구조

```text
codyssey/
├── index.html          # 미션 1-1 포트폴리오 (GitHub Pages 루트)
├── css/
│   └── style.css
├── js/
│   └── main.js
├── images/
│   └── profile.svg
├── docs/
│   └── learning-notes.md
├── missions/           # 이후 미션 결과물 (예정)
└── README.md
```

## 실행 방법

별도 빌드 과정이 없습니다. 로컬에서 확인하려면 정적 서버로 여는 것을 권장합니다
(파일을 직접 열면 GitHub API 호출 등 일부 동작이 제한될 수 있어요).

```bash
# 저장소 클론
git clone https://github.com/hyper-tokki/codyssey.git
cd codyssey

# 방법 1: Python 내장 서버
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000 접속

# 방법 2: VS Code Live Server 확장으로 index.html 열기
```

## 배포

GitHub Pages로 배포합니다.

- 배포 주소: https://hyper-tokki.github.io/codyssey/
- 설정: 저장소 **Settings → Pages → Branch: `main` / (root)** 선택 후 저장

## 스크린샷

제출용 스크린샷 3종(데스크톱/모바일/다크 모드) 캡처를 완료했습니다.

- [x] 데스크톱 화면
- [x] 모바일 화면
- [x] 다크 모드 화면

<!-- 스크린샷을 images/ 폴더에 넣고 아래처럼 연결하세요.
![데스크톱 화면](images/screenshot-desktop.png)
![모바일 화면](images/screenshot-mobile.png)
![다크 모드 화면](images/screenshot-dark.png)
-->

## 코디세이 미션 진행 상황

AI/SW 도구학습 과정은 총 19개 미션, 7개 그룹으로 구성되어 있습니다.

| 미션 | 제목 | 상태 |
| --- | --- | --- |
| 1-1 | 나를 소개하는 웹페이지 처음부터 만들기 | ✅ 배포 완료 · 평가 요청 준비 |
| 1-2 | 버튼 누르면 화면이 스르륵 바뀌는 요즘 웹사이트 만들기 | ✅ 구현·배포 빌드 완료 |
| 2-1 | 나만의 용돈 기입장 프로그램 만들기 | ✅ 구현 완료 (테스트 14개 통과) |
| 2-2 | 친구 3~5명과 함께 프로그램 만드는 법 연습하기 | 🧑‍🤝‍🧑 팀원 모집 필요 · 준비물 완료 |
| 3-1 | 클라우드 기초와 서비스 배포: AWS/Azure/GCP 활용 | ☁️ 클라우드 계정 필요 · 준비물 완료 |
| 3-2 | 내 웹사이트를 인터넷에 공개하고, 사람들이 접속하는지 확인하기 | ✅ 점검 완료 · 분석/모니터링 계정 필요 |
| 3-3 | 내가 고친 코드 설명을 AI가 대신 써주는 도우미 만들기 | ✅ 구현 완료 (테스트 19개 통과) |
| 4-1 | AI로 나만의 동화책 만들기 | ✅ 동화책 PDF 완성 (10페이지) |
| 4-2 | 내 서버에 아무나 못 들어오게 문단속하기 | ✅ 점검 보고서 완료 · 실제 서버 적용 필요 |
| 4-3 | 컴퓨터가 알아서 자기 상태를 점검하게 만들기 | ✅ 모니터 구현 완료 |
| 4-4 | 컴퓨터가 갑자기 느려지거나 멈췄을 때 원인 찾아 고치기 | ✅ 장애 재현·진단 보고서 완료 |
| 5-1 | 엑셀 자동화로 가계부 리포트 뚝딱 완성하기 | ✅ 엑셀 리포트 자동화 완료 |
| 5-2 | 저장소가 오래된 데이터를 알아서 비우게 만들기 | ✅ 데이터 정리 프로그램 완료 (테스트 10개) |
| 5-3 | 파일이 언제 어떻게 바뀌었는지 기록하는 작은 프로그램 만들기 | ✅ 파일 감시 프로그램 완료 (테스트 13개) |
| 6-1 | 정보를 깔끔하게 정리하는 디지털 서랍장 만들기 | ✅ DB 설계·CRUD 완료 (테스트 8개) |
| 6-2 | 글을 쓰고·보고·고치고·지울 수 있는 게시판형 웹 서비스 만들기 | ✅ 게시판 웹 서비스 완료 (테스트 12개) |
| 6-3 | 로그인이 되고 회원끼리 연결되는 웹 서비스 만들기 | ✅ 로그인·팔로우 서비스 완료 (테스트 14개) |
| 7-1 | 웹 기반 AI 챗봇 서비스 개발 프로젝트 | 🔒 잠김 |
| 7-2 | 웹 기반 AI 챗봇 서비스 고도화 프로젝트 | 🔒 잠김 |
