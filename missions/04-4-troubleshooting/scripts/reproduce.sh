#!/usr/bin/env bash
# 미션 4-4: 디스크 사용 급증(로그 폭증) 장애를 임시 디렉터리 안에서만 안전하게 재현한다.
#
# 사용법:
#   ./scripts/reproduce.sh [reproduce|status|clean] [대상디렉터리]
#
# 안전장치:
#   - 대상은 /tmp 아래이고 이름에 codyssey-04-4 가 포함된 경로만 허용한다.
#   - 심볼릭 링크, ".." 포함 경로, 마커 파일 없는 기존 비어 있지 않은 폴더는 거부한다.
#   - 총 생성량은 최대 128MiB로 제한하고, 여유 공간이 부족하면 시작하지 않는다.
#   - 시스템 설정은 건드리지 않는다. clean 은 마커가 있는 재현 폴더만 지운다.
set -euo pipefail

MODE="${1:-reproduce}"
TARGET="${2:-${TMPDIR:-/tmp}/codyssey-04-4-incident}"
APP_MB="${APP_MB:-64}"
ERROR_MB="${ERROR_MB:-32}"
MARKER=".codyssey-04-4-marker"

die() { echo "오류: $*" >&2; exit 1; }

validate_target() {
  case "$TARGET" in
    /tmp/*codyssey-04-4*) ;;
    *) die "대상은 /tmp 아래 codyssey-04-4 포함 경로만 허용됩니다: $TARGET" ;;
  esac
  case "$TARGET" in
    *".."*|"/"|"/tmp"|"/tmp/") die "위험한 경로입니다: $TARGET" ;;
  esac
  [ ! -L "$TARGET" ] || die "심볼릭 링크 대상은 거부합니다: $TARGET"
  # 기존 폴더가 비어 있지 않은데 우리 마커가 없으면 남의 폴더일 수 있어 거부
  if [ -d "$TARGET" ] && [ -n "$(ls -A "$TARGET" 2>/dev/null)" ] && [ ! -f "$TARGET/$MARKER" ]; then
    die "마커 파일이 없는 기존 폴더는 건드리지 않습니다: $TARGET"
  fi
}

check_sizes() {
  case "$APP_MB" in ''|*[!0-9]*) die "APP_MB는 정수여야 합니다" ;; esac
  case "$ERROR_MB" in ''|*[!0-9]*) die "ERROR_MB는 정수여야 합니다" ;; esac
  local total=$((APP_MB + ERROR_MB))
  [ "$total" -ge 1 ] && [ "$total" -le 128 ] || die "총 생성량은 1~128MiB여야 합니다 (현재 ${total}MiB)"
  # 여유 공간이 (생성량 + 64MiB)보다 적으면 중단해 실제 디스크 압박을 만들지 않는다
  local avail_kb need_kb
  avail_kb=$(df -Pk /tmp | awk 'NR==2 {print $4}')
  need_kb=$(( (total + 64) * 1024 ))
  [ "$avail_kb" -gt "$need_kb" ] || die "/tmp 여유 공간 부족: avail=${avail_kb}KB need>${need_kb}KB"
}

# 정확한 크기의 로그 파일을 만든다(sparse 아님: du로 실제 사용량이 보인다).
make_log() {
  local path="$1" mb="$2" level="$3" msg="$4"
  python3 - "$path" "$mb" "$level" "$msg" <<'PY'
import sys
path, mb, level, msg = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
target = mb * 1024 * 1024
line = f"2026-12-21T19:40:00+09:00 {level} app.worker {msg}\n".encode()
# 마지막 줄이 잘리지 않도록 온전한 줄 단위로만 쓴다(목표 크기에 근접).
lines = target // len(line)
block = line * 4096
with open(path, "wb") as f:
    full, rest = divmod(lines, 4096)
    for _ in range(full):
        f.write(block)
    f.write(line * rest)
PY
}

reproduce() {
  validate_target
  check_sizes
  mkdir -p "$TARGET/logs" "$TARGET/config" "$TARGET/data"
  printf 'codyssey mission 04-4 reproduced incident\ncreated=%s\n' \
    "$(TZ=Asia/Seoul date '+%Y-%m-%dT%H:%M:%S%z')" > "$TARGET/$MARKER"

  # 장애의 설정 원인: 로그 레벨 DEBUG + 로테이션 꺼짐 (임시 폴더 안 설정 파일일 뿐)
  cat > "$TARGET/config/app.conf" <<'EOF'
# 재현용 앱 설정 (시스템 설정 아님)
log_level=DEBUG
log_file=logs/app.log
log_rotation=off
log_max_size_mb=0
retry_logging=verbose
EOF
  echo "정상 데이터 파일 (작음)" > "$TARGET/data/readme.txt"

  make_log "$TARGET/logs/app.log"   "$APP_MB"   "DEBUG" "retry queue poll ok, payload dump follows (verbose)"
  make_log "$TARGET/logs/error.log" "$ERROR_MB" "ERROR" "upstream timeout, retrying with full request dump"

  echo "재현 완료: $TARGET"
  status
}

status() {
  validate_target
  [ -d "$TARGET" ] || die "대상 폴더가 없습니다: $TARGET (먼저 reproduce 실행)"
  echo "== df -h $TARGET =="
  df -h "$TARGET"
  echo "== du -sh $TARGET =="
  du -sh "$TARGET"
  echo "== 가장 큰 파일 (du -ah | sort -hr | head) =="
  du -ah "$TARGET" | sort -hr | head -n 10
}

clean() {
  validate_target
  [ -d "$TARGET" ] || { echo "이미 없습니다: $TARGET"; return 0; }
  [ -f "$TARGET/$MARKER" ] || die "마커가 없어 삭제를 거부합니다: $TARGET"
  rm -rf -- "$TARGET"
  echo "정리 완료: $TARGET 삭제됨"
  df -h /tmp
}

case "$MODE" in
  reproduce) reproduce ;;
  status)    status ;;
  clean)     clean ;;
  *) echo "사용법: $0 [reproduce|status|clean] [대상디렉터리]" >&2; exit 2 ;;
esac
