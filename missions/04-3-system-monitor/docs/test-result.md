# 테스트 결과 (실제 실행 캡처)

아래 출력은 이 환경에서 실제로 실행해 캡처한 것이다. 수치는 실행 시점마다 달라진다.
타임스탬프는 시스템 로컬 시간대 기준이다(이 환경은 UTC).

## 1. 정상 config 실행 — `python3 monitor/monitor.py`

기본 임계값(CPU 80, 메모리 85, 디스크 90)으로 실행했다.
이 환경은 메모리 사용률이 실제로 85%를 넘어, 정상 config에서도 메모리 경고가
발생했고 종료 코드 1이 반환됐다. 경고 판정 자체가 동작함을 보여준다.

```text
$ python3 monitor/monitor.py
=== 시스템 상태 점검 (2026-12-21T10:41:28+00:00) ===
호스트: htch-runtime
CPU 사용률: 31.3% (코어 4개, 0.5초 샘플링)
메모리 사용률: 94.0% (7514.5 / 7997.8 MiB, 가용 483.3 MiB)
디스크(/) 사용률: 1.5% (0.11 / 7.5 GiB, 여유 7.38 GiB)
네트워크 소켓: 총 1개 (tcp=1, tcp6=0, udp=0, udp6=0)
  TCP 상태별: LISTEN=1
상위 프로세스 (메모리 RSS 기준):
  1. PID 706 hatch - RSS 489.9 MiB, CPU 40.0%, 누적 CPU 시간 173.58초
  2. PID 9012 python3 - RSS 14.3 MiB, CPU 2.0%, 누적 CPU 시간 0.06초
  3. PID 3345 python3 - RSS 10.2 MiB, CPU 0.0%, 누적 CPU 시간 0.26초
  4. PID 1648 hatch-execd - RSS 8.2 MiB, CPU 0.0%, 누적 CPU 시간 4.09초
  5. PID 1 systemd - RSS 7.0 MiB, CPU 0.0%, 누적 CPU 시간 0.42초
업타임: 0일 0시간 30분 56초 (1856.8초)
경고:
  [경고] 메모리 사용률 94.0%가 임계값 85% 이상입니다.
상태: warning
exit=1
```

## 2. JSON 출력 — `python3 monitor/monitor.py --json`

기계 판독용 JSON으로 같은 정보가 출력된다(`status`, `warnings` 포함).

```text
$ python3 monitor/monitor.py --json
{
  "timestamp": "2026-12-21T10:41:29+00:00",
  "hostname": "htch-runtime",
  "cpu": {
    "usage_percent": 21.1,
    "sample_interval_sec": 0.5,
    "cpu_count": 4
  },
  "memory": {
    "total_mb": 7997.8,
    "used_mb": 7510.4,
    "available_mb": 487.4,
    "usage_percent": 93.9
  },
  "disks": [
    {
      "path": "/",
      "total_gb": 7.5,
      "used_gb": 0.11,
      "free_gb": 7.38,
      "usage_percent": 1.5
    }
  ],
  "network": {
    "protocols": {
      "tcp": 1,
      "tcp6": 0,
      "udp": 0,
      "udp6": 0
    },
    "tcp_states": {
      "LISTEN": 1
    },
    "total_sockets": 1
  },
  "top_processes": [
    {
      "pid": 706,
      "name": "hatch",
      "rss_mb": 489.7,
      "cpu_percent": 28.0,
      "cpu_time_sec": 173.86
    },
    {
      "pid": 9038,
      "name": "python",
      "rss_mb": 231.6,
      "cpu_percent": null,
      "cpu_time_sec": 0.46
    },
    {
      "pid": 9030,
      "name": "python3",
      "rss_mb": 14.3,
      "cpu_percent": 0.0,
      "cpu_time_sec": 0.05
    },
    {
      "pid": 3345,
      "name": "python3",
      "rss_mb": 10.2,
      "cpu_percent": 0.0,
      "cpu_time_sec": 0.26
    },
    {
      "pid": 1648,
      "name": "hatch-execd",
      "rss_mb": 8.4,
      "cpu_percent": 0.0,
      "cpu_time_sec": 4.1
    }
  ],
  "uptime": {
    "seconds": 1857.9,
    "human": "0일 0시간 30분 57초"
  },
  "thresholds": {
    "cpu_percent": 80,
    "memory_percent": 85,
    "disk_percent": 90
  },
  "warnings": [
    "[경고] 메모리 사용률 93.9%가 임계값 85% 이상입니다."
  ],
  "status": "warning"
}
exit=1
```

## 3. 낮은 임계값 config 실행 — 경고 발생 확인

`examples/config.low-threshold.json`은 임계값을 모두 0으로 낮춘 설정이다.
CPU·메모리·디스크 세 항목 모두 경고가 발생하는 것을 확인했다.

```text
$ python3 monitor/monitor.py --config examples/config.low-threshold.json
=== 시스템 상태 점검 (2026-12-21T10:41:30+00:00) ===
호스트: htch-runtime
CPU 사용률: 19.3% (코어 4개, 0.5초 샘플링)
메모리 사용률: 92.6% (7404.1 / 7997.8 MiB, 가용 593.7 MiB)
디스크(/) 사용률: 1.5% (0.11 / 7.5 GiB, 여유 7.38 GiB)
네트워크 소켓: 총 1개 (tcp=1, tcp6=0, udp=0, udp6=0)
  TCP 상태별: LISTEN=1
상위 프로세스 (메모리 RSS 기준):
  1. PID 706 hatch - RSS 488.3 MiB, CPU 6.0%, 누적 CPU 시간 174.01초
  2. PID 9044 python3 - RSS 14.3 MiB, CPU 2.0%, 누적 CPU 시간 0.08초
  3. PID 3345 python3 - RSS 10.2 MiB, CPU 0.0%, 누적 CPU 시간 0.26초
  4. PID 1648 hatch-execd - RSS 8.4 MiB, CPU 0.0%, 누적 CPU 시간 4.11초
  5. PID 1 systemd - RSS 5.9 MiB, CPU 0.0%, 누적 CPU 시간 0.42초
업타임: 0일 0시간 30분 59초 (1859.0초)
경고:
  [경고] CPU 사용률 19.3%가 임계값 0% 이상입니다.
  [경고] 메모리 사용률 92.6%가 임계값 0% 이상입니다.
  [경고] 디스크(/) 사용률 1.5%가 임계값 0% 이상입니다.
상태: warning
exit=1
```

## 4. 로그 기록 — `logs/monitor.log`

위 실행들이 타임스탬프와 함께 한 줄씩 기록됐다.

```text
2026-12-21T10:41:25+00:00 status=warning cpu=33.2% memory=94.5% disk=[/:1.5%] sockets=1 uptime_sec=1853.7 warnings=[경고] 메모리 사용률 94.5%가 임계값 85% 이상입니다.
2026-12-21T10:41:28+00:00 status=warning cpu=31.3% memory=94.0% disk=[/:1.5%] sockets=1 uptime_sec=1856.8 warnings=[경고] 메모리 사용률 94.0%가 임계값 85% 이상입니다.
2026-12-21T10:41:29+00:00 status=warning cpu=21.1% memory=93.9% disk=[/:1.5%] sockets=1 uptime_sec=1857.9 warnings=[경고] 메모리 사용률 93.9%가 임계값 85% 이상입니다.
2026-12-21T10:41:30+00:00 status=warning cpu=19.3% memory=92.6% disk=[/:1.5%] sockets=1 uptime_sec=1859.0 warnings=[경고] CPU 사용률 19.3%가 임계값 0% 이상입니다. | [경고] 메모리 사용률 92.6%가 임계값 0% 이상입니다. | [경고] 디스크(/) 사용률 1.5%가 임계값 0% 이상입니다.
```

## 5. 로그 로테이션 검증

`max_bytes=300`, `backup_count=2`인 임시 설정으로 4회 실행했다.
한 줄이 약 212바이트라 매 실행마다 로테이션이 일어났고,
보관 개수 2개를 넘는 가장 오래된 로그는 삭제되어 파일이 3개만 남았다.

```text
$ ls /tmp/monitor-rotation-test/
monitor.log
monitor.log.1
monitor.log.2
```

## 6. 실패 항목 graceful 처리 검증

존재하지 않는 디스크 경로(`/nonexistent-path-xyz`)를 설정에 넣어도
전체 실행이 멈추지 않고 해당 항목만 `수집 실패`로 표시됐다.

```text
디스크(/nonexistent-path-xyz): 수집 실패 ([Errno 2] No such file or directory: '/nonexistent-path-xyz')
```

## 결론

- 일반 실행, `--json` 실행, 낮은 임계값 실행 모두 정상 동작했다.
- 임계값 초과 시 경고 메시지 출력 + 종료 코드 1 + 로그 기록이 확인됐다.
- 로그 로테이션(크기 초과 시 `.1`, `.2` 회전, 보관 개수 초과분 삭제)이 확인됐다.
- cron/systemd는 예시 파일만 제공했고 실제 등록은 하지 않았다.
