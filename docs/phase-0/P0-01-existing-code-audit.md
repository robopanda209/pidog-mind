# P0-01 — Existing Code Audit

| Field | Value |
| --- | --- |
| Phase | 0 — Foundation |
| Task | P0-01 Existing Code Audit |
| Date | 2026-12-23 |
| Implementation changes | None |
| Hardware operated | No |
| Application source imported | No |
| Revision | Independent review corrections CR-01 through CR-06 |

This document is the baseline for Version 1. It records what exists, where it lives, and how far it is from the approved design. Companion documents:

- [P0-01-component-matrix.md](P0-01-component-matrix.md)
- [P0-01-risk-register.md](P0-01-risk-register.md)
- [P0-01-migration-recommendations.md](P0-01-migration-recommendations.md)

## 1. Sources reviewed

| Source | Identity | Reviewed how | Status |
| --- | --- | --- | --- |
| Approved Version 1 design | `What we're building for Nori.pdf`, 14 pages, dated Dec 23, 2026. SHA-256 `d752e66e55539321d1e54e679e2a60cd95d02189c2e1bf64eb0555b264aa3261` | Text extracted from the local PDF | Available |
| Current GitHub repository | `https://github.com/robopanda209/pidog-mind`, branch `main`, commit `cee4bff0874641143c1dad101a40ba88897a4c20` (2026-09-11). Public API reports the repo was created 2026-12-23 | Local clone of the public repository plus GitHub API | Available |
| Existing Part 1 implementation | Archive `pidog-mind-part1.zip`, 62,524 bytes, 2026-12-23 00:45. SHA-256 `1673dc355797fdcc68e3f2d4ddd3cf4b81e8ae078326c729f0e1203e1335337e`. Package version `pidog_mind` `0.1.0` | Inspected the zip and a byte-identical extract. Not copied into Git | Available |
| Earlier PiDog Mind snapshot | Archive `pidog-mind.zip`, 52,422 bytes, 2026-12-22 15:16. SHA-256 `ce94cdeb34b782986a7a9af1c561d82b1f649d1c7abf084940ab944ee1347582` | Compared with Part 1 | Available |
| Live Raspberry Pi | Live robot host on the local LAN, expected tree `~/pidog-mind` | SSH, ping, and file share from the audit PC on 2026-12-23 | **Unavailable.** Connection timed out. Live files, service state, installed package versions, and `data/mind.db` were not inspected |
| Operational notes | Private project notes last updated 2026-12-22 | Read for operational context only | Available. Those claims are not treated as code evidence |
| Older redesign plan | Editor plan `pidog_mind_redesign_9f7c0523.plan.md` | Read as historical context | Superseded by the Dec 23 design PDF |

If a required source is unavailable, the missing evidence is named in place. Live-dog behavior, installed library versions on the Pi, and the current contents of persistent memory remain unverified.

Evidence classes used in this revision:

- **Verified from source code** — Part 1 archive or GitHub tree
- **Verified through automated tests** — Part 1 pytest, or a fake-body path trace on the audit PC
- **Reported through historical documentation** — earlier notes, not re-measured
- **Unverified on physical hardware** — no servo, sensor, or live-Pi observation in this task

## 2. Inventory of existing software

### 2.1 What GitHub currently contains

The GitHub repository named `pidog-mind` currently holds the SunFounder PiDog Python library, not the PiDog Mind creature application.

Evidence:

- `README.md` is the SunFounder Pidog library README and points at `https://github.com/sunfounder/pidog`.
- `pyproject.toml` packages `pidog`, version attribute `pidog.version.__version__` = `1.4.0`.
- `git log` on `main` is the SunFounder history. HEAD is `cee4bff`, matching `sunfounder/pidog` `main` as fetched from the GitHub API on 2026-12-23.
- Recursive GitHub tree listing contains `pidog/`, `examples/`, `basic_examples/`, `test/`, `sounds/`, `pidog-control/`, and library install files. It does not contain `pidog_mind/`, `config/`, `docs/`, or `tests/`.

Tracked in GitHub today:

| Area | Paths | Role |
| --- | --- | --- |
| Hardware library | `pidog/*.py` | Servos, IMU, ultrasonic, touch, sound direction, RGB, sound playback |
| Vendor examples | `examples/`, `basic_examples/` | Demo loops, including GPT / Gemini / Ollama voice dogs and SunFounder app control |
| Hardware scripts | `test/*.py` | Manual hardware exercisers, not automated unit tests |
| Audio helper | `i2samp.sh` | Speaker setup |
| OpenClaw skill | `pidog-control/` | Local helper that constructs `Pidog()` and issues actions |
| Sounds | `sounds/` | Bark and effect audio |

Not tracked in GitHub:

- The PiDog Mind application (`pidog_mind`, YAML config, systemd unit, start script, fake-body tests)
- Runtime data (`data/mind.db`, face models, Vosk/Piper models)
- Secrets (`config/secrets.yaml`)
- Live Pi service state

This audit did **not** import or merge the untracked application into Git.

### 2.2 Part 1 PiDog Mind application

Part 1 is a single-process Python package. Layout of the reviewed zip:

```
pidog-mind/
  config/character.yaml, model.yaml, power.yaml, retention.yaml, secrets.yaml.example
  pidog_mind/
    __main__.py, runtime.py, config.py
    body/ hardware.py, fake.py, referee.py, power.py, protocol.py
    perception/ filter.py, world.py
    mind/ drives.py, behavior.py, expressions.py
    memory/ store.py, learning.py
    llm/ wrapper.py, intents.py
    vision/ detect.py, identity.py
    voice/ engine.py, commands.py
    web/ app.py
  scripts/ start_mind.sh, pidog-mind.service, plus diagnostic helpers
  tests/ test_mind.py, test_part1_commands.py
```

Runtime entry: `python3 -m pidog_mind --hardware --port 8765` from `scripts/start_mind.sh`. Fake mode: `python3 -m pidog_mind --fake`.

Declared dependencies in the Part 1 tree: none as a lockfile or `requirements.txt`. The code imports `pidog`, `robot_hat`, `vilib`, `flask`, `yaml`, `cv2`, `numpy`, `sounddevice`, `sunfounder_voice_assistant`, `google.generativeai`, and `openai` as needed. Exact installed versions on the live Pi were not re-checked because the Pi was unreachable. The older redesign notes recorded `pidog` 1.4.0, `robot_hat` 2.5.8, `vilib` 0.4.0; those figures are historical, not re-verified here.

### 2.3 Part 1 versus the 2026-12-22 snapshot

The desktop zip and Part 1 share the same package version `0.1.0`. SHA-256 comparison of zip members found these Part 1 changes:

- Added `tests/test_part1_commands.py`
- Changed `README.md`, `pidog_mind/runtime.py`, `pidog_mind/voice/commands.py`, `pidog_mind/voice/engine.py`, `pidog_mind/body/hardware.py`, `pidog_mind/mind/behavior.py`, `pidog_mind/web/app.py`

Part 1 adds named-command parsing, stop generation counting, blocked-move handling while held/tipped/critical, dropping of stale mind replies after stop, and a hardware pose retry after an interrupted action. Those changes are the Part 1 safety work. They do not create the three-service architecture.

A separate temporary extract on the audit PC contains extra diagnostic scripts that are not in the Part 1 zip. That extract is not treated as the live Pi, because the Pi could not be read.

### 2.4 Hardware integration

Part 1 `HardwareBody` is the only creature-level owner of `Pidog()` in the reviewed application. It calls:

- `Pidog.do_action` / `wait_all_done`
- `head_move`, `rgb_strip.set_mode`, `speak`
- `dual_touch.read`, `read_distance`, `ears.isdetected` / `ears.read`
- IMU `pitch` / `roll` / `accData`
- `robot_hat.device.get_battery_voltage`, with `Pidog.get_battery_voltage` as fallback
- `body_stop`, `head_stop`, `tail_stop`, `legs_stop`, `stop_and_lie`, `close`

The SunFounder constructor `Pidog.__init__` calls `utils.reset_mcu()` and starts daemon threads for legs, head, tail, RGB, IMU, and a sensory thread (`pidog/pidog.py`). Instantiating `Pidog()` is a hardware action. This audit did not instantiate it.

Camera: `vision/detect.py` starts Vilib. Face identity: OpenCV YuNet/SFace in `vision/identity.py`, models expected under `data/models`. Microphone: USB device preferred in `voice/engine.py`. Speaker path: Robot HAT, enabled in `start_mind.sh`.

Hardcoded environment assumptions in Part 1 scripts include a local service-account home path for the application, `/dev/i2c-1`, `/dev/snd/pcmC4D0c`, PulseAudio paths, and a specific USB microphone source name.

### 2.5 Startup scripts and services

Part 1 includes:

- `scripts/pidog-mind.service` — systemd unit, hardcoded local service account, `Restart=on-failure`, `ExecStart=.../start_mind.sh`
- `scripts/start_mind.sh` — wait for I2C and USB mic, wait for PulseAudio, kill leftover `stt_vosk_stream.py`, enable speaker, start hardware mode
- `scripts/free_mic.sh` — `sudo pkill` of the leftover Vosk stream

The unit has no `WatchdogSec`. Restart after failure re-runs `HardwareBody.__init__`, which constructs `Pidog()` and commands `lie`. Whether the live Pi currently has this unit installed was not verified.

GitHub `bin/pidog_app` and `bin/pidog_app_install.sh` belong to the SunFounder app, not PiDog Mind.

### 2.6 AI integrations

| Stack | Location | Behavior |
| --- | --- | --- |
| Part 1 mind | `pidog_mind/llm/wrapper.py` | Gemini if a key is present, else OpenAI. Blocking `generate_content` / chat completion on the main loop. Intent JSON only |
| Part 1 local voice | `voice/engine.py` | Vosk STT thread, Piper TTS |
| SunFounder examples | `examples/20_voice_active_dog_gpt.py`, `19_voice_active_dog_ollama.py`, `18.online_llm_test.py`, `examples/voice_active_dog.py` | Listen-ask-speak loops. The LLM is instructed that it can perform actions |
| SunFounder wrappers | `pidog/llm.py`, `pidog/voice_assistant.py`, `pidog/tts.py`, `pidog/stt.py` | Re-exports of `robot_hat` helpers |

Part 1 `config.py` loads keys from `config/secrets.yaml`, environment variables, or legacy example key files under the home directory. Those secret files were not opened. The Part 1 zip contains only `secrets.yaml.example` with empty keys.

Design target: local model on Pi 5 / Hailo-10H, cloud as backup, Pi 4 continues if the brain link drops. None of that link or Hailo path exists in Part 1.

### 2.7 Configuration

Part 1 YAML:

- `character.yaml` — name Nori, wake word, starting drives, quiet hours, speech length cap
- `model.yaml` — `gemini-3.5-flash-lite`, fallback `gpt-4o-mini`, `timeout_s: 20`, `max_calls_per_hour: 40`
- `power.yaml` — low 6.8 V, critical 6.5 V, walk minimum 7.6 V, sleep after 180 s
- `retention.yaml` — raw 3 days, events 21 days, summaries 365 days

`timeout_s` is present in YAML and unused in `MindClient.think`. `retention.yaml` `raw_sensor_days` and `summary_days` are unused; `MemoryStore.expire` only deletes old events, and only on `Runtime.close`.

GitHub library config is `~/.config/pidog/pidog.conf` for servo calibration, referenced from `pidog/pidog.py`.

### 2.8 Tests

See section 5. GitHub `test/` scripts require hardware and were not run. Part 1 pytest suite was run on this Windows PC against the fake body.

### 2.9 Documentation

GitHub documentation is the SunFounder README plus `pidog-control` notes. Part 1 has a short README. The approved design lives outside the repository as the Nori PDF. There is no `docs/` tree on `main` before this audit.

### 2.10 External dependencies

GitHub `pyproject.toml` lists `dependencies = []`. Runtime still needs `robot-hat` and, for examples, `vilib` and voice packages, as the README describes.

Part 1 has no dependency manifest. Migration must add one before the application is treated as a reproducible build.

## 3. GitHub versus Part 1

| Topic | GitHub `robopanda209/pidog-mind` | Part 1 archive |
| --- | --- | --- |
| Product | SunFounder PiDog library 1.4.0 | Creature application `pidog_mind` 0.1.0 |
| Process model | Library plus example scripts | One process owning body, life, mind, web |
| Safety referee | `body_stop` / `stop_and_lie` helpers only | `Referee` plus runtime stop rules |
| Memory | None | SQLite `data/mind.db` |
| Tests | Hardware scripts | 75 fake-body pytest cases |
| Service | None for Mind | `pidog-mind.service` in the archive |
| Secrets | Example GPT scripts expect local key files | `secrets.yaml.example`; loader can read legacy key files |

The repository name and the running creature currently refer to different codebases. That is the main inventory finding.

## 4. Architectural conflicts

Each item below is required by the task. Evidence is from Part 1 unless noted. Live confirmation on the dog was not possible.

### 4.1 Blocking AI requests

`Runtime._think` calls `self.mind.think(payload)` on the main loop. `MindClient._gemini` calls `model.generate_content(prompt)` with no timeout, even though `model.yaml` sets `timeout_s: 20`. While that call runs, `Runtime.step` does not return, so sensor reads, stop-from-voice handling on the main loop, and behavior selection pause. The debug HTTP thread can still call `request_stop`, and a later check drops the reply if `stop_count` changed. Voice stop cannot be processed by the main loop until the model returns.

SunFounder voice-dog examples likewise wait on the LLM inside the conversation loop.

### 4.2 Blocking movement operations

`HardwareBody.do_action` calls `self.dog.do_action(...)` then `self.dog.wait_all_done()`. `wait_all_done` busy-waits until leg, head, and tail buffers are empty (`pidog/pidog.py`). `HardwareBody.speak_effect` and `VoiceEngine.speak` also block the caller. `look` queues a head move and does not wait, but the next `do_action` still waits for all parts.

A stop from another thread can set `stopped` and call `body_stop`. `do_action` then notices `stopped` after `wait_all_done` returns. The main loop itself remains inside the wait until the buffers clear. During that blocking walk sequence there is no continuous obstacle reassessment. After `stand`, `Runtime._execute` re-reads sensors only for battery sag (`runtime.py` 452–454).

### 4.3 Hardware ownership

Part 1 intends one owner: `HardwareBody` constructs a single `Pidog()`. That is better than the vendor examples, which construct `Pidog()` in each script. It is still one process for body, perception, behavior, memory, voice, mind, and Flask. A crash in vision, web, or the mind takes the body owner with it.

`pidog-control/scripts/pidog_ctl.py` and every SunFounder example construct their own `Pidog()`. If those run while Mind is up, two owners exist. Whether any of those processes currently run on the Pi was not verified.

`Pidog.speak` runs `sudo killall pulseaudio`. That is a machine-wide audio action from the hardware library.

### 4.4 Safety and stop behavior

Present in Part 1:

- Voice “stop” without the wake name (`commands.py`)
- Debug `/api/stop`
- Long still head hold of about 5 seconds (`runtime.py`)
- Stop clears queued commands and heard speech
- Named command required to leave stop, unless debug `Clear stop` is used
- Held: `freeze_legs`; tipped: `lie_still`

Gaps against the design:

- No physical stop button in software
- After stop, debug **Clear stop** resumes without her name (`web/app.py`)
- Design: tipped means legs stay still and she asks for help. Code: `HardwareBody.lie_still` commands `do_action("lie")` directly (`hardware.py` 127–135)
- Design: held keeps legs still; head, tail, lights, and voice still work. Code: `Referee.apply_protection` blocks every command except lights and stop, and `Runtime.step` returns before behavior runs
- Design: critical battery lies down slowly and shuts down; if already stopped, held, or tipped, shut down without moving. Code never shuts the Pi down. The critical path is traced in section 4.4.1. A requested `lie` is not always an accepted command
- Design: start every boot stopped, in home mode. Code: `BodyState.stopped` defaults to `False`; `HardwareBody.__init__` commands `lie`
- `HardwareBody.close` calls `stop_and_lie()`, which is a direct hardware pose command
- Walk is allowed whenever a person asks, with obstacle and voltage checks. Unknown distance and default 7.6 V can both pass those checks. There is no home/outing mode and no cable sense
- Historical notes record a 2026-12-22 walk click that crashed and rebooted the Pi. That event was not re-tested here

### 4.4.1 Safety execution paths

These paths distinguish a requested action, an accepted referee command, a direct hardware call, and a verified physical outcome. Physical outcomes remain **unverified on hardware**. Fake-body traces are **automated tests**. Line numbers are from Part 1 `0.1.0`.

Shared gates:

- `Referee.execute` returns false when `state.stopped` is true, unless the command is `clear_stop` (`referee.py` 45–47). **Source.**
- `HardwareBody.do_action` also returns false when stopped, held, or tipped (`hardware.py` 37–38). **Source.**
- `Referee.apply_protection` does not check `stopped`. Tipped calls `body.lie_still()`; held calls `body.freeze_legs()`; both return true (`referee.py` 26–36). **Source.**
- `Runtime.step` returns immediately when `apply_protection` is true, before battery handling (`runtime.py` 168–171). **Source.**

**Critical battery while operating normally.** Not held, not tipped, not stopped. `power.status()` is `critical`. Runtime requests `{"kind": "action", "name": "lie"}` and then `request_stop` (`runtime.py` 181–184). The referee can accept that request. Fake-body trace from stand: history `lie`, `stop`. If hardware posture is already `lie`, `HardwareBody.do_action` returns true without a new `Pidog.do_action` (`hardware.py` 47–48). No OS shutdown. **Source** plus fake-body trace. Hardware pose **unverified**.

**Critical battery while stopped.** Runtime still requests `lie`. `Referee.execute` rejects it. Fake-body trace after `request_stop`: later critical steps added only extra `stop` records, not `lie`. `request_stop` then sets referee reason to `critical battery`, which can hide the earlier `blocked: stopped` reason. Low battery while stopped is also rejected; fake-body trace added no new actions. **Source** plus fake-body trace. The earlier audit statement that critical handling moves an already-stopped dog through this referee path was incorrect.

**Critical battery while held.** Held is confirmed only after 0.8 s (`runtime.py` 161–167). After confirmation, `apply_protection` returns true and `step` never reaches the battery branch. Fake-body trace: repeated `freeze`, `stopped` stayed false, no `lie`. Critical handling is skipped, so the design rule “shut down without moving” is not executed either. During the unconfirmed 0.8 s window, protection is not yet active, so a critical reading can still take the normal critical path. **Source** plus fake-body trace.

**Critical battery while tipped.** Tipped protection runs first. `lie_still` is issued every tipped step. Battery handling is skipped. Fake-body trace: history `lie_still`, `stopped` stayed false. On hardware, `lie_still` is a direct `Pidog.body_stop()` plus `Pidog.do_action("lie")` (`hardware.py` 131–133), not a referee command. **Source** plus fake-body trace. Hardware motion **unverified**.

**Tipped protection while stopped.** `Runtime.step` still calls `apply_protection`. `lie_still` still runs. Fake-body trace: `lie_still` was appended while `stopped` remained true. Fake `lie_still` does not call `do_action`; hardware `lie_still` does. **Source** plus fake-body trace.

**Normal runtime shutdown.** SIGTERM/SIGINT clears `running` (`__main__.py` 22–23). `Runtime.loop` then calls `Runtime.close` (`runtime.py` 263–264, 266–274), which calls `body.close()`. `HardwareBody.close` calls `Pidog.stop_and_lie()` then `Pidog.close()` (`hardware.py` 193–200). `stop_and_lie` moves legs to the lie pose and recenters head and tail (`pidog/pidog.py` 624–630). `Pidog.close` calls `stop_and_lie` again (`pidog/pidog.py` 295). None of that path checks referee stop, held, or tipped. Fake `close` only appends `close`. **Source.** Hardware motion **unverified**.

Low battery while not stopped still requests `lie` through the referee and then continues the step (`runtime.py` 186–187). That request is accepted only if stop and protection allow it.

### 4.5 Threading and process management

Part 1 threads: main loop at 8 Hz, Flask daemon thread, Vosk listen thread, plus SunFounder daemon threads inside `Pidog`. There is no second process for life or brain. `pidog-mind.service` restarts the whole process on failure. There is no independent body watchdog.

`MemoryStore` opens SQLite with `check_same_thread=False` because the web thread reads memory while the main loop writes.

### 4.6 Command interruption

Part 1 can interrupt a queued command with stop, and `body_stop` clears action buffers. An in-flight `wait_all_done` still occupies the main loop. Intentions with pause/resume rules do not exist. After stop, leftover behavior is cleared; there is no later “fresh safety check” resume path because pause is not modeled.

`test_command_after_stop_in_same_moment` documents that “stop” then “nori stand” in the same `step` ends with stand. That is ordered handling, not a stuck command. It also means a name-plus-command immediately after stop will move.

### 4.7 Stale commands and responses

Part 1 drops mind replies if stop happened during `_think`, or if `person_status` changed. It does not timestamp commands, expire movement commands, or discard a backlog after reconnect, because there is no brain link. Debug and voice commands have no expiry. After process restart, in-memory queues vanish; hardware init still moves the dog to lie.

### 4.8 Sensor reliability

`SelfNoiseFilter` drops sound while moving or speaking, and drops held while moving. Distance values outside `(0, 200)` become “no obstacle”. Held/tipped are IMU threshold deltas from a baseline captured at lie-down (`pitch` 28/55, `roll` 32/50). Those thresholds were not re-measured on hardware in this task.

`listen_once` discards **all** heard text while `speaking` or for 1 second after speech, including the word stop. Design: ordinary listening may pause while talking; stop-word listening never pauses.

Ultrasonic and touch reads swallow exceptions. Touch keeps the per-sample default `"N"`. Distance is reset to `-1.0` at the start of each `HardwareBody.read_sensors` call and stays `-1.0` if `read_distance` throws (`hardware.py` 139–153). `Pidog.distance` itself starts at `-1.0` (`pidog/pidog.py` 256). If the ultrasonic thread throws, it logs and exits, leaving the last stored value or that default (`pidog/pidog.py` 579–588). `WorldModel` then stores `obstacle_cm = None` for any distance outside `(0, 200)` (`world.py` 39–43). Walk refuses only a known distance below 30 cm (`runtime.py` 442–446). Fake-body trace: `obstacle_cm = None` authorized `stand`, `forward`, `sit`. Unknown distance is therefore treated as clear. Touch default `"N"` and sound default false do not authorize walking by themselves. Those are noncritical silent failures, except that a missed touch can also miss the 5 s head-hold stop.

### 4.9 Battery monitoring

`PowerMonitor` keeps a median of readings `>= 5.0 V`. Runtime logs battery about once a minute. Walk refuses only when voltage is below 7.6 V and aborts if a later reading sags. Low battery requests `lie` through the referee. Critical battery requests `lie`, then stop, unless held or tipped protection already returned from `step`. There is no cable/home-spot detection, no reserved shutdown budget beyond the critical threshold, and no OS shutdown. Historical notes list evening home-spot cable behavior as an open question. Cable detection was not measured in this task. Battery telemetry failure is traced in section 4.9.1.

### 4.9.1 Battery telemetry failure

**Source:**

- `BodyState.battery_v` defaults to `7.6` (`protocol.py` 41).
- `PowerMonitor.voltage` defaults to `7.6` with an empty sample deque (`power.py` 20–22).
- `walk_min_voltage` is `7.6` (`config/power.yaml`). Walk allows voltage that is not `< 7.6` (`runtime.py` 447–450).
- `HardwareBody.read_sensors` keeps the previous `state.battery_v` when both ADC reads fail, and writes a new value only when the sample is `>= 5.0` (`hardware.py` 160–176).
- `PowerMonitor.read` discards samples `< 5.0`. If any earlier valid samples remain, the previous median stays in force (`power.py` 24–33).
- Samples have no timestamps. Runtime, walk, and `debug_state` do not check freshness.
- `Runtime` constructs `PowerMonitor` with `reader=lambda: float(self.body.snapshot().battery_v or 0.0)` (`runtime.py` 34–35), so a retained body default becomes a monitor sample.

**Automated test:** `test_power_discards_low_reads` asserts that a first `0.0` read returns `7.6`. Fake-body trace: default `7.6` V with unknown obstacle authorized walk. `test_walk_refuses_low_battery` uses `7.2` V only.

**Consequence:** until a valid reading arrives, or after later invalid readings, movement can be authorized from unverified voltage sitting on the walk threshold. Recommended future handling, not implemented here: treat unavailable, stale, and invalid measurements as unsafe for walk and for “ok” status; require a fresh timestamped sample; do not default to the walk threshold. Hardware ADC behavior remains **unverified**.

### 4.10 Memory ownership

SQLite lives on the Pi 4 path `data/mind.db` under the application root. That matches the design rule that memory stays on the dog. The Pi 5 does not exist in this code, so there is no split ownership yet. Face embeddings are stored in the same database. Event expiry runs only at process close. No backup job exists. Design places event-log backups in Phase 2 and nightly summaries in Phase 6. Live database contents were not read. Any later preservation must use a consistent SQLite backup, not a casual file copy; see the migration recommendations.

### 4.11 AI provider integration

Part 1 has a provider wrapper, an intent allow-list, a call-rate limit, model-version logging, and an offline fallback line. Missing versus design: Pi 5 local model, Hailo, spend cap, timeout enforcement, pause after repeated failures, non-blocking wait, and “thinking” that does not stall the body loop. Cloud is the only model path.

SunFounder examples give the model action authority. Part 1 correctly keeps the model on an intent menu and drops `do: forward`.

### 4.12 Network and dashboard security

`start_debug_server` binds `0.0.0.0:8765`. There is no login. Any host that can reach the port can read state, fetch `/camera.jpg`, stop, clear stop, sit/stand/lie, walk from `/debug`, edit facts, and reset learning. Design: controls need a login separate from viewing; only trusted devices reach the page.

No TLS. Historical notes say a private overlay network is not installed on the robot. That was not re-verified.

### 4.13 Configuration management

YAML exists for character, model, power, and retention. Many safety numbers remain literals in code: 5 s head-hold stop, 0.8 s held confirm, 3 degree look deadband, 30 cm walk obstacle, IMU held/tipped thresholds, 8 Hz loop. Scripts hardcode a local service-account home and device names. There is no config schema or environment overlay.

### 4.14 Hardcoded hardware and environment assumptions

Examples: USB mic match on `"USB"` in the device name; Pulse sink `alsa_output.platform-soc_sound.stereo-fallback`; capture device `pcmC4D0c`; a hardcoded local service account; camera start before mic because Vilib forks; Piper models in `~/.piper_models`; face models in `data/models`. These match one robot. They will break a second machine or a renamed user.

### 4.15 Separation of body, life, and brain

Part 1 folders already suggest a split: `body/`, `perception/` + `mind/`, `llm/`. `Runtime` still calls all of them in one `step()`. The language model runs in-process on the same Pi as the servos. Design: body service and life service on Pi 4, brain service on Pi 5. That split is not implemented.

## 5. Existing tests

### 5.1 GitHub / SunFounder `test/`

Thirteen scripts, including `servo_test.py`, `stand_test.py`, `power_test.py`, `imu_test.py`, `ultrasonic_test.py`. They construct hardware objects and move or poll the dog. They are not pytest tests. They were **not run**. This PC is Windows; the library expects Raspberry Pi I2C and `robot_hat`. Running them would operate hardware.

They verify that a human can exercise a device. They do not verify Version 1 safety rules.

### 5.2 Part 1 pytest

Command, from the Part 1 extract, not from Git:

```text
python -m pytest -q --tb=short
```

Environment: Windows, Python 3.12.8, pytest 9.2.0. No Pi, no `pidog` hardware import except one test that injects a fake `pidog` module. No network calls.

Result: **75 passed**, 1 warning from an unrelated `anyio` pytest plugin, 2.12 s.

What they actually verify:

- Fake-body stop blocks actions; protection freeze; self-noise filter
- World model touch and two-hit arrival
- Behavior command priority, rest does not re-issue lie, greet once
- Local command parse, including Part 1 named commands, negation, and stop phrases
- Intent parser drops unknown types and walk
- Preference learn/reset; facts stay unconfirmed until confirm
- Runtime touch wag, person keeps awake, debug stop then command ignored
- Power monitor discards reads below 5 V
- Face/relationship store helpers; name enroll; walk blocked by obstacle or low battery
- Part 1 stop ordering, held/tipped move blocking, critical battery block after an initial stop, interrupted hardware pose marked unknown

Additional fake-body path traces run for this revision, outside the original 75-test suite: critical `lie` accepted when free; critical `lie` rejected while stopped; confirmed held skips battery handling; tipped while stopped still records `lie_still`; unknown obstacle and default 7.6 V authorize walk. The original suite was re-run on this correction pass: **75 passed**.

What they do not verify:

- Real servos, stop latency, pickup detection, voice-stop reliability
- Blocking LLM or movement on the main loop
- Stop-word hearing while speaking
- Debug authentication
- Home/outing, cable, watchdog, command expiry
- Three-service isolation
- Camera, Vosk, Piper, Gemini
- Persistent memory migration
- Hardware verification of any kind
- Hardware `lie_still` or `stop_and_lie` while stopped, held, or tipped
- Walk refusal when distance or battery telemetry is missing

`scripts/run_local_tests.py` runs only a subset of `test_mind.py` and was not used as the official result.

GitHub tests cannot run without hardware. Part 1 tests can run without hardware and without external services.

## 6. Missing information

- Live `~/pidog-mind` file hashes versus the Part 1 zip
- Whether `pidog-mind.service` is enabled and which code it is running
- Installed versions of `pidog`, `robot_hat`, `vilib`, Vosk, Piper on the Pi today
- Contents and size of live `data/mind.db`
- Whether leftover SunFounder or OpenClaw processes can still open `Pidog()`
- Servo behavior on process crash, which Phase 0 lists as a separate checklist item
- Cable detection, pickup reliability, and voice-stop accuracy, also Phase 0 hardware measurements

Until the Pi is reachable, reuse estimates apply to the Part 1 archive and the GitHub library, not to an unseen live tree.

## 7. Reuse summary

Useful foundations in Part 1: fake body, referee skeleton, self-noise filter, world-model sketch, four drives, behavior selector, expression names, SQLite memory, intent allow-list, local command parser, debug page content, systemd start sequence.

Must change before Version 1: process split, non-blocking body loop, stop that always wins including during speech and shutdown, home/outing, watchdog and expiry, authenticated controls, Pi 5 brain link.

Must build: home and outing modes, watchdog and command expiry, getting used to things, temperament, emotion, intentions, brain link, Phase 2 memory backups, Phase 6 nightly summaries, logging and replay. Significance scoring is Phase 5.

SunFounder `pidog` 1.4.0 should remain the hardware driver behind the body service. Vendor example loops and `pidog-control` direct `Pidog()` use should stay out of the runtime path.

No component currently meets the approved Version 1 requirement in full. Disposition counts: KEEP 0, MODIFY 21, REPLACE 3, BUILD 9. Details are in the component matrix.
