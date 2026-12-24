# P0-02 Raspberry Pi 4 benchmark tools

These scripts measure Pi 4 capacity for Nori. They are meant to run **on the robot computer**.

## Safety

- Do not import `pidog` or construct `Pidog()`.
- Do not start `python3 -m pidog_mind`.
- Do not restart existing hardware services.
- Do not open the live `mind.db`.
- Do not save camera frames or microphone audio.
- Stop if temperature, throttling, or unexpected movement appears.

The runner refuses to collect measurements on a non-Linux host so PC numbers cannot be mistaken for Pi 4 results.

## Run on the Pi

Copy this directory to a temporary folder on the Pi. Do not install or upgrade packages for this task.

```bash
cd tools/benchmarks/p0_02
python3 inventory.py > /tmp/p0-02-inventory.json
python3 run_benchmarks.py --scenario A --duration 60 --stabilize 10
python3 run_benchmarks.py --all --duration 60 --stabilize 10 --repeats 3
python3 run_benchmarks.py --scenario K --duration 900 --stabilize 15 --repeats 1
```

`--all` repeats combined scenarios J, K, and L three times when `--repeats 3` is set. The 15-minute run is a separate sustained K test.

Results are written as sanitized JSON under `results/`. Review them before committing. Do not commit raw audio, images, hostnames, or network addresses.

## Scenarios

| ID | Workload |
| --- | --- |
| A | Idle baseline |
| B | Camera capture only |
| C | Frame-difference motion detection |
| D | Vilib person detection |
| E | Vilib face tracking |
| F | Vosk recognition; recognized text discarded |
| G | Piper synthesis with audio discarded |
| H | Local dashboard poller on localhost |
| I | Camera + Vosk |
| J | Camera + Vosk + dashboard |
| K | Daily-life mix: capture, person detect, Vosk, dashboard, scratch SQLite |
| L | High demand: face, Vosk, Piper, dashboard, scratch SQLite |

If a library, camera, or microphone is busy or missing, that scenario is marked unavailable.
