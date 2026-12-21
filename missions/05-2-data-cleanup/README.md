# 미션 5-2: 저장소가 오래된 데이터를 알아서 비우게 만들기

> **상태:** ✅ 완료 · 테스트 10개 통과
>
> [← 저장소 메인으로](../../README.md)

보관 기간을 초과한 오래된 파일을 찾아 삭제·아카이브·압축하는 Python 도구입니다.
Python 3.10 이상, 표준 라이브러리만 사용합니다.

**기본 동작은 dry-run입니다.** 옵션을 붙이지 않으면 대상 목록·개수·총 용량만
출력하고 실제로는 아무것도 삭제하거나 이동하지 않습니다. 실제로 처리하려면
`--execute`를 명시해야 하며, 그 경우에도 처리 전에 백업 zip을 먼저 만듭니다.

## 구조

```
05-2-data-cleanup/
├── data_cleanup/
│   ├── cleanup.py      # 정리 도구 진입점
│   ├── config.json     # 대상 디렉터리, 보관 기간, 처리 방식 설정
│   └── logs/           # 실행 로그 (.gitkeep만 커밋, 실제 로그는 .gitignore)
├── make_samples.py     # 오래된/새 파일 혼합 샘플 생성 (mtime 조작)
├── tests/
│   └── test_cleanup.py # unittest 테스트
├── docs/
│   ├── test-result.md  # 실제 샘플 실행 출력 기록
│   └── learning-notes.md
└── .gitignore          # sample_data/, archive/, backups/, 로그 제외
```

## 실행 방법

미션 루트(`05-2-data-cleanup/`)에서 실행합니다.

```bash
# 1) 샘플 데이터 생성 (오래된 파일 3개 + 새 파일 + 숨김 파일 + 심볼릭 링크)
python3 make_samples.py

# 2) dry-run (기본): 대상 목록/개수/총 용량만 출력, 실제 삭제 없음
python3 data_cleanup/cleanup.py

# 3) 실제 실행: 백업 zip을 먼저 만들고 archive 방식으로 이동
python3 data_cleanup/cleanup.py --execute
```

CLI 옵션으로 설정을 덮어쓸 수 있습니다.

```bash
# 삭제 방식으로, 보관 기간 7일 기준 실제 실행
python3 data_cleanup/cleanup.py --mode delete --retention-days 7 --execute

# zip으로 압축한 뒤 원본 삭제
python3 data_cleanup/cleanup.py --mode compress --execute

# 다른 디렉터리를 대상으로, 숨김 파일까지 포함해 dry-run
python3 data_cleanup/cleanup.py --target ~/Downloads --include-hidden
```

| 옵션 | 설명 |
| --- | --- |
| `--config PATH` | 설정 파일 경로 (기본 `data_cleanup/config.json`) |
| `--target DIR` | 대상 디렉터리 |
| `--retention-days N` | 보관 기간(일). mtime이 이 기간을 초과한 파일만 대상 |
| `--mode delete\|archive\|compress` | 처리 방식 |
| `--archive-dir DIR` | archive/compress 결과 디렉터리 |
| `--backup-dir DIR` | 실행 전 백업 zip 저장 디렉터리 |
| `--log-dir DIR` | 로그 파일 저장 디렉터리 |
| `--include-hidden` | 숨김 파일도 대상에 포함 (기본 제외) |
| `--execute` | 실제로 처리. 없으면 dry-run |

처리 방식 세 가지:

- `delete`: 대상 파일을 삭제합니다.
- `archive`: 아카이브 디렉터리로 이동하되 상대 경로를 유지합니다.
  (예: `sample_data/old_logs/app.log` → `archive/old_logs/app.log`)
  같은 이름이 이미 있으면 `_1`, `_2` 접미사를 붙여 덮어쓰지 않습니다.
- `compress`: 대상 파일들을 하나의 zip으로 압축한 뒤 원본을 삭제합니다.
  압축에 실패한 파일은 원본을 지우지 않습니다.

실행 결과는 콘솔 요약(성공/실패 개수, 확보 용량)과 함께
`data_cleanup/logs/cleanup_YYYYMMDD_HHMMSS.log`에 대상·결과·시각이 기록됩니다.
건별 오류(권한 등)가 나도 기록만 하고 나머지 처리를 계속 진행합니다.

## config.json 설명

```json
{
  "target_dir": "../sample_data",
  "retention_days": 30,
  "mode": "archive",
  "archive_dir": "../archive",
  "backup_dir": "../backups",
  "log_dir": "./logs",
  "include_hidden": false
}
```

| 키 | 설명 |
| --- | --- |
| `target_dir` | 정리 대상 디렉터리 |
| `retention_days` | 보관 기간(일). mtime 기준 초과 파일만 대상 |
| `mode` | `delete` / `archive` / `compress` 중 하나 |
| `archive_dir` | archive 이동·compress zip 저장 위치 |
| `backup_dir` | 실행 전 백업 zip 저장 위치 |
| `log_dir` | 로그 파일 저장 위치 |
| `include_hidden` | 숨김 파일 포함 여부 |

설정 파일 안의 상대 경로는 **설정 파일이 있는 디렉터리**(`data_cleanup/`)를
기준으로 해석합니다. 그래서 위 예시의 `../sample_data`는 미션 루트의
`sample_data/`를 가리킵니다. CLI 옵션으로 준 경로는 현재 작업 디렉터리 기준이며,
CLI 옵션이 설정 파일 값보다 우선합니다.

## 안전장치

자동 삭제 도구는 잘못 돌면 되돌릴 수 없으므로 여러 겹의 안전장치를 둡니다.

1. **기본 dry-run**: `--execute` 없이는 절대 삭제·이동하지 않습니다.
2. **실행 전 백업**: `--execute` 시 대상 파일 전체를 상대 경로를 유지한
   백업 zip으로 먼저 묶고 그 경로를 출력합니다. 백업에 실패하면 아무것도
   처리하지 않고 중단합니다.
3. **위험한 대상 거부**: 대상 디렉터리가 `/`(루트), 홈 디렉터리 자체, 또는
   시스템 디렉터리(`/etc`, `/usr`, `/bin`, `/sbin`, `/var`, `/System`,
   `/Library`, `/proc`, `/sys`, `/dev`, `/boot`)나 그 하위이면 명확한 오류
   메시지와 함께 거부합니다(종료 코드 2).
4. **자기 자신 제외**: 백업·아카이브·로그 디렉터리가 대상 안에 있어도
   그 안의 파일은 정리 대상에서 제외합니다.
5. **건별 오류 격리**: 파일 하나가 실패해도 기록 후 계속 진행하고, 최종
   요약에 성공/실패 개수와 확보 용량을 출력합니다. 실패가 있으면 종료 코드 1.

## 정책: 심볼릭 링크와 숨김 파일

- **심볼릭 링크는 따라가지 않고 기본 제외합니다.** 링크가 가리키는 원본이
  대상 디렉터리 밖에 있을 수 있는데, 링크를 따라가 삭제하면 의도하지 않은
  파일이 사라질 수 있기 때문입니다. 링크 디렉터리 안으로도 내려가지 않습니다.
- **숨김 파일은 기본 제외합니다.** 이름이 `.`으로 시작하는 파일·디렉터리
  (예: `.hidden_old.txt`, `.git/`)는 설정 파일이나 프로그램 상태일 가능성이
  높아 함부로 지우지 않습니다. 정말 포함하려면 `--include-hidden` 옵션을
  명시하세요.

## cron으로 주기 실행하기

매일 새벽에 자동으로 돌리려면 `crontab -e`에 아래처럼 등록합니다.
경로는 실제 미션 위치에 맞게 바꾸세요.

```cron
# 매일 03:30에 dry-run 결과를 로그로 남겨 확인 (삭제 없음)
30 3 * * * cd /path/to/05-2-data-cleanup && /usr/bin/python3 data_cleanup/cleanup.py >> data_cleanup/logs/cron.log 2>&1

# 매주 월요일 04:00에 실제 실행 (archive 방식, 백업 zip 자동 생성)
0 4 * * 1 cd /path/to/05-2-data-cleanup && /usr/bin/python3 data_cleanup/cleanup.py --execute >> data_cleanup/logs/cron.log 2>&1
```

처음에는 dry-run 줄만 등록해 며칠간 대상 목록이 예상과 같은지 확인한 뒤,
`--execute` 줄을 켜는 것을 권장합니다.

## 테스트 실행 방법

```bash
python3 -m unittest discover -s tests -v
```

임시 디렉터리에서 dry-run 무삭제, 오래된 파일만 대상 선정, 안전 검사 거부
(`/`, 홈, 시스템 디렉터리), `--execute` 시 백업 zip 생성, archive 이동,
delete/compress, 숨김·심볼릭 링크 정책 등을 검증합니다.
실제 샘플 실행 출력은 [docs/test-result.md](docs/test-result.md)에 기록했습니다.

## 스크린샷

샘플 생성 후 dry-run (대상 3개, 실제 삭제/이동 없음):

![dry-run 실행 화면](screenshots/dry-run.svg)

`--execute` 실제 실행 (백업 zip 생성 후 archive 이동, 성공 3개):

![execute 실행 화면](screenshots/execute.svg)
