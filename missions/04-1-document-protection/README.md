# 미션 4-1 변형 · 아무나 내 문서를 삭제하지 못하게 하기

> **상태:** ✅ 완료 · 실제 그룹 생성은 sudo 환경 필요
>
> [← 저장소 메인으로](../../README.md)

문서 보관 폴더를 역할(editors/viewers)별로 나누고, sticky bit·읽기 전용
폴더·휴지통으로 실수나 타인의 삭제를 막는 권한 설계 미션이다.
임시 디렉터리에서 실제로 적용하고 다른 사용자(`nobody`)로 거부 동작까지
검증했다. 실제 시스템 사용자/그룹은 만들지 않았다.

## 문서 보관 구조와 권한 설계표

```text
documents/
├── public/          공용 문서 (editors 작성, viewers 읽기)
├── private/         개인 문서 (사용자별 하위 폴더)
│   └── <사용자>/
├── submissions/     제출 문서 (마감 후 읽기 전용)
└── .trash/          휴지통 (trash.sh 이동 대상)
```

| 경로 | 소유자:그룹 | 권한 | editors | viewers | 삭제 가능 |
| --- | --- | --- | --- | --- | --- |
| `documents/` | 관리자:editors | `751` | 읽기/쓰기* | 통과만 | 관리자 |
| `public/` | 관리자:editors | `3775` (setgid+sticky) | 읽기/쓰기 | 읽기 | 파일 소유자와 관리자만 |
| `public/*` 파일 | 작성자:editors | `664` 권장 | 읽기/쓰기 | 읽기 | 파일 소유자와 관리자만 |
| `private/` | root:editors | `711` | 통과만 | 통과만 | 관리자 |
| `private/<사용자>/` | 본인:본인 그룹 | `700` | 본인만 전체 | 본인만 전체 | 본인 |
| `private/<사용자>/*` | 본인 | `600` 권장 | 본인만 읽기/쓰기 | 본인만 | 본인 |
| `submissions/` (마감 후) | 관리자:editors | `555` | 읽기 | 읽기 | 아무도 불가(관리자 제외) |
| `submissions/` (접수 중) | 관리자:editors | `1730` drop box | 넣기만 가능, 목록/삭제 불가 | 접근 불가 | 관리자만 |
| `submissions/*` | 관리자:editors | `444` | 읽기 | 읽기 | 아무도 불가(관리자 제외) |
| `.trash/` | 관리자:editors | `3770` (setgid+sticky) | 자기 파일만 관리 | 접근 불가 | 파일 소유자와 관리자만 |

\* 루트 폴더 자체의 파일 생성은 관리자만 하도록 운영한다. 하위 폴더 권한이
실제 접근을 결정한다.

> 주의: `submissions` 555는 누구나 읽을 수 있다. 제출물이 비공개여야 하면
> `550`(관리자:editors만 읽기)으로 바꾸는 것이 좋다.

## 핵심 원리

- **삭제 권한은 파일이 아니라 부모 디렉터리에서 온다.** 파일을 지우거나
  이름을 바꾸려면 부모 디렉터리에 쓰기(`w`)와 실행(`x`) 권한이 필요하다.
  파일 자체가 읽기 전용(444)이어도 부모 폴더에 쓰기 권한이 있으면 삭제된다.
- **디렉터리 `x`는 통과 권한**이다. `r` 없이 `x`만 있으면 폴더 목록은 못
  보지만 이름을 아는 파일에는 접근할 수 있다. `private/`를 711로 두는 이유다.
- **sticky bit(`t`)**가 걸린 폴더에서는 부모 쓰기 권한이 있어도 자기 파일만
  지울 수 있다. `/tmp`(1777)가 대표적이다. `public/`에 3775를 적용했다.
- **setgid(`s`)** 폴더에서 만든 파일은 만든 사람의 기본 그룹이 아니라 폴더
  그룹(editors)을 상속해 협업 파일의 그룹이 일정하게 유지된다.

## 실행 방법

### 데모/검증 (시스템 변경 없음)

```bash
./setup.sh --demo /tmp/document-protection-demo
./verify.sh
```

`verify.sh`는 임시 디렉터리에 구조를 적용하고, root 실행 시 기존 `nobody`
계정으로 다음을 실제로 확인한다. 자세한 출력은
[docs/verification.md](docs/verification.md) 참고.

1. 읽기 전용 `submissions`(555)에 파일 생성 → `Permission denied`
2. sticky bit 공용 폴더에서 남의 파일 삭제 → `Operation not permitted`
3. 개인 폴더(700) 파일 읽기 → `Permission denied`
4. `trash.sh` 휴지통 이동 → 목록 조회 → 복원 성공
5. setuid/setgid 파일 목록과 777 파일 탐지

### 실제 서버 적용 (sudo 필요)

```bash
sudo APPLY_SYSTEM=1 ADMIN_USER=alice \
  EDITOR_USERS="alice bob" VIEWER_USERS="carol dave" \
  ./setup.sh --system /srv/documents
```

- `APPLY_SYSTEM=1` 확인과 root 권한이 없으면 거부한다.
- `editors`/`viewers` 그룹이 없으면 만들고, **기존 사용자만** 그룹에 배치한다
  (사용자를 새로 만들지 않음).
- `SUBMISSIONS_MODE=open`이면 접수용 drop box(1730), 기본 `closed`는 555다.
- `APPLY_ACL=1`이면 `setfacl`로 viewers ACL도 적용한다(보너스).
- 그룹 변경은 사용자가 다시 로그인한 뒤 반영된다.

### 휴지통 사용

```bash
export TRASH_DIR=/srv/documents/.trash
./trash.sh 문서.txt          # 삭제 대신 이동
./trash.sh --list            # 휴지통 목록
./trash.sh --restore <이름>  # 복원
```

`rm` 대신 쓰는 습관이 실수 삭제를 막는다. 이동 기록은 `.trash/trash.log`에 남는다.

## 특수 권한 점검

```bash
# setuid/setgid 파일 목록
find /usr/bin /bin -type f \( -perm -4000 -o -perm -2000 \) \
  -printf '%m %u:%g %p\n' | sort

# 777 파일 탐지
find /usr/bin /bin /etc -type f -perm 0777 -printf '%m %u:%g %p\n'
```

2026-12-21 현재 환경 결과: setuid/setgid는 `passwd`, `sudo`, `su`,
`mount` 등 표준 시스템 바이너리 14개만 있었고, 777 파일은 0개였다.
낯선 setuid 파일이 보이면 소유자와 출처를 확인해야 한다.

## 백업과 복구

```bash
./backup.sh /srv/documents /srv/backups/documents
```

- `backup.sh`는 ACL/확장 속성을 포함해 `tar.gz`로 백업하고 백업 파일
  권한을 600으로 제한한다. 자동 실행 예시는
  [examples/backup.cron](examples/backup.cron) 참고(등록은 하지 않음).
- 복원: `tar --acls --xattrs -xzf <백업파일> -C /복원할/위치`
- 권한만 다시 적용하려면 `setup.sh`를 같은 대상으로 재실행한다(멱등).
  submissions를 다시 열어야 하면 관리자가
  `sudo chmod 1730 /srv/documents/submissions`(접수) 후 마감 시
  `sudo chmod 555 /srv/documents/submissions`로 되돌린다.
- 휴지통에서 지운 파일은 `trash.sh --restore`로 되돌린다. 휴지통까지
  비운 파일은 백업에서만 복구할 수 있다.

## 파일 구성

| 파일 | 설명 |
| --- | --- |
| `setup.sh` | 데모/실제 서버 권한 적용 (가드 포함) |
| `trash.sh` | 삭제 대신 휴지통 이동·목록·복원 |
| `verify.sh` | 임시 디렉터리 실제 검증 시나리오 |
| `backup.sh` | 권한 포함 백업 |
| `docs/verification.md` | 실제 검증 출력과 미실행 항목 |
| `docs/learning-notes.md` | rwx, sticky bit, setuid/setgid, ACL 정리 |
| `examples/backup.cron` | 자동 백업 cron 예시 |
| `storage/` | 폴더 구조 뼈대 (실제 권한은 setup.sh가 적용) |

## 테스트 방법

```bash
bash verify.sh   # 임시 디렉터리에서 권한 거부/허용 동작 검증 (시스템 변경 없음)
```
