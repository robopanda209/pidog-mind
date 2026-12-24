#!/usr/bin/env python3
"""Collect a sanitized Raspberry Pi inventory for P0-02.

Does not import pidog, start Mind, or print network addresses.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from safety import (
    SafetyError,
    assert_linux_pi_environment,
    assert_no_forbidden_modules_loaded,
)


def _run(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return (result.stdout or "").strip()


def _read(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _python_module(name: str) -> dict[str, str | bool]:
    try:
        module = __import__(name)
    except Exception as exc:
        return {"available": False, "detail": type(exc).__name__}
    version = getattr(module, "__version__", "") or getattr(module, "VERSION", "")
    return {"available": True, "detail": str(version)}


def collect() -> dict:
    assert_linux_pi_environment()
    assert_no_forbidden_modules_loaded()
    model = _read("/proc/device-tree/model").replace("\x00", "")
    meminfo = _read("/proc/meminfo")
    mem_total_kb = ""
    for line in meminfo.splitlines():
        if line.startswith("MemTotal:"):
            mem_total_kb = line.split()[1]
            break
    governors = sorted(
        {
            path.read_text(encoding="utf-8").strip()
            for path in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_governor")
        }
    )
    freqs = []
    for path in sorted(Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq")):
        try:
            freqs.append(int(path.read_text(encoding="utf-8").strip()) / 1000.0)
        except (OSError, ValueError):
            continue
    disk = shutil.disk_usage("/")
    running = _run(["systemctl", "list-units", "--type=service", "--state=running", "--no-pager", "--no-legend"])
    service_names = []
    for line in running.splitlines():
        parts = line.split()
        if parts:
            service_names.append(parts[0])
    interesting = [
        name
        for name in service_names
        if any(
            token in name.lower()
            for token in ("pidog", "mind", "camera", "pulse", "vosk", "ssh", "vnc")
        )
    ]
    processes = _run(["ps", "-eo", "comm="])
    process_names = sorted({line.strip() for line in processes.splitlines() if line.strip()})
    watch = [
        name
        for name in process_names
        if any(token in name.lower() for token in ("pidog", "python", "vilib", "vosk", "piper"))
    ]
    return {
        "model": model,
        "machine": platform.machine(),
        "kernel": platform.release(),
        "os": _read("/etc/os-release"),
        "python": sys.version.split()[0],
        "cpu_count": os.cpu_count(),
        "mem_total_kb": mem_total_kb,
        "governors": governors,
        "cpu_mhz": freqs,
        "root_total_gb": round(disk.total / (1024**3), 2),
        "root_free_gb": round(disk.free / (1024**3), 2),
        "temp_c": _run(["vcgencmd", "measure_temp"]),
        "throttled": _run(["vcgencmd", "get_throttled"]),
        "arm_freq": _run(["vcgencmd", "measure_clock", "arm"]),
        "relevant_running_services": interesting,
        "relevant_process_names": watch,
        "python_modules": {
            "vilib": _python_module("vilib"),
            "cv2": _python_module("cv2"),
            "numpy": _python_module("numpy"),
            "vosk": _python_module("vosk"),
            "sounddevice": _python_module("sounddevice"),
            "flask": _python_module("flask"),
            "sunfounder_voice_assistant": _python_module("sunfounder_voice_assistant"),
        },
        "piper_models_present": Path.home().joinpath(".piper_models").exists(),
        "vosk_models_present": Path.home().joinpath(".vosk_models").exists(),
        "notes": [
            "Network addresses, hostnames, and account names are omitted.",
            "Live database contents are not read.",
            "Pidog() is not constructed.",
        ],
    }


def main() -> int:
    try:
        data = collect()
    except SafetyError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    json.dump(data, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
