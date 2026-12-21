# 검증 기록

2026-12-21에 `verify.sh`를 실행한 실제 출력이다. 시스템 사용자/그룹을 만들지 않았고,
기존 `nobody` 계정을 다른 사용자로, `nogroup`을 editors 그룹 역할로 사용해
임시 디렉터리 안에서만 권한을 적용했다.

## 실제 실행 출력

```text
검증 시각: 2026-12-21T11:03:13+00:00
실행 사용자: uid=0(root) gid=0(root) groups=0(root)
다른 사용자 시뮬레이션: nobody
임시 디렉터리: /tmp/document-protection-verify.10VHfU
데모 문서 구조를 적용했습니다: /tmp/document-protection-verify.10VHfU/documents
drwxr-x--x 6 root root 120 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents
drwxrws--T 2 root root  40 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/.trash
drwx--x--x 3 root root  60 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/private
drwx------ 2 root root  60 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/private/example-user
drwxrwsr-t 2 root root  60 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/public
dr-xr-xr-x 2 root root  60 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/submissions

### 적용된 권한
drwxr-x--x 6 root root    120 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents
drwxrws--T 2 root nogroup  40 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/.trash
drwx--x--x 3 root root     60 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/private
drwx------ 2 root root     60 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/private/example-user
drwxrwsr-t 2 root nogroup  60 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/public
dr-xr-xr-x 2 root root     60 Dec 21 11:03 /tmp/document-protection-verify.10VHfU/documents/submissions
3775 drwxrwsr-t root:nogroup /tmp/document-protection-verify.10VHfU/documents/public
711 drwx--x--x root:root /tmp/document-protection-verify.10VHfU/documents/private
555 dr-xr-xr-x root:root /tmp/document-protection-verify.10VHfU/documents/submissions
3770 drwxrws--T root:nogroup /tmp/document-protection-verify.10VHfU/documents/.trash

### 시나리오 1: 읽기 전용 submissions에 파일 생성
$ as_other touch /tmp/document-protection-verify.10VHfU/documents/submissions/new-submission.txt
touch: cannot touch '/tmp/document-protection-verify.10VHfU/documents/submissions/new-submission.txt': Permission denied
결과: 실패(예상대로 거부됨, 종료 코드 1)

### 시나리오 1b: submissions 기존 문서 읽기
$ as_other cat /tmp/document-protection-verify.10VHfU/documents/submissions/sample-submission.txt
제출 완료 문서 예시입니다. 마감 후에는 읽기 전용입니다.
결과: 성공(예상대로)

### 시나리오 2: sticky bit 공용 폴더에서 남의 파일 삭제
$ as_other rm /tmp/document-protection-verify.10VHfU/documents/public/owner-only.txt
rm: cannot remove '/tmp/document-protection-verify.10VHfU/documents/public/owner-only.txt': Operation not permitted
결과: 실패(예상대로 거부됨, 종료 코드 1)

### 시나리오 3: 개인 폴더(700) 안 파일 읽기
$ as_other cat /tmp/document-protection-verify.10VHfU/documents/private/example-user/note.txt
cat: /tmp/document-protection-verify.10VHfU/documents/private/example-user/note.txt: Permission denied
결과: 실패(예상대로 거부됨, 종료 코드 1)

### 시나리오 4: 휴지통 이동과 복원
휴지통으로 이동했습니다: /tmp/document-protection-verify.10VHfU/documents/public/my-draft.txt -> /tmp/document-protection-verify.10VHfU/documents/.trash/20261221T110313__my-draft.txt
원본 위치에서 사라짐: 확인
휴지통 목록: 20261221T110313__my-draft.txt
복원했습니다: /tmp/document-protection-verify.10VHfU/documents/public/my-draft.txt
지울 문서
결과: 휴지통 이동 후 복원 성공(예상대로)

### 특수 권한 점검: setuid/setgid 파일(/usr/bin, /bin)
2755 root:root /usr/bin/chage
2755 root:root /usr/bin/expiry
2755 root:root /usr/bin/ssh-agent
4755 root:root /usr/bin/chfn
4755 root:root /usr/bin/chsh
4755 root:root /usr/bin/gpasswd
4755 root:root /usr/bin/mount
4755 root:root /usr/bin/newgidmap
4755 root:root /usr/bin/newgrp
4755 root:root /usr/bin/newuidmap
4755 root:root /usr/bin/passwd
4755 root:root /usr/bin/su
4755 root:root /usr/bin/sudo
4755 root:root /usr/bin/umount

### 777 파일 탐지(/usr/bin, /bin, /etc 및 검증 폴더)
777 파일 개수: 0

검증 결과: 모든 시나리오가 예상대로 동작했습니다.

```

## 해석

- `public`은 `3775 drwxrwsr-t`로 setgid(`s`)와 sticky bit(`t`)가 모두 켜졌다.
  그룹 쓰기 권한이 있어도 `nobody`는 root 소유 파일을 지우지 못했다
  (`Operation not permitted`). 이것이 sticky bit의 삭제 방지 효과다.
- `submissions`는 `555 dr-xr-xr-x`라 기존 문서 읽기는 되지만 새 파일 생성은
  `Permission denied`로 거부됐다.
- `private/example-user`는 `700`이라 다른 사용자의 파일 읽기가 거부됐다.
- `trash.sh`로 자기 파일을 휴지통에 이동한 뒤 목록 조회와 복원까지 성공했다.
- setuid/setgid 파일은 `/usr/bin`의 표준 시스템 바이너리 14개
  (`passwd`, `sudo`, `su`, `mount` 등)만 확인됐고, 검사 범위에서
  777 파일은 0개였다.

## 미실행 항목 (정직하게 구분)

아래는 실제 서버의 sudo 환경과 실제 사용자 계정이 필요해 이번 검증에서는
실행하지 않았다.

- `editors`/`viewers` 그룹 생성과 실제 사용자 배치(`setup.sh --system`)
- 실제 editors/viewers 계정으로 로그인해 그룹 권한이 반영되는지 확인
  (그룹 변경은 재로그인 후 반영됨)
- ACL 적용(`setfacl`이 현재 환경에 없음)과 `getfacl` 확인
- cron 백업 등록 (예시 파일만 제공, 등록하지 않음)

실제 서버에서는 다음 순서로 실행한다.

```bash
sudo APPLY_SYSTEM=1 ADMIN_USER=alice \
  EDITOR_USERS="alice bob" VIEWER_USERS="carol dave" \
  ./setup.sh --system /srv/documents
# 각 사용자로 재로그인한 뒤
id
ls -ld /srv/documents/public /srv/documents/private /srv/documents/submissions
```
