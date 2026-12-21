"""data_cleanup.cleanup 단위 테스트.

실행 (미션 루트에서):
    python3 -m unittest discover -s tests -v
또는:
    python3 -m unittest tests.test_cleanup -v
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

MISSION_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MISSION_ROOT))

from data_cleanup.cleanup import (  # noqa: E402
    find_candidates,
    run_cleanup,
    validate_target_dir,
)


def make_file(path: Path, age_days: float, content: str = "내용\n") -> Path:
    """파일을 만들고 mtime을 age_days일 전으로 조작한다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    mtime = time.time() - age_days * 86400
    os.utime(path, (mtime, mtime))
    return path


class CleanupTestCase(unittest.TestCase):
    """임시 디렉터리 기반 공통 준비."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.target = base / "target"
        self.target.mkdir()
        self.archive_dir = base / "archive"
        self.backup_dir = base / "backups"
        self.log_dir = base / "logs"

    def run_tool(self, **overrides: object):
        """테스트용 기본값으로 run_cleanup을 호출한다."""
        kwargs: dict[str, object] = dict(
            target_dir=self.target,
            retention_days=30,
            mode="archive",
            archive_dir=self.archive_dir,
            backup_dir=self.backup_dir,
            log_dir=self.log_dir,
        )
        kwargs.update(overrides)
        return run_cleanup(**kwargs)  # type: ignore[arg-type]


class TestDryRun(CleanupTestCase):
    def test_dry_run_does_not_delete_anything(self) -> None:
        """기본 dry-run은 대상을 세기만 하고 실제로 지우지 않는다."""
        old = make_file(self.target / "old.txt", age_days=90)
        result = self.run_tool()  # execute 기본값 False
        self.assertTrue(result.dry_run)
        self.assertEqual(len(result.candidates), 1)
        self.assertTrue(old.exists(), "dry-run인데 파일이 사라졌습니다")
        self.assertIsNone(result.backup_path)
        self.assertEqual(result.freed_size, 0)

    def test_only_old_files_are_candidates(self) -> None:
        """보관 기간을 초과한 파일만 대상으로 선정된다."""
        make_file(self.target / "old.txt", age_days=31)
        make_file(self.target / "sub" / "older.txt", age_days=365)
        make_file(self.target / "recent.txt", age_days=1)
        make_file(self.target / "edge.txt", age_days=29)
        candidates = find_candidates(self.target, retention_days=30)
        names = {str(c.relative_path) for c in candidates}
        self.assertEqual(names, {"old.txt", "sub/older.txt"})


class TestSafety(CleanupTestCase):
    def test_rejects_root_home_and_system_dirs(self) -> None:
        """루트, 홈 자체, 시스템 디렉터리는 거부된다."""
        for dangerous in (Path("/"), Path.home(), Path("/etc"),
                          Path("/usr"), Path("/var"), Path("/etc/passwd").parent):
            with self.subTest(path=str(dangerous)):
                with self.assertRaises(ValueError):
                    validate_target_dir(dangerous)

    def test_rejects_missing_and_file_paths(self) -> None:
        """없는 경로와 파일 경로는 거부된다."""
        with self.assertRaises(ValueError):
            validate_target_dir(self.target / "no_such_dir")
        a_file = make_file(self.target / "a.txt", age_days=1)
        with self.assertRaises(ValueError):
            validate_target_dir(a_file)

    def test_accepts_normal_directory(self) -> None:
        """일반 디렉터리는 통과한다."""
        self.assertEqual(validate_target_dir(self.target),
                         self.target.resolve())


class TestExecute(CleanupTestCase):
    def test_execute_creates_backup_zip(self) -> None:
        """--execute 시 처리 전에 백업 zip이 생성된다."""
        make_file(self.target / "old.txt", age_days=90, content="백업될 내용\n")
        result = self.run_tool(mode="delete", execute=True)
        self.assertIsNotNone(result.backup_path)
        assert result.backup_path is not None
        self.assertTrue(result.backup_path.exists())
        with zipfile.ZipFile(result.backup_path) as zf:
            self.assertEqual(zf.namelist(), ["old.txt"])
            self.assertEqual(zf.read("old.txt").decode("utf-8"), "백업될 내용\n")
        self.assertFalse((self.target / "old.txt").exists())

    def test_archive_moves_preserving_relative_path(self) -> None:
        """archive 방식은 상대 경로를 유지해 이동한다."""
        make_file(self.target / "sub" / "old.txt", age_days=90)
        make_file(self.target / "recent.txt", age_days=1)
        result = self.run_tool(mode="archive", execute=True)
        self.assertEqual(len(result.succeeded), 1)
        self.assertEqual(len(result.failed), 0)
        self.assertTrue((self.archive_dir / "sub" / "old.txt").exists())
        self.assertFalse((self.target / "sub" / "old.txt").exists())
        self.assertTrue((self.target / "recent.txt").exists())

    def test_delete_and_compress_modes(self) -> None:
        """delete는 지우고, compress는 zip으로 묶은 뒤 원본을 지운다."""
        make_file(self.target / "old1.txt", age_days=90)
        result = self.run_tool(mode="delete", execute=True)
        self.assertEqual(len(result.succeeded), 1)
        self.assertFalse((self.target / "old1.txt").exists())
        self.assertGreater(result.freed_size, 0)

        make_file(self.target / "old2.txt", age_days=90)
        result = self.run_tool(mode="compress", execute=True)
        self.assertEqual(len(result.succeeded), 1)
        self.assertFalse((self.target / "old2.txt").exists())
        assert result.compressed_path is not None
        with zipfile.ZipFile(result.compressed_path) as zf:
            self.assertEqual(zf.namelist(), ["old2.txt"])

    def test_log_file_is_written(self) -> None:
        """실행 후 대상/결과/시각이 담긴 로그 파일이 남는다."""
        make_file(self.target / "old.txt", age_days=90)
        result = self.run_tool(mode="delete", execute=True)
        assert result.log_path is not None
        self.assertTrue(result.log_path.exists())
        text = result.log_path.read_text(encoding="utf-8")
        self.assertIn("old.txt", text)
        self.assertIn("성공", text)


class TestPolicies(CleanupTestCase):
    def test_hidden_and_symlink_excluded_by_default(self) -> None:
        """숨김 파일과 심볼릭 링크는 기본 제외, 옵션으로 숨김만 포함 가능."""
        make_file(self.target / "old.txt", age_days=90)
        make_file(self.target / ".hidden_old.txt", age_days=90)
        link = self.target / "link.txt"
        try:
            link.symlink_to("old.txt")
        except OSError:
            self.skipTest("심볼릭 링크를 만들 수 없는 환경")

        names = {str(c.relative_path)
                 for c in find_candidates(self.target, retention_days=30)}
        self.assertEqual(names, {"old.txt"})

        names = {str(c.relative_path) for c in find_candidates(
            self.target, retention_days=30, include_hidden=True)}
        self.assertEqual(names, {"old.txt", ".hidden_old.txt"})


if __name__ == "__main__":
    unittest.main()
