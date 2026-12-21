# 미션 3-3: 내가 고친 코드 설명을 AI가 대신 써주는 도우미

> **상태:** ✅ 완료 · 테스트 19개 통과
>
> [← 저장소 메인으로](../../README.md)

git diff를 읽어 AI(OpenAI 호환 API)로 **커밋 메시지**와 **PR 설명** 초안을 만들어 주는 CLI 도구입니다.
Python 3.10+ 표준 라이브러리만으로 동작하며, 외부 SDK를 쓰지 않고 `urllib`로 API를 호출합니다.
API 키가 없거나 호출이 실패하면 규칙 기반 오프라인 초안으로 자동 폴백하므로, 키 없이도 바로 실행할 수 있습니다.

## 구조

```text
03-3-ai-commit-helper/
├── ai_commit_helper/
│   ├── main.py        # CLI 진입점, 결과 검증, 확인/편집 프롬프트
│   ├── git_utils.py   # git diff 수집, 긴 diff 요약, 민감정보 검사
│   ├── ai_client.py   # urllib API 호출, 오프라인 초안 생성
│   ├── prompt.py      # 프롬프트 템플릿 (역할/형식/길이 제한)
│   └── config.py      # 환경변수 + .env 직접 파싱
├── tests/
│   └── test_helper.py # unittest (API 호출은 mock 사용)
├── docs/
│   └── learning-notes.md
├── .env.example
└── .gitignore         # .env 제외
```

## 설치와 실행

별도 설치가 필요 없습니다. Python 3.10 이상과 git만 있으면 됩니다.

```bash
cd missions/03-3-ai-commit-helper

# 커밋 메시지 초안 출력 (기본 동작: 출력만, 커밋하지 않음)
python -m ai_commit_helper.main --repo /path/to/your/repo

# 저장소 폴더 안에서 실행하면 --repo 생략 가능 (PYTHONPATH 지정)
cd /path/to/your/repo
PYTHONPATH=/path/to/03-3-ai-commit-helper python -m ai_commit_helper.main
```

diff 수집 규칙: **staged 변경을 우선** 사용하고, staged가 없으면 unstaged 변경을 사용합니다.
변경이 전혀 없으면 안내 메시지를 출력하고 종료합니다.

## 환경변수

AI 초안을 쓰려면 API 키가 필요합니다. `.env.example`을 `.env`로 복사해 키를 넣으세요.
`.env`는 `.gitignore`에 등록되어 있어 커밋되지 않습니다. 키를 코드에 직접 쓰지 마세요.

```bash
cp .env.example .env
# .env 파일을 열어 OPENAI_API_KEY=sk-... 입력
```

| 변수 | 설명 | 기본값 |
| --- | --- | --- |
| `OPENAI_API_KEY` | API 키 (없으면 오프라인 초안) | 없음 |
| `OPENAI_MODEL` | 모델 이름 | `gpt-4o-mini` |
| `OPENAI_BASE_URL` | OpenAI 호환 API 주소 | `https://api.openai.com/v1` |

우선순위는 실제 환경변수 > `.env` 파일 > 기본값입니다.

## 옵션

| 옵션 | 설명 |
| --- | --- |
| `--type commit\|pr` | 초안 종류 (기본 `commit`) |
| `--lang ko\|en` | 초안 언어 (기본 `ko`) |
| `--staged` | staged 변경만 사용 |
| `--dry-run` | API를 호출하지 않고 프롬프트 미리보기 + 오프라인 초안 출력 |
| `--apply` | 확인 프롬프트에서 승인하면 초안으로 실제 커밋 (commit 전용) |
| `--yes` | `--apply` 확인 프롬프트 생략 (자동화용, 주의) |
| `--repo 경로` | 대상 git 저장소 경로 (기본 현재 폴더) |
| `--max-diff-chars N` | 프롬프트에 넣을 diff 최대 길이 (기본 12000) |

`--apply` 확인 단계에서는 `[y]예 [e]편집 [n]취소` 중 고를 수 있습니다.
편집은 `$EDITOR`가 설정되어 있으면 편집기로, 없으면 수동 입력으로 진행합니다.
unstaged 변경으로 커밋할 때는 `git add -A` 스테이징 여부를 한 번 더 확인합니다.

## 실행 예시 1: 커밋 메시지 초안

API 키 없이 실행하면 오프라인 폴백이 동작합니다.

```bash
$ python -m ai_commit_helper.main --repo /tmp/commit-helper-demo
[정보] staged 변경 2개 파일에서 diff를 가져왔습니다.
[안내] API 키가 없어 오프라인 규칙 기반 초안을 만듭니다. ...
feat: README.md 외 1개 파일 변경

- README.md 수정
- greet.py 수정

변경 이유: (오프라인 초안입니다. 실제 변경 이유를 직접 적어 주세요.)
[토큰 사용량] 오프라인 모드 (API 키 없음)
```

API 키가 있으면 같은 형식으로 AI가 diff 내용을 읽고 구체적인 제목/본문/변경 이유를 채워 줍니다.

## 실행 예시 2: PR 설명 초안

```bash
$ python -m ai_commit_helper.main --type pr --repo /tmp/commit-helper-demo
feat: README.md 외 1개 파일 변경

## 요약
(오프라인 초안입니다. 실제 변경 이유를 직접 적어 주세요.)

## 변경 사항
- README.md 수정
- greet.py 수정

## 변경 이유
(오프라인 초안입니다. 실제 변경 이유를 직접 적어 주세요.)

## 테스트
아직 검증하지 않음
```

## 스크린샷

임시 git 저장소에서 `--dry-run`을 실제 실행한 출력입니다
(프롬프트 미리보기와 diff는 핵심 부분만 남기고 생략 표시했습니다).

![dry-run 실행](screenshots/dry-run.svg)

## 프롬프트 설계 의도

프롬프트는 `ai_commit_helper/prompt.py`에 분리해 두었습니다.

- **역할 지정**: "명확한 커밋 메시지를 쓰는 시니어 개발자"로 두어, 단순 나열이 아니라 변경의 목적을 파악하게 합니다.
- **출력 형식 고정**: `type: 제목` / 본문 불릿 / `변경 이유` 구조를 강제합니다. 형식이 고정돼 있어야 결과를 코드로 검증(형식, 제목 50자)할 수 있습니다.
- **길이 제한 명시**: 제목 50자 이내, 본문 3~5개 불릿으로 제한해 장황한 출력을 막습니다.
- **type 가이드 제공**: feat/fix/docs/style/refactor/test/chore의 기준을 프롬프트에 적어 분류가 흔들리지 않게 합니다.
- **추측 금지**: "diff에 없는 내용을 지어내지 마세요", PR에서는 테스트 결과를 지어내지 말고 "아직 검증하지 않음"이라고 쓰게 합니다.
- **언어 옵션**: `--lang ko|en`에 따라 시스템 프롬프트 자체를 해당 언어로 바꿉니다.

## 안전 장치

- **민감정보 검사**: diff에서 비밀번호 대입, `sk-` API 키, AWS 키, 개인 키 블록, Bearer 토큰 패턴을 찾으면 경고하고, **API 전송을 차단**한 뒤 오프라인 초안으로 전환합니다. 경고 메시지에서는 비밀값을 `********`로 가립니다.
- **긴 diff 요약**: diff가 `--max-diff-chars`를 넘으면 파일별로 예산을 나눠 앞부분만 남기고 생략 줄 수를 표시합니다. 파일 헤더는 유지되므로 어떤 파일이 바뀌었는지는 알 수 있습니다.
- **결과 검증**: `type: subject` 형식, 제목 50자, 본문/변경 이유 존재 여부를 검사해 경고합니다.
- **에러별 안내**: API 키 없음, 네트워크 실패, 한도 초과(429), 인증 실패(401/403), git 저장소 아님을 구분해 안내하고, API 실패 시 오프라인 초안으로 폴백합니다.
- **토큰 사용량 출력**: API 응답의 usage를 출력하고, 오프라인 모드에서는 추정치를 표시합니다.

## 테스트

```bash
python -m unittest discover -s tests -v
```

설정 파싱, 프롬프트, diff 요약, 민감정보 검사, mock을 쓴 API 호출/한도 초과,
오프라인 초안, 형식 검증, 임시 저장소 dry-run까지 19개 테스트가 있습니다.

## 한계와 주의점

- 오프라인 초안은 파일명 기반 규칙이라 변경의 "이유"를 알 수 없습니다. 반드시 직접 채워 넣으세요.
- AI 초안도 틀릴 수 있습니다. 커밋 전에 diff와 대조해 확인하세요. 특히 변경 이유는 추측이 섞일 수 있습니다.
- diff를 외부 API로 전송하므로, 사내 코드나 비밀정보가 포함된 저장소에서는 사용 정책을 먼저 확인하세요. 민감정보 검사는 패턴 기반이라 모든 비밀을 잡아내지는 못합니다.
- 긴 diff는 요약 과정에서 뒷부분이 생략되어, 생략된 변경은 설명에 반영되지 않을 수 있습니다.
- `--apply --yes`는 확인 없이 커밋하므로 자동화가 꼭 필요할 때만 쓰세요.
