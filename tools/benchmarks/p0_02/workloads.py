"""Isolated P0-02 workloads. No servo I/O, no Mind runtime, no live DB."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from typing import Any, Callable

from metrics import summarize
from safety import SafetyError, create_scratch_database, refuse_live_database, remove_scratch_database


STATUSES = ("measured", "partial", "unavailable", "failed", "aborted")


def classify_scenario(workload_statuses: list[str], aborted: bool = False) -> str:
    if aborted:
        return "aborted"
    if not workload_statuses:
        return "measured"
    if all(status == "measured" for status in workload_statuses):
        return "measured"
    if all(status == "unavailable" for status in workload_statuses):
        return "unavailable"
    if any(status == "aborted" for status in workload_statuses):
        return "aborted"
    if any(status == "measured" for status in workload_statuses):
        return "partial"
    if any(status == "partial" for status in workload_statuses):
        return "partial"
    if any(status == "failed" for status in workload_statuses):
        return "failed"
    return "unavailable"


def aggregate_run_status(scenario_statuses: list[str], abort_reason: str | None = None) -> str:
    if not scenario_statuses:
        return "failed"
    if any(status == "interrupted" for status in scenario_statuses):
        return "interrupted"
    if any(status == "aborted" for status in scenario_statuses):
        return "aborted"
    if all(status == "measured" for status in scenario_statuses):
        return "completed"
    if any(status == "measured" for status in scenario_statuses):
        return "partial"
    if any(status in {"failed", "unavailable", "partial"} for status in scenario_statuses):
        return "failed" if all(status == "failed" for status in scenario_statuses) else "partial"
    return "failed"


class Workload:
    kind = "generic"

    def __init__(self, name: str) -> None:
        self.name = name
        self.required = True
        self.status = "unavailable"
        self.startup_failures: list[str] = []
        self.runtime_failures: list[str] = []
        self.success_count = 0
        self.unexpected_termination = False
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._started = False
        self._measuring = False
        self._frozen = False
        self._lock = threading.RLock()
        self._window_id = 0
        self.cleanup_failures: list[str] = []
        self._frozen_snapshot: dict[str, Any] | None = None
        self.failure_count = 0
        self._measure_started_mono: float | None = None
        self._measure_ended_mono: float | None = None
        self._clock = time.monotonic

    def start(self) -> None:
        self._started = True

    def reset_measurement(self) -> None:
        with self._lock:
            self.runtime_failures = []
            self.success_count = 0
            self.failure_count = 0
            self.unexpected_termination = False
            self._window_id += 1
            self._measuring = True
            self._frozen = False
            self._frozen_snapshot = None
            self._measure_started_mono = self._clock()
            self._measure_ended_mono = None

    def freeze_measurement(self) -> None:
        with self._lock:
            self._measuring = False
            self._frozen = True
            self._measure_ended_mono = self._clock()
            self.mark_finished_status()
            self._frozen_snapshot = self._measurement_snapshot_unlocked()

    def begin_measured_operation(self) -> int | None:
        with self._lock:
            if self._measuring and not self._frozen:
                return self._window_id
            return None

    def accept_measured_operation(self, token: int | None) -> bool:
        with self._lock:
            return (
                token is not None
                and self._measuring
                and not self._frozen
                and token == self._window_id
            )

    def record_measured_success(self, token: int | None, on_accept: Callable[[], None] | None = None) -> bool:
        with self._lock:
            if (
                token is None
                or not self._measuring
                or self._frozen
                or token != self._window_id
            ):
                return False
            self.success_count += 1
            if on_accept is not None:
                on_accept()
            return True

    def record_measured_failure(self, token: int | None, reason: str) -> bool:
        with self._lock:
            if self._frozen or not self._measuring:
                self.cleanup_failures.append(reason)
                return False
            if token is None or token != self._window_id:
                return False
            self.failure_count += 1
            self.runtime_failures.append(reason)
            return True

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=3.0)
        alive = [thread.name for thread in self._threads if thread.is_alive()]
        if alive:
            self.cleanup_failures.append("worker_still_alive:" + ",".join(alive))
            if not self._frozen:
                self.unexpected_termination = True
                self.runtime_failures.append("worker_still_alive:" + ",".join(alive))

    def workers_alive(self) -> bool:
        return any(thread.is_alive() for thread in self._threads)

    def mark_finished_status(self) -> None:
        if self.startup_failures:
            self.status = "unavailable"
        elif self.unexpected_termination and self.success_count == 0:
            self.status = "failed"
        elif self.success_count > 0 and (self.runtime_failures or self.unexpected_termination):
            self.status = "partial"
        elif self.success_count > 0:
            self.status = "measured"
        elif self._started:
            self.status = "failed"
        else:
            self.status = "unavailable"

    def _measurement_snapshot_unlocked(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "status": self.status,
            "startup_failures": list(self.startup_failures),
            "runtime_failures": list(self.runtime_failures),
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "unexpected_termination": self.unexpected_termination,
            "measurement_elapsed_s": (
                None
                if self._measure_started_mono is None or self._measure_ended_mono is None
                else max(0.0, self._measure_ended_mono - self._measure_started_mono)
            ),
        }

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            if self._frozen and self._frozen_snapshot is not None:
                data = dict(self._frozen_snapshot)
            else:
                self.mark_finished_status()
                data = self._measurement_snapshot_unlocked()
        data["cleanup_failures"] = list(self.cleanup_failures)
        data["workers_alive"] = self.workers_alive()
        return data


def _fingerprint(frame: Any) -> str:
    if frame is None:
        return ""
    if hasattr(frame, "tobytes"):
        data = frame.tobytes()
        return hashlib.sha1(data[:4096] + data[-4096:]).hexdigest()
    return hashlib.sha1(repr(frame).encode("utf-8", errors="replace")).hexdigest()


class CameraBackend:
    def start(self, mode: str) -> None:
        raise NotImplementedError

    def read(self) -> dict[str, Any]:
        raise NotImplementedError

    def detection_active(self, mode: str) -> bool:
        return mode == "capture"

    def close(self) -> None:
        return None


class VilibCameraBackend(CameraBackend):
    def __init__(self) -> None:
        self._vilib = None
        self.mode = "capture"

    def start(self, mode: str) -> None:
        try:
            from vilib import Vilib
        except Exception as exc:
            raise SafetyError(f"vilib unavailable: {exc}") from exc
        self._vilib = Vilib
        self.mode = mode
        Vilib.camera_start(vflip=False, hflip=False)
        Vilib.display(local=False, web=False)
        if hasattr(Vilib, "face_detect_switch"):
            Vilib.face_detect_switch(mode == "face")
        if hasattr(Vilib, "object_detect_switch"):
            Vilib.object_detect_switch(mode == "person")

    def read(self) -> dict[str, Any]:
        img = getattr(self._vilib, "img", None)
        params = getattr(self._vilib, "detect_obj_parameter", {}) or {}
        seq = None
        timestamp = None
        for attr in ("frame_seq", "capture_seq", "frame_id", "img_seq"):
            if hasattr(self._vilib, attr):
                seq = getattr(self._vilib, attr)
                break
        for attr in ("frame_timestamp", "capture_timestamp", "img_timestamp"):
            if hasattr(self._vilib, attr):
                timestamp = getattr(self._vilib, attr)
                break
        objects = getattr(self._vilib, "object_detection_list_parameter", None)
        return {
            "frame": img,
            "seq": seq,
            "timestamp": timestamp,
            "params": dict(params) if isinstance(params, dict) else {},
            "objects": objects,
        }

    def detection_active(self, mode: str) -> bool:
        params = getattr(self._vilib, "detect_obj_parameter", {}) or {}
        if mode == "face":
            return bool(params.get("hdf_flag"))
        if mode == "person":
            return bool(params.get("odf_flag"))
        return True

    def close(self) -> None:
        if self._vilib is not None:
            try:
                self._vilib.camera_close()
            except Exception:
                pass


class CameraWorkload(Workload):
    kind = "camera"

    def __init__(
        self,
        mode: str = "capture",
        backend: CameraBackend | None = None,
        clock: Callable[[], float] | None = None,
        stall_timeout_s: float = 1.0,
    ) -> None:
        super().__init__(f"camera:{mode}")
        self.mode = mode
        self.backend = backend or VilibCameraBackend()
        self.clock = clock or time.monotonic
        self.stall_timeout_s = stall_timeout_s
        self.unique_frames = 0
        self.duplicate_reads = 0
        self.dropped_frames = 0
        self.capture_events = 0
        self.process_latencies_ms: list[float] = []
        self.detect_latencies_ms: list[float] = []
        self.capture_fps: float | None = None
        self.capture_fps_available = False
        self.dropped_available = False
        self.detection_verified = mode in {"capture", "motion"}
        self.detection_latency_available = False
        self.frozen_feed = False
        self._last_seq = None
        self._last_fingerprint = ""
        self._last_detection_seq = None
        self._measure_started = 0.0
        self._measure_ended = 0.0
        self._last_new_frame_mono: float | None = None
        self._reliable_frame_id = False
        self._final_snapshot: dict[str, Any] | None = None
        self._prev_gray = None

    def start(self) -> None:
        try:
            self.backend.start(self.mode)
            self._started = True
        except Exception as exc:
            self.startup_failures.append(str(exc))
            raise
        thread = threading.Thread(target=self._loop, name=self.name, daemon=True)
        self._threads.append(thread)
        thread.start()

    def reset_measurement(self) -> None:
        super().reset_measurement()
        self.unique_frames = 0
        self.duplicate_reads = 0
        self.dropped_frames = 0
        self.capture_events = 0
        self.process_latencies_ms = []
        self.detect_latencies_ms = []
        self.capture_fps = None
        self.detection_latency_available = False
        self.frozen_feed = False
        self._measure_started = self.clock()
        self._measure_ended = 0.0
        self._last_seq = None
        self._last_fingerprint = ""
        self._last_detection_seq = None
        self._last_new_frame_mono = None
        self._reliable_frame_id = False
        self._final_snapshot = None
        self._prev_gray = None

    def freeze_measurement(self) -> None:
        with self._lock:
            self._measure_ended = self.clock()
            self._measuring = False
            self._frozen = True
            self.mark_finished_status()
        data = self.snapshot()
        with self._lock:
            self._final_snapshot = dict(data)
            self._frozen_snapshot = dict(data)

    def _loop(self) -> None:
        while not self._stop.is_set():
            started = self.clock()
            try:
                sample = self.backend.read()
                frame = sample.get("frame")
                if frame is None:
                    time.sleep(0.01)
                    continue
                seq = sample.get("seq")
                timestamp = sample.get("timestamp")
                fingerprint = _fingerprint(frame)
                reliable = seq is not None or timestamp is not None
                is_new = False
                with self._lock:
                    if not self._measuring:
                        time.sleep(0.005)
                        continue
                    if reliable:
                        self._reliable_frame_id = True
                        self.capture_fps_available = seq is not None
                        self.dropped_available = seq is not None
                        marker = seq if seq is not None else timestamp
                        if self._last_seq is None or marker != self._last_seq:
                            if (
                                seq is not None
                                and self._last_seq is not None
                                and isinstance(seq, int)
                                and isinstance(self._last_seq, int)
                            ):
                                gap = seq - self._last_seq - 1
                                if gap > 0:
                                    self.dropped_frames += gap
                            is_new = True
                            self.capture_events += 1
                            self._last_seq = marker
                            self._last_new_frame_mono = self.clock()
                        else:
                            self.duplicate_reads += 1
                    else:
                        if fingerprint and fingerprint != self._last_fingerprint:
                            is_new = True
                            self._last_fingerprint = fingerprint
                        else:
                            self.duplicate_reads += 1
                if not is_new:
                    time.sleep(0.005)
                    continue
                detect_started = self.clock()
                process_ms = None
                if self.mode == "motion":
                    gray = frame.mean(axis=2) if getattr(frame, "ndim", 0) == 3 else frame
                    if self._prev_gray is not None:
                        _ = float(abs(gray.astype("float32") - self._prev_gray).mean())
                    self._prev_gray = gray.astype("float32")
                    process_ms = (self.clock() - detect_started) * 1000.0
                elif self.mode == "person":
                    objects = sample.get("objects")
                    params = sample.get("params") or {}
                    if objects is None and "object_n" not in params and "odf_flag" not in params:
                        with self._lock:
                            if self._measuring:
                                self.runtime_failures.append("person_detection_unverified")
                    else:
                        self.detection_verified = bool(self.backend.detection_active("person"))
                elif self.mode == "face":
                    params = sample.get("params") or {}
                    if "human_n" not in params and "hdf_flag" not in params:
                        with self._lock:
                            if self._measuring:
                                self.runtime_failures.append("face_detection_unverified")
                    else:
                        self.detection_verified = bool(self.backend.detection_active("face"))
                infer_ms = self._inference_latency_ms(sample)
                with self._lock:
                    if not self._measuring:
                        continue
                    if process_ms is not None:
                        self.detect_latencies_ms.append(process_ms)
                    if infer_ms is not None:
                        self.detection_latency_available = True
                        self.detect_latencies_ms.append(infer_ms)
                    self.unique_frames += 1
                    self.success_count += 1
                    self.process_latencies_ms.append((self.clock() - started) * 1000.0)
            except Exception as exc:
                with self._lock:
                    if self._measuring:
                        self.runtime_failures.append(type(exc).__name__)
            time.sleep(0.005)

    def _inference_latency_ms(self, sample: dict[str, Any]) -> float | None:
        duration = sample.get("inference_duration_s")
        if duration is not None:
            return float(duration) * 1000.0
        started = sample.get("inference_started")
        completed = sample.get("inference_completed")
        if started is None or completed is None:
            return None
        return max(0.0, (float(completed) - float(started)) * 1000.0)

    def stop(self) -> None:
        super().stop()
        self.backend.close()

    def mark_finished_status(self) -> None:
        ended = self._measure_ended or self.clock()
        if (
            self._reliable_frame_id
            and self._last_new_frame_mono is not None
            and (ended - self._last_new_frame_mono) >= self.stall_timeout_s
        ):
            self.frozen_feed = True
            self.runtime_failures.append("camera_stall")
            self.status = "failed"
            return
        if self._started and self.unique_frames == 0:
            self.status = "failed"
            self.runtime_failures.append("no_unique_camera_frames")
            return
        super().mark_finished_status()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            if self._final_snapshot is not None:
                data = dict(self._final_snapshot)
                data["cleanup_failures"] = list(self.cleanup_failures)
                data["workers_alive"] = self.workers_alive()
                return data
            data = super().snapshot()
            ended = self._measure_ended or self._measure_started
            elapsed = max(0.001, ended - self._measure_started) if self._measure_started else None
            unique_fps = None if not elapsed else self.unique_frames / elapsed
            if self.capture_fps_available and elapsed:
                self.capture_fps = self.capture_events / elapsed
            if self.mode in {"person", "face"} and not self.detection_verified:
                if self.status == "measured":
                    self.status = "partial"
                    data["status"] = "partial"
            data.update(
                {
                    "capture_fps": self.capture_fps if self.capture_fps_available else None,
                    "capture_fps_available": self.capture_fps_available,
                    "unique_processed_fps": unique_fps,
                    "unique_frames": self.unique_frames,
                    "duplicate_frame_reads": self.duplicate_reads,
                    "dropped_frames": self.dropped_frames if self.dropped_available else None,
                    "dropped_frames_available": self.dropped_available,
                    "capture_events": self.capture_events,
                    "process_latency_ms": summarize(list(self.process_latencies_ms)),
                    "process_latency_samples_ms": list(self.process_latencies_ms),
                    "detection_latency_ms": (
                        summarize(list(self.detect_latencies_ms))
                        if self.detection_latency_available
                        else None
                    ),
                    "detection_latency_available": self.detection_latency_available,
                    "detection_latency_samples_ms": list(self.detect_latencies_ms),
                    "detection_verified": self.detection_verified,
                    "frozen_feed": self.frozen_feed,
                    "reliable_frame_id": self._reliable_frame_id,
                    "stall_timeout_s": self.stall_timeout_s,
                    "measurement_elapsed_s": elapsed,
                    "polling_frequency_is_not_capture_fps": True,
                }
            )
            if self._frozen:
                self._final_snapshot = dict(data)
            return data


class SpeechWorkload(Workload):
    kind = "speech"

    def __init__(
        self,
        recognizer_factory: Callable[[], Any] | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        super().__init__("speech:vosk")
        self.recognizer_factory = recognizer_factory
        self.clock = clock or time.monotonic
        self._clock = self.clock
        self.listen_durations_ms: list[float] = []
        self.recognition_latencies_ms: list[float] = []
        self.recognition_latency_available = False
        self._recognizer = None
        self.operation_completed: threading.Event | None = None

    def start(self) -> None:
        try:
            if self.recognizer_factory is not None:
                self._recognizer = self.recognizer_factory()
            else:
                from sunfounder_voice_assistant.stt.vosk import Vosk

                recognizer = Vosk()
                recognizer.set_language("en-us")
                self._recognizer = recognizer
            self._started = True
        except Exception as exc:
            self.startup_failures.append(str(exc))
            raise SafetyError(f"speech unavailable: {exc}") from exc
        thread = threading.Thread(target=self._loop, name=self.name, daemon=True)
        self._threads.append(thread)
        thread.start()

    def reset_measurement(self) -> None:
        super().reset_measurement()
        self.listen_durations_ms = []
        self.recognition_latencies_ms = []

    def _loop(self) -> None:
        while not self._stop.is_set():
            token = self.begin_measured_operation()
            started = self.clock()
            try:
                result = self._recognizer.listen(stream=False)
                listen_ms = (self.clock() - started) * 1000.0
                del result
                def _accept() -> None:
                    self.listen_durations_ms.append(listen_ms)
                    processing = getattr(self._recognizer, "last_recognition_latency_s", None)
                    if processing is not None:
                        self.recognition_latency_available = True
                        self.recognition_latencies_ms.append(float(processing) * 1000.0)

                if self.record_measured_success(token, _accept) and self.operation_completed is not None:
                    self.operation_completed.set()
            except Exception as exc:
                self.record_measured_failure(token, type(exc).__name__)
                time.sleep(0.2)

    def stop(self) -> None:
        stopper = getattr(self._recognizer, "stop_listening_event", None)
        if stopper is not None:
            try:
                stopper.set()
            except Exception:
                pass
        closer = getattr(self._recognizer, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception:
                pass
        super().stop()

    def freeze_measurement(self) -> None:
        super().freeze_measurement()
        with self._lock:
            if self._frozen_snapshot is not None:
                self._frozen_snapshot.update(
                    {
                        "listen_duration_ms": summarize(list(self.listen_durations_ms)),
                        "listen_duration_samples_ms": list(self.listen_durations_ms),
                        "recognition_processing_latency_ms": (
                            summarize(list(self.recognition_latencies_ms))
                            if self.recognition_latency_available
                            else None
                        ),
                        "recognition_processing_latency_available": self.recognition_latency_available,
                        "recognition_processing_samples_ms": list(self.recognition_latencies_ms),
                    }
                )

    def snapshot(self) -> dict[str, Any]:
        data = super().snapshot()
        if "listen_duration_ms" not in data:
            data.update(
                {
                    "listen_duration_ms": summarize(self.listen_durations_ms),
                    "listen_duration_samples_ms": list(self.listen_durations_ms),
                    "recognition_processing_latency_ms": (
                        summarize(self.recognition_latencies_ms)
                        if self.recognition_latency_available
                        else None
                    ),
                    "recognition_processing_latency_available": self.recognition_latency_available,
                    "recognition_processing_samples_ms": list(self.recognition_latencies_ms),
                }
            )
        return data


class PiperWorkload(Workload):
    kind = "piper"

    def __init__(
        self,
        phrase: str = "Nori is standing by.",
        synthesizer: Callable[[str], int] | None = None,
        clock: Callable[[], float] | None = None,
        piper_bin: str | None = None,
        model_path: Path | None = None,
        interval_s: float = 2.0,
    ) -> None:
        super().__init__("piper:silent")
        self.phrase = phrase
        self.synthesizer = synthesizer
        self.clock = clock or time.monotonic
        self._clock = self.clock
        self.piper_bin = piper_bin
        self.model_path = model_path
        self.interval_s = interval_s
        self.latencies_ms: list[float] = []
        self.operation_completed: threading.Event | None = None

    def _resolve(self) -> tuple[str, Path]:
        model = self.model_path
        if model is None:
            model_dir = Path.home() / ".piper_models"
            models = sorted(model_dir.glob("*.onnx")) if model_dir.exists() else []
            model = models[0] if models else None
        binary = self.piper_bin or which("piper")
        if not binary:
            local = Path.home() / ".local/bin/piper"
            binary = str(local) if local.exists() else None
        if not binary or model is None or not Path(model).exists():
            raise SafetyError("Silent Piper synthesis unavailable: piper binary or model missing")
        return str(binary), Path(model)

    def _synthesize_once(self) -> None:
        if self.synthesizer is not None:
            produced = self.synthesizer(self.phrase)
            if produced <= 0:
                raise RuntimeError("synthesis produced no audio")
            return
        binary, model = self._resolve()
        result = subprocess.run(
            [binary, "--model", str(model), "--output-raw"],
            input=self.phrase.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
            check=False,
        )
        produced = len(result.stdout or b"")
        return_code = result.returncode
        # Discard audio immediately. Do not retain it.
        result = None
        if return_code != 0:
            raise RuntimeError(f"piper exited {return_code}")
        if produced <= 0:
            raise RuntimeError("synthesis produced no audio")

    def start(self) -> None:
        try:
            if self.synthesizer is None:
                self._resolve()
            self._started = True
        except Exception as exc:
            self.startup_failures.append(str(exc))
            raise SafetyError(str(exc)) from exc
        thread = threading.Thread(target=self._loop, name=self.name, daemon=True)
        self._threads.append(thread)
        thread.start()

    def reset_measurement(self) -> None:
        super().reset_measurement()
        self.latencies_ms = []

    def _loop(self) -> None:
        while not self._stop.is_set():
            token = self.begin_measured_operation()
            started = self.clock()
            try:
                self._synthesize_once()
                latency_ms = (self.clock() - started) * 1000.0
                if self.record_measured_success(token, lambda: self.latencies_ms.append(latency_ms)):
                    if self.operation_completed is not None:
                        self.operation_completed.set()
            except Exception as exc:
                self.record_measured_failure(token, type(exc).__name__)
            self._stop.wait(self.interval_s)

    def freeze_measurement(self) -> None:
        super().freeze_measurement()
        with self._lock:
            if self._frozen_snapshot is not None:
                self._frozen_snapshot.update(
                    {
                        "synthesis_latency_ms": summarize(list(self.latencies_ms)),
                        "synthesis_latency_samples_ms": list(self.latencies_ms),
                        "speaker_playback": False,
                    }
                )

    def snapshot(self) -> dict[str, Any]:
        data = super().snapshot()
        if "synthesis_latency_ms" not in data:
            data.update(
                {
                    "synthesis_latency_ms": summarize(self.latencies_ms),
                    "synthesis_latency_samples_ms": list(self.latencies_ms),
                    "speaker_playback": False,
                }
            )
        return data


def representative_state(counter: int) -> dict[str, Any]:
    return {
        "behavior": "watch",
        "why": "synthetic dashboard load",
        "thinking": False,
        "drives": {"rest": 0.31, "social": 0.44, "curiosity": 0.52, "caution": 0.22},
        "world": {
            "person_present": True,
            "person_last_seen_s": 1.2,
            "obstacle_cm": 84.0,
            "touch": "N",
            "posture": "sit",
        },
        "body": {
            "posture": "sit",
            "moving": False,
            "speaking": False,
            "stopped": False,
            "battery_v": 7.82,
        },
        "power": "ok",
        "recent_events": [
            {"kind": "arrival", "n": counter},
            {"kind": "touch", "value": "L"},
            {"kind": "battery", "voltage": 7.82},
        ],
        "facts": [{"text": "synthetic fact", "confirmed": True}],
        "simulated": True,
    }


def encode_synthetic_image(width: int = 320, height: int = 240) -> tuple[bytes, str]:
    try:
        import numpy as np

        frame = np.zeros((height, width, 3), dtype="uint8")
        frame[:, :, 1] = 80
        try:
            import cv2

            ok, encoded = cv2.imencode(".jpg", frame)
            if ok:
                return encoded.tobytes(), "image/jpeg"
        except Exception:
            pass
        return frame.tobytes(), "application/octet-stream"
    except Exception:
        payload = bytes([(index * 17) % 256 for index in range(width * height)])
        return payload, "application/octet-stream"


class DashboardWorkload(Workload):
    kind = "dashboard"

    def __init__(
        self,
        interval_s: float = 0.4,
        include_image: bool = True,
        clock: Callable[[], float] | None = None,
    ) -> None:
        super().__init__("dashboard:simulated")
        self.interval_s = interval_s
        self.include_image = include_image
        self.clock = clock or time.monotonic
        self._clock = self.clock
        self.request_latencies_ms: list[float] = []
        self.request_count = 0
        self.failures = 0
        self._server: ThreadingHTTPServer | None = None
        self.image_content_type = ""
        self.image_bytes = 0
        self.operation_entered: threading.Event | None = None
        self.operation_release: threading.Event | None = None
        self.operation_completed: threading.Event | None = None
        self.operation_finished: threading.Event | None = None

    def start(self) -> None:
        image_payload, content_type = encode_synthetic_image()
        self.image_content_type = content_type
        self.image_bytes = len(image_payload)
        state_counter = {"n": 0}
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:  # noqa: N802
                token = owner.begin_measured_operation()
                started = owner.clock()
                if owner.operation_entered is not None:
                    owner.operation_entered.set()
                if owner.operation_release is not None:
                    owner.operation_release.wait(timeout=2.0)
                try:
                    if self.path.startswith("/camera.jpg"):
                        payload = image_payload
                        ctype = content_type
                    else:
                        state_counter["n"] += 1
                        payload = json.dumps(representative_state(state_counter["n"])).encode("utf-8")
                        ctype = "application/json"
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    latency_ms = (owner.clock() - started) * 1000.0

                    def _accept() -> None:
                        owner.request_count += 1
                        owner.request_latencies_ms.append(latency_ms)

                    if owner.record_measured_success(token, _accept) and owner.operation_completed is not None:
                        owner.operation_completed.set()
                except Exception as exc:
                    if owner.record_measured_failure(token, type(exc).__name__):
                        owner.failures += 1
                finally:
                    if owner.operation_finished is not None:
                        owner.operation_finished.set()

        try:
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            self._server = server
            thread = threading.Thread(target=server.serve_forever, name=self.name + ":server", daemon=True)
            self._threads.append(thread)
            thread.start()
            client = threading.Thread(
                target=self._client, args=(server.server_address[1],), name=self.name + ":client", daemon=True
            )
            self._threads.append(client)
            client.start()
            self._started = True
        except Exception as exc:
            self.startup_failures.append(str(exc))
            raise

    def reset_measurement(self) -> None:
        super().reset_measurement()
        self.request_latencies_ms = []
        self.request_count = 0
        self.failures = 0

    def _client(self, port: int) -> None:
        import urllib.request

        while not self._stop.is_set():
            started = self.clock()
            token = self.begin_measured_operation()
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=2).read()
                if self.include_image:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/camera.jpg", timeout=2).read()
            except Exception as exc:
                if self.record_measured_failure(token, type(exc).__name__):
                    self.failures += 1
            delay = self.interval_s - (self.clock() - started)
            if delay > 0:
                self._stop.wait(delay)

    def stop(self) -> None:
        self._stop.set()
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        super().stop()

    def freeze_measurement(self) -> None:
        super().freeze_measurement()
        with self._lock:
            if self._frozen_snapshot is not None:
                self._frozen_snapshot.update(
                    {
                        "simulated": True,
                        "production_dashboard": False,
                        "interval_s": self.interval_s,
                        "request_count": self.request_count,
                        "failures": self.failures,
                        "request_latency_ms": summarize(list(self.request_latencies_ms)),
                        "request_latency_samples_ms": list(self.request_latencies_ms),
                        "synthetic_image_bytes": self.image_bytes,
                        "synthetic_image_content_type": self.image_content_type,
                    }
                )

    def snapshot(self) -> dict[str, Any]:
        data = super().snapshot()
        if "request_count" not in data:
            data.update(
                {
                    "simulated": True,
                    "production_dashboard": False,
                    "interval_s": self.interval_s,
                    "request_count": self.request_count,
                    "failures": self.failures,
                    "request_latency_ms": summarize(self.request_latencies_ms),
                    "request_latency_samples_ms": list(self.request_latencies_ms),
                    "synthetic_image_bytes": self.image_bytes,
                    "synthetic_image_content_type": self.image_content_type,
                }
            )
        return data


class SqliteWorkload(Workload):
    kind = "sqlite"

    def __init__(
        self,
        directory: Path,
        created_files: set[Path],
        clock: Callable[[], float] | None = None,
    ) -> None:
        super().__init__("sqlite:scratch")
        self.directory = directory
        self.created_files = created_files
        self.clock = clock or time.monotonic
        self._clock = self.clock
        self.path: Path | None = None
        self.latencies_ms: list[float] = []
        self.operation_entered: threading.Event | None = None
        self.operation_release: threading.Event | None = None
        self.operation_completed: threading.Event | None = None
        self.operation_finished: threading.Event | None = None

    def start(self) -> None:
        try:
            self.path = create_scratch_database(self.directory)
            self.created_files.add(self.path)
            refuse_live_database(self.path)
            conn = sqlite3.connect(self.path)
            conn.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, t REAL, kind TEXT)")
            conn.commit()
            conn.close()
            self._started = True
        except Exception as exc:
            self.startup_failures.append(str(exc))
            raise
        thread = threading.Thread(target=self._loop, name=self.name, daemon=True)
        self._threads.append(thread)
        thread.start()

    def reset_measurement(self) -> None:
        super().reset_measurement()
        self.latencies_ms = []

    def _loop(self) -> None:
        while not self._stop.is_set():
            token = self.begin_measured_operation()
            started = self.clock()
            if self.operation_entered is not None:
                self.operation_entered.set()
            if self.operation_release is not None:
                self.operation_release.wait(timeout=2.0)
            try:
                conn = sqlite3.connect(self.path)
                conn.execute("INSERT INTO events(t, kind) VALUES (?, ?)", (time.time(), "bench"))
                conn.execute("SELECT COUNT(*) FROM events").fetchone()
                conn.commit()
                conn.close()
                latency_ms = (self.clock() - started) * 1000.0
                if self.record_measured_success(token, lambda: self.latencies_ms.append(latency_ms)):
                    if self.operation_completed is not None:
                        self.operation_completed.set()
            except Exception as exc:
                self.record_measured_failure(token, type(exc).__name__)
            finally:
                if self.operation_finished is not None:
                    self.operation_finished.set()
            self._stop.wait(0.25)

    def stop(self) -> None:
        super().stop()
        if self.path is not None:
            remove_scratch_database(self.path, self.created_files)

    def freeze_measurement(self) -> None:
        super().freeze_measurement()
        with self._lock:
            if self._frozen_snapshot is not None:
                self._frozen_snapshot.update(
                    {
                        "transaction_latency_ms": summarize(list(self.latencies_ms)),
                        "transaction_latency_samples_ms": list(self.latencies_ms),
                    }
                )

    def snapshot(self) -> dict[str, Any]:
        data = super().snapshot()
        if "transaction_latency_ms" not in data:
            data.update(
                {
                    "transaction_latency_ms": summarize(self.latencies_ms),
                    "transaction_latency_samples_ms": list(self.latencies_ms),
                }
            )
        return data


class SchedulerProbe:
    def __init__(self, hz: float = 8.0, clock: Callable[[], float] | None = None) -> None:
        self.hz = hz
        self.clock = clock or time.monotonic
        self.samples_ms: list[float] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._loop, name="p0-02-scheduler", daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        delay = 1.0 / self.hz
        next_tick = self.clock()
        while not self._stop.is_set():
            next_tick += delay
            sleep_for = next_tick - self.clock()
            if sleep_for > 0:
                self._stop.wait(sleep_for)
            self.samples_ms.append(max(0.0, (self.clock() - next_tick) * 1000.0))

    def stop(self) -> list[float]:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        return list(self.samples_ms)
