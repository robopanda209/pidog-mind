# P0-01A — Live Installation Reconciliation

| Field | Value |
| --- | --- |
| Phase | 0 — Foundation |
| Task | P0-01A Live Installation Reconciliation |
| Date | 2026-12-25 |
| Implementation changes | None |
| Hardware operated | No |
| Application source modified | No |
| Service restarted | No |
| `Pidog()` constructed | No |
| Benchmarks executed | No |
| Live database modified | No |
| Deployment performed | No |

This document reconciles the software currently running on the robot with GitHub `main`, the Part 1 archive, and the approved 33-component Version 1 design. It does not replace that design with the earlier eight-part upgrade plan.

Companion document:

- [P0-01A-deployment-risks.md](P0-01A-deployment-risks.md)

Related Phase 0 documents:

- [P0-01-existing-code-audit.md](P0-01-existing-code-audit.md)
- [P0-01-component-matrix.md](P0-01-component-matrix.md)
- [P0-01-risk-register.md](P0-01-risk-register.md)
- [P0-01-migration-recommendations.md](P0-01-migration-recommendations.md)

P0-01 could not read the live robot. This task could. Network addresses, hostnames, account names, credentials, and private memory contents are omitted from this public document.

## 1. Sources reviewed

| Source | Identity | Reviewed how | Status |
| --- | --- | --- | --- |
| Approved Version 1 design | 33-component design dated 2026-12-23, as recorded by P0-01 | Used through the merged P0-01 matrix. The design itself was not rewritten | Available |
| GitHub `main` | `robopanda209/pidog-mind` commit `b33c38f89bc608b5b01d264894c5c13952973223` | Local clone of the public repository | Available |
| Part 1 archive | `pidog-mind-part1.zip`, 62,524 bytes, SHA-256 `1673dc355797fdcc68e3f2d4ddd3cf4b81e8ae078326c729f0e1203e1335337e` | Fresh extract. Hash matches the P0-01 record | Available |
| Live application | Application directory on the robot, package version `0.1.0` | Read-only SSH file hashes, service inspection, source read, and read-only database counts | Available |
| P0-02 branch | `phase-0/p0-02-pi4-performance` commit `4a36c02c995554af058a9f2659d7a4e3692877cf` | Read only. PR #2 was not changed | Available |
| P0-02 result files | Result directories on the robot under the benchmark tools tree | Read only. Not copied into Git | Available |

Evidence classes:

- **Live source** — files hashed and read on the robot
- **Live runtime** — service state, process list, open device files, and the local state API
- **Live memory counts** — table and event counts only. Names, embeddings, facts, and speech text were not copied into Git
- **Archive / Git** — Part 1 zip or GitHub tree
- **Unverified on motion** — no movement command was issued in this task

## 2. What is running now

### 2.1 Application identity

| Item | Live finding |
| --- | --- |
| Application directory | `~/pidog-mind` |
| Git checkout | No. The live tree is not a Git repository |
| Package version | `pidog_mind` `0.1.0` |
| Entry | `python3 -u -m pidog_mind --hardware --port 8765` |
| Service | `pidog-mind.service`, enabled, active, running |
| Unit file | `/etc/systemd/system/pidog-mind.service` |
| Start script | `~/pidog-mind/scripts/start_mind.sh` |
| Working directory | `~/pidog-mind` |
| Restart policy | `Restart=on-failure`, `RestartSec=5` |
| Wanted by | `graphical.target` |
| Listen address | Flask debug/brain server on `0.0.0.0:8765` |

The installed unit matches the Part 1 unit file. The live application tree does not contain `scripts/pidog-mind.service`; the unit lives only under systemd.

Start sequence in `start_mind.sh`:

1. Wait for I2C and the USB capture device.
2. Wait for the user PulseAudio session.
3. Stop a leftover Vosk stream helper if present.
4. Enable the Robot HAT speaker.
5. Set the default sink and USB microphone source.
6. `exec python3 -u -m pidog_mind --hardware --port 8765`.

### 2.2 Installed versions observed without constructing `Pidog()`

| Component | Observed |
| --- | --- |
| Robot computer | Raspberry Pi 4 Model B Rev 1.2 |
| OS / kernel | Debian, Linux 6.12.119+rpt-rpi-v8 aarch64 |
| Python | 3.11.2 |
| `pidog` | 1.4.0 |
| `robot_hat` | 2.5.8 |
| `vilib` | Import starts camera setup. A separate import during this task failed because the camera was already busy. The running service had already started Vilib 0.4.0 and Picamera2 0.3.31 |
| Flask | 2.2.2 |
| OpenCV | 4.11.0 |
| `sounddevice` | 0.5.2 |
| Piper | `/usr/local/bin/piper`, 1.9.2 |

### 2.3 Runtime snapshot at inspection

The service was left running. No stop, stand, walk, or other movement command was sent.

| Item | Observation |
| --- | --- |
| Power status | `ok` |
| Battery enforcement | `power_enforced: false` |
| Stopped / held / tipped | false / false / false |
| Listening / STT / TTS | true / true / true |
| Persistent people rows | 3 |
| Confirmed facts | 0 |
| Event rows | 27,830 |
| Face rows | 3 |

These counts describe that memory exists. They are not a copy of that memory.

## 3. File-level comparison

GitHub `main` still does not contain the PiDog Mind application. It contains the SunFounder library, vendor examples, and the merged P0-01 documents under `docs/phase-0/`. There is no `pidog_mind/` tree on `main`.

The live tree and the Part 1 archive share package version `0.1.0`. SHA-256 comparison of application files found the differences below. Secrets, `data/`, bytecode, and caches were excluded.

### 3.1 Same in live and Part 1

These matched, including `scripts/start_mind.sh`, `pidog_mind/body/power.py`, `pidog_mind/body/referee.py`, `pidog_mind/vision/*`, `pidog_mind/memory/*`, `pidog_mind/llm/*`, `config/character.yaml`, `config/model.yaml`, and `config/retention.yaml`.

`.gitignore` and `pytest.ini` also match the Part 1 hashes.

### 3.2 Present only in Part 1

| Path | Meaning |
| --- | --- |
| `tests/test_part1_commands.py` | Part 1 command tests are not installed live |
| `scripts/pidog-mind.service` | Present in the zip. Live uses the installed systemd unit instead |

### 3.3 Different between live and Part 1

| Path | Live relative to Part 1 |
| --- | --- |
| `README.md` | Live README lacks the Part 1 obey rules |
| `config/power.yaml` | Live adds `enforce_limits: false` |
| `pidog_mind/runtime.py` | Live lacks Part 1 stop-generation and named-move release. Live adds battery-limit recording and the enforcement switch |
| `pidog_mind/voice/commands.py` | Live still uses substring command matching. Moves do not require the wake name |
| `pidog_mind/voice/engine.py` | Live lacks `forget_heard()` |
| `pidog_mind/mind/behavior.py` | Live lacks `clear_pending()` |
| `pidog_mind/body/hardware.py` | Live lacks the interrupted-pose `unknown` recovery |
| `pidog_mind/web/app.py` | Live shows battery events. Part 1 shows `stop_cleared` and `move_blocked` |
| `tests/test_mind.py` | Live adds two battery-bypass tests. Part 1 keeps the earlier suite and adds `test_part1_commands.py` |

No other application source file differed.

### 3.4 GitHub `main` versus both application trees

`main` cannot be deployed as PiDog Mind. It has no creature runtime, no `config/power.yaml`, and no live service files. A direct checkout of `main` would replace the robot application with the vendor library if someone treated the repository root as the app.

## 4. Every application source difference

This section lists the behavioral meaning of each live-versus-Part-1 source difference. It is the complete source delta, not a sample.

### 4.1 `pidog_mind/voice/commands.py`

Part 1:

- `stop` anywhere in the sentence wins, with or without the name.
- A move needs the name and a short whole-word command.
- Substring matches such as `visit` / `sit` and `welcome` / `come` do not move her.
- Negation marks talk as `no_moves`.

Live:

- Only exact `stop` / `halt` / `freeze`, or a phrase ending in ` stop`, is a stop.
- After aliases are stripped, an exact command works even without the name.
- A command phrase found inside a longer sentence also works. `sit` inside another word can still match.
- There is no `no_moves` flag.

### 4.2 `pidog_mind/runtime.py`

Part 1 only:

- `stop_count` so a command issued before a stop cannot undo it.
- `request_stop(..., drop_waiting=True)` clears waiting commands, speech, and heard audio.
- `_consume_while_blocked` drops moves while held, tipped, or critically low, and records `move_blocked`.
- A named move can clear stop through `_release_for_voice_move`, unless held, tipped, or critically low.
- A mind reply that arrives after a stop is discarded.
- Face enrollment rejects command words as names.

Live only:

- `enforce_limits` defaults to true in code, and live config sets it false.
- Low or critical readings are recorded as `battery_limit` events.
- When enforcement is off, low/critical readings do not lie down or stop, and drives are given `ok`.
- Debug state includes `power_enforced`.

Shared:

- Camera starts before the microphone.
- Name is asked once per process.
- Walk uses the same 30 cm and 7.6 V checks.
- Shutdown still closes vision, voice, and body.

### 4.3 `pidog_mind/voice/engine.py`

The listen, USB-device, self-speech, and 1-second post-speech ignore paths match. Part 1 adds `forget_heard()`, used when a stop drops waiting audio. Live has no equivalent.

### 4.4 `pidog_mind/mind/behavior.py`

Part 1 adds `clear_pending()`. Live cannot drop a queued command or intent after stop except by ordinary consumption.

### 4.5 `pidog_mind/body/hardware.py`

Part 1, after `wait_all_done()`, marks posture `unknown` if stop arrived during the action. Live can still record the requested pose after an interrupted action. Both still construct `Pidog()` at startup and command `lie`. Both still call `stop_and_lie()` on close. Both still walk one step at speed 45.

### 4.6 `pidog_mind/web/app.py`

Both serve the brain page, debug page, camera still, and unauthenticated POST controls. Live adds battery event text and a `recorded` marker when enforcement is off. Part 1 adds `stop_cleared` and `move_blocked` event text.

### 4.7 `config/power.yaml`

Thresholds match: low 6.8 V, critical 6.5 V, walk minimum 7.6 V. Live adds `enforce_limits: false`. Part 1 has no such key, so Part 1 code treats limits as enforced.

### 4.8 Tests and README

Live tests cover the bypass. Part 1 tests cover the obey rules. The live README does not document the Part 1 stop and name rules.

## 5. Targeted investigations

### 5.1 Battery protection bypass

Live `config/power.yaml` sets `enforce_limits: false`. In `Runtime.step`, a low or critical median voltage is recorded and then ignored for lie-down, stop, and drive rest. The state API reported `power_enforced: false` during this inspection.

The event log contains 17,724 historical `stop` events whose reason is critical battery. Those stops were recorded before the bypass. After the bypass was installed, this inspection found 0 `battery_limit` rows. That means no low or critical median had been recorded since the current process started, not that the recorder is absent. The recorder is present in live source.

Part 1 has no bypass. A direct Part 1 deploy would restore lie-down on low battery and stop on critical battery.

The bypass does not disable the walk voltage check.

### 5.2 Voltage measurement source and freshness

`HardwareBody.read_sensors` reads `robot_hat.device.get_battery_voltage()`, then `Pidog.get_battery_voltage()`, then the previous cached value. Reads below 5.0 V are discarded and the previous `battery_v` is kept. `PowerMonitor` keeps a 7-sample median, also ignoring values below 5.0 V. If no valid sample exists, the monitor stays at the default 7.6 V.

There is no sample timestamp and no stale-reading timeout. A failed read can leave an old voltage in place. The default 7.6 V equals the walk threshold, so an unread battery can look walkable. This matches P0-01 risk R26. Live and Part 1 share `power.py`.

Walk uses `body.snapshot().battery_v` first, which is the last accepted raw reading, then the median. The debug state API also classifies power from the body voltage, not only from the median.

### 5.3 Walking voltage restrictions

Live and Part 1 share the walk branch:

- Refuse if a known obstacle is closer than 30 cm.
- If distance is unknown, walking is not refused.
- Refuse if voltage is below 7.6 V.
- After standing, abort to sit if voltage is below 7.4 V.
- Then take one walk action and sit.

`HardwareBody` still allows walk because runtime constructs it with `allow_walk=True`. There is still no home/outing mode. This task did not issue a walk.

### 5.4 Startup and shutdown movement

On hardware start, `HardwareBody` constructs `Pidog()`, which resets the MCU, then commands `lie`. That is a startup movement. This task did not restart the service, so the current boot movement was not re-observed. The source path is present in both live and Part 1.

On close, both call `stop_and_lie()`. systemd stop sends SIGTERM, the runtime loop exits, and `close()` runs. Tipped protection also calls `lie_still` outside the ordinary stopped-action path, as P0-01 recorded.

### 5.5 Stop behavior

Live stop sources:

- Voice phrases that the live parser accepts as stop.
- Debug/brain Stop button.
- Head hold of about 5 seconds.
- Critical battery, only if `enforce_limits` is true. It is currently false.

Live stop does not clear the command queue, does not drop heard audio, and cannot be cleared by a later named voice command. The web Clear stop button is the live voice-independent release. Referee still rejects ordinary actions while `stopped` is true. Held freezes legs. Tipped lies still.

Part 1 stop always wins if the sentence contains `stop`. After stop, a named short command can clear stop unless safety blocks it. Waiting moves from before the stop are dropped.

Spoken stop during Piper playback can still be discarded in both trees. `listen_once` returns nothing while speaking or during the 1-second ignore window.

### 5.6 Voice command handling

Live ordinary talk still needs the wake name before the cloud mind is asked. Live moves do not. A bare `sit` can be accepted. Part 1 requires the name for moves and keeps stop available without the name.

The live debug page can still send sit, stand, lie, come, and walk with no name and no login.

### 5.7 Hearing and repeated `huh` events

The live listener stores every non-empty Vosk result. There is no confidence score and no rejection of a one-word filler.

Read-only counts from the live event table:

| Count | Value |
| --- | --- |
| `stt` events | 2,181 |
| `stt` payloads that are exactly the short token `huh` | 727 |
| Same token in the last hour of the first inspection window | 83 |
| `heard` events containing that token | 795 |

The token is recorded as ordinary speech. Without the wake name, live runtime treats unrecognized speech as a perk, not as a mind query. The repeated events still fill the event log and show that the recognizer is producing a short false phrase. This task did not change hearing, restart the listener, or copy other speech text into Git.

Part 1 uses the same listen loop. Deploying Part 1 would not by itself stop the repeated token.

### 5.8 Face enrollment rules

Shared live and Part 1 rules:

- A new face can start a one-time name question.
- Enrollment needs a pending embedding.
- Accepted prompts include `my name is`, `call me`, `i am`, or a single word while waiting for a name.
- A small blocked-word list rejects fillers such as `yeah` and `hello`.
- The stored id is the name with spaces turned into underscores.

Difference: Part 1 also rejects a name that is itself a command word. Live does not. Live enrollment can therefore store a command-like or otherwise weak name if it passes the shorter live check. The live database currently has 3 face rows and 5 `face_enrolled` events. Those names were not copied into this document.

### 5.9 Existing memory preservation

Live persistent memory is `~/pidog-mind/data/mind.db`, plus face models under `data/models/`. Tables present: `events`, `faces`, `facts`, `preferences`, `relationships`.

A direct Part 1 copy that replaces the whole application directory would risk deleting or overwriting that database, the models, and `config/secrets.yaml`. Part 1 source itself uses the same `MemoryStore` schema, so the database can be kept if deployment copies source only and leaves `data/` and secrets in place.

This task opened the database read-only for counts. It did not write, vacuum, or export it.

### 5.10 Camera and microphone ownership

The running Mind process holds the USB capture device. Its Vilib child holds the camera devices. No other inspected process held those devices.

Runtime starts the camera before the microphone so the camera child does not inherit an open mic. That order is present in both live and Part 1.

A later `import vilib` in a separate Python process failed with `Failed to acquire camera: Device or resource busy`. That is consistent with Mind already owning the camera. The service remained active after that failed import.

## 6. Live improvements that a direct Part 1 deploy would lose

If the Part 1 zip were copied over the live tree, these live changes would disappear unless they were merged first:

1. Battery-limit bypass and `battery_limit` recording.
2. Brain-page battery event text and the `recorded` marker.
3. The two live battery-bypass tests.
4. The live `enforce_limits: false` setting.

Part 1 would restore useful obey and stop behavior that live does not have. Those Part 1 gains are not a reason to overwrite the live battery recording change, the live database, or the live secrets.

Live also has diagnostic scripts that match the Part 1 zip. Those would not be lost if the zip were copied carefully. The loss risk is the later live edits listed above, plus any careless overwrite of `data/` and `config/secrets.yaml`.

## 7. P0-02 result files and the A/G/H discrepancy

Two reports disagree:

- An earlier report said scenarios A, G, and H were measured.
- The later P0-02 documents on PR #2 say no live Pi 4 measurements were taken.

Available evidence:

| Location | Finding |
| --- | --- |
| Robot benchmark tools tree | Result directories `p0-02-A-idle`, `p0-02-G-piper`, and `p0-02-H-dashboard` exist |
| Those manifests | Tool `p0-02-pi4-benchmarks` version `0.2.3`, commit `unknown`, hardware identified as Raspberry Pi 4 Model B Rev 1.2, status `completed` |
| Result timestamps | 2026-12-24 04:33 UTC for A, 04:34 UTC for G, 04:35 UTC for H |
| Scenario status inside the files | A, G, and H each report `measured` |
| Other scenarios | No result directories for B, C, D, E, F, I, J, K, L, or K-15 |
| GitHub PR #2 | `tools/benchmarks/p0_02/results/README.md` still says no measurement files are present. The P0-02 benchmark document says every scenario is unavailable because the Pi was unreachable |
| This task | Did not rerun any benchmark |

Reconciliation:

The earlier report is supported by result files that are still on the robot. A, G, and H were measured on 2026-12-24 by tool version 0.2.3. The later PR #2 report is also true of that branch and of Git: those result files were never added to the repository, and the correction-pass documents describe the later unreachable-host attempt, not the earlier on-robot run.

The on-robot files are not a completed P0-02 baseline:

- Only three of the planned scenarios are present.
- The recorded commit is `unknown`.
- Scenario A reports average CPU about 77.6 percent, which is not evidence of a quiet idle machine.
- The Mind service journal for that UTC window had no entries, so this task cannot prove from the journal whether Mind was running during A.
- G recorded 7 silent Piper syntheses, average latency about 5.8 s, no speaker playback.
- H recorded 300 simulated dashboard requests, average latency about 1.3 ms. The file marks the workload simulated, not the production page.

P0-02 remains incomplete. PR #2 stays open and unchanged. These result files should be reviewed in a later authorized P0-02 resume, not treated as a finished capacity baseline, and not copied into this PR.

## 8. Reconciliation with the 33-component design

The approved design is unchanged. Live software and Part 1 are both still a single-process creature, not the three-service layout.

| Design area | Live now | Part 1 archive | GitHub `main` |
| --- | --- | --- | --- |
| Body service | In-process `HardwareBody` | Same, plus interrupted-pose recovery | Vendor `Pidog` driver only |
| Power and sleep | Median monitor, walk guard, limits not enforced | Median monitor, walk guard, limits enforced | No Mind power policy |
| Stop | Stop flag, web clear, weak voice stop | Stop generation, named release, blocked-move drop | No Mind stop |
| Local voice | USB mic, Vosk, Piper, substring commands | Same audio path, stricter command parser | Vendor examples only |
| Face learning | Live enrollment rules, memory present | Slightly stricter name filter | No Mind memory |
| Debug / access | Unauthenticated brain and debug pages | Same exposure, different event text | No Mind pages |
| Brain link / Pi 5 | Not connected | Not connected | Not present |
| Event log and backups | Live SQLite exists. No reviewed backup job | Same schema | No live database |

KEEP remains 0. The live robot is a later operational snapshot of the untracked application, not a completed Version 1 implementation.

## 9. Recommended migration strategy

Do not deploy the Part 1 zip directly. Do not deploy GitHub `main` onto the robot.

Recommended later sequence, after this PR is reviewed and a separate deployment is authorized:

1. Keep the approved 33-component design as the target. Treat Part 1 as a command-and-stop improvement, not as the whole architecture.
2. Take the backups in [P0-01A-deployment-risks.md](P0-01A-deployment-risks.md) before any file on the robot is replaced.
3. Build a merge tree, not an overwrite:
   - Start from the live application source.
   - Port Part 1 command parsing, stop generation, blocked-move handling, named stop release, interrupted-pose recovery, and the stricter face-name filter.
   - Keep the live battery recorder and the current decision on `enforce_limits` until battery telemetry is reviewed.
   - Keep the 7.6 V walk guard, one-step walk, camera-before-microphone start, and boot service.
4. Leave `data/mind.db`, `data/models/`, and `config/secrets.yaml` in place.
5. Run fake-body tests on the audit PC. Do not treat those tests as a hardware trial.
6. Only after authorization, install the merged source, restart the service, and then do the floor checks. This task does not authorize that step.

## 10. What this task did not do

- No application source on the robot was modified
- No Part 1 file was deployed
- The service was not restarted or stopped
- No movement command was sent
- `Pidog()` was not constructed
- No benchmark was run
- No package was installed
- Battery enforcement was not changed
- The live database was not modified
- Credentials and private memory were not copied into Git
- PR #2 was not changed
- This PR is not merged

## 11. Completion status

P0-01A is a read-only reconciliation. The live robot is running PiDog Mind `0.1.0` from `~/pidog-mind`, and that tree is neither Part 1 nor GitHub `main`. Deployment remains unauthorized until the risks and backup procedure are reviewed.
