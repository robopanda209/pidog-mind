"""Safety guards for P0-02 benchmarks.

These helpers never import pidog, never construct Pidog(), and never start
the Mind runtime. They also refuse to open the live memory database.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path


FORBIDDEN_IMPORTS = ("pidog", "pidog_mind", "robot_hat")
LIVE_DB_NAMES = ("mind.db", "mind.db-wal", "mind.db-shm", "mind.db-journal")
TEMP_ABORT_C = 80.0
MISSING_TELEMETRY_POLICY = "abort"


class SafetyError(RuntimeError):
    """Raised when a benchmark would violate P0-02 restrictions."""


def assert_no_forbidden_modules_loaded() -> None:
    loaded = [name for name in FORBIDDEN_IMPORTS if name in sys.modules]
    if loaded:
        raise SafetyError("Forbidden modules already imported: " + ", ".join(loaded))


def refuse_live_database(path: Path) -> None:
    resolved = path.resolve()
    names = {resolved.name, *(part for part in resolved.parts)}
    if resolved.name in LIVE_DB_NAMES or resolved.name.startswith("mind.db"):
        raise SafetyError(f"Refusing to open live database path: {resolved}")
    if "mind.db" in names:
        raise SafetyError(f"Refusing to open live database path: {resolved}")


def create_scratch_database(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        prefix="p0_02_scratch_",
        suffix=".db",
        dir=directory,
        delete=False,
    )
    path = Path(handle.name)
    handle.close()
    refuse_live_database(path)
    return path


def remove_scratch_database(path: Path, created: set[Path]) -> None:
    resolved = path.resolve()
    if resolved not in {item.resolve() for item in created}:
        raise SafetyError(f"Refusing to delete a file the benchmark did not create: {path}")
    refuse_live_database(path)
    if path.exists():
        path.unlink()
    for suffix in ("-wal", "-shm", "-journal"):
        extra = Path(str(path) + suffix)
        if extra.exists():
            extra.unlink()


def read_temp_c() -> float | None:
    thermal = Path("/sys/class/thermal/thermal_zone0/temp")
    if thermal.exists():
        try:
            return int(thermal.read_text(encoding="utf-8").strip()) / 1000.0
        except (OSError, ValueError):
            return None
    return None


def evaluate_safety(
    temp_c: float | None,
    throttled_hex: str | None,
    missing_policy: str = MISSING_TELEMETRY_POLICY,
) -> None:
    missing = temp_c is None or not throttled_hex
    if missing:
        if missing_policy == "abort":
            raise SafetyError(
                "Safety telemetry unavailable "
                f"(temp_c={temp_c}, throttled={throttled_hex}); policy={missing_policy}"
            )
        return
    if temp_c >= TEMP_ABORT_C:
        raise SafetyError(f"Temperature {temp_c:.1f} C reached abort threshold")
    try:
        bits = int(str(throttled_hex), 16)
    except ValueError as exc:
        raise SafetyError(f"Unrecognized throttle telemetry: {throttled_hex}") from exc
    # Bit 0: undervoltage now. Bit 2: currently throttled.
    if bits & 0x1 or bits & 0x4:
        raise SafetyError(f"Power or thermal protection active (throttled={throttled_hex})")
