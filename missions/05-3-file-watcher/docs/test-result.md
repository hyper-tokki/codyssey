# 테스트 결과 — 미션 5-3 파일 변경 기록 프로그램

실행 환경: Python 3.12.3, 2026-12-21. 아래 출력은 실제 실행 결과 그대로다
(시각은 실행 환경 시간대 UTC 기준 ISO 8601로 기록됨).

## 1. 단위 테스트 (unittest)

`python3 -m unittest discover -s tests -v` — 스냅샷 비교로
생성/수정/삭제/이름변경 감지, 해시 동일 시 수정 아님, 해시 변경 전/후 기록,
하위 폴더 옵션, 디바운스 묶음·상쇄, 이력 저장/재조회, 파일·기간·종류 필터,
시스템 폴더 거부 등 13개.

```
test_created_then_deleted_cancels (test_watcher.DebouncerTest.test_created_then_deleted_cancels) ... ok
test_repeated_modifications_merged (test_watcher.DebouncerTest.test_repeated_modifications_merged) ... ok
test_persistence_across_reopen (test_watcher.HistoryStoreTest.test_persistence_across_reopen) ... ok
test_query_filters (test_watcher.HistoryStoreTest.test_query_filters) ... ok
test_created_detected (test_watcher.SnapshotDiffTest.test_created_detected) ... ok
test_deleted_detected (test_watcher.SnapshotDiffTest.test_deleted_detected) ... ok
test_hash_change_records_before_and_after (test_watcher.SnapshotDiffTest.test_hash_change_records_before_and_after) ... ok
test_hash_same_means_not_modified (test_watcher.SnapshotDiffTest.test_hash_same_means_not_modified)
내용은 그대로인데 mtime만 바뀌면( touch ) 수정으로 기록하지 않는다. ... ok
test_modified_detected (test_watcher.SnapshotDiffTest.test_modified_detected) ... ok
test_recursive_option (test_watcher.SnapshotDiffTest.test_recursive_option) ... ok
test_renamed_detected_by_inode_and_hash (test_watcher.SnapshotDiffTest.test_renamed_detected_by_inode_and_hash) ... ok
test_missing_and_file_rejected (test_watcher.ValidateWatchDirTest.test_missing_and_file_rejected) ... ok
test_system_dirs_rejected (test_watcher.ValidateWatchDirTest.test_system_dirs_rejected) ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.011s

OK
```

## 2. 실제 시나리오 실행

임시 폴더를 `--interval 0.2 --debounce 0.3 --hash`로 감시하면서
파일 생성 → 수정 → 이름변경 → 삭제를 차례로 수행하고 Ctrl+C(SIGINT)로
종료한 뒤, 이력 조회 CLI(전체/종류별/파일별/기간별)를 실행했다.
생성·수정·이름변경·삭제 4건이 순서대로 기록됐고, 이름변경은 삭제+생성이
아닌 `renamed` 한 건으로, 해시는 변경 전/후가 함께 남았다.

```
감시 대상(임시 폴더): /tmp/watch-demo-afgehr5o
$ python3 -m file_watcher.watcher watch <임시폴더> --interval 0.2 --debounce 0.3 --hash
[조작] hello.txt 생성
[조작] hello.txt 수정(내용 추가)
[조작] hello.txt -> greeting.txt 이름변경
[조작] greeting.txt 삭제
[조작] Ctrl+C(SIGINT) 전송, 종료 코드 0
--- watcher 출력 ---
감시 시작: /tmp/watch-demo-afgehr5o (하위 폴더 포함, 간격 0.2초, 디바운스 0.3초, 해시 사용)
이력 파일: /home/hatch/workspace/codyssey/missions/05-3-file-watcher/file_watcher/data/history.jsonl / 종료: Ctrl+C
2026-12-21T10:41:46+00:00  created   hello.txt  (16B)  sha256:- -> 8d0648e42d05
2026-12-21T10:41:47+00:00  modified  hello.txt  (57B)  sha256:8d0648e42d05 -> 575ed9168b52
2026-12-21T10:41:48+00:00  renamed   hello.txt -> greeting.txt  (57B)  sha256:575ed9168b52 -> 575ed9168b52
2026-12-21T10:41:49+00:00  deleted   greeting.txt  (57B)  sha256:575ed9168b52 -> -
감시 종료: 총 4건 기록 (/home/hatch/workspace/codyssey/missions/05-3-file-watcher/file_watcher/data/history.jsonl)

=== 이력 조회 CLI ===
$ python3 -m file_watcher.watcher history (필터 없음)
2026-12-21T10:41:46+00:00  created   hello.txt  (16B)  sha256:- -> 8d0648e42d05
2026-12-21T10:41:47+00:00  modified  hello.txt  (57B)  sha256:8d0648e42d05 -> 575ed9168b52
2026-12-21T10:41:48+00:00  renamed   hello.txt -> greeting.txt  (57B)  sha256:575ed9168b52 -> 575ed9168b52
2026-12-21T10:41:49+00:00  deleted   greeting.txt  (57B)  sha256:575ed9168b52 -> -
총 4건

$ python3 -m file_watcher.watcher history --type renamed
2026-12-21T10:41:48+00:00  renamed   hello.txt -> greeting.txt  (57B)  sha256:575ed9168b52 -> 575ed9168b52
총 1건

$ python3 -m file_watcher.watcher history --file greeting
2026-12-21T10:41:48+00:00  renamed   hello.txt -> greeting.txt  (57B)  sha256:575ed9168b52 -> 575ed9168b52
2026-12-21T10:41:49+00:00  deleted   greeting.txt  (57B)  sha256:575ed9168b52 -> -
총 2건

$ python3 -m file_watcher.watcher history --since 2026-12-21
2026-12-21T10:41:46+00:00  created   hello.txt  (16B)  sha256:- -> 8d0648e42d05
2026-12-21T10:41:47+00:00  modified  hello.txt  (57B)  sha256:8d0648e42d05 -> 575ed9168b52
2026-12-21T10:41:48+00:00  renamed   hello.txt -> greeting.txt  (57B)  sha256:575ed9168b52 -> 575ed9168b52
2026-12-21T10:41:49+00:00  deleted   greeting.txt  (57B)  sha256:575ed9168b52 -> -
총 4건

=== 이력 파일 원본 (file_watcher/data/history.jsonl) ===
{"timestamp": "2026-12-21T10:41:46+00:00", "type": "created", "path": "hello.txt", "size": 16, "hash_after": "8d0648e42d053f74bd9c37413b282b7cc79170d02b0ac6ea5bc92860e14a1935"}
{"timestamp": "2026-12-21T10:41:47+00:00", "type": "modified", "path": "hello.txt", "size": 57, "hash_before": "8d0648e42d053f74bd9c37413b282b7cc79170d02b0ac6ea5bc92860e14a1935", "hash_after": "575ed9168b529ee5880312c06ea2fe2c0b94fa9965e2861327791ac6465a1060"}
{"timestamp": "2026-12-21T10:41:48+00:00", "type": "renamed", "path": "greeting.txt", "size": 57, "old_path": "hello.txt", "hash_before": "575ed9168b529ee5880312c06ea2fe2c0b94fa9965e2861327791ac6465a1060", "hash_after": "575ed9168b529ee5880312c06ea2fe2c0b94fa9965e2861327791ac6465a1060"}
{"timestamp": "2026-12-21T10:41:49+00:00", "type": "deleted", "path": "greeting.txt", "size": 57, "hash_before": "575ed9168b529ee5880312c06ea2fe2c0b94fa9965e2861327791ac6465a1060"}
```

## 확인 사항

- Ctrl+C(SIGINT) 후 종료 코드 0, 대기 중 이벤트까지 저장됨.
- 이력은 `file_watcher/data/history.jsonl`(JSONL)에 남아 재시작 후에도 조회 가능.
  실제 이력 파일은 `.gitignore`로 커밋에서 제외됨(`.gitkeep`만 유지).
- 파일 내용은 이력에 저장되지 않고 메타데이터만 기록됨.
