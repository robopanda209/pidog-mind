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
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from metrics import Sampler, summarize
from safety import (
    SafetyError,
    abort_if_unsafe,
    assert_linux_pi_environment,
    assert_no_forbidden_modules_loaded,
    read_temp_c,
)
from workloads import (
    CameraWorkload,
    DashboardWorkload,
    PiperWorkload,
    SpeechWorkload,
    SqliteWorkload,
    measure_loop_delay,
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


def build_workloads(scenario: str, workdir: Path):
    items = []
    if scenario == "B":
        items.append(CameraWorkload("capture"))
    if scenario == "C":
        items.append(CameraWorkload("motion"))
    if scenario in {"D", "I", "J", "K"}:
        items.append(CameraWorkload("person"))
    if scenario in {"E", "L"}:
        items.append(CameraWorkload("face"))
    if scenario in {"F", "I", "J", "K", "L"}:
        items.append(SpeechWorkload())
    if scenario in {"G", "L"}:
        items.append(PiperWorkload())
    if scenario in {"H", "J", "K", "L"}:
        items.append(DashboardWorkload(0.4 if scenario != "L" else 0.2))
    if scenario in {"K", "L"}:
        items.append(SqliteWorkload(workdir / "p0_02_scratch.db"))
    return items


def run_one(
    scenario: str,
    duration_s: float,
    stabilize_s: float,
    workdir: Path,
) -> dict:
    assert_no_forbidden_modules_loaded()
    abort_if_unsafe(read_temp_c(), None)
    workloads = []
    unavailable = None
    try:
        workloads = build_workloads(scenario, workdir)
        for item in workloads:
            item.start()
    except SafetyError as exc:
        unavailable = str(exc)
        for item in workloads:
            item.stop()
        return {
            "scenario": scenario,
            "name": SCENARIOS[scenario],
            "status": "unavailable",
            "reason": unavailable,
        }

    time.sleep(stabilize_s)
    sampler = Sampler()
    started = time.time()
    rows = []
    try:
        while time.time() - started < duration_s:
            row = sampler.sample()
            rows.append(row)
            abort_if_unsafe(row.get("temp_c"), row.get("throttled"))
            time.sleep(1.0)
        loop_delay = measure_loop_delay(min(10.0, duration_s), hz=8.0)
    finally:
        for item in workloads:
            item.stop()

    workload_summaries = []
    latencies: list[float] = []
    frames = 0
    dropped = 0
    errors: list[str] = []
    fps_values = []
    for item in workloads:
        snap = item.snapshot()
        workload_summaries.append(
            {
                "type": type(item).__name__,
                "frames": snap["frames"],
                "dropped": snap["dropped"],
                "fps": snap.get("fps"),
                "errors": snap["errors"][:20],
                "latency_ms": summarize(snap["latency_ms"]),
            }
        )
        latencies.extend(snap["latency_ms"])
        frames += snap["frames"]
        dropped += snap["dropped"]
        errors.extend(snap["errors"])
        if snap.get("fps") is not None:
            fps_values.append(snap["fps"])

    status = "measured"
    if workloads and frames == 0 and scenario != "A":
        status = "unavailable"
    return {
        "scenario": scenario,
        "name": SCENARIOS[scenario],
        "status": status,
        "duration_s": duration_s,
        "stabilize_s": stabilize_s,
        "metrics": sampler.summary(),
        "event_loop_delay_ms": summarize(loop_delay),
        "workloads": workload_summaries,
        "frames": frames,
        "dropped": dropped,
        "fps": None if not fps_values else sum(fps_values) / len(fps_values),
        "latency_ms": summarize(latencies),
        "errors": errors[:50],
        "sample_preview_count": len(rows),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P0-02 Pi 4 benchmarks")
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), help="Run one scenario")
    parser.add_argument("--all", action="store_true", help="Run scenarios A-L")
    parser.add_argument("--duration", type=float, default=60.0)
    parser.add_argument("--stabilize", type=float, default=10.0)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--workdir", type=Path, default=Path("/tmp/p0-02-bench"))
    parser.add_argument("--out", type=Path, default=Path("tools/benchmarks/p0_02/results"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        assert_linux_pi_environment()
        assert_no_forbidden_modules_loaded()
    except SafetyError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    scenarios = sorted(SCENARIOS) if args.all or not args.scenario else [args.scenario]
    args.workdir.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    report = {
        "task": "P0-02",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "duration_s": args.duration,
        "stabilize_s": args.stabilize,
        "repeats": args.repeats,
        "results": [],
    }
    for scenario in scenarios:
        repeats = args.repeats if scenario in {"J", "K", "L"} else 1
        for repeat in range(1, repeats + 1):
            result = run_one(scenario, args.duration, args.stabilize, args.workdir)
            result["repeat"] = repeat
            report["results"].append(result)
            print(f"{scenario} repeat {repeat}: {result['status']}")
    report["finished_utc"] = datetime.now(timezone.utc).isoformat()
    out_path = args.out / "p0-02-results.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
