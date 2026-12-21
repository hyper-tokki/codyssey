#!/usr/bin/env bash
# check.sh — 서버 보안 상태 읽기 전용 점검 (미션 4-2)
#
# 원칙:
#   - 읽기 전용: 시스템 설정을 바꾸는 명령은 하나도 실행하지 않는다.
#   - 비밀값 출력 금지: 비밀번호 해시(/etc/shadow 내용), 개인키 내용은
#     절대 읽거나 출력하지 않는다. 권한(숫자)과 존재 여부만 확인한다.
#   - 한 항목이 실패해도(set -e 없음) 나머지 점검을 계속한다.
#
# 사용법: bash scripts/check.sh
#   일반 사용자 권한으로도 실행할 수 있으나, 일부 항목(방화벽 규칙 등)은
#   권한이 없으면 "확인 불가"로 표시될 수 있다.

set -u

section() {
  printf '\n=== %s ===\n' "$1"
}

# 명령 존재 여부만 확인 (실행하지 않음)
have() {
  command -v "$1" >/dev/null 2>&1
}

section "1. 기본 정보"
date '+점검 시각: %Y-%m-%d %H:%M:%S %Z' 2>/dev/null || echo "점검 시각: 확인 불가"
if [ -r /etc/os-release ]; then
  grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release 2>/dev/null || echo "OS 정보: 확인 불가"
else
  echo "OS 정보: /etc/os-release 없음"
fi
uname -sr 2>/dev/null || echo "커널: 확인 불가"
printf '실행 사용자: %s (uid=%s)\n' "$(id -un 2>/dev/null || echo '?')" "$(id -u 2>/dev/null || echo '?')"

section "2. 열린 포트 (수신 대기 소켓)"
# -t TCP, -u UDP, -l 수신 대기, -n 숫자 표기. 프로세스명(-p)은 생략해 노출을 줄인다.
if have ss; then
  ss -tuln 2>/dev/null || echo "ss 실행 실패 (권한/환경 문제일 수 있음)"
elif have netstat; then
  netstat -tuln 2>/dev/null || echo "netstat 실행 실패"
else
  echo "ss/netstat 없음: 열린 포트를 확인할 수 없음"
fi

section "3. 로그인 가능한 계정 (/etc/passwd)"
# 셸이 nologin/false가 아닌 계정만 나열한다. 비밀번호 정보는 다루지 않는다.
if [ -r /etc/passwd ]; then
  echo "-- 로그인 셸이 있는 계정 (계정명 UID 셸) --"
  awk -F: '$7 !~ /(nologin|false)$/ {printf "%s uid=%s shell=%s\n", $1, $3, $7}' \
    /etc/passwd 2>/dev/null || echo "파싱 실패"
  printf '로그인 셸 계정 수: %s\n' \
    "$(awk -F: '$7 !~ /(nologin|false)$/ {c++} END {print c+0}' /etc/passwd 2>/dev/null)"
  printf '전체 계정 수: %s\n' "$(wc -l < /etc/passwd 2>/dev/null || echo '?')"
  echo "-- UID 0 (root 권한) 계정 --"
  awk -F: '$3 == 0 {print $1}' /etc/passwd 2>/dev/null || echo "확인 불가"
else
  echo "/etc/passwd를 읽을 수 없음"
fi
# 관리자 그룹 소속 (계정명만)
for grp in sudo wheel admin; do
  if have getent; then
    line="$(getent group "$grp" 2>/dev/null || true)"
    if [ -n "$line" ]; then
      printf '%s 그룹: %s\n' "$grp" "$(printf '%s' "$line" | cut -d: -f4)"
    fi
  fi
done

section "4. SSH 서버 설정"
if have sshd; then
  echo "sshd 바이너리: 있음 ($(command -v sshd))"
else
  echo "sshd 바이너리: 없음 (SSH 서버가 설치되지 않았거나 PATH에 없음)"
fi
ssh_found=0
for cfg in /etc/ssh/sshd_config /etc/ssh/sshd_config.d/*.conf; do
  # glob이 확장되지 않은 경우(파일 없음) 건너뛴다.
  [ -f "$cfg" ] || continue
  ssh_found=1
  printf -- '-- %s (주석 아닌 주요 항목만) --\n' "$cfg"
  grep -E '^[[:space:]]*(Port|PermitRootLogin|PasswordAuthentication|PubkeyAuthentication|PermitEmptyPasswords|MaxAuthTries|AllowUsers|AllowGroups|X11Forwarding|ChallengeResponseAuthentication|KbdInteractiveAuthentication)[[:space:]]' \
    "$cfg" 2>/dev/null || echo "(명시된 주요 항목 없음 — 배포판 기본값 적용)"
done
if [ "$ssh_found" -eq 0 ]; then
  echo "/etc/ssh/sshd_config 없음: SSH 서버 설정 파일이 존재하지 않음"
fi
if have systemctl; then
  for unit in ssh sshd; do
    state="$(systemctl is-active "$unit" 2>/dev/null || true)"
    [ -n "$state" ] && printf 'systemctl is-active %s: %s\n' "$unit" "$state"
  done
else
  echo "systemctl 없음: 서비스 상태 확인 불가"
fi

section "5. 방화벽 도구 상태"
for tool in ufw nft iptables firewall-cmd; do
  if have "$tool"; then
    printf '%s: 설치됨 (%s)\n' "$tool" "$(command -v "$tool")"
  else
    printf '%s: 없음\n' "$tool"
  fi
done
if have ufw; then
  echo "-- ufw status (앞 20줄) --"
  ufw status 2>&1 | head -n 20 || echo "ufw status 확인 불가 (권한 문제일 수 있음)"
fi
if have iptables; then
  echo "-- iptables 기본 정책 (Chain 정책 줄만) --"
  # 규칙 전체를 쏟아내지 않고 기본 정책(ACCEPT/DROP)만 요약한다.
  ipt_out="$(iptables -L -n 2>/dev/null | grep -E '^Chain ' | head -n 20 || true)"
  if [ -n "$ipt_out" ]; then
    printf '%s\n' "$ipt_out"
  else
    echo "iptables 정책 확인 불가 (권한/환경 문제이거나 규칙 없음)"
  fi
fi
if have nft; then
  echo "-- nftables 체인 정책 요약 --"
  nft_out="$(nft list ruleset 2>/dev/null | grep -E 'type filter hook|policy' | head -n 20 || true)"
  if [ -n "$nft_out" ]; then
    printf '%s\n' "$nft_out"
  else
    echo "nftables 정책 출력 없음 (규칙 미설정이거나 권한/환경 문제로 확인 불가)"
  fi
fi

section "6. 비밀번호 정책 (설정값만, 해시는 읽지 않음)"
if [ -r /etc/login.defs ]; then
  grep -E '^(PASS_MAX_DAYS|PASS_MIN_DAYS|PASS_WARN_AGE|ENCRYPT_METHOD)[[:space:]]' \
    /etc/login.defs 2>/dev/null || echo "/etc/login.defs에 명시 항목 없음"
else
  echo "/etc/login.defs 없음"
fi
if [ -r /etc/security/pwquality.conf ]; then
  echo "-- /etc/security/pwquality.conf (주석 아닌 항목) --"
  grep -Ev '^[[:space:]]*(#|$)' /etc/security/pwquality.conf 2>/dev/null \
    || echo "(명시 항목 없음)"
else
  echo "/etc/security/pwquality.conf 없음 (libpam-pwquality 미설치 가능)"
fi
if [ -r /etc/pam.d/common-password ]; then
  echo "-- PAM 비밀번호 모듈 줄 --"
  grep -E 'pam_(pwquality|cracklib|unix)' /etc/pam.d/common-password 2>/dev/null \
    || echo "(관련 모듈 줄 없음)"
fi

section "7. world-writable 파일 탐지 (범위·시간 제한)"
# 전체 파일시스템을 훑지 않는다: 홈 디렉터리 깊이 4까지, node_modules 제외,
# 최대 15초. 심볼릭 링크는 제외한다.
scan_root="${HOME:-/home}"
printf '탐지 범위: %s (maxdepth 4, node_modules 제외, timeout 15초)\n' "$scan_root"
if [ -d "$scan_root" ] && have timeout && have find; then
  found="$(timeout 15 find "$scan_root" -maxdepth 4 \
      \( -name node_modules -type d -prune \) -o \
      \( -perm -0002 ! -type l -print \) 2>/dev/null | head -n 50)"
  if [ -n "$found" ]; then
    printf '%s\n' "$found"
    echo "(최대 50개까지만 표시)"
  else
    echo "범위 안에서 world-writable 파일 없음 (또는 시간 초과/권한으로 미탐지)"
  fi
else
  echo "탐지 불가: 홈 디렉터리 없음 또는 timeout/find 없음"
fi

section "8. 중요 파일 권한 (내용은 읽지 않음)"
for path in /etc/passwd /etc/shadow /etc/group /etc/gshadow \
            /etc/ssh/sshd_config /etc/sudoers; do
  if [ -e "$path" ]; then
    stat -c '%a %U:%G %n' "$path" 2>/dev/null || ls -ld "$path" 2>/dev/null
  else
    printf '없음: %s\n' "$path"
  fi
done
ssh_dir="${HOME:-}/.ssh"
if [ -d "$ssh_dir" ]; then
  stat -c '%a %U:%G %n' "$ssh_dir" 2>/dev/null || ls -ld "$ssh_dir" 2>/dev/null
  # 파일명과 권한만 나열한다. 키 내용은 절대 출력하지 않는다.
  find "$ssh_dir" -maxdepth 1 -type f -printf '%m %f\n' 2>/dev/null \
    || echo ".ssh 내부 목록 확인 불가"
else
  echo "없음: $ssh_dir"
fi

section "9. 자동 보안 업데이트"
if have unattended-upgrades; then
  echo "unattended-upgrades: 설치됨"
else
  echo "unattended-upgrades: 명령 없음 (미설치 가능)"
fi
if [ -r /etc/apt/apt.conf.d/20auto-upgrades ]; then
  echo "-- /etc/apt/apt.conf.d/20auto-upgrades --"
  cat /etc/apt/apt.conf.d/20auto-upgrades 2>/dev/null
else
  echo "/etc/apt/apt.conf.d/20auto-upgrades 없음 (자동 업데이트 미설정 가능)"
fi
if have systemctl; then
  state="$(systemctl is-enabled unattended-upgrades 2>/dev/null || true)"
  [ -n "$state" ] && printf 'systemctl is-enabled unattended-upgrades: %s\n' "$state"
fi

printf '\n점검 완료. 이 스크립트는 읽기 전용이며 어떤 설정도 변경하지 않았습니다.\n'
