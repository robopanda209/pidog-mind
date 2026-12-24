# P0-02 — Performance Benchmarks

| Field | Value |
| --- | --- |
| Phase | 0 — Foundation |
| Task | P0-02 Raspberry Pi 4 Performance Benchmarks |
| Date | 2026-12-23 |
| Measurements collected on Pi 4 | **None** |
| PC results substituted | **No** |
| Tooling revision | CR-01 through CR-12, remaining measurement-window follow-up |
| Task complete | **No** |

The live robot computer was unreachable. See [P0-02-hardware-inventory.md](P0-02-hardware-inventory.md). This document records the corrected method, the scenarios that could not be run, and the unavailable measurements. It does not present Windows or other PC timings as Pi 4 capacity.

Hardware benchmarking remains unauthorized until these tooling corrections are independently reviewed.

## 1. Methodology prepared for the Pi

The scripts in `tools/benchmarks/p0_02/` are the measurement method. They are written to run on a Raspberry Pi 4 Model B.

Identity: both `inventory.py` and `run_benchmarks.py` require Linux device-tree identification of a Raspberry Pi 4 Model B. Non-Linux hosts, ordinary Linux computers, Pi 5, other Pi models, and missing identification are rejected.

Planned procedure, once the Pi is reachable and the corrections are approved:

1. Run `inventory.py` and record interfering services without restarting them.
2. Confirm `Pidog()` is not constructed and the Mind runtime is not started by these scripts.
3. Monitor temperature and throttle telemetry during initialization, stabilization, and measurement. Missing safety telemetry aborts the run.
4. Stabilize each scenario, then reset workload counters and sample for the measurement period.
5. Repeat combined scenarios J, K, and L three times.
6. Run a sustained K workload for 15 minutes if temperature, power, and device access remain safe. Time-series CPU, memory, temperature, frequency, throttle, and scheduling-delay samples are retained for the whole measurement window.
7. Use monotonic clocks for elapsed time. Keep full-run latency samples for average, 95th percentile, and maximum.
8. Report each workload separately. Do not combine camera, speech, dashboard, and SQLite into one FPS or latency figure.
9. Classify each scenario as `measured`, `partial`, `unavailable`, `failed`, or `aborted`. A scenario is fully measured only when every required workload operated successfully.
10. Save each completed scenario immediately under a unique run directory. Do not overwrite earlier results.
11. Discard recognized speech text and synthesized audio immediately. Do not write images or recordings.
12. Freeze measurement counters at the end of the measurement window, before cleanup. Cleanup time is excluded from FPS and latency.
13. Release camera, microphone, dashboard, and scratch-database resources before the next scenario. Abort further testing if workers cannot be released.
14. Aggregate run status is `completed`, `partial`, `failed`, `aborted`, or `interrupted`. Failure and abort reasons are preserved. The finalizer cannot overwrite a more accurate terminal status.
15. A camera stall is confirmed only when a reliable sequence or timestamp stops advancing past the stall timeout. Unchanged image content alone is not treated as a confirmed freeze.
16. Inference latency requires paired start/completion times or a directly reported duration. Inspecting already-completed results is not inference timing.
17. Speech, Piper, dashboard, and SQLite count an operation only when it starts and finishes inside the active measurement window. Operations that cross stabilization or cleanup are excluded.
18. After freeze, success counts, failure counts, latency samples, measurement errors, measurement duration, and workload classification stay fixed. Cleanup failures are recorded separately and do not rewrite those frozen values.

If the Mind service already holds the camera or microphone, camera and speech scenarios must be marked unavailable or measured only if those devices can be opened without stopping the service. This task is not allowed to restart hardware services.

### Camera

Stock Vilib exposes the latest frame but no public capture sequence, acquisition timestamp, or frame callback. Capture FPS is therefore **unavailable** unless a future library version provides a reliable new-frame signal. Unique processed FPS, duplicate reads, and processing latency can still be recorded. A frozen feed that stops producing new frames is a failed measurement, not a successful one. Face and person inference latency is reported only from paired start/completion times or a directly reported duration; otherwise it is unavailable. Polling frequency is not reported as capture FPS. Reading detection flags or completion-only metadata is not treated as inference latency. A later stall after successful frames is detected from a reliable sequence or timestamp that stops advancing.

### Speech

Listen duration is recorded for each recognition call. Recognition processing latency is recorded only if the recognizer exposes it; otherwise that metric is unavailable.

### Piper

Silent synthesis requires an installed `piper` binary and an existing model. The tool does not download models. `engine.say()` is not used. A synthesis counts as successful only when the process returns success and produces audio bytes, which are then discarded.

### Dashboard

The dashboard workload is a localhost simulation with representative synthetic JSON, configurable polling, and optional synthetic image transfer. It is not a measurement of the production debug page.

## 2. Scenario status

| ID | Scenario | Status | Why |
| --- | --- | --- | --- |
| A | System idle baseline | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| B | Camera capture only | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| C | Basic motion detection | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| D | Person detection | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| E | Face tracking | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| F | Vosk speech recognition | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| G | Piper synthesis without speaker playback | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| H | Simulated dashboard workload | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| I | Camera plus speech recognition | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| J | Camera plus speech plus dashboard | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| K | Combined daily-life workload | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| L | Simulated high-demand workload | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |
| K-15 | Sustained 15-minute combined workload | Unavailable | Pi 4 unreachable; hardware run not authorized in this correction pass |

## 3. Measurement table

All values below are **unavailable**. None are estimates presented as measurements.

| Measurement | A | B | C | D | E | F | G | H | I | J | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Average CPU | — | — | — | — | — | — | — | — | — | — | — | — |
| Peak CPU | — | — | — | — | — | — | — | — | — | — | — | — |
| Per-core CPU | — | — | — | — | — | — | — | — | — | — | — | — |
| Available memory | — | — | — | — | — | — | — | — | — | — | — | — |
| Process memory | — | — | — | — | — | — | — | — | — | — | — | — |
| Swap usage | — | — | — | — | — | — | — | — | — | — | — | — |
| Average / peak temperature | — | — | — | — | — | — | — | — | — | — | — | — |
| CPU frequency | — | — | — | — | — | — | — | — | — | — | — | — |
| Throttling | — | — | — | — | — | — | — | — | — | — | — | — |
| Camera capture FPS | n/a | — | — | — | — | n/a | n/a | n/a | — | — | — | — |
| Unique processed FPS | n/a | — | — | — | — | n/a | n/a | n/a | — | — | — | — |
| Frame / detection latency | n/a | — | — | — | — | n/a | n/a | n/a | — | — | — | — |
| Speech listen duration | n/a | n/a | n/a | n/a | n/a | — | n/a | n/a | — | — | — | — |
| Recognition processing latency | n/a | n/a | n/a | n/a | n/a | — | n/a | n/a | — | — | — | — |
| Event-loop delay avg / p95 / max | — | — | — | — | — | — | — | — | — | — | — | — |
| Errors / dropped frames | — | — | — | — | — | — | — | — | — | — | — | — |

Repeatability, environmental notes, and the 15-minute thermal curve are also unavailable.

## 4. Tooling validation on the audit PC

Mock-based regression tests live in `tools/benchmarks/p0_02/tests/`. They cover hardware identity, partial scenario failure, duplicate camera frames, failed synthesis, output preservation, stabilization exclusion, worker cleanup, thermal and power abort, missing telemetry, scratch-database protection, and measurement-window boundaries for speech, Piper, dashboard, and SQLite.

`inventory.py` and `run_benchmarks.py` still refuse to collect Pi measurements on this Windows PC. That check is not a performance result.

## 5. What this task did not do

- No application source was modified
- No servos were moved
- `Pidog()` was not instantiated
- The Mind runtime was not started
- No hardware service was restarted
- The live database was not read or written
- No packages were installed
- No images or recordings were retained
- No live hardware benchmark was run during this correction pass

## 6. Resume P0-02 when the Pi 4 is reachable

Do these steps only after independent review approves the tooling corrections. Do not start live benchmarks before that approval.

1. Confirm the robot computer is powered and on the LAN. From the audit PC, ping the last recorded address and try SSH. If the name does not resolve, use the last recorded LAN address. If both fail, stop and record the blocker again. Do not substitute the separate Pi 5 / Hailo computer.
2. Open an SSH session to the Pi 4. Confirm Linux device-tree identity reports Raspberry Pi 4 Model B:
   `tr -d '\0' </proc/device-tree/model`
3. Confirm this task still does not construct `Pidog()`, start `python3 -m pidog_mind`, restart hardware services, move servos, or open the live `mind.db`.
4. Copy or pull `tools/benchmarks/p0_02/` onto the Pi 4. Run the mock tests only if a Python test environment is already present. Do not install packages for this task.
5. From `tools/benchmarks/p0_02/`, run `python3 inventory.py` and save the JSON. Record interfering services. Do not restart them.
6. If the Mind service already holds the camera or microphone, mark those scenarios unavailable unless the devices can be opened without stopping the service.
7. Run a short identity and safety check with scenario A. Abort if temperature, throttle, or required telemetry is missing.
8. Run scenarios A through L with `--duration 60 --stabilize 10`. Repeat J, K, and L three times with `--repeats 3`.
9. If temperature, power, and device access remain safe, run the sustained K workload for 15 minutes.
10. Copy the unique `results/<run-id>/` directory back to the audit PC. Fill the measurement table from those files only. Do not present PC timings as Pi 4 results.
11. Update the three P0-02 documents with the live inventory, measurements, and recommendations. Keep PR #2 unmerged until that evidence is reviewed.

## 7. Completion status

P0-02 is **blocked**. Idle, individual, combined, and sustained Pi 4 performance have not been measured. The task must be resumed on the reachable Pi only after independent review of these tooling corrections. Do not treat this document as a capacity baseline.
