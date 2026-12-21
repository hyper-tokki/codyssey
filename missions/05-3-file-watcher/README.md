# 미션 5-3 · 파일이 언제 어떻게 바뀌었는지 기록하는 작은 프로그램 만들기

> **상태:** ✅ 완료 · 테스트 13개 통과
>
> [← 저장소 메인으로](../../README.md)

폴더를 지켜보다가 파일이 **언제, 어떻게** 바뀌었는지(생성/수정/삭제/이름변경)
기록하는 작은 프로그램입니다. Python 3.10+ 표준 라이브러리만 사용하며,
watchdog 같은 외부 라이브러리 없이 **폴링(polling)** 방식으로 동작합니다.
파일 내용은 저장하지 않고 시각·종류·경로·크기·해시 같은 메타데이터만 남깁니다.

## 구조

```
05-3-file-watcher/
├── file_watcher/
│   ├── watcher.py   # 폴링 감시 진입점 + 스냅샷 비교 + 디바운스 + CLI
│   ├── history.py   # 이력(JSONL) 저장/조회
│   └── data/        # 이력 파일이 쌓이는 곳 (history.jsonl, 커밋 제외)
├── tests/test_watcher.py
└── docs/
    ├── learning-notes.md  # 폴링 vs 이벤트, 해시, 디바운스 설명
    └── test-result.md     # 실제 실행 결과
```

## 실행 방법

미션 폴더(`05-3-file-watcher/`)에서 실행합니다.

### 감시 시작

```bash
python3 -m file_watcher.watcher watch ~/Documents
python3 -m file_watcher.watcher watch ./my-folder --hash --interval 0.5
```

- 시작 시점의 기존 파일은 기준점으로만 삼고 이벤트로 기록하지 않습니다.
- 종료는 `Ctrl+C` — 대기 중이던 이벤트까지 이력에 저장한 뒤 끝납니다.
- `/etc`, `/usr` 같은 시스템 폴더와 루트(`/`)는 감시를 거부합니다.

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `path` (인자) | — | 감시할 폴더 |
| `--recursive` / `--no-recursive` | 포함 | 하위 폴더까지 감시할지 |
| `--interval 초` | `1.0` | 폴링 간격. 짧을수록 빨리 감지하지만 CPU를 더 씀 |
| `--debounce 초` | `0.5` | 짧은 시간 반복되는 수정을 하나로 묶는 시간 |
| `--hash` | 끔 | sha256 해시로 실제 내용 변경 여부 구분(아래 참고) |
| `--history-file 경로` | `file_watcher/data/history.jsonl` | 이력 파일 위치 |
| `--duration 초` | 없음 | 지정한 시간만 감시하고 종료(데모/테스트용) |

### 이력 조회

```bash
python3 -m file_watcher.watcher history                      # 전체
python3 -m file_watcher.watcher history --file memo.txt      # 파일별
python3 -m file_watcher.watcher history --type modified      # 종류별
python3 -m file_watcher.watcher history --since 2026-12-21 --until 2026-12-22  # 기간별
python3 -m file_watcher.watcher history --file memo --type renamed --json
```

- `--file`: 경로에 문자열이 포함된 이벤트만(이름변경은 이전 경로도 검사).
- `--since` / `--until`: 날짜(`2026-12-21`) 또는 날짜+시각(ISO 8601).
  날짜만 주면 since는 그날 00:00, until은 그날 23:59:59로 봅니다.
- `--type`: `created` / `modified` / `deleted` / `renamed`.
- 필터는 조합할 수 있고(AND), `--json`이면 JSON 배열로 출력합니다.
- 이력은 파일에 남아 있어 프로그램을 재시작해도 조회할 수 있습니다.

## 동작 방식

1. `--interval`마다 폴더 스냅샷(상대 경로, 크기, 수정시각, inode,
   `--hash` 시 sha256)을 찍습니다.
2. 이전 스냅샷과 비교합니다.
   - 새로 생긴 파일 → `created`, 사라진 파일 → `deleted`
   - 크기/수정시각/해시가 바뀐 파일 → `modified`
   - 사라진 파일과 새로 생긴 파일이 같은 파일(inode, 또는 크기+해시 일치)이면
     삭제+생성이 아니라 `renamed` 하나로 기록합니다.
3. `--hash`를 켜면 변경 전/후 해시를 함께 기록하고, 수정시각만 바뀌고
   해시가 같으면(내용 동일) 수정 이벤트로 기록하지 않습니다.
4. 이벤트는 디바운스 시간만큼 조용해진 뒤 이력에 기록됩니다.
   에디터가 저장할 때처럼 수정이 연달아 일어나도 한 건으로 묶입니다.

## 이력 형식 (JSONL)

`file_watcher/data/history.jsonl`에 한 줄 = 이벤트 하나로 append 됩니다.
실제 이력 파일은 `.gitignore`로 커밋에서 제외됩니다.

```json
{"timestamp": "2026-12-21T19:41:02+09:00", "type": "created", "path": "memo.txt", "size": 12, "hash_after": "b94d27b9..."}
{"timestamp": "2026-12-21T19:41:05+09:00", "type": "renamed", "path": "note.txt", "size": 12, "old_path": "memo.txt", "hash_before": "b94d27b9...", "hash_after": "b94d27b9..."}
```

| 필드 | 설명 |
|---|---|
| `timestamp` | 이벤트 시각(ISO 8601, 시간대 포함) |
| `type` | `created` / `modified` / `deleted` / `renamed` |
| `path` | 감시 폴더 기준 상대 경로(renamed면 새 경로) |
| `old_path` | renamed일 때 이전 경로 |
| `size` | 파일 크기(바이트). deleted면 삭제 전 크기 |
| `hash_before` / `hash_after` | `--hash` 사용 시 변경 전/후 sha256 |

## 테스트

```bash
python3 -m unittest discover -s tests -v
```

스냅샷 비교로 생성/수정/삭제/이름변경 감지, 해시 동일 시 수정 아님,
디바운스 묶음, 이력 저장/조회 필터, 시스템 폴더 거부 등 13개 테스트가
임시 디렉터리에서 감시 루프 없이 실행됩니다.
실제 감시 시나리오 실행 결과는 [docs/test-result.md](docs/test-result.md) 참고.

## 스크린샷

파일 생성 → 수정 → 이름변경 → 삭제 시나리오를 감시한 뒤 이력을 조회한 화면
(created / modified / renamed / deleted 4건, 해시 포함):

![이력 조회 화면](screenshots/history.svg)
