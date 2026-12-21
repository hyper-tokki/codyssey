# 미션 4-3: 컴퓨터가 알아서 자기 상태를 점검하게 만들기

> **상태:** ✅ 완료
>
> [← 저장소 메인으로](../../README.md)

Python 표준 라이브러리만으로 CPU·메모리·디스크·네트워크·상위 프로세스·업타임을
수집하고, 임계값을 넘으면 경고하는 시스템 모니터입니다. Linux(`/proc`) 기준이며,
시스템 상태를 바꾸는 동작은 하지 않습니다(읽기 전용 수집 + 로그 기록만).

## 구조

```
04-3-system-monitor/
├── monitor/
│   ├── monitor.py    # 수집·경고·로그·로테이션 본체
│   └── config.json   # 임계값 등 설정 (코드와 분리)
├── examples/
│   ├── config.low-threshold.json  # 경고 테스트용 낮은 임계값 설정
│   ├── crontab.example            # cron 5분 간격 예시 (자동 등록 안 함)
│   ├── system-monitor.service     # systemd service 예시 (자동 등록 안 함)
│   └── system-monitor.timer       # systemd timer 예시 (5분 간격)
├── logs/
│   └── monitor.log   # 실행마다 타임스탬프 한 줄 기록 (자동 생성)
└── docs/
    ├── learning-notes.md  # 수집 원리·임계값·로테이션 정리
    └── test-result.md     # 실제 실행 결과 캡처
```

## 실행 방법

```bash
cd missions/04-3-system-monitor

# 사람이 읽는 요약 (기본)
python3 monitor/monitor.py

# 기계 판독용 JSON
python3 monitor/monitor.py --json

# 다른 설정 파일 사용 (예: 경고 테스트용 낮은 임계값)
python3 monitor/monitor.py --config examples/config.low-threshold.json

# 로그를 남기지 않고 실행
python3 monitor/monitor.py --no-log
```

- 종료 코드: 정상 `0`, 임계값 초과 경고 시 `1`, 설정 파일 오류 시 `2`.
  cron/systemd가 실패로 감지해 알림에 연결할 수 있게 한 것입니다.
- 실행할 때마다 `logs/monitor.log`에 타임스탬프가 붙은 요약 한 줄이 쌓입니다.
  경고만 찾으려면 `grep status=warning logs/monitor.log`.

## 설정 (`monitor/config.json`)

| 항목 | 기본값 | 설명 |
| --- | --- | --- |
| `thresholds.cpu_percent` | 80 | CPU 사용률 경고 임계값(%) |
| `thresholds.memory_percent` | 85 | 메모리 사용률 경고 임계값(%) |
| `thresholds.disk_percent` | 90 | 디스크 사용률 경고 임계값(%) |
| `disk_paths` | `["/"]` | 점검할 디스크 경로 목록 (예: `["/", "/home"]`) |
| `cpu_sample_interval_sec` | 0.5 | CPU 사용률 샘플링 간격(초) |
| `top_process_count` | 5 | 상위 프로세스 표시 개수 (메모리 RSS 기준) |
| `log.file` | `logs/monitor.log` | 로그 파일 (미션 루트 기준 상대 경로 또는 절대 경로) |
| `log.max_bytes` | 1048576 (1 MiB) | 이 크기를 넘기면 로테이션 |
| `log.backup_count` | 5 | `monitor.log.1` ~ `.5`까지 보관, 그보다 오래된 것은 삭제 |

사용률이 임계값 **이상**이면 `[경고] ...` 메시지가 출력과 로그에 남습니다.

## 주기 실행 (예시만 제공, 실제 등록은 수동)

이 저장소의 예시 파일은 자동으로 등록되지 않습니다. 직접 확인한 뒤 골라서 등록하세요.

### cron (5분 간격)

`examples/crontab.example`의 경로를 본인 환경에 맞게 바꾼 뒤 `crontab -e`에
아래 한 줄을 추가합니다.

```cron
*/5 * * * * /usr/bin/python3 /home/YOUR_USER/workspace/codyssey/missions/04-3-system-monitor/monitor/monitor.py >> /home/YOUR_USER/workspace/codyssey/missions/04-3-system-monitor/logs/cron.out 2>&1
```

### systemd timer (5분 간격)

`examples/system-monitor.service`와 `examples/system-monitor.timer`의 경로를
바꾼 뒤 사용자 단위로 등록합니다.

```bash
mkdir -p ~/.config/systemd/user
cp examples/system-monitor.service examples/system-monitor.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now system-monitor.timer
systemctl --user list-timers system-monitor.timer   # 다음 실행 시각 확인
```

해제는 `systemctl --user disable --now system-monitor.timer` 후 파일 삭제입니다.
임계값 초과 시 서비스가 `failed`가 되므로
`journalctl --user -u system-monitor.service`로 경고 이력을 볼 수 있습니다.

## 스크린샷

실제 실행한 터미널 출력입니다. 이 환경은 메모리 사용률이 실제로 기본
임계값(85%)을 넘어, 기본 설정 실행에서도 메모리 경고가 표시됩니다.

![기본 설정 실행](screenshots/monitor.svg)

낮은 임계값 설정(`examples/config.low-threshold.json`, 임계값 0%)으로
실행하면 CPU·메모리·디스크 모두 경고가 발생합니다.

![낮은 임계값 경고](screenshots/warning.svg)

## 수집 항목

| 항목 | 출처 | 비고 |
| --- | --- | --- |
| CPU 사용률 | `/proc/stat` 두 번 샘플링 | 구간 델타로 계산 |
| 메모리 사용률 | `/proc/meminfo` | `MemTotal - MemAvailable` 기준 |
| 디스크 사용률 | `shutil.disk_usage()` | 설정한 경로별 |
| 네트워크 상태 | `/proc/net/tcp{,6}`, `udp{,6}` | 소켓 수 + TCP 상태별 개수 |
| 상위 프로세스 5개 | `/proc/<pid>/stat` 스캔 | RSS 기준, CPU% 참고값 포함 |
| 업타임 | `/proc/uptime` | 부팅 후 경과 시간 |

한 항목 수집에 실패해도 전체가 멈추지 않고 해당 항목에 `수집 실패`로 표시됩니다.
자세한 원리는 [docs/learning-notes.md](docs/learning-notes.md),
실제 실행 결과는 [docs/test-result.md](docs/test-result.md)를 참고하세요.
