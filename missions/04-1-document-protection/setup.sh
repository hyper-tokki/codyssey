#!/usr/bin/env bash
# 문서 보관 폴더의 소유자·그룹·권한을 적용한다.
#
# 데모(시스템 사용자/그룹을 만들지 않음):
#   ./setup.sh --demo /tmp/document-protection-demo
#
# 실제 서버(sudo 환경, 명시적 확인 필요):
#   sudo APPLY_SYSTEM=1 ADMIN_USER=alice \
#     EDITOR_USERS="alice bob" VIEWER_USERS="carol dave" \
#     ./setup.sh --system /srv/documents
#
# --system은 기존 사용자만 editors/viewers 그룹에 배치한다. 사용자를 새로
# 만들지 않는다. 그룹이 없을 때만 editors/viewers 그룹을 만든다.
set -euo pipefail

MODE=""
TARGET=""

usage() {
  cat <<'EOF'
사용법:
  setup.sh --demo <대상-디렉터리>
  sudo APPLY_SYSTEM=1 ADMIN_USER=<관리자> EDITOR_USERS="..." VIEWER_USERS="..." \
    setup.sh --system <대상-디렉터리>

환경 변수(--system):
  APPLY_SYSTEM=1       실제 적용 확인(필수)
  ADMIN_USER           문서 루트와 submissions 소유자(기존 사용자, 필수)
  EDITOR_USERS         editors 그룹에 넣을 기존 사용자 목록(공백 구분)
  VIEWER_USERS         viewers 그룹에 넣을 기존 사용자 목록(공백 구분)
  SUBMISSIONS_MODE     closed(기본, 555) 또는 open(접수용 1730)
  APPLY_ACL=1          setfacl이 있으면 viewers ACL도 적용
EOF
}

while (($#)); do
  case "$1" in
    --demo|--system)
      MODE="${1#--}"; shift
      [[ $# -ge 1 ]] || { usage >&2; exit 2; }
      TARGET="$1"; shift
      ;;
    -h|--help) usage; exit 0 ;;
    *) echo "알 수 없는 인자: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[[ -n "$MODE" && -n "$TARGET" ]] || { usage >&2; exit 2; }

# 실수로 시스템 루트나 주요 디렉터리에 권한을 덮어쓰지 않도록 막는다.
case "$TARGET" in
  /|/bin|/boot|/dev|/etc|/home|/lib|/lib64|/proc|/root|/run|/sbin|/sys|/usr|/var)
    echo "거부: 시스템 디렉터리를 대상으로 지정할 수 없습니다: $TARGET" >&2
    exit 2
    ;;
esac
if [[ "$TARGET" != /* && "$MODE" == system ]]; then
  echo "거부: --system 대상은 절대 경로여야 합니다: $TARGET" >&2
  exit 2
fi

make_tree() {
  # 재실행할 수 있도록, 이전 실행에서 555가 된 submissions를 잠시 풀어 둔다.
  if [[ -d "$TARGET/submissions" ]]; then
    chmod u+w "$TARGET/submissions" 2>/dev/null || true
  fi
  mkdir -p "$TARGET/public" "$TARGET/private" "$TARGET/submissions" "$TARGET/.trash"

  if [[ ! -e "$TARGET/public/README.txt" ]]; then
    printf '%s\n' '공용 문서 폴더입니다. editors는 쓰고, viewers는 읽습니다.' \
      > "$TARGET/public/README.txt"
  fi
  if [[ ! -e "$TARGET/submissions/sample-submission.txt" ]]; then
    printf '%s\n' '제출 완료 문서 예시입니다. 마감 후에는 읽기 전용입니다.' \
      > "$TARGET/submissions/sample-submission.txt"
  fi
}

apply_modes() {
  local submissions_mode="${SUBMISSIONS_MODE:-closed}"

  chmod 751 "$TARGET"
  # public: setgid(2)로 새 파일이 editors 그룹을 상속하고,
  # sticky bit(1)로 파일 소유자만 자기 파일을 지울 수 있다.
  chmod 3775 "$TARGET/public"
  chmod 664 "$TARGET/public/README.txt"
  # private: 부모는 통과(x)만 허용해 다른 사람 폴더 목록을 숨긴다.
  chmod 711 "$TARGET/private"
  # .trash: editors만 접근하고 sticky bit로 남의 휴지통 파일을 보호한다.
  chmod 3770 "$TARGET/.trash"

  case "$submissions_mode" in
    closed)
      chmod 444 "$TARGET/submissions/sample-submission.txt"
      # 마감 후 읽기 전용: 누구도 새 파일을 만들거나 기존 파일을 지울 수 없다.
      chmod 555 "$TARGET/submissions"
      ;;
    open)
      # 접수 중 drop box: editors는 넣을 수 있지만 목록 조회/삭제는 못 한다.
      chmod 1730 "$TARGET/submissions"
      ;;
    *)
      echo "SUBMISSIONS_MODE는 closed 또는 open이어야 합니다." >&2
      exit 2
      ;;
  esac
}

if [[ "$MODE" == demo ]]; then
  make_tree
  mkdir -p "$TARGET/private/example-user"
  printf '%s\n' '개인 문서 예시입니다.' > "$TARGET/private/example-user/note.txt"
  # 데모에서는 현재 사용자/그룹으로 chown/chgrp 적용 경로를 보여 준다.
  chown "$(id -un)" "$TARGET" "$TARGET/public" "$TARGET/private" \
    "$TARGET/submissions" "$TARGET/.trash"
  chgrp "$(id -gn)" "$TARGET/public" "$TARGET/submissions" "$TARGET/.trash"
  chmod 700 "$TARGET/private/example-user"
  chmod 600 "$TARGET/private/example-user/note.txt"
  apply_modes
  echo "데모 문서 구조를 적용했습니다: $TARGET"
  ls -ld "$TARGET" "$TARGET/public" "$TARGET/private" \
    "$TARGET/private/example-user" "$TARGET/submissions" "$TARGET/.trash"
  exit 0
fi

# ---- 실제 시스템 적용 경로 ----
if [[ "${APPLY_SYSTEM:-}" != 1 ]]; then
  echo "거부: 실제 적용에는 APPLY_SYSTEM=1 확인이 필요합니다." >&2
  exit 2
fi
if [[ $EUID -ne 0 ]]; then
  echo "거부: --system은 sudo/root 환경에서 실행해야 합니다." >&2
  exit 2
fi
: "${ADMIN_USER:?ADMIN_USER 환경 변수가 필요합니다}"
id "$ADMIN_USER" >/dev/null

# 역할 그룹 생성(없을 때만). 사용자는 만들지 않고 기존 사용자만 배치한다.
getent group editors >/dev/null || groupadd editors
getent group viewers >/dev/null || groupadd viewers

for user in ${EDITOR_USERS:-}; do
  id "$user" >/dev/null
  usermod -aG editors "$user"
done
for user in ${VIEWER_USERS:-}; do
  id "$user" >/dev/null
  usermod -aG viewers "$user"
done

make_tree

chown "$ADMIN_USER:editors" "$TARGET"
chown "$ADMIN_USER:editors" "$TARGET/public"
chown "root:editors" "$TARGET/private"
chown "$ADMIN_USER:editors" "$TARGET/submissions" "$TARGET/.trash"
chgrp editors "$TARGET/public/README.txt" \
  "$TARGET/submissions/sample-submission.txt"

# 사용자별 개인 폴더: 본인만 접근(700), 파일은 600을 권장한다.
for user in ${EDITOR_USERS:-} ${VIEWER_USERS:-}; do
  mkdir -p "$TARGET/private/$user"
  chown "$user:$(id -gn "$user")" "$TARGET/private/$user"
  chmod 700 "$TARGET/private/$user"
done

apply_modes

# 선택: 기본 권한으로 표현하기 어려운 viewers 읽기 권한을 ACL로 명시한다.
if [[ "${APPLY_ACL:-}" == 1 ]]; then
  if command -v setfacl >/dev/null 2>&1; then
    setfacl -m g:viewers:r-x "$TARGET/public"
    setfacl -d -m g:editors:rwx,g:viewers:r-x,m::rwx "$TARGET/public"
  else
    echo "경고: setfacl이 없어 ACL 적용을 건너뜁니다." >&2
  fi
fi

echo "문서 권한 구조를 적용했습니다: $TARGET"
echo "주의: 그룹 변경은 사용자가 다시 로그인한 뒤 반영됩니다."
ls -ld "$TARGET" "$TARGET/public" "$TARGET/private" \
  "$TARGET/submissions" "$TARGET/.trash"
