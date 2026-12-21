# 장애 보고서 (Postmortem): 로그 폭증으로 인한 디스크 사용 급증

> **정직한 전제**: 이 장애는 실제 운영 장애가 아니라, 미션 4-4 학습을 위해
> 2026-12-21에 임시 디렉터리(`/tmp/codyssey-04-4-incident`) 안에서 **의도적으로 재현한** 장애입니다.
> 시스템 설정은 변경하지 않았고, 생성량은 96MiB로 제한했으며, 종료 후 임시 파일은 모두 정리했습니다.
> 아래 명령 출력은 그날 실제로 실행해 얻은 값입니다.

## 요약

| 항목 | 내용 |
| --- | --- |
| 날짜 | 2026-12-21 19:41 KST |
| 증상 | `/tmp` 사용률 33% → 51% 급증, 재현 폴더 97M |
| 최종 원인 | 로그 로테이션 꺼짐(`log_rotation=off`) + DEBUG 레벨 장황한 재시도 로그 누적 |
| 조치 | 압축 백업(334K) 검증 후 원본 로그 삭제, 설정 수정(INFO·로테이션 on) |
| 정상화 | 폴더 97M → 352K, load·swap 안정 유지 |
| 영향 범위 | 임시 폴더뿐. 실제 서비스·시스템 영향 없음 |

## 타임라인 (2026-12-21, KST)

| 시각 | 단계 | 내용 |
| --- | --- | --- |
| 19:41:20 | 기준선 측정 | `uptime`, `free -h`, `df -h /tmp` 기록 |
| 19:41:20 | 장애 재현 | `reproduce.sh reproduce` — app.log 64M + error.log 32M 생성 |
| 19:41:20 | 증상·진단 | `diagnose.sh`로 CPU/메모리/디스크/프로세스/네트워크 증거 수집 |
| 19:41:24 | 조치 | 압축 백업 → 검증 → 원본 삭제 → 설정 수정 |
| 19:41:26 | 정상화 확인 | `du` 352K, `df`·`free`·`uptime` 재확인 |
| 19:41:29 | 정리 | `reproduce.sh clean`, 폴더 삭제 확인 |

## 1. 기준선과 증상

재현 전 기준선:

```text
$ uptime; nproc; free -h; df -h /tmp
 10:41:20 up 30 min,  0 user,  load average: 1.71, 0.95, 0.73
nproc=4
               total        used        free      shared  buff/cache   available
Mem:           7.8Gi       7.3Gi       247Mi       210Mi       750Mi       533Mi
Swap:          1.0Gi       478Mi       545Mi
Filesystem      Size  Used Avail Use% Mounted on
tmpfs           512M  165M  348M  33% /tmp
```

재현 직후 증상 — `/tmp` 사용량이 정확히 로그 크기만큼(165M → 261M, +96M) 늘었습니다:

```text
$ ./scripts/reproduce.sh reproduce
재현 완료: /tmp/codyssey-04-4-incident
== df -h /tmp/codyssey-04-4-incident ==
Filesystem      Size  Used Avail Use% Mounted on
tmpfs           512M  261M  252M  51% /tmp
== du -sh /tmp/codyssey-04-4-incident ==
97M	/tmp/codyssey-04-4-incident
== 가장 큰 파일 (du -ah | sort -hr | head) ==
97M	/tmp/codyssey-04-4-incident
96M	/tmp/codyssey-04-4-incident/logs
64M	/tmp/codyssey-04-4-incident/logs/app.log
32M	/tmp/codyssey-04-4-incident/logs/error.log
4.0K	/tmp/codyssey-04-4-incident/data/readme.txt
```

```text
$ ls -lh logs/ && tail -n 2 logs/app.log && cat config/app.conf
total 96M
-rw-rw---- 1 root root 64M Dec 21 10:41 app.log
-rw-rw---- 1 root root 32M Dec 21 10:41 error.log
2026-12-21T19:40:00+09:00 DEBUG app.worker retry queue poll ok, payload dump follows (verbose)
2026-12-21T19:40:00+09:00 DEBUG app.worker retry queue poll ok, payload dump follows (verbose)
# 재현용 앱 설정 (시스템 설정 아님)
log_level=DEBUG
log_file=logs/app.log
log_rotation=off
log_max_size_mb=0
retry_logging=verbose
```

## 2. 가설과 우선순위

증상(디스크 급증)과의 거리와 확인 비용이 낮은 순서로 세웠습니다.

| 순위 | 가설 | 확인 명령 | 판정 |
| --- | --- | --- | --- |
| 1 | 디스크: 특정 파일/폴더가 공간을 먹음 | `df -h`, `du -ah \| sort -hr` | **확정** — logs 96M이 증가분과 일치 |
| 2 | 설정: 로테이션·로그 레벨 문제 | `cat config/app.conf` | **근본 원인** — rotation off + DEBUG |
| 3 | 프로세스: 폭주 프로세스가 계속 씀 | `ps --sort=-%cpu` | 배제 — 지속 폭주 프로세스 없음 |
| 4 | CPU 포화 | `uptime`, `nproc` | 배제 — load 1.71 < 코어 4 |
| 5 | 메모리 부족·스왑 thrashing | `free -h` | 배제 — swap 불변 (아래 설명) |
| 6 | 네트워크 포화/연결 폭증 | `ss -s` | 배제 — established 2개뿐 |

## 3. 진단 증거 (`./scripts/diagnose.sh` 실제 출력 발췌)

```text
===== 시각 / 부하 (uptime, nproc) =====
2026-12-21 19:41:20 KST
 10:41:20 up 30 min,  0 user,  load average: 1.71, 0.95, 0.73
CPU 코어 수: 4

===== 메모리 (free -h) =====
               total        used        free      shared  buff/cache   available
Mem:           7.8Gi       7.4Gi       140Mi       306Mi       846Mi       426Mi
Swap:          1.0Gi       478Mi       545Mi

===== 디스크 (df -h) =====
Filesystem      Size  Used Avail Use% Mounted on
overlay         7.5G  114M  7.4G   2% /
tmpfs           512M  261M  252M  51% /tmp

===== CPU 상위 프로세스 (ps) =====
    PID    PPID %CPU %MEM     ELAPSED COMMAND
   8724    8722 13.8  0.7       00:08 pip
    706       0  9.4  6.1       30:19 hatch
   1648       0  0.2  0.1       29:55 hatch-execd

===== 네트워크 소켓 요약 (ss -s) =====
Total: 990
TCP:   45 (estab 2, closed 42, orphaned 0, timewait 0)
```

### 배제된 가설과 이유

- **CPU 포화 배제**: load average 1.71은 코어 4개 기준 포화(4.0 이상 지속)와 거리가 멉니다.
  상위 프로세스 `pip` 13.8%는 실행 8초짜리 일시 작업이라 장애 원인으로 보기 어렵고,
  모르는 프로세스를 함부로 죽이지 않는 것이 원칙입니다.
- **메모리 부족 배제 (단, 함정 주의)**: `available`이 533Mi → 426Mi로 줄고 `shared`가
  210Mi → 306Mi로 늘었지만, 이는 `/tmp`가 tmpfs(메모리 기반 파일시스템)라
  로그 파일이 메모리를 차지한 **디스크 문제의 그림자**입니다. swap 사용량이 478Mi로
  변하지 않아 실제 메모리 압박(thrashing)은 아니었습니다.
- **네트워크 배제**: established 연결 2개, 소켓 폭증 없음.
- **프로세스 폭주 배제**: 로그를 계속 쓰는 지속 프로세스가 보이지 않았고,
  파일 크기는 재현 시점에 고정돼 있었습니다.

### 원인 확정

`df` 증가분(+96M) = `du`로 찾은 logs 폴더(96M)로 정확히 일치하고,
설정 파일에서 `log_rotation=off`, `log_max_size_mb=0`, `log_level=DEBUG`,
`retry_logging=verbose`를 확인했습니다.
**원인: 로테이션 없이 DEBUG 레벨의 장황한 재시도 로그가 무한히 쌓이는 설정.**

## 4. 조치 (백업 후 정리)

지우기 전에 반드시 백업하고, 백업이 열리는지 검증한 뒤에만 원본을 지웠습니다.

```text
$ tar -czf backup/logs-20261221.tar.gz logs/app.log logs/error.log
$ gzip -t backup/logs-20261221.tar.gz && echo 무결성 OK
무결성 OK
$ tar -tzf backup/logs-20261221.tar.gz
logs/app.log
logs/error.log
$ sha256sum backup/logs-20261221.tar.gz
b032eba2b5cff43267431ff855fcc48cac73d79cacc468a075dbc12ceea6a990  backup/logs-20261221.tar.gz
$ ls -lh backup/
total 336K
-rw-rw---- 1 root root 334K Dec 21 10:41 logs-20261221.tar.gz
$ rm logs/app.log logs/error.log   # 백업 검증 후에만 삭제
```

반복 패턴 로그라 96M → 334K로 약 1/287까지 압축됐습니다.
이어서 임시 폴더 안 설정만 수정했습니다(시스템 설정 아님):

```ini
log_level=INFO
log_file=logs/app.log
log_rotation=on
log_max_size_mb=10
log_retention_days=7
retry_logging=summary
```

## 5. 정상화 확인

```text
$ du -sh /tmp/codyssey-04-4-incident && du -ah /tmp/codyssey-04-4-incident | sort -hr | head
352K	/tmp/codyssey-04-4-incident
336K	/tmp/codyssey-04-4-incident/backup/logs-20261221.tar.gz
4.0K	/tmp/codyssey-04-4-incident/logs/app.log

$ df -h /tmp; free -h; uptime
Filesystem      Size  Used Avail Use% Mounted on
tmpfs           512M  196M  317M  39% /tmp
               total        used        free      shared  buff/cache   available
Mem:           7.8Gi       7.4Gi       169Mi       243Mi       772Mi       445Mi
Swap:          1.0Gi       476Mi       545Mi
 10:41:26 up 30 min,  0 user,  load average: 1.65, 0.95, 0.73
```

- 폴더 사용량 **97M → 352K** (백업 포함, 약 99.6% 감소) — 핵심 정상화 지표
- `/tmp` 사용률 51% → 39%. 재현 전 33%로 완전히 돌아가지 않은 것은 `/tmp`를
  다른 작업과 공유하기 때문이며, 우리 폴더 기여분은 `du`로 제거가 확인됐습니다.
  공유 자원은 `df`(전체)와 `du`(내 몫)를 함께 봐야 한다는 교훈입니다.
- load·swap 안정 유지, 새 `app.log`에 INFO 시작 로그가 정상 기록됨.

마지막으로 `./scripts/reproduce.sh clean`으로 임시 폴더를 삭제하고
`ls: cannot access '/tmp/codyssey-04-4-incident'`로 정리 완료를 확인했습니다.

## 6. 재발 방지

1. **미션 4-3 모니터 연계**: 디스크 사용률 임계 알림(예: 70% 경고 / 85% 심각),
   주요 로그 파일 크기·폴더별 `du` 증가율 감시를 추가하면 폭증을 초기에 잡을 수 있습니다.
   이번 사례처럼 사용률이 짧은 시간에 18%p 오르는 패턴은 증가율 알림이 특히 효과적입니다.
2. **로그 로테이션 적용안** (예시이며, 이번 미션에서 시스템에 적용하지는 않았습니다):

   ```text
   /var/log/myapp/*.log {
       daily
       rotate 7
       maxsize 10M
       compress
       missingok
       notifempty
       copytruncate
   }
   ```

3. **운영 로그 레벨은 INFO 기본**, DEBUG는 문제 해결 시에만 켜고 자동으로 끄기.
4. **보관 정책 명문화**: 크기 상한(10MB) + 보관 기간(7일) + 압축을 세트로 설정.

## 7. 배운 점

- 증상을 숫자로 먼저 고정하면(33% → 51%, +96M) 가설 검증이 빨라집니다.
- `df`는 "어느 파일시스템이", `du -ah | sort -hr`는 "어느 파일이"를 답합니다. 둘을 짝으로 써야 합니다.
- tmpfs에서는 디스크 문제가 메모리 지표에도 나타납니다. swap 불변 같은 반대 증거로 가려내야 합니다.
- 삭제는 백업 → 무결성 검증 → 삭제 순서가 안전합니다. 압축만으로 96M가 334K가 됐습니다.
- 모르는 프로세스는 죽이지 않고, 공유 자원은 내 기여분(`du`)으로 정상화를 판단합니다.
