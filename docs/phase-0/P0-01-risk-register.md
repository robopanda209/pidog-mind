# P0-01 — Risk Register

Severity:

- **CRITICAL** — physical safety, data loss, or serious security risk
- **HIGH** — reliability or architectural problems
- **MEDIUM** — maintainability and integration concerns
- **LOW** — minor improvements

Evidence classes used below:

- **Source** — verified from Part 1 or GitHub source
- **Automated test** — verified through Part 1 pytest or a fake-body path trace on the audit PC
- **Historical** — reported through earlier notes, not re-measured
- **Hardware** — unverified on the physical dog in this task

Live Pi inspection was not possible on 2026-12-23. The live robot host did not answer. Risks below are from GitHub `cee4bff`, Part 1 `pidog-mind-part1.zip`, and the approved design. Where a risk depends on the live dog, that limit is stated.

This register was revised after independent review. R3 no longer claims that critical-battery handling moves an already-stopped dog through `Referee.execute`. R16 is now the ultrasonic walking risk. R26 and R27 are new.

## CRITICAL

### R1. Unauthenticated network control of motion and camera

| | |
| --- | --- |
| Evidence | **Source:** `pidog_mind/web/app.py`: `start_debug_server(..., host="0.0.0.0")`. POST `/api/stop`, `/api/clear_stop`, `/api/command`, `/api/speech`. `/debug` Walk button. GET `/camera.jpg`. No login |
| Consequence | Any host that can reach port 8765 can move the dog, clear a stop, and view the camera |
| Resolution | Phase 1 access control: trusted devices, login for commands, viewing separated from control. Do not expose the current page as the Version 1 interface |
| Live status | Unverified whether the service is currently listening. The Part 1 code is sufficient to establish the risk if that code is what runs |

### R2. Stop is not heard while the dog is speaking

| | |
| --- | --- |
| Evidence | **Source:** `VoiceEngine.listen_once` returns `""` and drains heard text while `speaking` or during the 1 s `ignore_until` window. Design: stop-word listening never pauses |
| Consequence | A spoken stop during Piper playback can be discarded. Physical stop hardware is not in the software |
| Resolution | Keep a dedicated stop-word path that stays open during speech. Add the physical stop button. Measure voice-stop reliability in Phase 0 as the design checklist requires |
| Live status | Code path verified in Part 1. Acoustic reliability not measured |

### R3. Tipped, shutdown, and some critical-battery paths can still command motion

| | |
| --- | --- |
| Evidence | **Source:** `Runtime.step` (`runtime.py` 168–184) calls `Referee.apply_protection` and returns before battery handling when held or tipped. On critical battery it requests `lie` through `Referee.execute`, then `request_stop`. `Referee.execute` (`referee.py` 45–47) rejects every command except `clear_stop` when `state.stopped` is true. `HardwareBody.do_action` (`hardware.py` 37–38) also refuses actions while stopped, held, or tipped. `HardwareBody.lie_still` (`hardware.py` 127–135) calls `Pidog.do_action("lie")` directly and does not check `stopped`. `HardwareBody.close` (`hardware.py` 193–197) calls `Pidog.stop_and_lie()`, which moves legs, head, and tail (`pidog/pidog.py` 624–630). `Pidog.close` also calls `stop_and_lie` (`pidog/pidog.py` 295). Design: if stopped, held, or tipped, shut down without moving; tipped legs stay still; stop holds through shutdown |
| Path results | **Critical, operating normally, not stopped/held/tipped:** `lie` is requested and accepted if the referee is free. Fake-body trace: history `lie`, then `stop`. If hardware posture is already `lie`, `HardwareBody.do_action` returns without a new servo command (`hardware.py` 47–48). No OS shutdown. **Critical while already stopped:** `lie` is requested; `Referee.execute` returns false; fake-body history gains only extra `stop` records, not `lie`. **Critical while confirmed held:** `apply_protection` returns before battery handling; `freeze_legs` runs; fake-body trace issued no `lie` and did not set `stopped`. Held is confirmed only after 0.8 s (`runtime.py` 161–167), so a critical reading in that window can still take the normal critical path. **Critical while tipped:** protection returns first; `lie_still` is issued; battery handling is skipped; fake-body history `lie_still`; `stopped` stays false. **Tipped while stopped:** `apply_protection` still calls `lie_still`; fake-body history adds `lie_still` while `stopped` remains true. **Normal runtime shutdown:** `Runtime.close` (`runtime.py` 266–274) calls `body.close()`. On hardware that is `stop_and_lie`, bypassing the referee. Fake body records only `close` |
| Consequence | An already-stopped dog is not moved by the critical-battery referee request. A tipped dog can still be commanded to lie, including while stopped. Process shutdown can still command `stop_and_lie`. Confirmed held currently skips critical-battery handling entirely, so the dog neither lies nor shuts down. Physical pose after `lie_still` or `stop_and_lie` was not observed |
| Resolution | Keep referee stopped-state enforcement. Route every pose change, including tip recovery and close, through the same stop/held/tipped rule. If stopped, held, or tipped, shut down without moving. Tipped: freeze legs and ask for help. Do not treat a rejected `lie` request as an accepted hardware command |
| Live status | **Source** and **automated test** on the fake body. **Hardware** outcome not tested. Severity remains CRITICAL because tipped and shutdown paths can still command motion |

### R4. Process start and restart move the servos

| | |
| --- | --- |
| Evidence | **Source:** `Pidog.__init__` resets the MCU and applies init angles (`pidog/pidog.py` 131). `HardwareBody.__init__` then `do_action("lie")` (`hardware.py` 24–27). systemd `Restart=on-failure` repeats that path. Design: boot stopped, never replay old commands |
| Consequence | A crash or service restart can move the dog with no person command. If she is on a stand or cable, that motion is unsafe |
| Resolution | Body service starts stopped. Init must not walk or stand. Phase 0 crash tests still need to record what servos do when the process dies |
| Live status | Code verified. Crash servo behavior not measured in this task |

### R5. Two hardware owners are possible

| | |
| --- | --- |
| Evidence | **Source:** Mind `HardwareBody` constructs `Pidog()`. SunFounder examples and `pidog-control/scripts/pidog_ctl.py` also construct `Pidog()`. `start_mind.sh` kills `stt_vosk_stream.py` but does not lock out other `Pidog()` users |
| Consequence | Two processes can drive the same servos. Stop in one process does not own the other |
| Resolution | One body service owns hardware. Disable or quarantine vendor examples and helper scripts that construct `Pidog()` on the dog while Mind runs |
| Live status | Running processes on the Pi were not listed |

### R6. Persistent memory is untracked and unbacked-up

| | |
| --- | --- |
| Evidence | **Source:** Memory path `data/mind.db` in Part 1 (`runtime.py` 41). Zip gitignore excludes `data/*.db` and `data/*.db-journal`. `MemoryStore` opens SQLite with default journal mode and no backup API (`store.py` 14). No backup job. GitHub has no Mind tree. Live Pi unreachable |
| Consequence | Face embeddings, facts, and events exist only on the robot, if they exist. Disk loss, a torn copy of a live SQLite file, or a careless wipe loses identity memory. This audit did not copy or checksum the live DB |
| Resolution | Before migration, take a consistent SQLite backup as specified in the migration recommendations. Deliver event-log backups in Phase 2. Never put the live DB in Git. Do not overwrite a live `mind.db` with an empty or unverified file |
| Live status | DB presence, journal mode, and contents unverified |

### R16. Failed or unknown ultrasonic distance can authorize walking

| | |
| --- | --- |
| Evidence | **Source:** `Pidog.distance` starts at `-1.0` (`pidog/pidog.py` 256). `read_distance` returns that shared value (`pidog/pidog.py` 266–267). If `_ultrasonic_thread` throws, it logs and exits (`pidog/pidog.py` 579–588), leaving the last stored value or the `-1.0` default. `HardwareBody.read_sensors` initializes `distance = -1.0` and, on exception, keeps `-1.0` for that sample (`hardware.py` 140, 150–153). `WorldModel.update` stores `obstacle_cm` only when `0 < distance < 200`; otherwise it sets `obstacle_cm = None` (`world.py` 39–43). `Runtime._execute` refuses walk only when `obstacle is not None and obstacle < 30` (`runtime.py` 442–446). After `stand`, walk re-reads sensors for battery sag only (`runtime.py` 452–454). `HardwareBody.do_action` then blocks in `wait_all_done` with no further obstacle check (`hardware.py` 57–58) |
| Path result | **Automated test / fake-body trace:** `world.obstacle_cm = None` and battery 8.0 V produced `stand`, `forward`, `sit`. World-model updates with `-1.0`, `0`, and `250` all stored `obstacle_cm = None`. Existing `test_walk_stops_when_blocked` covers only a known 12 cm reading |
| Consequence | A failed, default, or out-of-range ultrasonic sample looks like “no obstacle.” Walk can be authorized without a verified clear path. During the blocking stand/forward/sit sequence there is no continuous obstacle reassessment |
| Resolution | Treat unknown, stale, failed, or out-of-range distance as unsafe for walking. Reassess obstacles while a walk is in progress. Keep this separate from noncritical sensor defaults in R27 |
| Live status | **Source** path confirmed. Fake-body authorization confirmed. Ultrasonic hardware failure behavior not measured. Severity raised from MEDIUM to CRITICAL because the walk-authorization path is confirmed |

### R26. Battery telemetry can authorize movement from unverified voltage

| | |
| --- | --- |
| Evidence | **Source:** `BodyState.battery_v` defaults to `7.6` (`protocol.py` 41). `PowerMonitor.voltage` defaults to `7.6` and starts with an empty sample window (`power.py` 20–22). `config/power.yaml` sets `walk_min_voltage: 7.6`. Walk refuses only when `voltage < walk_min` (`runtime.py` 447–450), so `7.6` itself is allowed. `HardwareBody.read_sensors` updates `state.battery_v` only when a reading is `>= 5.0`; failed reads keep the earlier value (`hardware.py` 160–176). `PowerMonitor.read` discards samples `< 5.0` and, if any historical samples exist, keeps the previous median (`power.py` 24–33). Samples have no timestamps. Runtime, walk, and debug status never check freshness. `Runtime` feeds `PowerMonitor` from `body.snapshot().battery_v` (`runtime.py` 34–35), so a retained default or stale body value becomes a monitor sample |
| Path result | **Automated test:** `test_power_discards_low_reads` shows that a first `0.0` read returns `7.6`. Fake-body trace: default `7.6` V with unknown obstacle authorized `stand`, `forward`, `sit`. `test_walk_refuses_low_battery` covers `7.2` V, not missing telemetry |
| Consequence | Until a valid reading arrives, or after later invalid readings, walk and power status can use `7.6` V or an old median. That value equals the walk threshold, so movement can be authorized from unverified voltage. A later sag check uses the same unverified sources |
| Resolution | Future handling, not implemented here: treat unavailable, stale, and invalid battery measurements as unsafe for walking and for “battery ok” status. Require a fresh successful sample with a timestamp before authorizing walk. Do not keep a default that sits on the walk threshold. Surface telemetry health on the debug page. Keep a shutdown reserve only from verified readings |
| Live status | **Source** and **automated test**. ADC behavior on hardware, including cable effects, not measured. Classified CRITICAL because unverified voltage can authorize walking and can hide a critical pack |

## HIGH

### R7. Cloud model call blocks the safety loop

| | |
| --- | --- |
| Evidence | **Source:** `Runtime._think` calls `MindClient.think` on the main thread. Gemini `generate_content` has no timeout. `model.yaml` `timeout_s: 20` is unused |
| Consequence | Sensors, voice stop on the main loop, and behavior pause for the duration of the HTTP call. Debug stop can still fire from the Flask thread |
| Resolution | Body loop never waits on a model. Brain requests are asynchronous, timed out, and discarded when stale |
| Live status | Code verified |

### R8. Movement waits block the same loop

| | |
| --- | --- |
| Evidence | **Source:** `HardwareBody.do_action` calls `wait_all_done`, a busy wait on action buffers (`hardware.py` 57–58, `pidog/pidog.py` 1014–1017) |
| Consequence | Stop handling on the main loop waits until the current action finishes or another thread clears the buffers. During that wait, obstacle distance is not rechecked for the in-flight walk (see R16). Walk crash history on 2026-12-22 is **historical** and was not re-tested |
| Resolution | Body service accepts interruptible commands with expiry. Main safety loop must not sit inside `wait_all_done`. Walking needs continuous obstacle reassessment |
| Live status | Code verified. Walk reboot not reproduced |

### R9. Current architecture cannot isolate a crash

| | |
| --- | --- |
| Evidence | **Source:** One process: `Runtime` plus Flask thread plus Vosk thread plus `Pidog` threads. Design: body service survives life/brain failure |
| Consequence | A vision, web, or model fault stops hardware ownership. systemd restart then hits R4 |
| Resolution | Split body and life on Pi 4; brain on Pi 5. Independent body watchdog |
| Live status | Code verified |

### R10. Walk is not gated by home/outing or cable state

| | |
| --- | --- |
| Evidence | **Source:** `Runtime(..., hardware=True)` constructs `HardwareBody(allow_walk=True)`. Walk checks only obstacle and voltage. No cable read |
| Consequence | A spoken or debug walk can start while the dog is on the home-spot cable |
| Resolution | Build home/outing. Keep walk off until outing is confirmed and cable status is known |
| Live status | Cable sensing not measured |

### R11. Held protection silences head, tail, and voice

| | |
| --- | --- |
| Evidence | **Source:** `Referee.apply_protection` blocks all commands except lights and stop. `Runtime.step` returns while held. Design: head, tail, lights, and voice still work |
| Consequence | Not a fall hazard by itself. It is a safety-adjacent behavior fault: she cannot ask for help while held, which the tipped rule requires |
| Resolution | Freeze legs only. Keep head, tail, lights, and voice available unless stop is also active |
| Live status | Code verified |

### R12. Debug Clear stop bypasses the name rule

| | |
| --- | --- |
| Evidence | **Source:** `/api/clear_stop` calls `Runtime.clear_stop` with no name check. Part 1 README documents the button |
| Consequence | After a stop, a network client can re-enable motion without the spoken name rule |
| Resolution | Clear stop only by name-plus-command, or by an authenticated local control that is itself a deliberate operator action. Treat unauthenticated clear as unsafe |
| Live status | Code verified |

### R13. GitHub repository does not contain the creature application

| | |
| --- | --- |
| Evidence | **Source:** `main` is SunFounder `pidog` 1.4.0. No `pidog_mind` |
| Consequence | Review, rollback, and later phases have no Git history for the running creature. Part 1 exists only as a zip and, presumably, on the Pi |
| Resolution | After review of this audit, import Part 1 into Git as a documented snapshot, without secrets or `mind.db`. Do not confuse the vendor library with the application |
| Live status | GitHub verified. Pi tree unverified |

## MEDIUM

### R14. No dependency manifest for PiDog Mind

| | |
| --- | --- |
| Evidence | Part 1 has no `requirements.txt` or `pyproject.toml`. GitHub `pyproject.toml` is the vendor library with `dependencies = []` |
| Consequence | Rebuilds depend on whatever the Pi already has installed |
| Resolution | Add a pinned manifest during repository reorganization. Record live versions when the Pi is reachable |

### R15. Hardcoded host, user, and device names

| | |
| --- | --- |
| Evidence | **Source:** `start_mind.sh`, `pidog-mind.service`, `write_secrets.py`, `voice/engine.py`, diagnostic scripts hardcode a local service account, home directory, and device names |
| Consequence | Service fails or opens the wrong device if the user, mic, or paths change |
| Resolution | Move paths and device names into config during phase 1 |

### R17. SQLite used from two threads; expiry only on close

| | |
| --- | --- |
| Evidence | **Source:** `check_same_thread=False`; Flask reads facts while the loop writes; `expire` only in `Runtime.close`. Default SQLite journal mode; gitignore mentions `*.db-journal` |
| Consequence | Long-running process keeps events past retention. Concurrent access relies on SQLite defaults. A naive file copy of a live DB can miss journal state |
| Resolution | Single memory owner in the life service; periodic retention; backups must use a SQLite-aware procedure (see migration recommendations) |

### R18. Face identity and vision share the body process

| | |
| --- | --- |
| Evidence | **Source:** `Runtime.step` runs Vilib reads and YuNet/SFace on the hardware path |
| Consequence | Vision load can delay stop and sensor handling. Design: body service is never slowed; life sheds camera first |
| Resolution | Move vision to the life service; keep identity off the body loop |

### R19. Legacy key-file loader

| | |
| --- | --- |
| Evidence | **Source:** `config.py` reads a legacy examples key-file path under the home directory if `secrets.yaml` is empty |
| Consequence | Keys remain scattered. Accidental commit risk if those trees are copied carelessly |
| Resolution | One secrets file outside Git. Remove legacy path fallback after keys are moved |

### R20. License metadata mismatch in the vendor library

| | |
| --- | --- |
| Evidence | GitHub `LICENSE` is GPL-2.0. `pyproject.toml` classifier says GPLv3 |
| Consequence | Redistribution terms for the vendored library are unclear |
| Resolution | Keep the vendor tree intact and record the upstream license files as-is until legal review. Do not relicense in this task |

### R21. Part 1 tests do not cover hardware or security

| | |
| --- | --- |
| Evidence | 75 fake-body tests passed on Windows. No HTTP auth tests, no hardware tests run. Fake `lie_still` records `lie_still` and does not call `do_action`. Fake `close` does not call `stop_and_lie` |
| Consequence | Passing tests can be mistaken for a safe dog. Fake-body stop tests do not prove hardware tipped or shutdown motion |
| Resolution | Keep fake-body tests. Add contract tests for the body service, unknown-distance walk refusal, and unverified-battery walk refusal. Hardware checks stay manual and supervised |

### R27. Noncritical sensor failures fail silent

| | |
| --- | --- |
| Evidence | **Source:** `HardwareBody.read_sensors` catches touch and sound exceptions and keeps `touch="N"` and `sound_detected=False` (`hardware.py` 139–159). These defaults do not authorize walking by themselves |
| Consequence | A dead touch sensor looks like “not touched,” so pet reactions and the 5 s head-hold stop can be missed. A dead sound sensor looks like silence. These are reliability and interaction faults unless a later rule ties them to motion authorization |
| Resolution | Surface sensor health. Watchdog stops if a required sensor freezes. Keep walking authorization on the ultrasonic path in R16, not on these defaults |
| Live status | Code verified. Hardware sensor-fail behavior not measured |

## LOW

### R22. Unused config keys

| | |
| --- | --- |
| Evidence | `timeout_s`, `raw_sensor_days`, `summary_days`, `home_posture`, `cable_expected_evenings` unused or unused as modes |
| Consequence | Operators may believe a setting is active when it is not |
| Resolution | Either implement or remove during config migration |

### R23. Expression library uses whole-body actions

| | |
| --- | --- |
| Evidence | `EXPRESSIONS` maps curious/think/perk to head tilts and happy to `wag_tail`; sleepy uses `doze_off` |
| Consequence | Idle expression can move more of the body than the rest rule wants |
| Resolution | Phase 3 expression pass: rest uses head, tail, lights |

### R24. Temporary diagnostic scripts in older extracts

| | |
| --- | --- |
| Evidence | A PC temporary extract contains extra `scripts/diag_*.py` not in the Part 1 zip |
| Consequence | Live tree may differ from Part 1. Unknown until the Pi is read |
| Resolution | Hash the live tree against Part 1 before import |

### R25. Camera JPEG served whenever a page is open

| | |
| --- | --- |
| Evidence | Brain and debug pages refresh `/camera.jpg` every 400 ms |
| Consequence | Extra Pi 4 load and an always-on video view. Design keeps the stream off unless debugging |
| Resolution | Stream only on an authenticated debug view |

## Unverified items that could change severity

- Live service bind address and whether port 8765 is reachable
- Whether Part 1 or an older tree is what the Pi is running
- Pickup false positives from the IMU thresholds
- Battery ADC behavior on the home-spot cable, including failed or stuck readings
- Whether `HardwareBody.lie_still` or `stop_and_lie` actually moves a stopped or tipped dog
- Ultrasonic behavior when the sensor thread dies after a valid reading
- Servo state after `kill -9` of the Mind process
- Live SQLite journal mode and whether `-wal` / `-shm` files exist beside `mind.db`

These stay open until Phase 0 hardware measurements and a successful read of the Pi.
