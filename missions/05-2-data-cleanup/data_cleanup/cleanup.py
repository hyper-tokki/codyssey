#!/usr/bin/env python3
"""오래된 파일을 안전하게 정리하는 데이터 정리 도구.

기본 동작은 dry-run이다. 즉, 보관 기간을 초과한 파일의 목록·개수·총 용량만
출력하고 실제로는 아무것도 삭제·이동하지 않는다. ``--execute`` 옵션을
명시했을 때에만 백업 zip을 먼저 만든 뒤 설정된 방식(delete/archive/compress)
으로 처리한다.

정책
----
- 대상 선정: 파일의 수정 시각(mtime)이 보관 기간을 초과한 파일만 대상이다.
- 심볼릭 링크: 따라가지 않으며 기본적으로 대상에서 제외한다. 링크가 가리키는
  원본이 의도치 않게 삭제되는 사고를 막기 위해서다.
- 숨김 파일: 이름이 ``.`` 으로 시작하는 파일·디렉터리는 기본 제외하며,
  ``--include-hidden`` 옵션으로만 포함할 수 있다.
- 안전 검사: 대상 디렉터리가 ``/`` 이거나 홈 디렉터리 자체이거나 시스템
  디렉터리(``/etc``, ``/usr`` 등)이면 실행을 거부한다.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

MODES = ("delete", "archive", "compress")

# 대상 지정을 거부할 시스템 디렉터리 (그 하위 경로 포함).
SYSTEM_DIRS = (
    Path("/etc"),
    Path("/usr"),
    Path("/bin"),
    Path("/sbin"),
    Path("/var"),
    Path("/System"),
    Path("/Library"),
    Path("/proc"),
    Path("/sys"),
    Path("/dev"),
    Path("/boot"),
)

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config.json"


@dataclass
class Candidate:
    """정리 대상 파일 하나."""

    path: Path
    relative_path: Path
    size: int
    mtime: float


@dataclass
class CleanupResult:
    """한 번의 정리 실행 결과 요약."""

    mode: str
    dry_run: bool
    target_dir: Path
    candidates: list[Candidate] = field(default_factory=list)
    succeeded: list[Candidate] = field(default_factory=list)
    failed: list[tuple[Candidate, str]] = field(default_factory=list)
    backup_path: Optional[Path] = None
    compressed_path: Optional[Path] = None
    log_path: Optional[Path] = None

    @property
    def total_size(self) -> int:
        """대상 파일 전체 용량(바이트)."""
        return sum(c.size for c in self.candidates)

    @property
    def freed_size(self) -> int:
        """대상 디렉터리에서 확보한 용량(바이트). dry-run이면 0."""
        if self.dry_run:
            return 0
        return sum(c.size for c in self.succeeded)


def human_size(num_bytes: int) -> str:
    """바이트 수를 사람이 읽기 쉬운 단위 문자열로 바꾼다."""
    size = float(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.1f} TiB"  # pragma: no cover


def load_config(config_path: Path) -> dict[str, Any]:
    """JSON 설정 파일을 읽어 dict로 반환한다.

    설정 안의 상대 경로는 설정 파일이 있는 디렉터리를 기준으로 해석한다
    (호출하는 쪽에서 :func:`resolve_config_path` 로 변환).
    """
    with config_path.open(encoding="utf-8") as fh:
        config = json.load(fh)
    if not isinstance(config, dict):
        raise ValueError(f"설정 파일 형식이 올바르지 않습니다: {config_path}")
    return config


def resolve_config_path(raw: str, config_path: Path) -> Path:
    """설정값 경로를 절대 경로로 바꾼다. 상대 경로는 설정 파일 위치 기준."""
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = config_path.resolve().parent / path
    return path


def validate_target_dir(target_dir: Path) -> Path:
    """대상 디렉터리가 안전한지 검사하고 정규화된 경로를 반환한다.

    ``/``, 홈 디렉터리 자체, 시스템 디렉터리(및 그 하위)는 거부한다.
    존재하지 않거나 디렉터리가 아닌 경로도 거부한다.
    """
    resolved = target_dir.expanduser().resolve()

    if resolved == Path("/"):
        raise ValueError(
            "안전 검사 거부: 루트 디렉터리(/)는 정리 대상으로 지정할 수 없습니다."
        )
    if resolved == Path.home().resolve():
        raise ValueError(
            "안전 검사 거부: 홈 디렉터리 자체는 정리 대상으로 지정할 수 없습니다. "
            "홈 아래의 구체적인 하위 디렉터리를 지정하세요."
        )
    for system_dir in SYSTEM_DIRS:
        if resolved == system_dir or system_dir in resolved.parents:
            raise ValueError(
                f"안전 검사 거부: 시스템 디렉터리({system_dir}) 또는 그 하위는 "
                f"정리 대상으로 지정할 수 없습니다: {resolved}"
            )
    if not resolved.exists():
        raise ValueError(f"대상 디렉터리가 존재하지 않습니다: {resolved}")
    if not resolved.is_dir():
        raise ValueError(f"대상 경로가 디렉터리가 아닙니다: {resolved}")
    return resolved


def _is_hidden(relative_path: Path) -> bool:
    """상대 경로 구성 요소 중 하나라도 숨김 이름이면 True."""
    return any(part.startswith(".") for part in relative_path.parts)


def find_candidates(
    target_dir: Path,
    retention_days: float,
    include_hidden: bool = False,
    now: Optional[float] = None,
    exclude_dirs: Iterable[Path] = (),
) -> list[Candidate]:
    """보관 기간을 초과한 파일 목록을 찾는다.

    심볼릭 링크(파일·디렉터리 모두)는 따라가지 않고 제외한다. 숨김 파일은
    ``include_hidden`` 이 True일 때만 포함한다. ``exclude_dirs`` 아래의
    파일(예: 대상 안에 있는 백업/아카이브 디렉터리)도 제외한다.
    """
    if retention_days < 0:
        raise ValueError("보관 기간(retention_days)은 0 이상이어야 합니다.")
    cutoff = (time.time() if now is None else now) - retention_days * 86400
    # 대상 디렉터리 안에 있는 제외 경로만 의미가 있다. 대상의 부모 등을
    # 제외 목록에 넣었다고 전체가 제외되는 일이 없도록 걸러 낸다.
    target_resolved = target_dir.resolve()
    excluded = [
        resolved
        for resolved in (Path(d).expanduser().resolve() for d in exclude_dirs)
        if resolved == target_resolved or target_resolved in resolved.parents
    ]
    candidates: list[Candidate] = []

    for dirpath, dirnames, filenames in os.walk(target_dir, followlinks=False):
        current = Path(dirpath)
        # 심볼릭 링크 디렉터리, 숨김 디렉터리, 제외 디렉터리는 내려가지 않는다.
        kept: list[str] = []
        for name in dirnames:
            sub = current / name
            if sub.is_symlink():
                continue
            if not include_hidden and name.startswith("."):
                continue
            if any(sub.resolve() == ex or ex in sub.resolve().parents
                   for ex in excluded):
                continue
            kept.append(name)
        dirnames[:] = kept

        for name in filenames:
            path = current / name
            if path.is_symlink():
                continue  # 정책: 심볼릭 링크는 따라가지 않고 제외
            relative = path.relative_to(target_dir)
            if not include_hidden and _is_hidden(relative):
                continue  # 정책: 숨김 파일은 기본 제외
            try:
                stat = path.stat()
            except OSError:
                continue  # 검사 중 사라진 파일 등은 건너뛴다
            if stat.st_mtime < cutoff:
                candidates.append(
                    Candidate(
                        path=path,
                        relative_path=relative,
                        size=stat.st_size,
                        mtime=stat.st_mtime,
                    )
                )
    candidates.sort(key=lambda c: str(c.relative_path))
    return candidates


def create_backup(
    candidates: Sequence[Candidate],
    backup_dir: Path,
    timestamp: Optional[str] = None,
) -> Path:
    """대상 파일들을 상대 경로를 유지한 백업 zip으로 묶고 그 경로를 반환한다."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"backup_{stamp}.zip"
    # 같은 초에 두 번 실행돼도 덮어쓰지 않도록 접미사를 붙인다.
    counter = 1
    while backup_path.exists():
        backup_path = backup_dir / f"backup_{stamp}_{counter}.zip"
        counter += 1
    with zipfile.ZipFile(backup_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for cand in candidates:
            zf.write(cand.path, arcname=str(cand.relative_path))
    return backup_path


def _unique_destination(dest: Path) -> Path:
    """이미 존재하면 ``_1``, ``_2`` … 접미사를 붙인 빈 경로를 반환한다."""
    if not dest.exists() and not dest.is_symlink():
        return dest
    counter = 1
    while True:
        candidate = dest.with_name(f"{dest.stem}_{counter}{dest.suffix}")
        if not candidate.exists() and not candidate.is_symlink():
            return candidate
        counter += 1


def execute_cleanup(
    candidates: Sequence[Candidate],
    mode: str,
    archive_dir: Optional[Path] = None,
    timestamp: Optional[str] = None,
) -> tuple[list[Candidate], list[tuple[Candidate, str]], Optional[Path]]:
    """대상 파일들을 지정 방식으로 처리한다.

    건별 오류(권한 등)는 기록하고 계속 진행한다.
    (성공 목록, 실패 목록[(대상, 오류 메시지)], 압축 파일 경로) 를 반환한다.
    """
    if mode not in MODES:
        raise ValueError(f"알 수 없는 처리 방식입니다: {mode} (가능: {', '.join(MODES)})")

    succeeded: list[Candidate] = []
    failed: list[tuple[Candidate, str]] = []
    compressed_path: Optional[Path] = None

    if mode == "compress":
        if archive_dir is None:
            raise ValueError("compress 방식에는 아카이브 디렉터리가 필요합니다.")
        archive_dir.mkdir(parents=True, exist_ok=True)
        stamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
        compressed_path = _unique_destination(archive_dir / f"compressed_{stamp}.zip")
        # 압축이 통째로 성공한 파일만 원본을 삭제한다.
        archived: list[Candidate] = []
        try:
            with zipfile.ZipFile(
                compressed_path, "w", compression=zipfile.ZIP_DEFLATED
            ) as zf:
                for cand in candidates:
                    try:
                        zf.write(cand.path, arcname=str(cand.relative_path))
                        archived.append(cand)
                    except OSError as exc:
                        failed.append((cand, f"압축 실패: {exc}"))
        except OSError as exc:
            # zip 자체를 만들지 못하면 아무것도 삭제하지 않는다.
            return [], [(c, f"압축 파일 생성 실패: {exc}") for c in candidates], None
        for cand in archived:
            try:
                cand.path.unlink()
                succeeded.append(cand)
            except OSError as exc:
                failed.append((cand, f"압축 후 원본 삭제 실패: {exc}"))
        return succeeded, failed, compressed_path

    for cand in candidates:
        try:
            if mode == "delete":
                cand.path.unlink()
            else:  # archive: 상대 경로를 유지해 이동
                if archive_dir is None:
                    raise ValueError("archive 방식에는 아카이브 디렉터리가 필요합니다.")
                dest = _unique_destination(archive_dir / cand.relative_path)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(cand.path), str(dest))
            succeeded.append(cand)
        except (OSError, ValueError) as exc:
            failed.append((cand, str(exc)))
    return succeeded, failed, None


def write_log(result: CleanupResult, log_dir: Path, started_at: datetime) -> Path:
    """실행 대상·결과·시각을 로그 파일에 기록하고 그 경로를 반환한다."""
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = started_at.strftime("%Y%m%d_%H%M%S")
    log_path = _unique_destination(log_dir / f"cleanup_{stamp}.log")
    lines = [
        f"시각: {started_at.isoformat(timespec='seconds')}",
        f"대상 디렉터리: {result.target_dir}",
        f"처리 방식: {result.mode}",
        f"실행 모드: {'dry-run (실제 처리 없음)' if result.dry_run else 'execute'}",
    ]
    if result.backup_path is not None:
        lines.append(f"백업 파일: {result.backup_path}")
    if result.compressed_path is not None:
        lines.append(f"압축 파일: {result.compressed_path}")
    lines.append(f"대상 파일: {len(result.candidates)}개, "
                 f"총 {human_size(result.total_size)}")
    failed_map = {id(c): msg for c, msg in result.failed}
    succeeded_ids = {id(c) for c in result.succeeded}
    for cand in result.candidates:
        if result.dry_run:
            status = "대상 (dry-run, 처리 안 함)"
        elif id(cand) in succeeded_ids:
            status = "성공"
        else:
            status = f"실패: {failed_map.get(id(cand), '알 수 없는 오류')}"
        lines.append(f"- {cand.relative_path} ({human_size(cand.size)}): {status}")
    lines.append(
        f"요약: 성공 {len(result.succeeded)}개, 실패 {len(result.failed)}개, "
        f"확보 용량 {human_size(result.freed_size)}"
    )
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return log_path


def run_cleanup(
    target_dir: Path,
    retention_days: float,
    mode: str = "archive",
    archive_dir: Optional[Path] = None,
    backup_dir: Optional[Path] = None,
    log_dir: Optional[Path] = None,
    include_hidden: bool = False,
    execute: bool = False,
    now: Optional[float] = None,
) -> CleanupResult:
    """정리 한 번을 실행한다. ``execute=False``(기본)면 dry-run이다.

    실행 모드에서는 처리 전에 백업 zip을 먼저 만들며, 백업에 실패하면
    아무것도 처리하지 않고 예외를 전파한다.
    """
    if mode not in MODES:
        raise ValueError(f"알 수 없는 처리 방식입니다: {mode} (가능: {', '.join(MODES)})")
    target = validate_target_dir(target_dir)
    started_at = datetime.now()

    base_dir = Path(__file__).resolve().parent
    if archive_dir is None:
        archive_dir = target.parent / f"{target.name}_archive"
    if backup_dir is None:
        backup_dir = base_dir / "backups"
    if log_dir is None:
        log_dir = base_dir / "logs"
    # ``../backups`` 같은 경로가 출력·로그에 그대로 남지 않도록 정규화한다.
    archive_dir = archive_dir.expanduser().resolve()
    backup_dir = backup_dir.expanduser().resolve()
    log_dir = log_dir.expanduser().resolve()

    # 백업/아카이브/로그가 대상 안에 있어도 자기 자신을 정리하지 않게 제외한다.
    candidates = find_candidates(
        target,
        retention_days,
        include_hidden=include_hidden,
        now=now,
        exclude_dirs=[archive_dir, backup_dir, log_dir],
    )
    result = CleanupResult(
        mode=mode, dry_run=not execute, target_dir=target, candidates=candidates
    )

    if execute and candidates:
        result.backup_path = create_backup(candidates, backup_dir)
        succeeded, failed, compressed = execute_cleanup(
            candidates, mode, archive_dir=archive_dir
        )
        result.succeeded = succeeded
        result.failed = failed
        result.compressed_path = compressed

    result.log_path = write_log(result, log_dir, started_at)
    return result


def print_result(result: CleanupResult, retention_days: float) -> None:
    """실행 결과를 콘솔에 출력한다."""
    print(f"대상 디렉터리: {result.target_dir}")
    print(f"보관 기간: {retention_days:g}일 (mtime 기준 초과 파일만 대상)")
    print(f"처리 방식: {result.mode}")
    print(f"실행 모드: {'dry-run (실제 삭제/이동 없음)' if result.dry_run else 'execute'}")
    print(f"대상 파일: {len(result.candidates)}개, 총 {human_size(result.total_size)}")
    for cand in result.candidates:
        mtime = datetime.fromtimestamp(cand.mtime).strftime("%Y-%m-%d %H:%M:%S")
        print(f"  - {cand.relative_path} ({human_size(cand.size)}, 수정 {mtime})")
    if result.backup_path is not None:
        print(f"백업 파일: {result.backup_path}")
    if result.compressed_path is not None:
        print(f"압축 파일: {result.compressed_path}")
    for cand, message in result.failed:
        print(f"  ! 실패: {cand.relative_path} - {message}", file=sys.stderr)
    if result.dry_run:
        print("dry-run이라 아무것도 처리하지 않았습니다. "
              "실제로 처리하려면 --execute 옵션을 붙이세요.")
    else:
        print(f"요약: 성공 {len(result.succeeded)}개, 실패 {len(result.failed)}개, "
              f"확보 용량 {human_size(result.freed_size)}")
    if result.log_path is not None:
        print(f"로그 파일: {result.log_path}")


def build_parser() -> argparse.ArgumentParser:
    """CLI 인자 파서를 만든다."""
    parser = argparse.ArgumentParser(
        description="보관 기간을 초과한 오래된 파일을 정리합니다. 기본은 dry-run입니다."
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH,
                        help="설정 파일 경로 (기본: data_cleanup/config.json)")
    parser.add_argument("--target", type=Path, default=None,
                        help="대상 디렉터리 (설정 파일 값보다 우선)")
    parser.add_argument("--retention-days", type=float, default=None,
                        help="보관 기간(일). mtime이 이 기간을 초과한 파일만 대상")
    parser.add_argument("--mode", choices=MODES, default=None,
                        help="처리 방식: delete / archive / compress")
    parser.add_argument("--archive-dir", type=Path, default=None,
                        help="archive/compress 결과 디렉터리")
    parser.add_argument("--backup-dir", type=Path, default=None,
                        help="실행 전 백업 zip을 저장할 디렉터리")
    parser.add_argument("--log-dir", type=Path, default=None,
                        help="로그 파일을 저장할 디렉터리")
    parser.add_argument("--include-hidden", action="store_true", default=None,
                        help="숨김 파일도 대상에 포함 (기본: 제외)")
    parser.add_argument("--execute", action="store_true",
                        help="실제로 처리한다. 없으면 dry-run(목록만 출력)")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI 진입점. 성공 0, 안전 검사 거부 등 오류 시 2를 반환한다."""
    args = build_parser().parse_args(argv)

    config: dict[str, Any] = {}
    if args.config.exists():
        try:
            config = load_config(args.config)
        except (OSError, ValueError) as exc:
            print(f"오류: 설정 파일을 읽을 수 없습니다: {exc}", file=sys.stderr)
            return 2

    def cfg_path(key: str) -> Optional[Path]:
        raw = config.get(key)
        return resolve_config_path(str(raw), args.config) if raw else None

    target = args.target or cfg_path("target_dir")
    if target is None:
        print("오류: 대상 디렉터리가 지정되지 않았습니다. "
              "config.json의 target_dir 또는 --target 옵션을 사용하세요.",
              file=sys.stderr)
        return 2
    retention_days = (
        args.retention_days
        if args.retention_days is not None
        else float(config.get("retention_days", 30))
    )
    mode = args.mode or str(config.get("mode", "archive"))
    include_hidden = (
        bool(args.include_hidden)
        if args.include_hidden is not None
        else bool(config.get("include_hidden", False))
    )

    try:
        result = run_cleanup(
            target_dir=target,
            retention_days=retention_days,
            mode=mode,
            archive_dir=args.archive_dir or cfg_path("archive_dir"),
            backup_dir=args.backup_dir or cfg_path("backup_dir"),
            log_dir=args.log_dir or cfg_path("log_dir"),
            include_hidden=include_hidden,
            execute=args.execute,
        )
    except (ValueError, OSError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 2

    print_result(result, retention_days)
    return 1 if result.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
