# P0-02 — Performance Benchmarks

| Field | Value |
| --- | --- |
| Phase | 0 — Foundation |
| Task | P0-02 Raspberry Pi 4 Performance Benchmarks |
| Date | 2026-12-23 |
| Measurements collected on Pi 4 | **None** |
| PC results substituted | **No** |
| Task complete | **No** |

The live robot computer was unreachable. See [P0-02-hardware-inventory.md](P0-02-hardware-inventory.md). This document records the planned method, the scenarios that could not be run, and the unavailable measurements. It does not present Windows or other PC timings as Pi 4 capacity.

## 1. Methodology prepared for the Pi

The scripts in `tools/benchmarks/p0_02/` are the measurement method. They are written to run on the Pi, not on this PC.

Planned procedure, once the Pi is reachable:

1. Run `inventory.py` and record interfering services without restarting them.
2. Confirm `Pidog()` is not constructed and the Mind runtime is not started by these scripts.
3. Stabilize each scenario for 10 seconds, then sample for at least 60 seconds.
4. Repeat combined scenarios J, K, and L three times.
5. Run a sustained K workload for 15 minutes if temperature, power, and device access remain safe.
6. Sample CPU, per-core CPU, memory, process RSS, swap, temperature, frequency, and throttle bits once per second.
7. Record camera FPS and frame latency, speech-loop latency, dashboard latency, and 8 Hz event-loop delay.
8. Report average, 95th percentile, and maximum where samples exist.
9. Abort on unexpected movement, undervoltage, current throttling, or temperature at or above 80 C.
10. Discard recognized speech text immediately. Do not write images or audio.

If the Mind service already holds the camera or microphone, camera and speech scenarios must be marked unavailable or measured only if those devices can be opened without stopping the service. This task is not allowed to restart hardware services.

## 2. Scenario status

| ID | Scenario | Status | Why |
| --- | --- | --- | --- |
| A | System idle baseline | Unavailable | Pi 4 unreachable |
| B | Camera capture only | Unavailable | Pi 4 unreachable |
| C | Basic motion detection | Unavailable | Pi 4 unreachable |
| D | Person detection | Unavailable | Pi 4 unreachable |
| E | Face tracking | Unavailable | Pi 4 unreachable |
| F | Vosk speech recognition | Unavailable | Pi 4 unreachable |
| G | Piper synthesis without speaker playback | Unavailable | Pi 4 unreachable |
| H | Simulated dashboard workload | Unavailable | Pi 4 unreachable |
| I | Camera plus speech recognition | Unavailable | Pi 4 unreachable |
| J | Camera plus speech plus dashboard | Unavailable | Pi 4 unreachable |
| K | Combined daily-life workload | Unavailable | Pi 4 unreachable |
| L | Simulated high-demand workload | Unavailable | Pi 4 unreachable |
| K-15 | Sustained 15-minute combined workload | Unavailable | Pi 4 unreachable |

No scenario was skipped because of servo risk on a live session. The blocker is reachability.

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
| Camera FPS | n/a | — | — | — | — | n/a | n/a | n/a | — | — | — | — |
| Frame latency avg / p95 / max | n/a | — | — | — | — | n/a | n/a | n/a | — | — | — | — |
| Speech latency avg / p95 / max | n/a | n/a | n/a | n/a | n/a | — | n/a | n/a | — | — | — | — |
| Event-loop delay avg / p95 / max | — | — | — | — | — | — | — | — | — | — | — | — |
| Errors / dropped frames | — | — | — | — | — | — | — | — | — | — | — | — |

Repeatability, environmental notes, and the 15-minute thermal curve are also unavailable.

## 4. Tooling validation on the audit PC

The benchmark modules compiled with Python 3.12. `inventory.py` and `run_benchmarks.py --scenario A` refused to collect numbers on this Windows PC and exited with the message that Pi 4 measurements must run on the robot computer. That check only proves the guard works. It is not a performance result.

## 5. What this task did not do

- No application source was modified
- No servos were moved
- `Pidog()` was not instantiated
- The Mind runtime was not started
- No hardware service was restarted
- The live database was not read or written
- No packages were installed
- No images or recordings were retained

## 6. Completion status

P0-02 is **blocked**. Idle, individual, combined, and sustained Pi 4 performance have not been measured. The task must be resumed on the reachable Pi using the committed tooling. Do not treat this document as a capacity baseline.
