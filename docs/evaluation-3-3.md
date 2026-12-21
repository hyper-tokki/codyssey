# 미션 3-3 평가 요청 설명 (제출용 초안)

## 미션 개요
git diff를 읽어 AI(OpenAI 호환 API)로 커밋 메시지와 PR 설명 초안을 만드는 CLI 도구입니다. 폴더: `missions/03-3-ai-commit-helper/`. Python 3.10+ 표준 라이브러리만 쓰고 urllib로 API를 호출합니다.

## 구현 내용
- diff 수집: staged 우선, 없으면 unstaged, 변경 없으면 안내 후 종료. 긴 diff는 파일별 예산으로 요약하고 생략 줄 수 표시
- API 키는 환경변수/.env에서 로드(하드코딩 금지, .env는 .gitignore). 키가 없거나 호출 실패 시 규칙 기반 오프라인 초안으로 자동 폴백
- 프롬프트 분리(prompt.py): 역할 지정, type: 제목/본문/변경 이유 형식 고정, 제목 50자 제한, type 가이드, 추측 금지, 한국어/영어 옵션
- 옵션: --type commit|pr, --lang ko|en, --staged, --dry-run, --apply(확인/편집 프롬프트 후 실제 커밋), --max-diff-chars
- 안전 장치: diff에서 비밀번호·API 키·개인 키·Bearer 토큰 패턴을 찾으면 경고하고 API 전송을 차단한 뒤 오프라인 초안으로 전환(비밀값 마스킹), 결과 형식 검증, 에러별 안내(키 없음/네트워크/429/인증/git 저장소 아님), 토큰 사용량 출력

## 실행/검증
`python -m ai_commit_helper.main --repo <저장소>`로 초안만 출력하고 커밋하지 않습니다. `python -m unittest discover -s tests -v` 테스트 19개(mock API 호출, 민감정보, diff 요약, 오프라인 초안, 임시 저장소 dry-run 등)가 있습니다. API 키 없이 오프라인 초안이 생성되는 실행 예시를 README에 기록했습니다.

## 배운 점
프롬프트 형식 고정 덕분에 AI 출력을 코드로 검증할 수 있고, 비밀정보는 전송 전에 차단해야 한다는 것을 배웠습니다.

## 남은 것
실제 API 키로 AI 초안 품질을 확인하는 것은 키 발급 후 가능합니다. 오프라인 초안은 변경 이유를 알 수 없어 직접 채워야 합니다.
