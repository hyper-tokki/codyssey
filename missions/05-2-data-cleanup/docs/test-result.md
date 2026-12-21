# 테스트 결과

2026-12-21에 실제로 실행한 출력 기록이다. 샘플 데이터·아카이브·백업·로그
파일 자체는 저장소에 남기지 않으며(.gitignore), `make_samples.py`로 언제든
같은 샘플을 다시 만들 수 있다.

## 단위 테스트

`python3 -m unittest discover -s tests -v` 실행 결과 (10개 전부 통과):

```text
test_dry_run_does_not_delete_anything (test_cleanup.TestDryRun.test_dry_run_does_not_delete_anything)
기본 dry-run은 대상을 세기만 하고 실제로 지우지 않는다. ... ok
test_only_old_files_are_candidates (test_cleanup.TestDryRun.test_only_old_files_are_candidates)
보관 기간을 초과한 파일만 대상으로 선정된다. ... ok
test_archive_moves_preserving_relative_path (test_cleanup.TestExecute.test_archive_moves_preserving_relative_path)
archive 방식은 상대 경로를 유지해 이동한다. ... ok
test_delete_and_compress_modes (test_cleanup.TestExecute.test_delete_and_compress_modes)
delete는 지우고, compress는 zip으로 묶은 뒤 원본을 지운다. ... ok
test_execute_creates_backup_zip (test_cleanup.TestExecute.test_execute_creates_backup_zip)
--execute 시 처리 전에 백업 zip이 생성된다. ... ok
test_log_file_is_written (test_cleanup.TestExecute.test_log_file_is_written)
실행 후 대상/결과/시각이 담긴 로그 파일이 남는다. ... ok
test_hidden_and_symlink_excluded_by_default (test_cleanup.TestPolicies.test_hidden_and_symlink_excluded_by_default)
숨김 파일과 심볼릭 링크는 기본 제외, 옵션으로 숨김만 포함 가능. ... ok
test_accepts_normal_directory (test_cleanup.TestSafety.test_accepts_normal_directory)
일반 디렉터리는 통과한다. ... ok
test_rejects_missing_and_file_paths (test_cleanup.TestSafety.test_rejects_missing_and_file_paths)
없는 경로와 파일 경로는 거부된다. ... ok
test_rejects_root_home_and_system_dirs (test_cleanup.TestSafety.test_rejects_root_home_and_system_dirs)
루트, 홈 자체, 시스템 디렉터리는 거부된다. ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.016s

OK
```

## 샘플 실행 (dry-run → --execute archive)

```text
$ python3 make_samples.py
샘플 생성 위치: /home/hatch/workspace/codyssey/missions/05-2-data-cleanup/sample_data
  - old_report.txt (파일, 수정 2026-09-22)
  - old_logs/app.log (파일, 수정 2026-10-22)
  - data/old_data.csv (파일, 수정 2026-11-06)
  - recent.txt (파일, 수정 2026-12-20)
  - today.txt (파일, 수정 2026-12-21)
  - .hidden_old.txt (파일, 수정 2026-09-22)
  - link_to_old_report.txt (심볼릭 링크, 수정 2026-12-21)
보관 기간 30일 기준 예상 대상: old_report.txt, old_logs/app.log, data/old_data.csv (숨김 파일과 심볼릭 링크는 기본 제외)

$ python3 data_cleanup/cleanup.py   # 기본 dry-run
대상 디렉터리: /home/hatch/workspace/codyssey/missions/05-2-data-cleanup/sample_data
보관 기간: 30일 (mtime 기준 초과 파일만 대상)
처리 방식: archive
실행 모드: dry-run (실제 삭제/이동 없음)
대상 파일: 3개, 총 31.2 KiB
  - data/old_data.csv (9.7 KiB, 수정 2026-11-06 10:41:40)
  - old_logs/app.log (15.6 KiB, 수정 2026-10-22 10:41:40)
  - old_report.txt (5.9 KiB, 수정 2026-09-22 10:41:40)
dry-run이라 아무것도 처리하지 않았습니다. 실제로 처리하려면 --execute 옵션을 붙이세요.
로그 파일: /home/hatch/workspace/codyssey/missions/05-2-data-cleanup/data_cleanup/logs/cleanup_20261221_104140.log

$ ls -a sample_data   # dry-run 후에도 그대로
.
..
.hidden_old.txt
data
link_to_old_report.txt
old_logs
old_report.txt
recent.txt
today.txt

$ python3 data_cleanup/cleanup.py --execute   # archive 방식 실제 실행
대상 디렉터리: /home/hatch/workspace/codyssey/missions/05-2-data-cleanup/sample_data
보관 기간: 30일 (mtime 기준 초과 파일만 대상)
처리 방식: archive
실행 모드: execute
대상 파일: 3개, 총 31.2 KiB
  - data/old_data.csv (9.7 KiB, 수정 2026-11-06 10:41:40)
  - old_logs/app.log (15.6 KiB, 수정 2026-10-22 10:41:40)
  - old_report.txt (5.9 KiB, 수정 2026-09-22 10:41:40)
백업 파일: /home/hatch/workspace/codyssey/missions/05-2-data-cleanup/backups/backup_20261221_104140.zip
요약: 성공 3개, 실패 0개, 확보 용량 31.2 KiB
로그 파일: /home/hatch/workspace/codyssey/missions/05-2-data-cleanup/data_cleanup/logs/cleanup_20261221_104140_1.log

$ find sample_data archive backups -type f | sort
archive/data/old_data.csv
archive/old_logs/app.log
archive/old_report.txt
backups/backup_20261221_104140.zip
sample_data/.hidden_old.txt
sample_data/recent.txt
sample_data/today.txt

$ python3 data_cleanup/cleanup.py --target / --execute
오류: 안전 검사 거부: 루트 디렉터리(/)는 정리 대상으로 지정할 수 없습니다.
종료 코드: 2
```

확인한 점:

- dry-run에서는 오래된 파일 3개(총 31.2 KiB)만 대상으로 잡혔고, 실행 후에도
  `sample_data/` 내용이 그대로였다. 숨김 파일 `.hidden_old.txt`와 심볼릭
  링크 `link_to_old_report.txt`, 새 파일 `recent.txt`·`today.txt`는 제외됐다.
- `--execute`에서는 백업 zip(`backups/backup_*.zip`)이 먼저 생성된 뒤
  상대 경로를 유지해 `archive/`로 이동했고, 요약은 성공 3개·실패 0개·
  확보 용량 31.2 KiB였다.
- `--target /` 지정은 안전 검사에서 거부됐고 종료 코드는 2였다.

## 실행 로그 예시

`--execute` 실행 후 `data_cleanup/logs/`에 남은 로그 파일 내용:

```text
시각: 2026-12-21T10:41:40
대상 디렉터리: /home/hatch/workspace/codyssey/missions/05-2-data-cleanup/sample_data
처리 방식: archive
실행 모드: execute
백업 파일: /home/hatch/workspace/codyssey/missions/05-2-data-cleanup/backups/backup_20261221_104140.zip
대상 파일: 3개, 총 31.2 KiB
- data/old_data.csv (9.7 KiB): 성공
- old_logs/app.log (15.6 KiB): 성공
- old_report.txt (5.9 KiB): 성공
요약: 성공 3개, 실패 0개, 확보 용량 31.2 KiB
```
