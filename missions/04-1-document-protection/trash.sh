#!/usr/bin/env bash
# rm으로 바로 지우는 대신 휴지통으로 이동한다.
#
# 사용법:
#   TRASH_DIR=/srv/documents/.trash ./trash.sh 파일...
#   TRASH_DIR=/srv/documents/.trash ./trash.sh --list
#   TRASH_DIR=/srv/documents/.trash ./trash.sh --restore <휴지통-이름> [복원-경로]
set -euo pipefail

TRASH_DIR="${TRASH_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/document-trash}"
LOG_FILE="$TRASH_DIR/trash.log"

usage() {
  cat <<'EOF'
사용법:
  trash.sh <파일...>
  trash.sh --list
  trash.sh --restore <휴지통-이름> [복원-경로]
환경 변수 TRASH_DIR로 휴지통 위치를 지정할 수 있습니다.
EOF
}

mkdir -p "$TRASH_DIR"
touch "$LOG_FILE"

case "${1:-}" in
  -h|--help|"") usage; [[ -n "${1:-}" ]] ;;
  --list)
    (cd "$TRASH_DIR" && find . -mindepth 1 -maxdepth 1 ! -name 'trash.log' \
      -printf '%f\n' | sort)
    ;;
  --restore)
    [[ $# -ge 2 ]] || { usage >&2; exit 2; }
    name="$2"
    # 휴지통 밖 경로를 가리키는 이름을 거부한다.
    [[ "$name" != */* && "$name" != .. && "$name" != . ]] || {
      echo "잘못된 휴지통 이름: $name" >&2; exit 2;
    }
    src="$TRASH_DIR/$name"
    [[ -e "$src" || -L "$src" ]] || { echo "휴지통에 없습니다: $name" >&2; exit 1; }
    dest="${3:-$PWD/${name#*__}}"
    [[ ! -e "$dest" ]] || { echo "복원 대상이 이미 있습니다: $dest" >&2; exit 1; }
    mkdir -p "$(dirname "$dest")"
    mv -- "$src" "$dest"
    printf '%s\tRESTORE\t%s\t%s\n' "$(date -Is)" "$src" "$dest" >> "$LOG_FILE"
    echo "복원했습니다: $dest"
    ;;
  *)
    status=0
    for path in "$@"; do
      if [[ ! -e "$path" && ! -L "$path" ]]; then
        echo "없습니다: $path" >&2
        status=1
        continue
      fi
      base="$(basename "$path")"
      stamp="$(date +%Y%m%dT%H%M%S)"
      dest="$TRASH_DIR/${stamp}__${base}"
      suffix=1
      while [[ -e "$dest" || -L "$dest" ]]; do
        dest="$TRASH_DIR/${stamp}__${suffix}__${base}"
        suffix=$((suffix + 1))
      done
      # 이동(rename)도 부모 디렉터리 쓰기 권한이 필요하므로 sticky bit가
      # 걸린 공용 폴더에서는 남의 파일을 휴지통으로 옮길 수도 없다.
      mv -- "$path" "$dest"
      printf '%s\tTRASH\t%s\t%s\n' "$(date -Is)" "$path" "$dest" >> "$LOG_FILE"
      echo "휴지통으로 이동했습니다: $path -> $dest"
    done
    exit "$status"
    ;;
esac
