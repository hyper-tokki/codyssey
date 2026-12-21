# 미션 4-3 평가 요청 설명 (제출용 초안)

## 미션 개요
Python 표준 라이브러리만으로 CPU·메모리·디스크·네트워크·상위 프로세스·업타임을 수집하고 임계값 초과 시 경고하는 시스템 모니터입니다. 폴더: `missions/04-3-system-monitor/`. 읽기 전용 수집과 로그 기록만 합니다.

## 구현 내용
- 수집: CPU(/proc/stat 두 번 샘플링), 메모리(/proc/meminfo), 디스크(shutil.disk_usage), 네트워크 소켓(/proc/net), 상위 프로세스 5개(RSS 기준), 업타임
- 임계값 config.json 분리: CPU 80%, 메모리 85%, 디스크 90%. 이상이면 경고 출력과 로그 기록
- 종료 코드: 정상 0, 경고 1, 설정 오류 2로 cron/systemd 알림 연계 가능
- 실행마다 logs/monitor.log에 타임스탬프 한 줄 기록, 크기 기준 로테이션(1MiB, 백업 5개)
- 사람용 요약과 --json 기계 판독 출력 지원, 한 항목 수집 실패 시 전체를 멈추지 않고 해당 항목만 실패 표시
- cron 5분 간격과 systemd timer 예시 제공(자동 등록 안 함)

## 실행/검증
`python3 monitor/monitor.py`, `--json`, `--config examples/config.low-threshold.json`. 실제 실행 기록(docs/test-result.md)에서 메모리 94.0%로 임계값 85% 경고와 종료 코드 1을 확인했고, 낮은 임계값 설정으로 CPU·메모리·디스크 세 경고 발생, 로그 로테이션, 없는 디스크 경로의 graceful 처리를 검증했습니다.

## 배운 점
/proc를 직접 읽는 수집 원리, 임계값과 종료 코드 설계가 자동화 알림의 핵심이라는 것을 배웠습니다.

## 남은 것
cron/systemd 실제 등록은 본인 환경에 맞게 수동으로 해야 합니다.
