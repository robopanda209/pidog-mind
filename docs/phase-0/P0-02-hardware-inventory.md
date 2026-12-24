# P0-02 — Hardware Inventory

| Field | Value |
| --- | --- |
| Phase | 0 — Foundation |
| Task | P0-02 Raspberry Pi 4 Performance Benchmarks |
| Date | 2026-12-23 |
| Tooling revision | P0-02 corrections CR-01 through CR-12, remaining measurement-window follow-up |
| Application source modified | No |
| Physical movement commanded | No |
| `Pidog()` instantiated | No |
| Mind runtime started | No |
| Hardware services restarted | No |
| Live database modified | No |
| Permanent configuration changed | No |
| Task complete | **No.** The Pi 4 was unreachable, so live inventory was not collected |

Companion documents:

- [P0-02-performance-benchmarks.md](P0-02-performance-benchmarks.md)
- [P0-02-performance-recommendations.md](P0-02-performance-recommendations.md)

Benchmark tooling: [`tools/benchmarks/p0_02/`](../../tools/benchmarks/p0_02/)

## 1. Access attempt

On 2026-12-23 the audit PC tried to reach the live robot computer by local name and by the previously recorded LAN address.

| Check | Result |
| --- | --- |
| Local name resolution | Failed. Host name did not resolve |
| ICMP ping to the last recorded LAN address | Timed out, 100% loss |
| SSH to the local name | Failed. Name could not be resolved |
| SSH to the last recorded LAN address, port 22 | Connection timed out |
| TCP port 22 | Failed |

No login session was opened. No remote command ran on the Pi. Live files, service state, camera, microphone, and `mind.db` were not inspected.

Network addresses, hostnames, and account names are omitted from this public document.

## 2. Required inventory fields

Every live field below is **unmeasured in this task**. Historical notes from earlier project records are listed only as context. They are not substitutes for a current inventory.

| Item | Live measurement | Historical context only |
| --- | --- | --- |
| Raspberry Pi model and revision | Unavailable | Earlier notes describe a Pi 4B |
| Installed RAM | Unavailable | Earlier notes describe about 3.7 GiB usable |
| Operating system and kernel | Unavailable | Not re-read |
| Python version | Unavailable | P0-01 recorded an unverified expectation of 3.11 on the Pi |
| CPU frequency and governor | Unavailable | Not re-read |
| Available storage | Unavailable | Not re-read |
| Current temperature | Unavailable | Not re-read |
| Throttling and undervoltage | Unavailable | Not re-read |
| Relevant running services | Unavailable | Earlier notes say `pidog-mind.service` starts at boot. Not re-checked |
| Camera and voice dependencies | Unavailable | Part 1 source expects `vilib`, Vosk, Piper, and a USB microphone. Installed versions were not re-checked |

## 3. Workloads that could affect later results

These could not be observed live:

- Whether the Mind service is currently running and already holding the camera or microphone
- Whether vendor examples or other `Pidog()` owners are running
- Current CPU governor, background updates, or desktop session load
- Ambient temperature and whether the robot is on battery or cable power

When the Pi is reachable, `tools/benchmarks/p0_02/inventory.py` first validates Linux device-tree identity. It accepts only a Raspberry Pi 4 Model B. It rejects non-Linux hosts, ordinary Linux computers, Raspberry Pi 5, other Pi models, and missing or unrecognized identification. After that check it records model, RAM, OS, kernel, Python, governor, frequency, storage, temperature, throttle bits, selected services, and whether vision/voice modules import. It omits network addresses and does not open the live database.

## 4. Safety handling during this attempt

- Application source was not modified
- Servos were not operated
- `Pidog()` was not constructed
- The Mind runtime was not started
- No hardware service was restarted
- The live database was not opened
- No packages were installed or upgraded
- No camera images or microphone recordings were captured

## 5. Blocker

P0-02 cannot finish until the Pi 4 is reachable over SSH long enough to run the inventory script and the benchmark scenarios. Until then, this document is a blocker record plus the collection method, not a completed hardware inventory.

When connectivity returns, follow the resume steps in [P0-02-performance-benchmarks.md](P0-02-performance-benchmarks.md). Confirm Raspberry Pi 4 Model B identity from the device tree, run `inventory.py` without restarting services, and do not use the separate Pi 5 / Hailo computer as a substitute.
