"""Isolated P0-02 workloads. No servo I/O, no Mind runtime, no live DB."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from pathlib import Path as _Path
import sys as _sys

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

from safety import SafetyError, refuse_live_database


class Workload:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.latencies_ms: list[float] = []
        self.frames = 0
        self.dropped = 0
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []

    def start(self) -> None:
        return None

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=2.0)

    def snapshot(self) -> dict[str, Any]:
        elapsed = None
        fps = None
        return {
            "frames": self.frames,
            "dropped": self.dropped,
            "errors": list(self.errors),
            "latency_ms": self.latencies_ms[-500:],
            "fps": fps,
            "elapsed_s": elapsed,
        }


class CameraWorkload(Workload):
    def __init__(self, mode: str = "capture") -> None:
        super().__init__()
        self.mode = mode
        self._vilib = None
        self._prev = None
        self._started_at = 0.0

    def start(self) -> None:
        try:
            from vilib import Vilib
        except Exception as exc:
            raise SafetyError(f"vilib unavailable: {exc}") from exc
        self._vilib = Vilib
        Vilib.camera_start(vflip=False, hflip=False)
        Vilib.display(local=False, web=False)
        Vilib.face_detect_switch(self.mode == "face")
        Vilib.object_detect_switch(self.mode == "person")
        self._started_at = time.time()
        thread = threading.Thread(target=self._loop, name="p0-02-camera", daemon=True)
        self._threads.append(thread)
        thread.start()

    def _loop(self) -> None:
        import numpy as np

        while not self._stop.is_set():
            started = time.time()
            try:
                img = getattr(self._vilib, "img", None)
                if img is None:
                    self.dropped += 1
                    time.sleep(0.02)
                    continue
                frame = np.array(img, copy=True)
                if self.mode == "motion" and frame.ndim >= 2:
                    gray = frame.mean(axis=2) if frame.ndim == 3 else frame
                    if self._prev is not None:
                        _ = float(np.mean(np.abs(gray.astype("float32") - self._prev)))
                    self._prev = gray.astype("float32")
                elif self.mode == "person":
                    _ = getattr(self._vilib, "object_detection_list_parameter", [])
                elif self.mode == "face":
                    _ = getattr(self._vilib, "detect_obj_parameter", {})
                self.frames += 1
                self.latencies_ms.append((time.time() - started) * 1000.0)
            except Exception as exc:
                self.errors.append(type(exc).__name__)
                self.dropped += 1
            time.sleep(0.01)

    def stop(self) -> None:
        super().stop()
        if self._vilib is not None:
            try:
                self._vilib.camera_close()
            except Exception:
                pass

    def snapshot(self) -> dict[str, Any]:
        data = super().snapshot()
        elapsed = max(0.001, time.time() - self._started_at) if self._started_at else None
        data["elapsed_s"] = elapsed
        data["fps"] = None if not elapsed else self.frames / elapsed
        return data


class SpeechWorkload(Workload):
    def start(self) -> None:
        thread = threading.Thread(target=self._loop, name="p0-02-vosk", daemon=True)
        self._threads.append(thread)
        thread.start()

    def _loop(self) -> None:
        try:
            from sunfounder_voice_assistant.stt.vosk import Vosk
        except Exception as exc:
            self.errors.append(f"vosk_import:{type(exc).__name__}")
            return
        try:
            recognizer = Vosk()
            recognizer.set_language("en-us")
        except Exception as exc:
            self.errors.append(f"vosk_init:{type(exc).__name__}")
            return
        while not self._stop.is_set():
            started = time.time()
            try:
                _text = recognizer.listen(stream=False)
                # Discard recognized text immediately. Do not retain audio.
                del _text
                self.frames += 1
                self.latencies_ms.append((time.time() - started) * 1000.0)
            except Exception as exc:
                self.errors.append(type(exc).__name__)
                time.sleep(0.5)


class PiperWorkload(Workload):
    def __init__(self, phrase: str = "Nori is standing by.") -> None:
        super().__init__()
        self.phrase = phrase

    def start(self) -> None:
        thread = threading.Thread(target=self._loop, name="p0-02-piper", daemon=True)
        self._threads.append(thread)
        thread.start()

    def _loop(self) -> None:
        model = None
        model_dir = Path.home() / ".piper_models"
        if model_dir.exists():
            models = sorted(model_dir.glob("*.onnx"))
            if models:
                model = models[0]
        piper_bin = None
        for candidate in ("piper", str(Path.home() / ".local/bin/piper")):
            from shutil import which

            found = which(candidate) if candidate == "piper" else (
                candidate if Path(candidate).exists() else None
            )
            if found:
                piper_bin = found
                break
        while not self._stop.is_set():
            started = time.time()
            try:
                if piper_bin and model is not None:
                    import subprocess

                    subprocess.run(
                        [piper_bin, "--model", str(model), "--output-raw"],
                        input=self.phrase.encode("utf-8"),
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=20,
                        check=False,
                    )
                else:
                    from sunfounder_voice_assistant.tts.piper import Piper

                    engine = Piper()
                    if model is not None:
                        engine.set_model(model.stem)
                    # Synthesis without keeping audio. If this helper plays
                    # through the speaker, the caller records that limitation.
                    engine.say(self.phrase)
                self.frames += 1
                self.latencies_ms.append((time.time() - started) * 1000.0)
            except Exception as exc:
                self.errors.append(type(exc).__name__)
                time.sleep(1.0)
            time.sleep(2.0)


class DashboardWorkload(Workload):
    def __init__(self, interval_s: float = 0.4) -> None:
        super().__init__()
        self.interval_s = interval_s
        self._server: ThreadingHTTPServer | None = None

    def start(self) -> None:
        state = {"ok": True, "n": 0}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:  # noqa: N802
                started = time.time()
                if self.path.startswith("/camera.jpg"):
                    # Synthetic in-memory JPEG substitute. No camera frame is stored.
                    payload = b"\xff\xd8\xff\xd9"
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                else:
                    state["n"] += 1
                    payload = json.dumps(state).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                self.server.latencies.append((time.time() - started) * 1000.0)  # type: ignore[attr-defined]

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.latencies = self.latencies_ms  # type: ignore[attr-defined]
        self._server = server
        thread = threading.Thread(target=server.serve_forever, name="p0-02-dash", daemon=True)
        self._threads.append(thread)
        thread.start()
        client = threading.Thread(target=self._client, args=(server.server_address[1],), daemon=True)
        self._threads.append(client)
        client.start()

    def _client(self, port: int) -> None:
        import urllib.request

        while not self._stop.is_set():
            started = time.time()
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=2).read()
                urllib.request.urlopen(f"http://127.0.0.1:{port}/camera.jpg", timeout=2).read()
                self.frames += 1
            except Exception as exc:
                self.errors.append(type(exc).__name__)
            delay = self.interval_s - (time.time() - started)
            if delay > 0:
                time.sleep(delay)

    def stop(self) -> None:
        self._stop.set()
        if self._server is not None:
            self._server.shutdown()
        super().stop()


class SqliteWorkload(Workload):
    def __init__(self, path: Path) -> None:
        super().__init__()
        refuse_live_database(path)
        self.path = path

    def start(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, t REAL, kind TEXT)")
        conn.commit()
        conn.close()
        thread = threading.Thread(target=self._loop, name="p0-02-sqlite", daemon=True)
        self._threads.append(thread)
        thread.start()

    def _loop(self) -> None:
        while not self._stop.is_set():
            started = time.time()
            try:
                conn = sqlite3.connect(self.path)
                conn.execute("INSERT INTO events(t, kind) VALUES (?, ?)", (time.time(), "bench"))
                conn.execute("SELECT COUNT(*) FROM events").fetchone()
                conn.commit()
                conn.close()
                self.frames += 1
                self.latencies_ms.append((time.time() - started) * 1000.0)
            except Exception as exc:
                self.errors.append(type(exc).__name__)
            time.sleep(0.25)

    def stop(self) -> None:
        super().stop()
        try:
            if self.path.exists():
                self.path.unlink()
        except OSError:
            pass


def measure_loop_delay(duration_s: float, hz: float = 8.0) -> list[float]:
    delay = 1.0 / hz
    samples: list[float] = []
    end = time.time() + duration_s
    next_tick = time.time()
    while time.time() < end:
        next_tick += delay
        sleep_for = next_tick - time.time()
        if sleep_for > 0:
            time.sleep(sleep_for)
        samples.append(max(0.0, (time.time() - next_tick) * 1000.0))
    return samples
