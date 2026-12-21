#!/usr/bin/env bash
# 미션 4-4: 읽기 전용 진단 수집. 아무것도 바꾸지 않는다.
# 사용법: ./scripts/diagnose.sh [대상디렉터리]
set -uo pipefail

TARGET="${1:-${TMPDIR:-/tmp}/codyssey-04-4-incident}"

echo "===== 시각 / 부하 (uptime, nproc) ====="
TZ=Asia/Seoul date '+%Y-%m-%d %H:%M:%S %Z'
uptime
echo "CPU 코어 수: $(nproc)"

echo
echo "===== 메모리 (free -h) ====="
free -h

echo
echo "===== 디스크 (df -h) ====="
df -h / /tmp "$TARGET" 2>/dev/null || df -h / /tmp

if [ -d "$TARGET" ]; then
  echo
  echo "===== 대상 폴더 사용량 (du) ====="
  du -sh "$TARGET"
  du -ah "$TARGET" | sort -hr | head -n 10
fi

echo
echo "===== CPU 상위 프로세스 (ps) ====="
ps -eo pid,ppid,%cpu,%mem,etime,comm --sort=-%cpu | head -n 8

echo
echo "===== 메모리 상위 프로세스 (ps) ====="
ps -eo pid,ppid,%cpu,%mem,etime,comm --sort=-%mem | head -n 8

echo
echo "===== 네트워크 소켓 요약 (ss -s) ====="
ss -s 2>/dev/null | head -n 6 || echo "ss 사용 불가"
