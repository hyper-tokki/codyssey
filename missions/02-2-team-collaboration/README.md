# 미션 2-2: 친구 3~5명과 함께 프로그램 만드는 법 연습하기

> **상태:** 🧑‍🤝‍🧑 준비물 완료 · 팀원 3~5명 모집 필요
>
> [← 저장소 메인으로](../../README.md)

## 미션 개요

혼자 만드는 프로그램이 아니라, 팀원 3~5명과 함께 하나의 저장소에서
Issue → 브랜치 → Pull Request → 코드 리뷰 → 머지 흐름으로 프로그램을 만드는
협업 방식을 연습하는 미션입니다.

## 현재 상태

> ⚠️ **팀원 모집 필요 (아직 시작 전)**
>
> 이 폴더는 팀이 구성된 뒤 바로 시작할 수 있도록 미리 준비한 준비물입니다.
> 실제 팀 저장소 생성, 팀원 초대, PR 리뷰 등 협업 활동은 아직 하지 않았습니다.
> `.github/` 아래 템플릿과 워크플로는 이 폴더에 보관 중인 사본으로,
> 실제 팀 저장소를 만들면 그 저장소 루트로 복사해 사용합니다.

## 준비물

| 파일 | 용도 |
| --- | --- |
| `docs/team-rules.md` | 브랜치 전략, 커밋 메시지, PR/리뷰 규칙 |
| `docs/retrospective.md` | 미션 종료 후 회고 템플릿 |
| `.github/ISSUE_TEMPLATE/` | 버그 리포트 / 기능 요청 Issue 템플릿 |
| `.github/pull_request_template.md` | PR 작성 템플릿 |
| `.github/workflows/ci.yml` | push/PR 시 `python -m unittest` 자동 실행 |
| `app/main.py` | 협업 실습용 예시 프로그램 뼈대 (할 일 관리 CLI) |
| `tests/test_main.py` | 예시 프로그램 unittest |

## 팀 구성 후 진행 절차 체크리스트

- [ ] 팀원 3~5명 확정, 팀 이름과 만들 프로그램 주제 정하기
- [ ] 팀 GitHub 저장소 생성 (또는 기존 저장소에 팀원 초대, 권한은 Write)
- [ ] 이 폴더의 `.github/` 템플릿과 `docs/team-rules.md`를 팀 저장소로 복사
- [ ] `main` 브랜치 보호 규칙 설정
  - [ ] 머지 전 PR 필수
  - [ ] 승인 리뷰 최소 1명 필수
  - [ ] CI(테스트) 통과 필수
  - [ ] `main` 직접 push 금지
- [ ] 프로그램 기능을 Issue로 쪼개고 담당자(Assignee) 분배
- [ ] 각자 `feature/<이슈번호>-<설명>` 브랜치에서 작업
- [ ] PR 올리고 팀원 리뷰 받기 (자기 PR은 자기가 머지하지 않기)
- [ ] 머지 충돌이 나면 충돌 해결 과정을 PR에 기록하기
- [ ] CI가 초록불일 때만 머지하기
- [ ] 기능 완성 후 릴리즈 태그 달기 (예: `v1.0.0`)와 릴리즈 노트 작성
- [ ] `docs/retrospective.md` 템플릿으로 팀 회고 작성

## 예시 프로그램 실행

```bash
cd missions/02-2-team-collaboration
python3 app/main.py add "장보기"
python3 app/main.py list
python3 app/main.py done 1
python3 app/main.py delete 1
python3 -m unittest discover -s tests -v
```

할 일 데이터는 기본적으로 `app/todos.json`에 저장됩니다.
