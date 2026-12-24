from __future__ import annotations

import json
from pathlib import Path

import pytest

from identity import assert_raspberry_pi_4, classify_hardware
from results_store import ResultStore
from run_benchmarks import run_one
from safety import SafetyError, create_scratch_database, evaluate_safety, refuse_live_database, remove_scratch_database
from workloads import (
    CameraWorkload,
    DashboardWorkload,
    PiperWorkload,
    SpeechWorkload,
    SqliteWorkload,
    classify_scenario,
)

from fakes import DuplicateCamera, FakeRecognizer, FakeSampler, SeqCamera, StuckWorkload


def test_identity_accepts_pi4_model_b():
    assert classify_hardware("linux", "Raspberry Pi 4 Model B Rev 1.4") == "pi4"
    assert assert_raspberry_pi_4(platform="linux", model="Raspberry Pi 4 Model B Rev 1.5")


@pytest.mark.parametrize(
    "platform, model, kind",
    [
        ("win32", "Raspberry Pi 4 Model B Rev 1.4", "non-linux"),
        ("linux", None, "missing"),
        ("linux", "", "missing"),
        ("linux", "Raspberry Pi 5 Model B Rev 1.0", "pi5"),
        ("linux", "Raspberry Pi 3 Model B Plus Rev 1.3", "unsupported-pi"),
        ("linux", "Raspberry Pi Zero 2 W Rev 1.0", "unsupported-pi"),
        ("linux", "Generic DT based system", "ordinary-linux"),
    ],
)
def test_identity_rejects_unsupported_hosts(platform, model, kind):
    assert classify_hardware(platform, model) == kind
    with pytest.raises(SafetyError):
        assert_raspberry_pi_4(platform=platform, model=model)


def test_partial_scenario_when_speech_fails_and_camera_succeeds(tmp_path: Path):
    def camera_factory(mode: str):
        return CameraWorkload(mode, backend=SeqCamera())

    def speech_factory():
        return SpeechWorkload(recognizer_factory=lambda: FakeRecognizer(fail=True))

    result = run_one(
        "I",
        duration_s=0.4,
        stabilize_s=0.1,
        workdir=tmp_path,
        factories={"camera": camera_factory, "speech": speech_factory},
        sampler_factory=FakeSampler,
        sleeper=lambda _s: None,
    )
    statuses = {item["name"]: item["status"] for item in result["workloads"]}
    assert statuses["camera:person"] == "measured"
    assert statuses["speech:vosk"] in {"failed", "partial"}
    assert result["status"] == "partial"
    assert result["combined_fps"] is None
    assert result["combined_latency_ms"] is None


def test_classify_requires_every_workload():
    assert classify_scenario(["measured", "measured"]) == "measured"
    assert classify_scenario(["measured", "failed"]) == "partial"
    assert classify_scenario(["unavailable", "unavailable"]) == "unavailable"
    assert classify_scenario(["failed", "failed"]) == "failed"
    assert classify_scenario(["measured"], aborted=True) == "aborted"


def test_duplicate_camera_frames_are_not_counted_as_new():
    camera = CameraWorkload("capture", backend=DuplicateCamera())
    camera.start()
    camera.reset_measurement()
    import time

    time.sleep(0.15)
    camera.stop()
    snap = camera.snapshot()
    assert snap["duplicate_frame_reads"] > 0
    assert snap["unique_frames"] <= 1
    assert snap["capture_fps_available"] is True
    camera_no_seq = CameraWorkload("capture", backend=type("NoSeq", (SeqCamera,), {"read": lambda self: {"frame": "same", "seq": None, "params": {}, "objects": []}})())
    camera_no_seq.start()
    camera_no_seq.reset_measurement()
    time.sleep(0.1)
    camera_no_seq.stop()
    snap2 = camera_no_seq.snapshot()
    assert snap2["capture_fps"] is None
    assert snap2["capture_fps_available"] is False
    assert snap2["polling_frequency_is_not_capture_fps"] is True


def test_failed_synthesis_is_not_counted_as_success():
    def boom(_phrase: str) -> int:
        raise RuntimeError("synth failed")

    piper = PiperWorkload(synthesizer=boom, interval_s=0.01)
    piper.start()
    piper.reset_measurement()
    import time

    time.sleep(0.08)
    piper.stop()
    snap = piper.snapshot()
    assert snap["success_count"] == 0
    assert snap["status"] in {"failed", "unavailable"}
    assert snap["speaker_playback"] is False


def test_silent_synthesis_counts_only_successful_output():
    piper = PiperWorkload(synthesizer=lambda _phrase: 128, interval_s=0.01)
    piper.start()
    piper.reset_measurement()
    import time

    time.sleep(0.08)
    piper.stop()
    snap = piper.snapshot()
    assert snap["success_count"] >= 1
    assert snap["status"] == "measured"


def test_result_store_does_not_overwrite(tmp_path: Path):
    store = ResultStore(tmp_path, run_id="run-a", config={"duration_s": 1}, commit="abc")
    store.save_scenario({"scenario": "A", "repeat": 1, "status": "measured"})
    with pytest.raises(FileExistsError):
        store.save_scenario({"scenario": "A", "repeat": 1, "status": "failed"})
    with pytest.raises(FileExistsError):
        ResultStore(tmp_path, run_id="run-a")
    store.write_manifest(status="interrupted")
    manifest = json.loads((store.run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["run_id"] == "run-a"
    assert "A-r1.json" in manifest["completed_files"]
    saved = json.loads((store.run_dir / "A-r1.json").read_text(encoding="utf-8"))
    assert saved["commit"] == "abc"
    assert saved["configuration"]["duration_s"] == 1


def test_stabilization_counts_are_excluded(tmp_path: Path):
    seen = {"n": 0}

    class CountingCamera(CameraWorkload):
        def reset_measurement(self) -> None:
            seen["n"] = self.success_count
            super().reset_measurement()

    def camera_factory(mode: str):
        return CountingCamera(mode, backend=SeqCamera())

    result = run_one(
        "B",
        duration_s=0.3,
        stabilize_s=0.2,
        workdir=tmp_path,
        factories={"camera": camera_factory},
        sampler_factory=FakeSampler,
        sleeper=lambda _s: None,
    )
    assert seen["n"] >= 0
    assert result["workloads"][0]["success_count"] >= 0
    # Measurement counters start at zero after reset, so unique frames come only from the measurement window.
    assert result["workloads"][0]["unique_frames"] == result["workloads"][0]["success_count"]


def test_worker_cleanup_and_release_flag(tmp_path: Path):
    def camera_factory(mode: str):
        return CameraWorkload(mode, backend=SeqCamera())

    result = run_one(
        "B",
        duration_s=0.2,
        stabilize_s=0.05,
        workdir=tmp_path,
        factories={"camera": camera_factory},
        sampler_factory=FakeSampler,
        sleeper=lambda _s: None,
    )
    assert result["workers_released"] is True
    assert result["workloads"][0]["workers_alive"] is False


def test_stuck_worker_aborts_classification(tmp_path: Path):
    result = run_one(
        "B",
        duration_s=0.1,
        stabilize_s=0.0,
        workdir=tmp_path,
        factories={"camera": lambda _mode: StuckWorkload()},
        sampler_factory=FakeSampler,
        sleeper=lambda _s: None,
    )
    assert result["workers_released"] is False
    assert result["status"] == "aborted"


def test_thermal_and_power_abort():
    with pytest.raises(SafetyError):
        evaluate_safety(81.0, "0x0")
    with pytest.raises(SafetyError):
        evaluate_safety(50.0, "0x1")
    with pytest.raises(SafetyError):
        evaluate_safety(50.0, "0x4")
    evaluate_safety(50.0, "0x0")


def test_missing_telemetry_aborts_by_default():
    with pytest.raises(SafetyError):
        evaluate_safety(None, "0x0")
    with pytest.raises(SafetyError):
        evaluate_safety(50.0, None)


def test_run_one_aborts_on_missing_telemetry(tmp_path: Path):
    result = run_one(
        "A",
        duration_s=0.1,
        stabilize_s=0.0,
        workdir=tmp_path,
        sampler_factory=lambda: FakeSampler(temp_c=None, throttled=None),
        sleeper=lambda _s: None,
    )
    assert result["status"] == "aborted"
    assert "telemetry unavailable" in (result["abort_reason"] or "")


def test_scratch_database_protection(tmp_path: Path):
    live = tmp_path / "mind.db"
    live.write_text("nope", encoding="utf-8")
    with pytest.raises(SafetyError):
        refuse_live_database(live)
    created: set[Path] = set()
    path = create_scratch_database(tmp_path)
    created.add(path)
    assert path.name.startswith("p0_02_scratch_")
    with pytest.raises(SafetyError):
        remove_scratch_database(live, created)
    assert live.exists()
    sqlite = SqliteWorkload(tmp_path, created)
    sqlite.start()
    sqlite.reset_measurement()
    import time

    time.sleep(0.3)
    sqlite.stop()
    assert sqlite.snapshot()["success_count"] >= 1
    assert not sqlite.path.exists()


def test_aborted_manifest_is_not_rewritten_completed(tmp_path: Path, monkeypatch):
    import sys

    import run_benchmarks as rb

    monkeypatch.setattr(rb, "assert_raspberry_pi_4", lambda: "Raspberry Pi 4 Model B Rev 1.4")
    monkeypatch.setattr(rb, "assert_no_forbidden_modules_loaded", lambda: None)
    monkeypatch.setattr(
        rb,
        "run_one",
        lambda *args, **kwargs: {
            "scenario": "A",
            "status": "aborted",
            "abort_reason": "telemetry unavailable",
            "workers_released": True,
        },
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["run_benchmarks.py", "--scenario", "A", "--out", str(tmp_path), "--run-id", "abort-run"],
    )
    assert rb.main() == 4
    manifest = json.loads((tmp_path / "abort-run" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "aborted"


def test_frozen_camera_feed_is_not_measured(tmp_path: Path):
    result = run_one(
        "B",
        duration_s=0.25,
        stabilize_s=0.05,
        workdir=tmp_path,
        factories={"camera": lambda mode: CameraWorkload(mode, backend=DuplicateCamera())},
        sampler_factory=FakeSampler,
        sleeper=lambda _s: None,
    )
    camera = result["workloads"][0]
    assert camera["frozen_feed"] is True
    assert camera["status"] == "failed"
    assert result["status"] == "failed"


def test_person_detection_latency_unavailable_without_completion_signal():
    camera = CameraWorkload("person", backend=SeqCamera())
    camera.start()
    camera.reset_measurement()
    import time

    time.sleep(0.12)
    camera.freeze_measurement()
    camera.stop()
    snap = camera.snapshot()
    assert snap["unique_frames"] > 1
    assert snap["detection_verified"] is True
    assert snap["detection_latency_available"] is False
    assert snap["detection_latency_ms"] is None


def test_cleanup_time_is_excluded_from_camera_fps(tmp_path: Path):
    class SlowCloseCamera(SeqCamera):
        def close(self) -> None:
            import time

            time.sleep(0.35)
            super().close()

    result = run_one(
        "B",
        duration_s=0.25,
        stabilize_s=0.0,
        workdir=tmp_path,
        factories={"camera": lambda mode: CameraWorkload(mode, backend=SlowCloseCamera())},
        sampler_factory=FakeSampler,
    )
    elapsed = result["measurement_elapsed_s"]
    camera_elapsed = result["workloads"][0]["measurement_elapsed_s"]
    assert elapsed is not None and elapsed < 0.45
    assert camera_elapsed is not None and camera_elapsed < 0.45
    assert result["workloads"][0]["unique_processed_fps"] is not None


def test_dashboard_uses_synthetic_payloads():
    dash = DashboardWorkload(interval_s=0.05, include_image=True)
    dash.start()
    dash.reset_measurement()
    import time

    time.sleep(0.35)
    dash.stop()
    snap = dash.snapshot()
    assert snap["simulated"] is True
    assert snap["production_dashboard"] is False
    assert snap["synthetic_image_bytes"] > 4
    assert snap["request_count"] >= 1
    assert snap["request_latency_ms"]["n"] >= 1
