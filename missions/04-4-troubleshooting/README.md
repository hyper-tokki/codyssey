# 미션 4-4: 컴퓨터가 갑자기 느려지거나 멈췄을 때 원인 찾아 고치기

> **상태:** ✅ 완료 · 장애 재현·진단 보고서
>
> [← 저장소 메인으로](../../README.md)

디스크 사용 급증(로그 폭증) 장애를 **임시 디렉터리 안에서만 안전하게 재현**하고,
가설 → 증거 수집 → 원인 확정 → 조치 → 정상화 확인 → 재발 방지까지 실제로 수행한 기록입니다.
실제 장애가 아니라 학습용으로 재현한 장애이며, 시스템 설정은 변경하지 않았습니다.

상세 기록: [docs/incident-report.md](docs/incident-report.md) (postmortem) ·
방법론 정리: [docs/learning-notes.md](docs/learning-notes.md)

## 구조

```text
04-4-troubleshooting/
├── scripts/
│   ├── reproduce.sh   # 장애 재현 / 상태 확인 / 정리 (안전 검사 포함)
│   └── diagnose.sh    # 읽기 전용 진단 수집 (uptime·free·df·du·ps·ss)
└── docs/
    ├── incident-report.md  # 타임라인·실제 명령 출력·원인·조치·배운 점
    └── learning-notes.md   # 가설-검증 진단 방법론
```

## 실행 방법

```bash
cd missions/04-4-troubleshooting

./scripts/reproduce.sh reproduce   # /tmp/codyssey-04-4-incident 에 로그 96MiB 생성
./scripts/diagnose.sh              # 진단 증거 수집 (읽기 전용)
./scripts/reproduce.sh status      # df/du로 증상 확인
./scripts/reproduce.sh clean       # 재현 폴더만 삭제하고 정리
```

크기 조절: `APP_MB=32 ERROR_MB=16 ./scripts/reproduce.sh reproduce` (총합 128MiB 상한)

## 안전장치

- 대상은 `/tmp` 아래이면서 이름에 `codyssey-04-4`가 포함된 경로만 허용합니다.
  `/etc` 같은 경로, `..` 포함 경로, 심볼릭 링크는 거부합니다(실제로 거부 확인 완료).
- 마커 파일(`.codyssey-04-4-marker`)이 없는 기존 폴더는 건드리지 않고, `clean`도 마커가 있을 때만 지웁니다.
- 총 생성량은 최대 128MiB로 제한하고, `/tmp` 여유 공간이 부족하면 시작하지 않습니다.
- sparse 파일이 아닌 실제 데이터를 써서 `du`로 사용량이 그대로 보입니다.

## 수행 결과 요약 (2026-12-21 실제 실행)

| 지표 | 재현 전 | 장애 상태 | 조치 후 |
| --- | --- | --- | --- |
| 재현 폴더 `du -sh` | 없음 | **97M** (logs 96M) | **352K** (백업 포함) |
| `/tmp` 사용률 (`df`) | 33% (165M) | **51% (261M)** | 39% (196M)* |
| 로그 원본 | — | app.log 64M + error.log 32M | 압축 백업 334K로 보관 후 삭제 |
| load average | 1.71 | 1.71 (코어 4개) | 1.65 |

\* `/tmp`는 다른 작업과 공유되는 공간이라 조치 후에도 재현 전 수치와 정확히 같지 않습니다.
우리 폴더 기여분은 `du` 기준 97M → 352K로 제거됐습니다.

- **원인**: 로그 로테이션 꺼짐(`log_rotation=off`) + DEBUG 레벨의 장황한 재시도 로그가 쌓임
- **조치**: `tar.gz` 압축 백업(334K) → 무결성·목록·체크섬 검증 → 원본 삭제 → 설정 수정(INFO, 로테이션 on, 10MB·7일 보관)
- **재발 방지**: 미션 4-3 모니터에 디스크 사용률·로그 크기 임계 알림 연계, logrotate 적용안 (보고서 참고)
- **정리**: `reproduce.sh clean`으로 임시 폴더 삭제 완료 확인

## 테스트 방법

```bash
./scripts/reproduce.sh reproduce   # 장애 재현
./scripts/diagnose.sh              # 진단 증거 수집
./scripts/reproduce.sh clean       # 정리 후 정상화 확인
```
