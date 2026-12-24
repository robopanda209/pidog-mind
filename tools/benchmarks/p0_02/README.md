# P0-02 Raspberry Pi 4 benchmark tools

These scripts measure Pi 4 capacity for Nori. They are meant to run **on the robot computer**.

Tool version: `0.2.3`

## Safety

- Confirm the host is a Raspberry Pi 4 Model B from Linux device-tree identity.
- Do not import `pidog` or construct `Pidog()`.
- Do not start `python3 -m pidog_mind`.
- Do not restart existing hardware services.
- Do not open the live `mind.db`.
- Do not save camera frames or microphone audio.
- Abort if temperature, throttling, undervoltage, or required safety telemetry is unavailable.
- Piper synthesis is silent only. There is no `say()` fallback.

PC mock tests may run on a development computer. Those tests are not Pi 4 benchmark results.

## Run on the Pi

From this directory:

```bash
cd tools/benchmarks/p0_02
python3 inventory.py > /tmp/p0-02-inventory.json
python3 run_benchmarks.py --scenario A --duration 60 --stabilize 10
python3 run_benchmarks.py --all --duration 60 --stabilize 10 --repeats 3
python3 run_benchmarks.py --scenario K --duration 900 --stabilize 15 --repeats 1
```

Default output is `results/<run-id>/` beside these scripts. Each run gets a unique directory. Existing results are not overwritten. Completed scenarios are saved immediately so an interruption still leaves partial files.

`--all` repeats combined scenarios J, K, and L three times when `--repeats 3` is set. The 15-minute run is a separate sustained K test.

## Measurement notes

- Stabilization, measurement, and cleanup are separate. Workload counters reset after stabilization.
- Scheduling delay is sampled during the measurement window, together with CPU, memory, temperature, frequency, and throttle telemetry.
- Camera capture FPS is reported only when a reliable new-frame sequence, timestamp, or callback exists. Polling `Vilib.img` is not treated as capture FPS.
- Speech listen duration is recorded separately from recognition processing latency. If the recognizer does not expose processing time, that latency is marked unavailable.
- Dashboard numbers come from a synthetic localhost simulation, not the production debug page.
- Combined scenarios keep per-workload status: `measured`, `partial`, `unavailable`, `failed`, or `aborted`.
- A frozen camera feed is a failed measurement.
- Face and person detection latency is unavailable unless a detection-completion signal exists.
- Measurement counters freeze before cleanup, so cleanup time is excluded from FPS and latency.
- An aborted or interrupted run keeps that manifest status and is not rewritten as completed.
- Run manifests use `completed`, `partial`, `failed`, `aborted`, or `interrupted`, and keep the failure or abort reason.
- A camera stall is confirmed only from a reliable sequence or timestamp that stops advancing past the stall timeout.
- Inference latency is reported only from paired start/completion times or a directly reported duration.
- Speech, Piper, dashboard, and SQLite count an operation only when it starts and finishes inside the measurement window.
- After freeze, measurement counts, latency samples, errors, duration, and classification stay fixed. Cleanup failures are recorded separately.

## Resume when the Pi 4 is reachable

Do not run these hardware steps until independent review approves the tooling.

1. Restore Pi 4 network access and confirm SSH. Do not use the separate Pi 5 / Hailo computer as a substitute.
2. Confirm `/proc/device-tree/model` reports Raspberry Pi 4 Model B.
3. Do not construct `Pidog()`, start the Mind runtime, restart services, move servos, or open live `mind.db`.
4. Run `python3 inventory.py` and record interfering services without restarting them.
5. Run scenarios A–L, repeat J/K/L three times, then the 15-minute K run only if temperature and power remain safe.
6. Copy `results/<run-id>/` back and fill the P0-02 documents from those files only.

## Tests

```bash
python3 -m pytest -q tools/benchmarks/p0_02/tests
```

These tests use mocks and synthetic inputs. They do not measure Pi 4 performance.
