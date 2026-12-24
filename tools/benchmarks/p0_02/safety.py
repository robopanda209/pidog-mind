"""Safety guards for P0-02 benchmarks.

These helpers never import pidog, never construct Pidog(), and never start
the Mind runtime. They also refuse to open the live memory database.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


FORBIDDEN_IMPORTS = ("pidog", "pidog_mind", "robot_hat")
LIVE_DB_NAMES = ("mind.db", "mind.db-wal", "mind.db-shm", "mind.db-journal")
TEMP_ABORT_C = 80.0


class SafetyError(RuntimeError):
    """Raised when a benchmark would violate P0-02 restrictions."""


def assert_linux_pi_environment() -> None:
    if sys.platform != "linux":
        raise SafetyError(
            "P0-02 measurements must run on the Raspberry Pi 4. "
            "This host is not Linux; PC results are not a substitute."
        )


def assert_no_forbidden_modules_loaded() -> None:
    loaded = [name for name in FORBIDDEN_IMPORTS if name in sys.modules]
    if loaded:
        raise SafetyError(
            "Forbidden modules already imported: " + ", ".join(loaded)
        )


def refuse_live_database(path: Path) -> None:
    resolved = path.resolve()
    if resolved.name in LIVE_DB_NAMES or resolved.name.startswith("mind.db"):
        raise SafetyError(f"Refusing to open live database path: {resolved}")


def read_temp_c() -> float | None:
    thermal = Path("/sys/class/thermal/thermal_zone0/temp")
    if thermal.exists():
        try:
            return int(thermal.read_text(encoding="utf-8").strip()) / 1000.0
        except (OSError, ValueError):
            return None
    return None


def abort_if_unsafe(temp_c: float | None, throttled_hex: str | None) -> None:
    if temp_c is not None and temp_c >= TEMP_ABORT_C:
        raise SafetyError(f"Temperature {temp_c:.1f} C reached abort threshold")
    if throttled_hex:
        try:
            bits = int(throttled_hex, 16)
        except ValueError:
            return
        # Bit 0: undervoltage now. Bit 2: currently throttled.
        if bits & 0x1 or bits & 0x4:
            raise SafetyError(
                f"Power or thermal protection active (throttled={throttled_hex})"
            )


def env_flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}
