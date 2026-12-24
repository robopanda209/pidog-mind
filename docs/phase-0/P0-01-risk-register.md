# P0-01 — Risk Register

Severity:

- **CRITICAL** — physical safety, data loss, or serious security risk
- **HIGH** — reliability or architectural problems
- **MEDIUM** — maintainability and integration concerns
- **LOW** — minor improvements

Live Pi inspection was not possible on 2026-12-23 (`192.168.0.143` timed out). Risks below are from GitHub `cee4bff`, Part 1 `pidog-mind-part1.zip`, and the approved design. Where a risk depends on the live dog, that limit is stated.

## CRITICAL

### R1. Unauthenticated network control of motion and camera

| | |
| --- | --- |
| Evidence | `pidog_mind/web/app.py`: `start_debug_server(..., host="0.0.0.0")`. POST `/api/stop`, `/api/clear_stop`, `/api/command`, `/api/speech`. `/debug` Walk button. GET `/camera.jpg`. No login |
| Consequence | Any host that can reach port 8765 can move the dog, clear a stop, and view the camera |
| Resolution | Phase 1 access control: trusted devices, login for commands, viewing separated from control. Do not expose the current page as the Version 1 interface |
| Live status | Unverified whether the service is currently listening. The Part 1 code is sufficient to establish the risk if that code is what runs |

### R2. Stop is not heard while the dog is speaking

| | |
| --- | --- |
| Evidence | `VoiceEngine.listen_once` returns `""` and drains heard text while `speaking` or during the 1 s `ignore_until` window. Design: stop-word listening never pauses |
| Consequence | A spoken stop during Piper playback can be discarded. Physical stop hardware is not in the software |
| Resolution | Keep a dedicated stop-word path that stays open during speech. Add the physical stop button. Measure voice-stop reliability in Phase 0 as the design checklist requires |
| Live status | Code path verified in Part 1. Acoustic reliability not measured |

### R3. Critical-battery and tipped paths can still command motion

| | |
| --- | --- |
| Evidence | `Runtime.step` on critical battery always `lie` then `request_stop`. `HardwareBody.lie_still` calls `do_action("lie")`. Design: if stopped, held, or tipped, shut down without moving; tipped legs stay still |
| Consequence | A tipped or already-stopped dog can be commanded to move. A falling or held dog is the wrong time for a pose change |
| Resolution | Encode the fixed shutdown rule: no motion if stopped, held, or tipped. Tipped: freeze legs and ask for help |
| Live status | Code verified. Hardware outcome not tested |

### R4. Process start and restart move the servos

| | |
| --- | --- |
| Evidence | `Pidog.__init__` resets the MCU and applies init angles. `HardwareBody.__init__` then `do_action("lie")`. systemd `Restart=on-failure` repeats that path. Design: boot stopped, never replay old commands |
| Consequence | A crash or service restart can move the dog with no person command. If she is on a stand or cable, that motion is unsafe |
| Resolution | Body service starts stopped. Init must not walk or stand. Phase 0 crash tests still need to record what servos do when the process dies |
| Live status | Code verified. Crash servo behavior not measured in this task |

### R5. Two hardware owners are possible

| | |
| --- | --- |
| Evidence | Mind `HardwareBody` constructs `Pidog()`. SunFounder examples and `pidog-control/scripts/pidog_ctl.py` also construct `Pidog()`. `start_mind.sh` kills `stt_vosk_stream.py` but does not lock out other `Pidog()` users |
| Consequence | Two processes can drive the same servos. Stop in one process does not own the other |
| Resolution | One body service owns hardware. Disable or quarantine vendor examples and OpenClaw helpers on the dog while Mind runs |
| Live status | Running processes on the Pi were not listed |

### R6. Persistent memory is untracked and unbacked-up

| | |
| --- | --- |
| Evidence | Memory path `data/mind.db` in Part 1. Zip gitignore excludes `data/*.db`. No backup job. GitHub has no Mind tree. Live Pi unreachable |
| Consequence | Face embeddings, facts, and events exist only on the robot, if they exist. Disk loss or a careless wipe loses identity memory. This audit could not copy or checksum the live DB |
| Resolution | Before migration, copy `mind.db` off the Pi without committing private contents. Add the backup job in phase 2/6. Never put the live DB in Git |
| Live status | DB presence and contents unverified |

## HIGH

### R7. Cloud model call blocks the safety loop

| | |
| --- | --- |
| Evidence | `Runtime._think` calls `MindClient.think` on the main thread. Gemini `generate_content` has no timeout. `model.yaml` `timeout_s: 20` is unused |
| Consequence | Sensors, voice stop on the main loop, and behavior pause for the duration of the HTTP call. Debug stop can still fire from the Flask thread |
| Resolution | Body loop never waits on a model. Brain requests are asynchronous, timed out, and discarded when stale |
| Live status | Code verified |

### R8. Movement waits block the same loop

| | |
| --- | --- |
| Evidence | `HardwareBody.do_action` calls `wait_all_done`, a busy wait on action buffers |
| Consequence | Stop handling on the main loop waits until the current action finishes or another thread clears the buffers. Walk crash history on 2026-12-22 is recorded on the wiki and was not re-tested |
| Resolution | Body service accepts interruptible commands with expiry. Main safety loop must not sit inside `wait_all_done` |
| Live status | Code verified. Walk reboot not reproduced |

### R9. Current architecture cannot isolate a crash

| | |
| --- | --- |
| Evidence | One process: `Runtime` plus Flask thread plus Vosk thread plus `Pidog` threads. Design: body service survives life/brain failure |
| Consequence | A vision, web, or model fault stops hardware ownership. systemd restart then hits R4 |
| Resolution | Split body and life on Pi 4; brain on Pi 5. Independent body watchdog |
| Live status | Code verified |

### R10. Walk is not gated by home/outing or cable state

| | |
| --- | --- |
| Evidence | `Runtime(..., hardware=True)` constructs `HardwareBody(allow_walk=True)`. Walk checks only obstacle and voltage. No cable read |
| Consequence | A spoken or debug walk can start while the dog is on the home-spot cable |
| Resolution | Build home/outing. Keep walk off until outing is confirmed and cable status is known |
| Live status | Cable sensing not measured |

### R11. Held protection silences head, tail, and voice

| | |
| --- | --- |
| Evidence | `Referee.apply_protection` blocks all commands except lights and stop. `Runtime.step` returns while held. Design: head, tail, lights, and voice still work |
| Consequence | Not a fall hazard by itself. It is a safety-adjacent behavior fault: she cannot ask for help while held, which the tipped rule requires |
| Resolution | Freeze legs only. Keep head, tail, lights, and voice available unless stop is also active |
| Live status | Code verified |

### R12. Debug Clear stop bypasses the name rule

| | |
| --- | --- |
| Evidence | `/api/clear_stop` calls `Runtime.clear_stop` with no name check. Part 1 README documents the button |
| Consequence | After a stop, a network client can re-enable motion without the spoken name rule |
| Resolution | Clear stop only by name-plus-command, or by an authenticated local control that is itself a deliberate operator action. Treat unauthenticated clear as unsafe |
| Live status | Code verified |

### R13. GitHub repository does not contain the creature application

| | |
| --- | --- |
| Evidence | `main` is SunFounder `pidog` 1.4.0. No `pidog_mind` |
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
| Evidence | `start_mind.sh`, `write_secrets.py`, `voice/engine.py`, diagnostic scripts |
| Consequence | Service fails or opens the wrong device if the user, mic, or paths change |
| Resolution | Move paths and device names into config during phase 1 |

### R16. Sensor failures fail silent

| | |
| --- | --- |
| Evidence | `HardwareBody.read_sensors` catches exceptions and keeps `touch="N"`, `distance=-1.0` |
| Consequence | A dead ultrasonic looks like “no obstacle”. Walk could proceed on a missing sensor |
| Resolution | Surface sensor health. Watchdog stops if a required sensor freezes |

### R17. SQLite used from two threads; expiry only on close

| | |
| --- | --- |
| Evidence | `check_same_thread=False`; Flask reads facts while the loop writes; `expire` only in `Runtime.close` |
| Consequence | Long-running process keeps events past retention. Concurrent access relies on SQLite defaults |
| Resolution | Single memory owner in the life service; periodic retention |

### R18. Face identity and vision share the body process

| | |
| --- | --- |
| Evidence | `Runtime.step` runs Vilib reads and YuNet/SFace on the hardware path |
| Consequence | Vision load can delay stop and sensor handling. Design: body service is never slowed; life sheds camera first |
| Resolution | Move vision to the life service; keep identity off the body loop |

### R19. Legacy key-file loader

| | |
| --- | --- |
| Evidence | `config.py` reads `~/Development/Custom/pidog/gpt_examples/gemini_keys.py` and `keys.py` if `secrets.yaml` is empty |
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
| Evidence | 75 fake-body tests passed on Windows. No HTTP auth tests, no hardware tests run |
| Consequence | Passing tests can be mistaken for a safe dog |
| Resolution | Keep fake-body tests. Add contract tests for the body service. Hardware checks stay manual and supervised |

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
| Evidence | A PC temp extract contains extra `scripts/diag_*.py` not in the Part 1 zip |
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
- Battery ADC behavior on the home-spot cable
- Servo state after `kill -9` of the Mind process

These stay open until Phase 0 hardware measurements and a successful read of the Pi.
