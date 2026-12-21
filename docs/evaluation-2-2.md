# 미션 2-2 평가 요청 설명 (제출용 초안)

## 미션 개요
친구 3~5명과 Issue → 브랜치 → PR → 코드 리뷰 → 머지 흐름으로 협업하는 미션입니다. 폴더: `missions/02-2-team-collaboration/`.

## 현재 상태 (정직하게)
아직 팀원이 모집되지 않아 실제 협업 활동(팀 저장소 생성, 팀원 초대, PR 리뷰)은 시작하지 않았습니다. 이 폴더는 팀 구성 후 바로 시작할 수 있는 준비물입니다.

## 준비한 것
- docs/team-rules.md: 브랜치 전략(feature/<이슈번호>-<설명>), 커밋 메시지 규칙, PR/리뷰 규칙
- docs/retrospective.md: 미션 종료 후 회고 템플릿
- .github/ Issue 템플릿(버그/기능), PR 템플릿, push/PR 시 unittest를 돌리는 CI 워크플로(ci.yml) — 팀 저장소 루트로 복사해 사용
- 협업 실습용 예시 프로그램 app/main.py(할 일 관리 CLI, JSON 저장)와 tests/test_main.py 테스트 7개
- 팀 구성 후 절차 체크리스트: 저장소 생성, main 브랜치 보호(PR 필수, 승인 리뷰 1명, CI 통과, 직접 push 금지), Issue 분배, 충돌 해결 기록, 릴리즈 태그, 회고

## 실행/검증
`python3 app/main.py add "장보기"`, `list`, `done 1`, `delete 1`로 예시 프로그램을 실행할 수 있고, `python3 -m unittest discover -s tests -v`로 테스트를 확인합니다.

## 배운 점
협업은 도구보다 규칙 합의가 먼저라는 것, 브랜치 보호와 CI가 실수를 시스템으로 막아준다는 것을 정리했습니다.

## 남은 것
팀원 3~5명 확정과 실제 협업 수행 전체가 남아 있습니다.
