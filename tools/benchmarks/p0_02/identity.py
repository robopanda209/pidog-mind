"""Raspberry Pi 4 hardware identity checks for P0-02."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

from safety import SafetyError

DEVICE_TREE_PATHS = (
    Path("/proc/device-tree/model"),
    Path("/sys/firmware/devicetree/base/model"),
)
PI4_MODEL_MARKERS = (
    "raspberry pi 4 model b",
    "raspberry pi 4 model b rev",
)


def read_device_tree_model(
    paths: tuple[Path, ...] = DEVICE_TREE_PATHS,
    reader: Callable[[Path], str] | None = None,
) -> str | None:
    def _default_reader(path: Path) -> str:
        return path.read_text(encoding="utf-8", errors="replace")

    read = reader or _default_reader
    for path in paths:
        try:
            raw = read(path)
        except OSError:
            continue
        model = raw.replace("\x00", "").strip()
        if model:
            return model
    return None


def classify_hardware(platform: str, model: str | None) -> str:
    if platform != "linux":
        return "non-linux"
    if not model:
        return "missing"
    lowered = model.lower()
    if "raspberry pi 5" in lowered:
        return "pi5"
    if any(marker in lowered for marker in PI4_MODEL_MARKERS) or lowered.startswith(
        "raspberry pi 4 model b"
    ):
        return "pi4"
    if "raspberry pi" in lowered:
        return "unsupported-pi"
    return "ordinary-linux"


def assert_raspberry_pi_4(
    platform: str | None = None,
    model: str | None = None,
    model_reader: Callable[[], str | None] | None = None,
) -> str:
    current_platform = sys.platform if platform is None else platform
    current_model = model
    if current_model is None:
        current_model = (model_reader or read_device_tree_model)()
    kind = classify_hardware(current_platform, current_model)
    if kind == "pi4":
        return current_model or ""
    reasons = {
        "non-linux": "This host is not Linux; PC results are not a substitute.",
        "missing": "Device-tree hardware identification is missing or unreadable.",
        "pi5": "Raspberry Pi 5 is not the P0-02 target.",
        "unsupported-pi": f"Unsupported Raspberry Pi model: {current_model}",
        "ordinary-linux": f"Ordinary Linux computer is not a Raspberry Pi 4: {current_model}",
    }
    raise SafetyError(
        "P0-02 measurements require a Raspberry Pi 4 Model B. " + reasons[kind]
    )
