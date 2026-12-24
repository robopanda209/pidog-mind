from __future__ import annotations

import threading
import time
from typing import Any

from metrics import Sampler
from workloads import CameraBackend, Workload


class FakeSampler(Sampler):
    def __init__(self, temp_c: float | None = 50.0, throttled: str | None = "0x0") -> None:
        self.temp_c = temp_c
        self.throttled = throttled
        self.series = []
        self.samples = {"cpu_pct": [], "mem_available_mb": [], "swap_used_mb": [], "rss_mb": [], "temp_c": [], "cpu_mhz": []}
        self.core_samples = []

    def sample(self) -> dict[str, Any]:
        row = {
            "monotonic_s": time.monotonic(),
            "cpu_pct": 10.0,
            "core_pct": [10.0, 11.0, 9.0, 10.5],
            "mem_available_mb": 1500.0,
            "swap_used_mb": 0.0,
            "rss_mb": 40.0,
            "temp_c": self.temp_c,
            "cpu_mhz": 1500.0,
            "throttled": self.throttled,
        }
        self.series.append(row)
        return row

    def summary(self) -> dict[str, Any]:
        return {"sample_count": len(self.series), "temp_c": {"avg": self.temp_c}}


class SeqCamera(CameraBackend):
    def __init__(self, unique: bool = True, detect: bool = True) -> None:
        self.seq = 0
        self.unique = unique
        self.detect = detect
        self.mode = "capture"
        self.closed = False

    def start(self, mode: str) -> None:
        self.mode = mode

    def read(self) -> dict[str, Any]:
        if self.unique:
            self.seq += 1
        frame = f"frame-{self.seq}"
        params = {"hdf_flag": self.mode == "face" and self.detect, "odf_flag": self.mode == "person" and self.detect, "human_n": 0, "object_n": 0}
        return {
            "frame": frame,
            "seq": self.seq if self.unique else 1,
            "timestamp": time.monotonic(),
            "params": params,
            "objects": [],
        }

    def detection_active(self, mode: str) -> bool:
        return self.detect

    def close(self) -> None:
        self.closed = True


class DuplicateCamera(SeqCamera):
    def __init__(self) -> None:
        super().__init__(unique=False)


class FreezeAfterCamera(SeqCamera):
    def __init__(self, freeze_after: int) -> None:
        super().__init__(unique=True)
        self.freeze_after = freeze_after

    def read(self) -> dict[str, Any]:
        if self.seq < self.freeze_after:
            self.seq += 1
        frame = f"frame-{self.seq}"
        params = {"hdf_flag": False, "odf_flag": False, "human_n": 0, "object_n": 0}
        return {"frame": frame, "seq": self.seq, "timestamp": float(self.seq), "params": params, "objects": []}


class RecoveringCamera(SeqCamera):
    def __init__(self, stall_reads: int = 8) -> None:
        super().__init__(unique=True)
        self.stall_reads = stall_reads
        self.reads = 0
        self.frozen_seq = None

    def read(self) -> dict[str, Any]:
        self.reads += 1
        if self.reads == 4:
            self.frozen_seq = self.seq
        if self.frozen_seq is not None and self.reads < 4 + self.stall_reads:
            seq = self.frozen_seq
        else:
            self.seq += 1
            seq = self.seq
            self.frozen_seq = None
        return {
            "frame": f"frame-{seq}",
            "seq": seq,
            "timestamp": float(seq),
            "params": {},
            "objects": [],
        }


class StaticNoSeqCamera(CameraBackend):
    def start(self, mode: str) -> None:
        return None

    def read(self) -> dict[str, Any]:
        return {"frame": "same-scene", "seq": None, "timestamp": None, "params": {}, "objects": []}

    def close(self) -> None:
        return None


class TimedDetectionCamera(SeqCamera):
    def __init__(self, paired: bool = False, duration: bool = False) -> None:
        super().__init__(unique=True)
        self.paired = paired
        self.duration = duration

    def read(self) -> dict[str, Any]:
        data = super().read()
        data["detection_seq"] = self.seq
        data["detection_timestamp"] = time.monotonic()
        if self.duration:
            data["inference_duration_s"] = 0.012
        if self.paired:
            now = time.monotonic()
            data["inference_started"] = now - 0.01
            data["inference_completed"] = now
        return data


class FakeRecognizer:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.closed = False

    def listen(self, stream: bool = False) -> str:
        if self.fail:
            raise RuntimeError("vosk failed")
        time.sleep(0.01)
        return "discard me"

    def close(self) -> None:
        self.closed = True


class GatedRecognizer:
    def __init__(self) -> None:
        self.entered = threading.Event()
        self.release = threading.Event()
        self.fail_on_close = False
        self.closed = False
        self.calls = 0

    def listen(self, stream: bool = False) -> str:
        self.calls += 1
        self.entered.set()
        self.release.wait(timeout=2.0)
        if self.closed and self.fail_on_close:
            raise RuntimeError("listen aborted during cleanup")
        return "discard me"

    def close(self) -> None:
        self.closed = True
        self.release.set()


class GatedSynthesizer:
    def __init__(self) -> None:
        self.entered = threading.Event()
        self.release = threading.Event()
        self.fail = False
        self.calls = 0
        self.finished = threading.Event()

    def __call__(self, phrase: str) -> int:
        del phrase
        self.calls += 1
        self.entered.set()
        self.release.wait(timeout=2.0)
        self.finished.set()
        if self.fail:
            raise RuntimeError("synthesis failed")
        return 16


class StuckWorkload(Workload):
    def __init__(self) -> None:
        super().__init__("stuck")
        self._alive = True

    def start(self) -> None:
        self._started = True
        self.success_count = 1

    def reset_measurement(self) -> None:
        super().reset_measurement()
        self.success_count = 1

    def stop(self) -> None:
        self.unexpected_termination = True
        self.runtime_failures.append("worker_still_alive:stuck")

    def workers_alive(self) -> bool:
        return True
