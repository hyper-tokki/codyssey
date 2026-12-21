#!/usr/bin/env python3
"""시스템 상태 점검 도구 (Codyssey 미션 4-3).

Python 표준 라이브러리만 사용해 Linux의 /proc 파일시스템과
shutil.disk_usage()로 CPU·메모리·디스크·네트워크·프로세스·업타임을 수집한다.

- 기본 출력: 사람이 읽는 한국어 요약
- --json: 기계 판독용 JSON
- 실행마다 타임스탬프가 붙은 한 줄 로그를 logs/monitor.log에 남긴다.
- 임계값 초과 시 경고 메시지를 출력하고 종료 코드 1을 반환한다.
- 시스템 상태를 바꾸는 동작(프로세스 종료 등)은 하지 않는다. 읽기 전용 수집 +
  로그 파일 기록만 수행한다.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import sys
import time
from datetime import datetime
from pathlib import Path

# monitor/ 의 부모가 미션 루트다. logs/는 미션 루트 아래에 둔다.
MONITOR_DIR = Path(__file__).resolve().parent
MISSION_DIR = MONITOR_DIR.parent
DEFAULT_CONFIG_PATH = MONITOR_DIR / "config.json"

DEFAULT_CONFIG = {
    "thresholds": {
        "cpu_percent": 80,
        "memory_percent": 85,
        "disk_percent": 90,
    },
    "disk_paths": ["/"],
    "cpu_sample_interval_sec": 0.5,
    "top_process_count": 5,
    "log": {
        # 미션 루트 기준 상대 경로
        "file": "logs/monitor.log",
        "max_bytes": 1048576,  # 1 MiB
        "backup_count": 5,     # monitor.log.1 ~ monitor.log.5 보관
    },
}

# /proc/net/tcp 의 st(상태) 코드 일부
TCP_STATES = {
    "01": "ESTABLISHED",
    "02": "SYN_SENT",
    "03": "SYN_RECV",
    "04": "FIN_WAIT1",
    "05": "FIN_WAIT2",
    "06": "TIME_WAIT",
    "07": "CLOSE",
    "08": "CLOSE_WAIT",
    "09": "LAST_ACK",
    "0A": "LISTEN",
    "0B": "CLOSING",
}


# --------------------------------------------------------------------------
# 설정
# --------------------------------------------------------------------------
def _merge(base: dict, override: dict) -> dict:
    """중첩 dict를 재귀적으로 병합한다(override 우선)."""
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(path: Path) -> dict:
    """config.json을 읽어 기본값과 병합한다. 파일이 없으면 기본값만 쓴다."""
    if not path.exists():
        return json.loads(json.dumps(DEFAULT_CONFIG))  # 깊은 복사
    with path.open(encoding="utf-8") as fh:
        user_config = json.load(fh)
    if not isinstance(user_config, dict):
        raise ValueError("설정 파일의 최상위 값은 JSON 객체여야 합니다.")
    return _merge(json.loads(json.dumps(DEFAULT_CONFIG)), user_config)


# --------------------------------------------------------------------------
# 수집기 (각 항목은 실패해도 예외를 밖으로 던지지 않고 error를 담아 반환)
# --------------------------------------------------------------------------
def _read_cpu_times() -> tuple[int, int]:
    """/proc/stat 첫 줄에서 (전체 시간, 유휴 시간)을 jiffies 단위로 읽는다."""
    with open("/proc/stat", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("cpu "):
                fields = [int(v) for v in line.split()[1:]]
                break
        else:
            raise ValueError("/proc/stat에서 cpu 줄을 찾지 못했습니다.")
    # user nice system idle iowait irq softirq steal guest guest_nice
    idle = fields[3] + (fields[4] if len(fields) > 4 else 0)  # idle + iowait
    return sum(fields), idle


def collect_cpu(sample_interval: float) -> dict:
    """짧은 간격으로 두 번 샘플링해 그 사이 구간의 CPU 사용률을 계산한다."""
    try:
        total1, idle1 = _read_cpu_times()
        time.sleep(max(0.0, sample_interval))
        total2, idle2 = _read_cpu_times()
        total_delta = total2 - total1
        idle_delta = idle2 - idle1
        if total_delta <= 0:
            raise ValueError("CPU 시간 델타가 0 이하입니다.")
        usage = (1.0 - idle_delta / total_delta) * 100.0
        return {
            "usage_percent": round(max(0.0, min(100.0, usage)), 1),
            "sample_interval_sec": sample_interval,
            "cpu_count": os.cpu_count(),
        }
    except Exception as exc:  # graceful: 한 항목 실패가 전체를 멈추지 않게
        return {"usage_percent": None, "error": str(exc)}


def collect_memory() -> dict:
    """/proc/meminfo에서 메모리 사용률을 계산한다.

    사용량은 MemTotal - MemAvailable 로 본다. MemAvailable은 캐시를 비우면
    실제로 쓸 수 있는 양을 커널이 추정한 값이라 MemFree보다 현실적이다.
    """
    try:
        info: dict[str, int] = {}
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                parts = rest.split()
                if parts:
                    info[key.strip()] = int(parts[0])  # 단위 kB
        total_kb = info["MemTotal"]
        available_kb = info.get("MemAvailable", info.get("MemFree", 0))
        used_kb = total_kb - available_kb
        return {
            "total_mb": round(total_kb / 1024, 1),
            "used_mb": round(used_kb / 1024, 1),
            "available_mb": round(available_kb / 1024, 1),
            "usage_percent": round(used_kb / total_kb * 100.0, 1) if total_kb else None,
        }
    except Exception as exc:
        return {"usage_percent": None, "error": str(exc)}


def collect_disks(paths: list[str]) -> list[dict]:
    """주요 경로별 디스크 사용량을 shutil.disk_usage()로 수집한다."""
    disks = []
    for raw_path in paths:
        path = os.path.expanduser(str(raw_path))
        try:
            usage = shutil.disk_usage(path)
            disks.append(
                {
                    "path": path,
                    "total_gb": round(usage.total / 1024**3, 2),
                    "used_gb": round(usage.used / 1024**3, 2),
                    "free_gb": round(usage.free / 1024**3, 2),
                    "usage_percent": round(usage.used / usage.total * 100.0, 1)
                    if usage.total
                    else None,
                }
            )
        except Exception as exc:
            disks.append({"path": path, "usage_percent": None, "error": str(exc)})
    return disks


def collect_network() -> dict:
    """/proc/net/{tcp,tcp6,udp,udp6}를 세어 소켓/연결 상태를 요약한다."""
    result: dict = {"protocols": {}, "tcp_states": {}, "total_sockets": 0}
    errors = []
    for proto in ("tcp", "tcp6", "udp", "udp6"):
        try:
            with open(f"/proc/net/{proto}", encoding="utf-8") as fh:
                lines = fh.readlines()[1:]  # 첫 줄은 헤더
            count = len([ln for ln in lines if ln.strip()])
            result["protocols"][proto] = count
            result["total_sockets"] += count
            if proto.startswith("tcp"):
                for line in lines:
                    fields = line.split()
                    if len(fields) > 3:
                        state = TCP_STATES.get(fields[3].upper(), fields[3])
                        result["tcp_states"][state] = (
                            result["tcp_states"].get(state, 0) + 1
                        )
        except Exception as exc:
            result["protocols"][proto] = None
            errors.append(f"{proto}: {exc}")
    if errors:
        result["error"] = "; ".join(errors)
    return result


def _process_snapshot() -> dict[int, dict]:
    """/proc/<pid>/stat 를 스캔해 프로세스별 이름·RSS·CPU 시간을 읽는다."""
    page_size = os.sysconf("SC_PAGE_SIZE")
    clk_tck = os.sysconf("SC_CLK_TCK")
    snapshot: dict[int, dict] = {}
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        pid = int(entry)
        try:
            with open(f"/proc/{pid}/stat", encoding="utf-8") as fh:
                raw = fh.read()
            # comm(2번 필드)은 괄호로 감싸져 있고 공백/괄호를 포함할 수 있어
            # 마지막 ')' 기준으로 나눈다.
            name = raw[raw.index("(") + 1 : raw.rindex(")")]
            rest = raw[raw.rindex(")") + 2 :].split()
            # rest[0]=state(3번)부터이므로 utime(14번)=rest[11],
            # stime(15번)=rest[12], rss(24번, 페이지 수)=rest[21]
            cpu_ticks = int(rest[11]) + int(rest[12])
            rss_bytes = int(rest[21]) * page_size
            snapshot[pid] = {
                "pid": pid,
                "name": name,
                "rss_mb": round(rss_bytes / 1024**2, 1),
                "cpu_time_sec": round(cpu_ticks / clk_tck, 2),
                "_cpu_ticks": cpu_ticks,
            }
        except Exception:
            # 스캔 도중 종료된 프로세스 등은 조용히 건너뛴다.
            continue
    return snapshot


def collect_top_processes(count: int, sample_interval: float) -> list[dict]:
    """메모리(RSS) 기준 상위 프로세스를 반환한다.

    CPU 사용률(%)도 두 번의 스냅샷 차이로 함께 계산해 참고값으로 넣는다.
    """
    try:
        clk_tck = os.sysconf("SC_CLK_TCK")
        first = _process_snapshot()
        time.sleep(max(0.0, sample_interval))
        second = _process_snapshot()
        processes = []
        for pid, proc in second.items():
            prev = first.get(pid)
            if prev is not None and sample_interval > 0:
                delta_sec = (proc["_cpu_ticks"] - prev["_cpu_ticks"]) / clk_tck
                cpu_percent = round(delta_sec / sample_interval * 100.0, 1)
            else:
                cpu_percent = None
            processes.append(
                {
                    "pid": proc["pid"],
                    "name": proc["name"],
                    "rss_mb": proc["rss_mb"],
                    "cpu_percent": cpu_percent,
                    "cpu_time_sec": proc["cpu_time_sec"],
                }
            )
        processes.sort(key=lambda p: p["rss_mb"], reverse=True)
        return processes[:count]
    except Exception as exc:
        return [{"error": str(exc)}]


def collect_uptime() -> dict:
    """/proc/uptime 첫 값(부팅 후 경과 초)을 읽는다."""
    try:
        with open("/proc/uptime", encoding="utf-8") as fh:
            seconds = float(fh.read().split()[0])
        total = int(seconds)
        days, rem = divmod(total, 86400)
        hours, rem = divmod(rem, 3600)
        minutes, secs = divmod(rem, 60)
        human = f"{days}일 {hours}시간 {minutes}분 {secs}초"
        return {"seconds": round(seconds, 1), "human": human}
    except Exception as exc:
        return {"seconds": None, "human": None, "error": str(exc)}


# --------------------------------------------------------------------------
# 경고 판정 / 로그
# --------------------------------------------------------------------------
def evaluate_warnings(report: dict, thresholds: dict) -> list[str]:
    warnings: list[str] = []

    def check(label: str, value, threshold) -> None:
        if value is not None and threshold is not None and value >= threshold:
            warnings.append(
                f"[경고] {label} 사용률 {value}%가 임계값 {threshold}% 이상입니다."
            )

    check("CPU", report["cpu"].get("usage_percent"), thresholds.get("cpu_percent"))
    check(
        "메모리",
        report["memory"].get("usage_percent"),
        thresholds.get("memory_percent"),
    )
    for disk in report["disks"]:
        check(
            f"디스크({disk['path']})",
            disk.get("usage_percent"),
            thresholds.get("disk_percent"),
        )
    return warnings


def rotate_log_if_needed(log_path: Path, incoming_bytes: int,
                         max_bytes: int, backup_count: int) -> None:
    """로그가 max_bytes를 넘기게 되면 .1, .2 … 순으로 회전시킨다.

    정책: 현재 파일이 (기존 크기 + 쓸 내용) > max_bytes 이면
    monitor.log.(n-1) → monitor.log.n 으로 밀어내고, backup_count를
    넘는 가장 오래된 파일은 삭제한다. backup_count가 0이면 회전 없이
    현재 파일을 비운다(잘라내기).
    """
    if max_bytes <= 0 or not log_path.exists():
        return
    if log_path.stat().st_size + incoming_bytes <= max_bytes:
        return
    if backup_count <= 0:
        log_path.write_text("", encoding="utf-8")
        return
    oldest = log_path.with_name(f"{log_path.name}.{backup_count}")
    if oldest.exists():
        oldest.unlink()
    for index in range(backup_count - 1, 0, -1):
        src = log_path.with_name(f"{log_path.name}.{index}")
        if src.exists():
            src.rename(log_path.with_name(f"{log_path.name}.{index + 1}"))
    log_path.rename(log_path.with_name(f"{log_path.name}.1"))


def write_log(report: dict, log_config: dict) -> Path:
    """타임스탬프가 붙은 요약 한 줄을 로그 파일에 append 한다."""
    raw = str(log_config.get("file", "logs/monitor.log"))
    log_path = Path(raw).expanduser()
    if not log_path.is_absolute():
        log_path = MISSION_DIR / log_path
    log_path.parent.mkdir(parents=True, exist_ok=True)

    cpu = report["cpu"].get("usage_percent")
    mem = report["memory"].get("usage_percent")
    disk_summary = ",".join(
        f"{d['path']}:{d.get('usage_percent')}%" for d in report["disks"]
    )
    line = (
        f"{report['timestamp']} status={report['status']} "
        f"cpu={cpu}% memory={mem}% disk=[{disk_summary}] "
        f"sockets={report['network'].get('total_sockets')} "
        f"uptime_sec={report['uptime'].get('seconds')}"
    )
    if report["warnings"]:
        line += " warnings=" + " | ".join(report["warnings"])
    line += "\n"

    rotate_log_if_needed(
        log_path,
        len(line.encode("utf-8")),
        int(log_config.get("max_bytes", 1048576)),
        int(log_config.get("backup_count", 5)),
    )
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(line)
    return log_path


# --------------------------------------------------------------------------
# 출력
# --------------------------------------------------------------------------
def format_human(report: dict) -> str:
    lines = []
    lines.append(f"=== 시스템 상태 점검 ({report['timestamp']}) ===")
    lines.append(f"호스트: {report['hostname']}")

    cpu = report["cpu"]
    if cpu.get("usage_percent") is not None:
        lines.append(
            f"CPU 사용률: {cpu['usage_percent']}% "
            f"(코어 {cpu.get('cpu_count')}개, {cpu.get('sample_interval_sec')}초 샘플링)"
        )
    else:
        lines.append(f"CPU 사용률: 수집 실패 ({cpu.get('error')})")

    mem = report["memory"]
    if mem.get("usage_percent") is not None:
        lines.append(
            f"메모리 사용률: {mem['usage_percent']}% "
            f"({mem['used_mb']} / {mem['total_mb']} MiB, 가용 {mem['available_mb']} MiB)"
        )
    else:
        lines.append(f"메모리 사용률: 수집 실패 ({mem.get('error')})")

    for disk in report["disks"]:
        if disk.get("usage_percent") is not None:
            lines.append(
                f"디스크({disk['path']}) 사용률: {disk['usage_percent']}% "
                f"({disk['used_gb']} / {disk['total_gb']} GiB, 여유 {disk['free_gb']} GiB)"
            )
        else:
            lines.append(f"디스크({disk['path']}): 수집 실패 ({disk.get('error')})")

    net = report["network"]
    proto_summary = ", ".join(
        f"{name}={count}" for name, count in net.get("protocols", {}).items()
    )
    state_summary = ", ".join(
        f"{state}={count}"
        for state, count in sorted(net.get("tcp_states", {}).items())
    )
    lines.append(f"네트워크 소켓: 총 {net.get('total_sockets')}개 ({proto_summary})")
    if state_summary:
        lines.append(f"  TCP 상태별: {state_summary}")
    if net.get("error"):
        lines.append(f"  (일부 수집 실패: {net['error']})")

    lines.append("상위 프로세스 (메모리 RSS 기준):")
    for rank, proc in enumerate(report["top_processes"], start=1):
        if "error" in proc:
            lines.append(f"  수집 실패 ({proc['error']})")
            break
        cpu_pct = proc.get("cpu_percent")
        cpu_text = f"{cpu_pct}%" if cpu_pct is not None else "측정 불가"
        lines.append(
            f"  {rank}. PID {proc['pid']} {proc['name']} "
            f"- RSS {proc['rss_mb']} MiB, CPU {cpu_text}, "
            f"누적 CPU 시간 {proc['cpu_time_sec']}초"
        )

    uptime = report["uptime"]
    if uptime.get("human"):
        lines.append(f"업타임: {uptime['human']} ({uptime['seconds']}초)")
    else:
        lines.append(f"업타임: 수집 실패 ({uptime.get('error')})")

    if report["warnings"]:
        lines.append("경고:")
        lines.extend(f"  {warning}" for warning in report["warnings"])
    else:
        lines.append("경고: 없음 (모든 항목이 임계값 미만)")
    lines.append(f"상태: {report['status']}")
    return "\n".join(lines)


def build_report(config: dict) -> dict:
    sample_interval = float(config.get("cpu_sample_interval_sec", 0.5))
    report = {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "hostname": socket.gethostname(),
        "cpu": collect_cpu(sample_interval),
        "memory": collect_memory(),
        "disks": collect_disks(config.get("disk_paths", ["/"])),
        "network": collect_network(),
        "top_processes": collect_top_processes(
            int(config.get("top_process_count", 5)), sample_interval
        ),
        "uptime": collect_uptime(),
        "thresholds": config.get("thresholds", {}),
    }
    report["warnings"] = evaluate_warnings(report, report["thresholds"])
    report["status"] = "warning" if report["warnings"] else "ok"
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="CPU·메모리·디스크·네트워크·프로세스·업타임을 점검합니다."
    )
    parser.add_argument(
        "--json", action="store_true", help="사람용 요약 대신 JSON으로 출력"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help=f"설정 파일 경로 (기본: {DEFAULT_CONFIG_PATH})",
    )
    parser.add_argument(
        "--no-log", action="store_true", help="로그 파일에 기록하지 않음"
    )
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
    except Exception as exc:
        print(f"설정 파일을 읽지 못했습니다: {exc}", file=sys.stderr)
        return 2

    report = build_report(config)

    if not args.no_log:
        try:
            write_log(report, config.get("log", {}))
        except Exception as exc:  # 로그 실패가 점검 결과 출력을 막지 않게
            print(f"로그 기록 실패: {exc}", file=sys.stderr)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_human(report))

    # 경고가 있으면 1: cron/systemd에서 실패로 감지해 알림에 연결할 수 있다.
    return 1 if report["warnings"] else 0


if __name__ == "__main__":
    sys.exit(main())
