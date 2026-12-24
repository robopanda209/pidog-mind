# P0-02 — Performance Recommendations

| Field | Value |
| --- | --- |
| Phase | 0 — Foundation |
| Task | P0-02 Raspberry Pi 4 Performance Benchmarks |
| Date | 2026-12-23 |
| Evidence basis | No live Pi 4 measurements |
| Tooling revision | CR-01 through CR-12, remaining measurement-window follow-up |
| Recommendations implemented | No |
| Task complete | **No** |

These notes keep the approved degradation order and list starting values that later measurements must confirm or replace. They are **not** evidence-based thresholds. P0-02 cannot certify Pi 4 capacity, and it cannot certify real-time servo safety.

## 1. Approved degradation order

When the Pi 4 is overloaded, the approved order remains:

1. Reduce camera processing
2. Reduce dashboard update frequency
3. Defer background jobs
4. Preserve body service and safety responsiveness

No enter/leave thresholds are recommended as facts yet, because CPU, memory, temperature, and latency under load were not measured.

## 2. Provisional starting values

The values below are **estimates for later confirmation**. They come from the approved design, Part 1 source defaults, and ordinary Pi 4 practice. They are not P0-02 measurements.

| Setting | Provisional start | Why it is only provisional |
| --- | --- | --- |
| Camera resolution and frame rate | 640×480 at the camera default, with processing no faster than needed for the active mode | Live FPS and CPU cost were not measured |
| Idle vision frequency | About 2–5 checks/second, motion or person mode only | Idle load is unknown |
| Person detection frequency | About 5 checks/second while watching for arrival | Detector cost on this Pi is unknown |
| Face tracking frequency | About 5–8 checks/second only while a person is engaged | Face mode cost is unknown |
| Dashboard refresh interval | 400 ms, matching the current Part 1 page, drop to 1000–2000 ms under load | Combined dashboard cost is unknown |
| Available memory reserve | Keep at least 400–600 MiB available | Live idle free memory is unknown |
| CPU headroom | Keep average CPU low enough that the 8 Hz safety loop still meets its delay budget | Loop delay was not measured |
| Temperature monitoring | Warn near 75 C; shed camera work before 80 C | Live thermals under combined load are unknown |
| Background jobs | Run SQLite expiry, backups, and summaries only when idle and cool | No idle window was measured |

Degradation enter/leave rules to calibrate after measurement:

- Enter camera reduction when combined CPU, temperature, or loop delay exceeds the measured safe band for more than a few seconds
- Leave camera reduction only after those values recover with margin
- Apply dashboard slowdown only after camera reduction is insufficient
- Defer background jobs next
- Never shed the body service or stop-path responsiveness to make room for vision or the dashboard

## 3. Architecture assessment

The approved architecture still requires the Pi 4 to run body, life, local voice, lightweight vision, SQLite, and the debug dashboard when the Pi 5 is disconnected.

This task **cannot confirm** that the Pi 4 can do that. The missing evidence is exactly the P0-02 measurement set.

Workloads that may later need optimization or Pi 5 offload, based on design placement rather than new measurements:

- Face identity and deeper vision, already intended for Hailo on the Pi 5
- Language-model inference, already intended for the Pi 5
- Nightly summaries, already intended for the Pi 5 or another host
- Continuous camera plus speech plus dashboard, which Part 1 currently runs in one process on the Pi 4

Until measured, treat simultaneous camera, Vosk, Piper, and dashboard load as an open capacity risk.

## 4. What must happen before these recommendations become evidence-based

1. Restore SSH access to the Pi 4 without restarting hardware services unless a later assignment allows it
2. Run `inventory.py`
3. Run scenarios A–L, three repeats of J/K/L, and the 15-minute K test if safe
4. Replace every provisional number in this document with measured enter/leave thresholds
5. Keep servo timing and stop latency in the later supervised Phase 0 timing task

## 5. Completion status

P0-02 remains incomplete. These recommendations must not be implemented from this document alone.
