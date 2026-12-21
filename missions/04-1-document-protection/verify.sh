#!/usr/bin/env bash
# 임시 디렉터리에 권한 구조를 적용하고 실제 거부/허용 동작을 검증한다.
# 시스템 사용자/그룹을 만들거나 시스템 권한을 바꾸지 않는다.
# root로 실행하면 기존 nobody 계정을 "다른 사용자"로 사용한다.
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/document-protection-verify.XXXXXX")"
TARGET="$WORK/documents"
KEEP="${KEEP:-0}"

cleanup() {
  if [[ "$KEEP" == 1 ]]; then
    echo "검증 디렉터리를 남겼습니다: $WORK"
  else
    chmod -R u+w "$WORK" 2>/dev/null || true
    rm -rf "$WORK"
  fi
}
trap cleanup EXIT

# 다른 사용자로 명령 실행. root가 아니면 현재 사용자로 실행한다.
OTHER_USER="current"
if [[ $EUID -eq 0 ]] && command -v runuser >/dev/null 2>&1 && id nobody >/dev/null 2>&1; then
  OTHER_USER="nobody"
fi
as_other() {
  if [[ "$OTHER_USER" == nobody ]]; then
    runuser -u nobody -- "$@"
  else
    "$@"
  fi
}

failures=0
expect_fail() {
  local title="$1"; shift
  echo
  echo "### $title"
  echo "\$ $*"
  if "$@" 2>&1; then
    echo "결과: 성공(예상과 다름)"
    failures=$((failures + 1))
  else
    echo "결과: 실패(예상대로 거부됨, 종료 코드 $?)"
  fi
}
expect_ok() {
  local title="$1"; shift
  echo
  echo "### $title"
  echo "\$ $*"
  if "$@" 2>&1; then
    echo "결과: 성공(예상대로)"
  else
    echo "결과: 실패(예상과 다름, 종료 코드 $?)"
    failures=$((failures + 1))
  fi
}

echo "검증 시각: $(date -Is)"
echo "실행 사용자: $(id)"
echo "다른 사용자 시뮬레이션: $OTHER_USER"
echo "임시 디렉터리: $WORK"

"$SCRIPT_DIR/setup.sh" --demo "$TARGET"
chmod 711 "$WORK"
# nobody가 홈 디렉터리를 통과하지 못할 수 있어 스크립트를 임시 폴더에 복사한다.
cp "$SCRIPT_DIR/trash.sh" "$WORK/trash.sh"
chmod 755 "$WORK/trash.sh"

# nobody를 editors 그룹 역할로 시뮬레이션한다. 새 그룹을 만들지 않고
# nobody의 기본 그룹(nogroup)을 공용/휴지통 폴더 그룹으로 지정한다.
if [[ "$OTHER_USER" == nobody ]]; then
  chgrp nogroup "$TARGET/public" "$TARGET/.trash"
  chmod 3775 "$TARGET/public"
  chmod 3770 "$TARGET/.trash"
fi

echo
echo "### 적용된 권한"
ls -ld "$TARGET" "$TARGET/public" "$TARGET/private" \
  "$TARGET/private/example-user" "$TARGET/submissions" "$TARGET/.trash"
stat -c '%a %A %U:%G %n' "$TARGET/public" "$TARGET/private" \
  "$TARGET/submissions" "$TARGET/.trash"

# sticky bit 기능 검증용: 소유자가 root인 공용 파일.
printf '%s\n' '소유자만 지울 수 있는 공용 문서' > "$TARGET/public/owner-only.txt"
chmod 666 "$TARGET/public/owner-only.txt"

expect_fail "시나리오 1: 읽기 전용 submissions에 파일 생성" \
  as_other touch "$TARGET/submissions/new-submission.txt"
expect_ok "시나리오 1b: submissions 기존 문서 읽기" \
  as_other cat "$TARGET/submissions/sample-submission.txt"
expect_fail "시나리오 2: sticky bit 공용 폴더에서 남의 파일 삭제" \
  as_other rm "$TARGET/public/owner-only.txt"
expect_fail "시나리오 3: 개인 폴더(700) 안 파일 읽기" \
  as_other cat "$TARGET/private/example-user/note.txt"

# 휴지통: 다른 사용자가 자기 파일을 만들고 trash.sh로 이동/복원한다.
echo
echo "### 시나리오 4: 휴지통 이동과 복원"
if [[ "$OTHER_USER" == nobody ]]; then
  as_other bash -c "printf '지울 문서\n' > '$TARGET/public/my-draft.txt'"
  as_other env TRASH_DIR="$TARGET/.trash" \
    "$WORK/trash.sh" "$TARGET/public/my-draft.txt"
  test ! -e "$TARGET/public/my-draft.txt" \
    && echo "원본 위치에서 사라짐: 확인"
  trashed="$(as_other env TRASH_DIR="$TARGET/.trash" "$WORK/trash.sh" --list)"
  echo "휴지통 목록: $trashed"
  as_other env TRASH_DIR="$TARGET/.trash" \
    "$WORK/trash.sh" --restore "$trashed" "$TARGET/public/my-draft.txt"
  as_other cat "$TARGET/public/my-draft.txt"
else
  printf '지울 문서\n' > "$TARGET/public/my-draft.txt"
  TRASH_DIR="$TARGET/.trash" "$WORK/trash.sh" "$TARGET/public/my-draft.txt"
  trashed="$(TRASH_DIR="$TARGET/.trash" "$WORK/trash.sh" --list)"
  echo "휴지통 목록: $trashed"
  TRASH_DIR="$TARGET/.trash" "$WORK/trash.sh" \
    --restore "$trashed" "$TARGET/public/my-draft.txt"
  cat "$TARGET/public/my-draft.txt"
fi
if [[ -z "${trashed:-}" || ! -f "$TARGET/public/my-draft.txt" ]]; then
  echo "결과: 휴지통 이동/복원 실패(예상과 다름)"
  failures=$((failures + 1))
else
  echo "결과: 휴지통 이동 후 복원 성공(예상대로)"
fi

echo
echo "### 특수 권한 점검: setuid/setgid 파일(/usr/bin, /bin)"
find /usr/bin /bin -type f \( -perm -4000 -o -perm -2000 \) \
  -printf '%m %u:%g %p\n' 2>/dev/null | sort

echo
echo "### 777 파일 탐지(/usr/bin, /bin, /etc 및 검증 폴더)"
count="$(find /usr/bin /bin /etc "$TARGET" -type f -perm 0777 2>/dev/null | wc -l)"
find /usr/bin /bin /etc "$TARGET" -type f -perm 0777 \
  -printf '%m %u:%g %p\n' 2>/dev/null | head -20
echo "777 파일 개수: $count"

echo
if [[ $failures -eq 0 ]]; then
  echo "검증 결과: 모든 시나리오가 예상대로 동작했습니다."
else
  echo "검증 결과: 예상과 다른 시나리오 ${failures}개"
fi
exit "$failures"
