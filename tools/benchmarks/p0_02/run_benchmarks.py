#!/usr/bin/env python3
"""Run P0-02 Raspberry Pi 4 benchmarks.

Safe defaults:
- never imports pidog or pidog_mind
- never constructs Pidog()
- never starts the Mind runtime
- never opens the live memory database
- never writes camera frames or microphone audio
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))

from identity import assert_raspberry_pi_4
from metrics import Sampler, summarize
from results_store import ResultStore
from safety import SafetyError, assert_no_forbidden_modules_loaded, evaluate_safety
from version import TOOL_VERSION
from workloads import (
    CameraWorkload,
    DashboardWorkload,
    PiperWorkload,
    SchedulerProbe,
    SpeechWorkload,
    SqliteWorkload,
    aggregate_run_status,
    classify_scenario,
)


SCENARIOS = {
    "A": "System idle baseline",
    "B": "Camera capture only",
    "C": "Basic motion detection",
    "D": "Person detection",
    "E": "Face tracking",
    "F": "Vosk speech recognition",
    "G": "Piper speech synthesis without speaker playback",
    "H": "Simulated dashboard workload",
    "I": "Camera plus speech recognition",
    "J": "Camera plus speech recognition plus dashboard",
    "K": "Combined representative daily-life workload",
    "L": "Simulated high-demand workload",
}

TOOL_DIR = Path(__file__).resolve().parent
DEFAULT_OUT = TOOL_DIR / "results"


def build_workloads(
    scenario: str,
    workdir: Path,
    created_files: set[Path],
    factories: dict[str, Callable[..., Any]] | None = None,
):
    factories = factories or {}
    items = []
    camera_factory = factories.get("camera", CameraWorkload)
    speech_factory = factories.get("speech", SpeechWorkload)
    piper_factory = factories.get("piper", PiperWorkload)
    dash_factory = factories.get("dashboard", DashboardWorkload)
    sqlite_factory = factories.get("sqlite", SqliteWorkload)
    if scenario == "B":
        items.append(camera_factory("capture"))
    if scenario == "C":
        items.append(camera_factory("motion"))
    if scenario in {"D", "I", "J", "K"}:
        items.append(camera_factory("person"))
    if scenario in {"E", "L"}:
        items.append(camera_factory("face"))
    if scenario in {"F", "I", "J", "K", "L"}:
        items.append(speech_factory())
    if scenario in {"G", "L"}:
        items.append(piper_factory())
    if scenario in {"H", "J", "K", "L"}:
        items.append(dash_factory(0.4 if scenario != "L" else 0.2))
    if scenario in {"K", "L"}:
        items.append(sqlite_factory(workdir, created_files))
    return items


def _monitor(sampler: Sampler | None, missing_policy: str) -> dict[str, Any]:
    if sampler is None:
        probe = Sampler()
        row = probe.sample()
    else:
        row = sampler.sample()
    evaluate_safety(row.get("temp_c"), row.get("throttled"), missing_policy=missing_policy)
    return row


def run_one(
    scenario: str,
    duration_s: float,
    stabilize_s: float,
    workdir: Path,
    missing_policy: str = "abort",
    factories: dict[str, Callable[..., Any]] | None = None,
    sampler_factory: Callable[[], Sampler] | None = None,
    clock: Callable[[], float] | None = None,
    sleeper: Callable[[float], None] | None = None,
) -> dict[str, Any]:
    clock = clock or time.monotonic
    sleeper = sleeper or time.sleep
    sampler_factory = sampler_factory or Sampler
    created_files: set[Path] = set()
    workloads = []
    aborted = False
    abort_reason = None
    scheduler = SchedulerProbe(clock=clock)
    sampler = sampler_factory()
    series: list[dict[str, Any]] = []
    measure_elapsed_s = None
    delay_samples: list[float] = []
    leftovers: list[str] = []

    def cleanup() -> list[str]:
        leftovers = []
        for item in workloads:
            try:
                item.stop()
            except Exception as exc:
                leftovers.append(f"{item.name}:{type(exc).__name__}")
            if item.workers_alive():
                leftovers.append(item.name)
        scheduler.stop()
        return leftovers

    try:
        _monitor(sampler, missing_policy)
        workloads = build_workloads(scenario, workdir, created_files, factories)
        for item in workloads:
            try:
                item.start()
            except Exception as exc:
                item.startup_failures.append(str(exc))
            _monitor(sampler, missing_policy)
        stabilize_end = clock() + stabilize_s
        while clock() < stabilize_end:
            series.append(_monitor(sampler, missing_policy))
            sleeper(0.2)
        for item in workloads:
            item.reset_measurement()
        sampler = sampler_factory()
        series = []
        scheduler = SchedulerProbe(clock=clock)
        scheduler.start()
        measure_started = clock()
        measure_end = measure_started + duration_s
        while clock() < measure_end:
            series.append(_monitor(sampler, missing_policy))
            remaining = measure_end - clock()
            if remaining > 0:
                sleeper(min(1.0, remaining))
        measure_elapsed_s = clock() - measure_started
        for item in workloads:
            freezer = getattr(item, "freeze_measurement", None)
            if callable(freezer):
                freezer()
        delay_samples = scheduler.stop()
    except SafetyError as exc:
        aborted = True
        abort_reason = str(exc)
        measure_elapsed_s = None
        delay_samples = scheduler.stop()
        for item in workloads:
            freezer = getattr(item, "freeze_measurement", None)
            if callable(freezer):
                freezer()
    except KeyboardInterrupt:
        aborted = True
        abort_reason = "keyboard interrupt"
        measure_elapsed_s = None
        delay_samples = scheduler.stop()
        for item in workloads:
            freezer = getattr(item, "freeze_measurement", None)
            if callable(freezer):
                freezer()
        leftovers = cleanup()
        raise
    finally:
        leftovers = cleanup()

    snapshots = [item.snapshot() for item in workloads]
    if leftovers:
        aborted = True
        abort_reason = abort_reason or ("workers not released: " + ", ".join(leftovers))
        for snap in snapshots:
            if snap["name"] in leftovers or snap.get("workers_alive"):
                failures = list(snap.get("cleanup_failures") or [])
                failures.append("resources remained active after cleanup")
                snap["cleanup_failures"] = failures
    status = classify_scenario([snap["status"] for snap in snapshots], aborted=aborted)
    return {
        "scenario": scenario,
        "name": SCENARIOS[scenario],
        "status": status,
        "abort_reason": abort_reason,
        "duration_s": duration_s,
        "stabilize_s": stabilize_s,
        "measurement_elapsed_s": measure_elapsed_s,
        "tool_version": TOOL_VERSION,
        "metrics": sampler.summary(),
        "time_series": series,
        "event_loop_delay_ms": summarize(delay_samples),
        "event_loop_delay_samples_ms": delay_samples,
        "workloads": snapshots,
        "workers_released": not leftovers,
        "combined_fps": None,
        "combined_latency_ms": None,
        "notes": [
            "Workload metrics are reported separately.",
            "Camera capture FPS is omitted unless a reliable new-frame signal exists.",
            "Dashboard figures are from a synthetic localhost simulation.",
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P0-02 Pi 4 benchmarks")
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), help="Run one scenario")
    parser.add_argument("--all", action="store_true", help="Run scenarios A-L")
    parser.add_argument("--duration", type=float, default=60.0)
    parser.add_argument("--stabilize", type=float, default=10.0)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--workdir", type=Path, default=Path("/tmp/p0-02-bench"))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--run-id", default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        model = assert_raspberry_pi_4()
        assert_no_forbidden_modules_loaded()
    except SafetyError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    scenarios = sorted(SCENARIOS) if args.all or not args.scenario else [args.scenario]
    args.workdir.mkdir(parents=True, exist_ok=True)
    config = {
        "scenarios": scenarios,
        "duration_s": args.duration,
        "stabilize_s": args.stabilize,
        "repeats": args.repeats,
        "hardware_model": model,
        "missing_telemetry_policy": "abort",
    }
    store = ResultStore(args.out, run_id=args.run_id, config=config)
    final_status = "completed"
    exit_code = 0
    reason = None
    scenario_statuses: list[str] = []
    try:
        for scenario in scenarios:
            repeats = args.repeats if scenario in {"J", "K", "L"} else 1
            for repeat in range(1, repeats + 1):
                result = run_one(scenario, args.duration, args.stabilize, args.workdir)
                result["repeat"] = repeat
                store.save_scenario(result)
                scenario_statuses.append(str(result["status"]))
                print(f"{scenario} repeat {repeat}: {result['status']}")
                if not result.get("workers_released", True):
                    final_status = "aborted"
                    reason = result.get("abort_reason") or "workers not released"
                    exit_code = 3
                    store.write_manifest(status="aborted", extra={"reason": reason})
                    print("Aborting remaining scenarios because workers were not released", file=sys.stderr)
                    return exit_code
                if result["status"] == "aborted":
                    final_status = "aborted"
                    reason = result.get("abort_reason")
                    exit_code = 4
                    store.write_manifest(status="aborted", extra={"reason": reason})
                    return exit_code
        final_status = aggregate_run_status(scenario_statuses)
        if final_status == "failed":
            reason = "one or more scenarios failed"
            exit_code = 5
        elif final_status == "partial":
            reason = "mixed successful and incomplete scenarios"
            exit_code = 6
    except KeyboardInterrupt:
        final_status = "interrupted"
        reason = "keyboard interrupt"
        exit_code = 130
        store.write_manifest(status="interrupted", extra={"reason": reason})
        print("Interrupted; partial results preserved in", store.run_dir, file=sys.stderr)
        return exit_code
    except Exception as exc:
        final_status = "failed"
        reason = f"unexpected exception: {type(exc).__name__}: {exc}"
        exit_code = 1
        store.write_manifest(status="failed", extra={"reason": reason})
        print(reason, file=sys.stderr)
        return exit_code
    finally:
        extra = {"reason": reason} if reason else None
        store.write_manifest(status=final_status, extra=extra)
    print(f"wrote {store.run_dir}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
