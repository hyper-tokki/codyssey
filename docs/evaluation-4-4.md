# 미션 4-4 평가 요청 설명 (제출용 초안)

## 미션 개요
디스크 사용 급증(로그 폭증) 장애를 임시 디렉터리 안에서 안전하게 재현하고, 가설 → 증거 수집 → 원인 확정 → 조치 → 정상화 확인 → 재발 방지까지 수행한 기록입니다. 폴더: `missions/04-4-troubleshooting/`. 실제 장애가 아닌 학습용 재현이며 시스템 설정은 변경하지 않았습니다.

## 수행 내용 (2026-12-21 실제 실행)
- 재현: /tmp/codyssey-04-4-incident에 로그 96MiB 생성. 재현 폴더 97M, /tmp 사용률 33%에서 51%로 상승
- 진단: diagnose.sh로 uptime·free·df·du·ps·ss 증거 수집. load average는 1.71로 CPU 가설 배제 등 가설별 검증 기록
- 원인: 로그 로테이션 꺼짐(log_rotation=off) + DEBUG 레벨 장황한 재시도 로그 누적
- 조치: tar.gz 압축 백업 334K 생성, 무결성·목록·체크섬 검증 후 원본 삭제, 설정 수정(INFO, 로테이션 on, 10MB·7일 보관). 조치 후 폴더 352K로 감소
- 재발 방지: 미션 4-3 모니터의 디스크·로그 크기 임계 알림 연계, logrotate 적용안
- 안전장치: /tmp 아래 이름에 codyssey-04-4 포함 경로만 허용, 마커 파일 없는 폴더는 건드리지 않음, 총 128MiB 상한, 심볼릭 링크·.. 경로 거부(실제 거부 확인)

## 산출물
docs/incident-report.md(postmortem: 타임라인, 명령 출력, 배제된 가설, 원인·조치, 배운 점), scripts/reproduce.sh, scripts/diagnose.sh, 학습 노트.

## 실행/검증
`./scripts/reproduce.sh reproduce`, `./scripts/diagnose.sh`, `./scripts/reproduce.sh clean`으로 재현과 정리를 반복할 수 있습니다.

## 배운 점
재부팅 전에 증거를 수집하고 가설을 하나씩 배제하는 진단 순서, 백업 검증 후 삭제하는 조치 순서의 중요성을 배웠습니다.

## 남은 것
실제 운영 환경 장애 경험은 아니므로, 실서버에서는 같은 절차를 적용해 봐야 합니다.
