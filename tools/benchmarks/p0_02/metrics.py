"""Host metrics for P0-02. Uses /proc and sysfs only; no extra packages."""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def cpu_times() -> tuple[list[int], list[list[int]]]:
    text = _read_text(Path("/proc/stat")) or ""
    total: list[int] = []
    cores: list[list[int]] = []
    for line in text.splitlines():
        if not line.startswith("cpu"):
            continue
        parts = line.split()
        values = [int(item) for item in parts[1:]]
        if parts[0] == "cpu":
            total = values
        else:
            cores.append(values)
    return total, cores


def cpu_percent(prev: list[int], curr: list[int]) -> float:
    if not prev or not curr:
        return 0.0
    prev_idle = prev[3] + (prev[4] if len(prev) > 4 else 0)
    curr_idle = curr[3] + (curr[4] if len(curr) > 4 else 0)
    prev_total = sum(prev)
    curr_total = sum(curr)
    delta_total = curr_total - prev_total
    delta_idle = curr_idle - prev_idle
    if delta_total <= 0:
        return 0.0
    return max(0.0, min(100.0, 100.0 * (1.0 - (delta_idle / delta_total))))


def meminfo() -> dict[str, int]:
    data: dict[str, int] = {}
    text = _read_text(Path("/proc/meminfo")) or ""
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        number = rest.strip().split()[0]
        try:
            data[key] = int(number)
        except ValueError:
            continue
    return data


def process_rss_kb(pid: int | None = None) -> int | None:
    status = Path(f"/proc/{pid or os.getpid()}/status")
    text = _read_text(status)
    if not text:
        return None
    for line in text.splitlines():
        if line.startswith("VmRSS:"):
            try:
                return int(line.split()[1])
            except (IndexError, ValueError):
                return None
    return None


def cpu_freq_mhz() -> float | None:
    path = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq")
    text = _read_text(path)
    if not text:
        return None
    try:
        return int(text.strip()) / 1000.0
    except ValueError:
        return None


def temperature_c() -> float | None:
    text = _read_text(Path("/sys/class/thermal/thermal_zone0/temp"))
    if not text:
        return None
    try:
        return int(text.strip()) / 1000.0
    except ValueError:
        return None


def throttled_hex() -> str | None:
    try:
        import subprocess

        result = subprocess.run(
            ["vcgencmd", "get_throttled"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    line = (result.stdout or "").strip()
    if "=" in line:
        return line.split("=", 1)[1].strip()
    return line or None


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def summarize(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"avg": None, "p95": None, "max": None, "min": None, "n": 0}
    return {
        "avg": sum(values) / len(values),
        "p95": percentile(values, 95),
        "max": max(values),
        "min": min(values),
        "n": len(values),
    }


class Sampler:
    def __init__(
        self,
        cpu_reader: Callable[[], tuple[list[int], list[list[int]]]] | None = None,
        mem_reader: Callable[[], dict[str, int]] | None = None,
        temp_reader: Callable[[], float | None] | None = None,
        freq_reader: Callable[[], float | None] | None = None,
        throttle_reader: Callable[[], str | None] | None = None,
        rss_reader: Callable[[], int | None] | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.cpu_reader = cpu_reader or cpu_times
        self.mem_reader = mem_reader or meminfo
        self.temp_reader = temp_reader or temperature_c
        self.freq_reader = freq_reader or cpu_freq_mhz
        self.throttle_reader = throttle_reader or throttled_hex
        self.rss_reader = rss_reader or process_rss_kb
        self.clock = clock or time.monotonic
        self.samples: dict[str, list[float]] = defaultdict(list)
        self.core_samples: list[list[float]] = []
        self.series: list[dict[str, Any]] = []
        self._prev_total, self._prev_cores = self.cpu_reader()
        self.errors: list[str] = []

    def sample(self) -> dict[str, Any]:
        total, cores = self.cpu_reader()
        cpu = cpu_percent(self._prev_total, total)
        core_pct = [
            cpu_percent(prev, curr) for prev, curr in zip(self._prev_cores, cores)
        ]
        self._prev_total, self._prev_cores = total, cores
        info = self.mem_reader()
        mem_avail_mb = info.get("MemAvailable", 0) / 1024.0
        swap_used_mb = (info.get("SwapTotal", 0) - info.get("SwapFree", 0)) / 1024.0
        rss_kb = self.rss_reader()
        temp = self.temp_reader()
        freq = self.freq_reader()
        throttle = self.throttle_reader()
        row = {
            "monotonic_s": self.clock(),
            "cpu_pct": cpu,
            "core_pct": core_pct,
            "mem_available_mb": mem_avail_mb,
            "swap_used_mb": swap_used_mb,
            "rss_mb": None if rss_kb is None else rss_kb / 1024.0,
            "temp_c": temp,
            "cpu_mhz": freq,
            "throttled": throttle,
        }
        self.series.append(row)
        self.samples["cpu_pct"].append(cpu)
        self.core_samples.append(core_pct)
        self.samples["mem_available_mb"].append(mem_avail_mb)
        self.samples["swap_used_mb"].append(swap_used_mb)
        if rss_kb is not None:
            self.samples["rss_mb"].append(rss_kb / 1024.0)
        if temp is not None:
            self.samples["temp_c"].append(temp)
        if freq is not None:
            self.samples["cpu_mhz"].append(freq)
        return row

    def summary(self) -> dict[str, Any]:
        core_avg: list[float] = []
        if self.core_samples:
            width = max(len(row) for row in self.core_samples)
            for index in range(width):
                values = [row[index] for row in self.core_samples if len(row) > index]
                core_avg.append(sum(values) / len(values) if values else 0.0)
        return {
            "cpu_pct": summarize(self.samples["cpu_pct"]),
            "core_pct_avg": core_avg,
            "mem_available_mb": summarize(self.samples["mem_available_mb"]),
            "swap_used_mb": summarize(self.samples["swap_used_mb"]),
            "rss_mb": summarize(self.samples["rss_mb"]),
            "temp_c": summarize(self.samples["temp_c"]),
            "cpu_mhz": summarize(self.samples["cpu_mhz"]),
            "sample_count": len(self.samples["cpu_pct"]),
        }
