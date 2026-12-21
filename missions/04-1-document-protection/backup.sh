#!/usr/bin/env bash
# 문서 폴더를 권한 정보와 함께 tar.gz로 백업한다.
# 사용법: ./backup.sh <문서-디렉터리> <백업-디렉터리>
set -euo pipefail

[[ $# -eq 2 ]] || { echo "사용법: $0 <문서-디렉터리> <백업-디렉터리>" >&2; exit 2; }
SRC="$1"
DEST_DIR="$2"
[[ -d "$SRC" ]] || { echo "문서 디렉터리가 없습니다: $SRC" >&2; exit 1; }

mkdir -p "$DEST_DIR"
chmod 700 "$DEST_DIR"
stamp="$(date +%Y%m%dT%H%M%S)"
archive="$DEST_DIR/documents-${stamp}.tar.gz"

# --acls/--xattrs를 지원하는 GNU tar에서는 ACL과 확장 속성도 보존한다.
tar --acls --xattrs -czf "$archive" -C "$(dirname "$SRC")" "$(basename "$SRC")"
chmod 600 "$archive"
echo "백업 완료: $archive"
echo "복원 예시: tar --acls --xattrs -xzf '$archive' -C /복원할/위치"
