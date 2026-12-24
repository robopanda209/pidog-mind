# P0-01 — Component Matrix

Approved Version 1 scope is the 33 parts in `What we're building for Nori.pdf` (Dec 23, 2026). Later parts (follow, games, looking where you point, room patrol) are out of scope.

Paths under `pidog_mind/` refer to the Part 1 archive `pidog-mind-part1.zip`, package version `0.1.0`. Paths under `pidog/` refer to GitHub `robopanda209/pidog-mind` at `cee4bff`, library version `1.4.0`. Live Pi files were not readable on 2026-12-23.

Disposition meanings: **KEEP** meets the intended requirement; **MODIFY** is a useful foundation; **REPLACE** needs substantial replacement; **BUILD** has no suitable implementation.

Hardware verification for every component: **not performed**. This task forbade physical movement. Fake-body tests are noted separately.

Evidence classes: **source** from Part 1 or GitHub; **automated test** from Part 1 pytest or a fake-body path trace; **historical** notes; **hardware** unverified.

Approved phase placement used below: Phase 2 includes the event log and memory backups; Phase 5 includes significance scoring; Phase 6 includes nightly summaries. Component 28 stays one combined part whose delivery spans Phase 2 and Phase 6. The approved count remains 33.

## Summary

| # | Component | Disposition | Phase |
| --- | --- | --- | --- |
| 1 | Body service | REPLACE | 1 |
| 2 | Power and sleep | MODIFY | 1 |
| 3 | Home and outing modes | BUILD | 1 |
| 4 | Stop | MODIFY | 1 |
| 5 | Reflexes | MODIFY | 1 |
| 6 | Body referee | MODIFY | 1 |
| 7 | Watchdog and command expiry | BUILD | 1 |
| 8 | Expression library | MODIFY | 3 |
| 9 | Perception | MODIFY | 2 |
| 10 | Getting used to things | BUILD | 2 |
| 11 | Vision attention | MODIFY | 2 |
| 12 | World model | MODIFY | 2 |
| 13 | Temperament | BUILD | 3 |
| 14 | Emotion | BUILD | 3 |
| 15 | Drives | MODIFY | 3 |
| 16 | Intentions | BUILD | 3 |
| 17 | Behavior selection | MODIFY | 3 |
| 18 | Things she starts on her own | MODIFY | 3 |
| 19 | Habits and idle life | MODIFY | 3 |
| 20 | Learned preferences | MODIFY | 5 |
| 21 | Local voice | MODIFY | 4 |
| 22 | Brain link | BUILD | 6 |
| 23 | The mind | REPLACE | 6 |
| 24 | Event log | MODIFY | 2 |
| 25 | Facts and beliefs | MODIFY | 6 |
| 26 | Relationships | MODIFY | 7 |
| 27 | Face learning and first meeting | MODIFY | 7 |
| 28 | Nightly summary and backups | BUILD | 2 and 6 |
| 29 | Debug page | MODIFY | 1 |
| 30 | Access and security | REPLACE | 1 |
| 31 | Fake body | MODIFY | 1 |
| 32 | Logging and replay | BUILD | 2 |
| 33 | Fixed rules | MODIFY | 1 |

Counts: KEEP 0, MODIFY 21, REPLACE 3, BUILD 9.

---

## Body and safety

### 1. Body service

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. `HardwareBody` wraps one `Pidog()` inside the Mind process. Not a separate service |
| File paths | Part 1: `pidog_mind/body/hardware.py`, `protocol.py`, `runtime.py`. GitHub: `pidog/pidog.py` |
| Classes and functions | `HardwareBody`, `Body`, `BodyState`, `Pidog.do_action`, `wait_all_done`, `read_distance`, `get_battery_voltage` |
| Current capabilities | Single in-process owner; reports posture, moving, speaking, battery; reads raw sensors |
| Missing requirements | Own process with top priority; survive a life/brain crash; never slowed by camera or debug work; boot without treating init as a finished safe state |
| Known defects | `HardwareBody.__init__` constructs `Pidog()` and commands `lie`. `do_action` blocks on `wait_all_done`. `HardwareBody.close` calls `stop_and_lie`. `Pidog.speak` kills PulseAudio |
| Dependencies | `pidog` 1.4.0, `robot_hat` |
| Test coverage | Fake `Pidog` in `test_real_body_retries_a_pose_that_was_cut_short`. No process-isolation test |
| Hardware verification | Not performed |
| Disposition | REPLACE |
| Reason | Design requires a separate top-priority body service. Current code is a useful driver wrapper inside a process that also runs vision, web, and the cloud model |
| Phase | 1 |

### 2. Power and sleep

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Median battery monitor, idle sleep flag, low/critical thresholds |
| File paths | `pidog_mind/body/power.py`, `protocol.py`, `hardware.py`, `runtime.py`, `config/power.yaml` |
| Classes and functions | `PowerMonitor.read`, `status`, `should_log`; `BodyState.battery_v`; `HardwareBody.read_sensors`; `Runtime.step` sleep and battery branches; `Runtime._execute` walk voltage check |
| Current capabilities | Discards ADC reads below 5 V; logs voltage; sleep after idle unless a person is present; wake on touch, sound, or person; low battery requests `lie` through the referee; walk refuses below 7.6 V |
| Missing requirements | Warn on low battery; slow lie then OS shutdown on critical; if stopped/held/tipped, shut down without moving; keep a shutdown reserve; refuse walk on unavailable, stale, or invalid voltage; turn vision down in sleep |
| Known defects | **Source:** `Runtime.step` requests `lie` on critical battery (`runtime.py` 181–184). If already stopped, `Referee.execute` rejects that request (`referee.py` 45–47); fake-body trace recorded no `lie`. If confirmed held or tipped, `apply_protection` returns before battery handling (`runtime.py` 168–171). Defaults are 7.6 V in `BodyState` and `PowerMonitor`, equal to the walk threshold. Failed reads keep earlier values. No sample timestamps. No shutdown. Sleep is a flag; vision keeps running |
| Dependencies | `robot_hat.device.get_battery_voltage` |
| Test coverage | `test_power_discards_low_reads` (invalid first read returns 7.6), `test_person_keeps_dog_awake`, `test_walk_refuses_low_battery` (7.2 V), `test_critical_battery_blocks` (starts from stop). No stale-telemetry test |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Voltage filtering and idle sleep exist. Shutdown policy, held/tipped critical handling, and verified battery telemetry do not. Referee stopped-state rejection of the critical `lie` request does exist |
| Phase | 1 |

### 3. Home and outing modes

| Field | Assessment |
| --- | --- |
| Existing implementation | None. `power.yaml` has `home_posture: lie` and `cable_expected_evenings: true`, unused as modes |
| File paths | `config/power.yaml`, `runtime.py` (`HardwareBody(allow_walk=True)`), `web/app.py` Walk button |
| Classes and functions | `Runtime._execute` walk branch |
| Current capabilities | Walk is a short outing if a person asks. A known obstacle ≥ 30 cm and battery ≥ 7.6 V pass the current checks. Unknown distance and default 7.6 V also pass |
| Missing requirements | Home vs outing; boot in home; walk only in outing; cable uncertain means no walk; outing ends on pickup, stop, low battery, timeout, restart, or lost person |
| Known defects | Walk allowed on the debug page with no mode check. Historical notes record a 2026-12-22 walk reboot; not re-tested |
| Dependencies | Cable detection hardware path unknown; not measured |
| Test coverage | Known-obstacle and 7.2 V walk tests only. No unknown-distance or default-voltage test |
| Hardware verification | Not performed |
| Disposition | BUILD |
| Reason | No mode state machine and no cable sense in code |
| Phase | 1 |

### 4. Stop

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Voice stop, debug stop, long head hold, stop generation counter |
| File paths | `runtime.py`, `referee.py`, `hardware.py`, `commands.py`, `web/app.py` |
| Classes and functions | `Runtime.request_stop`, `clear_stop`, `Referee.stop`, `HardwareBody.stop_voluntary`, `parse_command` |
| Current capabilities | Stop cancels voluntary motion flags and queued commands; named command can clear stop; stop heard while held in fake-body tests |
| Missing requirements | Physical stop button; stop-word listen while speaking; remain stopped across shutdown; boot stopped; no debug clear without the name rule |
| Known defects | `listen_once` drops all heard text while speaking. Debug **Clear stop** bypasses the name rule. `BodyState.stopped` starts false |
| Dependencies | Dual touch, Vosk, debug HTTP |
| Test coverage | Strong fake-body coverage in `test_mind.py` and `test_part1_commands.py`. No voice-while-speaking test |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Stop exists and Part 1 tests cover ordering. Several design triggers and the speech-time listen rule are missing |
| Phase | 1 |

### 5. Reflexes

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Held freeze, tipped lie, walk obstacle check at walk start, sound turn in behavior selection |
| File paths | `runtime.py`, `referee.py`, `hardware.py`, `mind/behavior.py` |
| Classes and functions | `apply_protection`, `freeze_legs`, `lie_still`, walk obstacle check, sound look |
| Current capabilities | Held after 0.8 s freezes legs; tipped calls `lie_still`; walk refused if a known distance is closer than 30 cm; recent sound can turn the head |
| Missing requirements | Reflex path that skips thinking; continuous close-obstacle stop while walking; tipped legs still plus ask for help; refuse walk when distance is unknown; loud-sound look unless own noise or habituated |
| Known defects | **Source:** `HardwareBody.lie_still` calls `do_action("lie")` directly and does not check `stopped` (`hardware.py` 127–135). Held blocks head, tail, and voice. Unknown distance becomes `obstacle_cm = None` and does not block walk (`world.py` 39–43, `runtime.py` 442–446). Obstacle check is not a walking watchdog. `do_action` blocks in `wait_all_done` with no further distance check. Sound turn is behavior, not a reflex |
| Dependencies | IMU, ultrasonic, sound direction |
| Test coverage | Held/tipped fake-body tests. No walking-obstacle interrupt test on hardware |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Sensor reactions exist, but they do not match the reflex rules or the “skip thinking” path |
| Phase | 1 |

### 6. Body referee

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. One `Referee` owns execute/stop/protection |
| File paths | `pidog_mind/body/referee.py` |
| Classes and functions | `Referee.stop`, `clear_stop`, `apply_protection`, `execute` |
| Current capabilities | Stop blocks referee actions, including a requested critical-battery `lie`; protection blocks most commands; lights still allowed while protected |
| Missing requirements | Per-part ownership of legs, head, tail, voice, lights; priority stop > reflexes > behavior; look-at target with expressions layered on top; resume only after a fresh safety check; close and `lie_still` must honor the same stop rule |
| Known defects | **Source:** `Referee.execute` enforces `state.stopped` (`referee.py` 45–47). `apply_protection` does not (`referee.py` 26–36). `HardwareBody.lie_still` and `HardwareBody.close` bypass the referee. Protection is a single flag that blocks head and voice. Voice `say` is executed by `Runtime._execute`, not by the referee |
| Dependencies | `Body` protocol |
| Test coverage | `test_stop_blocks_actions`, `test_protection_beats_action`, `test_stop_while_held_still_freezes` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | A referee object exists and is the right seam. It does not yet arbitrate body parts or voice |
| Phase | 1 |

### 7. Watchdog and command expiry

| Field | Assessment |
| --- | --- |
| Existing implementation | None for command TTL or sensor freeze. systemd `Restart=on-failure` restarts the whole process |
| File paths | `scripts/pidog-mind.service`, `runtime.py` queues |
| Classes and functions | In-memory `command_queue` / `speech_queue` with no timestamps |
| Current capabilities | Process restart on failure after 5 s |
| Missing requirements | Movement command expiry; stop if life messages cease or a sensor freezes; boot stopped; never replay old commands; independent watchdog for the body service |
| Known defects | Restart re-runs `HardwareBody.__init__` and commands `lie`. No `WatchdogSec` |
| Dependencies | systemd, body service split |
| Test coverage | None |
| Hardware verification | Not performed. Crash-time servo behavior is a separate Phase 0 checklist item |
| Disposition | BUILD |
| Reason | No expiry, freeze detection, or independent body watchdog exists |
| Phase | 1 |

### 8. Expression library

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Named expressions mapping to lights, look, and an action |
| File paths | `pidog_mind/mind/expressions.py` |
| Classes and functions | `Expressions.command_for`, `EXPRESSIONS` |
| Current capabilities | happy, content, curious, sleepy, alert, confused, think, perk |
| Missing requirements | Small random variation; startled flinch; listening/thinking/happy/low-battery light set as a first-class library; one coordinated performance including speech |
| Known defects | Several expressions call leg actions such as `wag_tail` or `doze_off` while the design wants legs folded at rest |
| Dependencies | Referee, RGB, preset actions |
| Test coverage | Indirect, via runtime touch/greet tests |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Named expressions are a usable start. Variation, rest-safe motion, and speech coupling are missing |
| Phase | 3 |

---

## Senses and awareness

### 9. Perception

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Sensor dict to events, plus self-noise filter |
| File paths | `perception/filter.py`, `perception/world.py`, `runtime.py`, `body/hardware.py` |
| Classes and functions | `SelfNoiseFilter.apply`, `WorldModel.update`, `HardwareBody.read_sensors` |
| Current capabilities | Touch, distance, sound, face/person counts; ignore sound while moving or speaking |
| Missing requirements | Stop-word listen never pauses; pickup as a perception event with reliability data; ignore walking shake beyond the held-while-moving drop |
| Known defects | All STT, including “stop”, is discarded while speaking. Ultrasonic exceptions become `-1.0`, which later looks like no obstacle. Touch and sound exceptions become non-walking defaults |
| Dependencies | PiDog sensors, Vilib, Vosk |
| Test coverage | `test_self_noise_filter_ignores_own_sound`, `test_world_touch_and_arrival` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Event conversion and self-noise filtering exist. Stop-word hearing and sensor-failure reporting do not |
| Phase | 2 |

### 10. Getting used to things

| Field | Assessment |
| --- | --- |
| Existing implementation | None. Preferences can change `investigate_sound`, but there is no per-event habituation counter |
| File paths | `memory/learning.py` only as a nearby mechanism |
| Classes and functions | None for habituation |
| Current capabilities | Repeated sounds still raise curiosity and can retrigger look |
| Missing requirements | Track how often each event kind happens; weaken repeated TV/fan; strengthen novel sounds |
| Known defects | Not applicable; feature absent |
| Dependencies | Perception events |
| Test coverage | None |
| Hardware verification | Not performed |
| Disposition | BUILD |
| Reason | No habituation store or reaction scaling exists |
| Phase | 2 |

### 11. Vision attention

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. One Vilib mode at a time: person or face |
| File paths | `vision/detect.py`, `runtime.py` |
| Classes and functions | `Vision.start`, `set_mode`, `read`, `frame` |
| Current capabilities | Person detect when idle; face detect when a person is present or the mind is thinking |
| Missing requirements | Cheap motion check while idle; video stream off unless debugging; Pi 5 deep vision later |
| Known defects | Brain and debug pages refresh `/camera.jpg` every 400 ms whenever the page is open |
| Dependencies | `vilib`, camera |
| Test coverage | None. Vision is disabled in fake mode |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Single-mode Vilib switching exists. Idle motion mode and stream policy do not |
| Phase | 2 |

### 12. World model

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Timestamped presence, sound, obstacle, touch, posture |
| File paths | `perception/world.py` |
| Classes and functions | `WorldModel.update`, `snapshot` |
| Current capabilities | Two-hit person present; 20 s hold after last sighting; sound age and bearing; obstacle cm when distance is inside `(0, 200)` |
| Missing requirements | Confidence; interesting-things list; anonymous stranger for the visit only; “lost for two seconds is not gone” as an explicit rule beyond the 20 s hold; unknown or stale distance kept distinct from “clear” |
| Known defects | **Source:** failed or out-of-range distance stores `obstacle_cm = None` (`world.py` 39–43). `person_hits` resets to 0 on a single miss, then presence still holds 20 s from last seen. No object list. No distance timestamp |
| Dependencies | Perception |
| Test coverage | `test_world_touch_and_arrival` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | A short-lived world snapshot exists and is used by drives and behavior. Curiosity targets and stranger lifetime are missing |
| Phase | 2 |

---

## Inner life

### 13. Temperament

| Field | Assessment |
| --- | --- |
| Existing implementation | Character YAML starting drives and talk/activity bases. No slow temperament layer |
| File paths | `config/character.yaml`, `mind/drives.py` |
| Classes and functions | `DriveSystem.__init__` reads `starting_drives` |
| Current capabilities | Boot values for rest, social, curiosity, caution |
| Missing requirements | Sociability, curiosity, energy, caution as slowly changing temperament; voice description; same source feeding mind prompt and body settings; four personality layers |
| Known defects | Drives change every tick and do not drift back to temperament |
| Dependencies | Character config |
| Test coverage | None for temperament change |
| Hardware verification | Not performed |
| Disposition | BUILD |
| Reason | Starting numbers exist, but the temperament layer described in the design does not |
| Phase | 3 |

### 14. Emotion

| Field | Assessment |
| --- | --- |
| Existing implementation | None. Expression names are not pleasure/arousal state |
| File paths | `mind/expressions.py` only |
| Classes and functions | None |
| Current capabilities | Named expressions chosen by behavior or mind |
| Missing requirements | Pleasure and arousal; fast event pushes; settle over minutes; shape motion and voice without replacing drives |
| Known defects | Not applicable; feature absent |
| Dependencies | Perception events, expression library |
| Test coverage | None |
| Hardware verification | Not performed |
| Disposition | BUILD |
| Reason | No emotion state exists |
| Phase | 3 |

### 15. Drives

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Four drives updated from world, prefs, familiarity, battery, quiet, sleep |
| File paths | `mind/drives.py` |
| Classes and functions | `DriveSystem.update`, `snapshot` |
| Current capabilities | Rest, social, curiosity, caution; quiet time raises social and curiosity when alone |
| Missing requirements | Drift back toward temperament; relationships as a first-class input beyond a familiarity scalar |
| Known defects | No decay toward a temperament baseline. Mind does not set drives, which matches the design |
| Dependencies | World model, learner, power |
| Test coverage | `test_drives_rise_with_sound` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | The four drives exist and already feed behavior. Temperament coupling is missing |
| Phase | 3 |

### 16. Intentions

| Field | Assessment |
| --- | --- |
| Existing implementation | A single `goal` string from the mind. No intention objects |
| File paths | `mind/behavior.py` `set_goal`, `runtime.py` |
| Classes and functions | `BehaviorSelector.set_goal` |
| Current capabilities | Goal `rest` biases rest selection |
| Missing requirements | Reason, done condition, expiry, interruption rules; pause and resume after petting; safety check before resume |
| Known defects | Interrupted work is dropped or overwritten; it is not paused |
| Dependencies | Behavior selection, reflexes |
| Test coverage | None |
| Hardware verification | Not performed |
| Disposition | BUILD |
| Reason | A goal string is not the intention system in the design |
| Phase | 3 |

### 17. Behavior selection

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Priority: command, hold, mind intent, sleep, pet, obstacle, sound, greet, watch, rest, habit, idle look |
| File paths | `mind/behavior.py` |
| Classes and functions | `BehaviorSelector.select`, `offer_command`, `offer_intents` |
| Current capabilities | Direct commands win; 8 s command hold; minimum-run style timers; idle look |
| Missing requirements | Intentions as options; hourly interaction limit; cooldowns on self-started acts; emotion input |
| Known defects | `min_run_s` is stored and unused. No hourly cap |
| Dependencies | Drives, world, prefs, character |
| Test coverage | `test_behavior_prefers_command_and_petting`, `test_dog_rest_does_not_reissue_lie`, `test_dog_greets_person_once` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | A selector exists and already merges commands, mind intents, and idle life. Design rules for limits and intentions are missing |
| Phase | 3 |

### 18. Things she starts on her own

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Greet on arrival, play-invite wag, idle curiosity |
| File paths | `mind/behavior.py`, `runtime.py` greet execution |
| Classes and functions | greet branch, play invite, idle habit |
| Current capabilities | Greet after arrival with 40 s cooldown; cautious greet for unknown faces; occasional wag as play |
| Missing requirements | Ask for attention; look at something then back; turn and settle; comment on change; bring up earlier talk; hourly limit |
| Known defects | Greet can bark (`single_bark_1`). Design forbids barking in reaction to a sound; greet bark is a separate choice and still needs an explicit rule |
| Dependencies | Behavior selection, mind for the last two items |
| Test coverage | `test_dog_greets_person_once` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Some self-started social acts exist. Most of the design list does not |
| Phase | 3 |

### 19. Habits and idle life

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Watch face, turn to sound, wag when petted, rest lie, glance around |
| File paths | `mind/behavior.py` |
| Classes and functions | `BehaviorSelector.select` |
| Current capabilities | The five named habits are approximated |
| Missing requirements | At rest, life shows through head, tail, and lights while legs stay folded; settle when the room goes quiet as its own habit |
| Known defects | Pet and idle paths can command `wag_tail`, a tail action, which is closer to the design than a leg walk, but rest still re-issues lie when posture is wrong |
| Dependencies | Behavior selection, referee |
| Test coverage | Rest and pet tests on the fake body |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Idle life is present enough to keep. Rest-time leg policy needs tightening |
| Phase | 3 |

### 20. Learned preferences

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Five capped weights, drift, debug reset |
| File paths | `memory/learning.py`, `memory/store.py`, `web/app.py` |
| Classes and functions | `Learner.observe`, `drift`, `reset`, `weights` |
| Current capabilities | Touch updates petting weight; weights shown on debug state; reset endpoint |
| Missing requirements | Learn only from likely causes; more preference kinds such as pet location and play time. Significance scoring is also Phase 5 work, owned with the event log rather than this weight table |
| Known defects | `Runtime.step` calls `observe("touch", pleasant=...)` for left/right/slide without a cause filter. Drift runs every step at 0.02 toward default |
| Dependencies | SQLite preferences table |
| Test coverage | `test_learning_and_reset` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Weight storage, caps, drift, display, and reset exist. Causal learning does not |
| Phase | 5 |

---

## Voice and mind

### 21. Local voice

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Vosk listen thread, local command list, Piper speak |
| File paths | `voice/engine.py`, `voice/commands.py` |
| Classes and functions | `VoiceEngine`, `parse_command` |
| Current capabilities | Wake name and aliases; sit/stay/come/lie/stand/walk/stop; offline-capable if models are installed |
| Missing requirements | Stop listen while talking; confirm models on the live Pi; “only her name starts listening for a request; petting doesn’t” as a full listen policy |
| Known defects | Speech drains the heard queue. USB device pick is hardcoded by name substring |
| Dependencies | `sunfounder_voice_assistant`, Vosk model, Piper model, USB mic |
| Test coverage | Parser tests only. STT/TTS not run |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Local command and Piper path exist. Stop-while-speaking and live model presence are unresolved |
| Phase | 4 |

### 22. Brain link

| Field | Assessment |
| --- | --- |
| Existing implementation | None |
| File paths | None |
| Classes and functions | None |
| Current capabilities | In-process `MindClient` on the same machine as the body |
| Missing requirements | Pi 4 ↔ Pi 5 authenticated link; events, speech clips, new-face photos up; intents down; reconnect; expiry; duplicate drop; latency on the debug page |
| Known defects | Not applicable; feature absent |
| Dependencies | Pi 5, network, access control |
| Test coverage | None |
| Hardware verification | Not performed |
| Disposition | BUILD |
| Reason | No inter-Pi protocol exists |
| Phase | 6 |

### 23. The mind

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial cloud wrapper on the Pi 4 process |
| File paths | `llm/wrapper.py`, `llm/intents.py`, `config/model.yaml`, `runtime.py` `_think` |
| Classes and functions | `MindClient.think`, `parse_intents` |
| Current capabilities | Intent menu; walk actions rejected; rate limit 40/hour; model version recorded; offline fallback line; stale reply drop on stop or person-status change |
| Missing requirements | Pi 5 Hailo local model; timeout; spend cap; pause after repeated failures; non-blocking wait; thinking display that does not stall the body |
| Known defects | Blocking call with unused `timeout_s`. No spend cap. Cloud is required for any model reply |
| Dependencies | Gemini and/or OpenAI keys, network |
| Test coverage | `test_intent_parser_drops_unknown_and_walk`, `test_stop_while_thinking_drops_the_reply` with a stub mind |
| Hardware verification | Not performed. No live model call was made |
| Disposition | REPLACE |
| Reason | Intent parsing can be reused, but the mind as specified runs on Pi 5 without blocking Pi 4. The current in-process cloud call conflicts with that architecture |
| Phase | 6 |

---

## Memory

### 24. Event log

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. SQLite `events` table with time, kind, JSON payload |
| File paths | `memory/store.py`, `config/retention.yaml` |
| Classes and functions | `MemoryStore.add_event`, `recent_events`, `expire` |
| Current capabilities | Runtime writes stop, touch, sound, arrival, heard, battery, and other events |
| Missing requirements | Raw sensor logs with day-scale retention; backups as soon as the log exists (Phase 2); expire while running. Significance scores are Phase 5, not Phase 2 |
| Known defects | `expire` runs only in `Runtime.close`. Raw sensor retention is unused. No backup job |
| Dependencies | SQLite |
| Test coverage | Indirect through runtime tests that read `recent_events` |
| Hardware verification | Not performed. Live DB not opened |
| Disposition | MODIFY |
| Reason | A local event log exists. Retention jobs and Phase 2 backups do not. Significance scoring belongs to Phase 5 |
| Phase | 2 |

### 25. Facts and beliefs

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Proposed vs confirmed facts with source and time |
| File paths | `memory/store.py`, `web/app.py` |
| Classes and functions | `propose_fact`, `confirm_fact`, `delete_fact`, `update_fact`, `list_facts` |
| Current capabilities | Mind proposals stay unconfirmed; debug page can confirm or delete |
| Missing requirements | Kinds: observation, reported, confirmed fact, inference, preference. Mind guesses stay inferences until a person confirms |
| Known defects | All facts share one untyped text field. Debug save can confirm immediately |
| Dependencies | SQLite |
| Test coverage | `test_facts_need_confirm` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Confirm-before-trust exists. The five kinds do not |
| Phase | 6 |

### 26. Relationships

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Per-person familiarity, last seen, greet count |
| File paths | `memory/store.py` |
| Classes and functions | `upsert_person`, `get_person`, `list_people` |
| Current capabilities | Seeing a known face raises familiarity; greet count increments |
| Missing requirements | Built from shared time, not from speech; tilt social drive and look target from relationship history |
| Known defects | Familiarity jumps on each seen tick (`+0.05`). No duration accounting |
| Dependencies | Face identity |
| Test coverage | `test_relationship_and_face_enroll` |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | A relationship table exists. The design’s shared-time model does not |
| Phase | 7 |

### 27. Face learning and first meeting

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. YuNet/SFace on Pi 4, first-meeting name ask, enroll |
| File paths | `vision/identity.py`, `runtime.py` `_maybe_enroll_name` |
| Classes and functions | `FaceIdentity.identify`, `enroll` |
| Current capabilities | Match stored embeddings; ask for a name once; enroll after a spoken name |
| Missing requirements | Hailo identity check once per new face; do not remember unnamed guests |
| Known defects | Identity runs on the Pi 4 main loop when hardware vision is on. Models missing means identify returns empty |
| Dependencies | OpenCV, ONNX models, memory |
| Test coverage | Name enroll tests with a fake embedding. No model inference test |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | First meeting and local embeddings exist. Placement on Hailo and guest policy need change |
| Phase | 7 |

### 28. Nightly summary and backups

| Field | Assessment |
| --- | --- |
| Existing implementation | None. `retention.yaml` mentions summary days; no job |
| File paths | `config/retention.yaml` |
| Classes and functions | None |
| Current capabilities | Event rows remain until close-time expiry |
| Missing requirements | Phase 2: memory backups that retry and never block the dog, starting as soon as the event log exists. Phase 6: sleep-time summaries on Pi 5 or the offline summary host; write-back |
| Known defects | No backup job and no summary job. Historical notes say the private overlay network is not on the robot, so an off-dog backup path is also unready. Not re-verified |
| Dependencies | Event log, network to an off-dog backup or summary host |
| Test coverage | None |
| Hardware verification | Not performed |
| Disposition | BUILD |
| Reason | Combined component. Backup delivery starts in Phase 2 with the event log. Nightly summaries are Phase 6 |
| Phase | 2 and 6 |

---

## Tools

### 29. Debug page

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Brain page and `/debug` with senses, drives, body, memory, events, stop, talk |
| File paths | `web/app.py` |
| Classes and functions | `start_debug_server`, `/api/state`, `/camera.jpg` |
| Current capabilities | Phone-width brain layout; stop; text box; fact edit; preference reset; walk on `/debug` |
| Missing requirements | Emotion; why in design terms; login for controls; Pi health: CPU, heat, memory, storage, services, link latency, model availability |
| Known defects | Unauthenticated controls. Camera stream always requested by the open page |
| Dependencies | Flask, runtime state |
| Test coverage | None for HTTP. Runtime debug command covered indirectly |
| Hardware verification | Not performed. Live page not opened because the Pi was unreachable |
| Disposition | MODIFY |
| Reason | The page already shows the live creature state. Auth, health, and emotion are missing |
| Phase | 1 |

### 30. Access and security

| Field | Assessment |
| --- | --- |
| Existing implementation | Opposite of the requirement: open bind, no login, no command expiry |
| File paths | `web/app.py`, `config.py`, `scripts/write_secrets.py` |
| Classes and functions | Flask routes with no auth decorator |
| Current capabilities | Secrets are intended to stay in `secrets.yaml`, gitignored in Part 1. GitHub currently has no Mind secrets because it has no Mind app |
| Missing requirements | Trusted devices only; login for controls; command and model-reply expiry; Tailscale or equivalent |
| Known defects | Anyone on the LAN can move the dog and read the camera if the service is running as in Part 1 |
| Dependencies | Network |
| Test coverage | None |
| Hardware verification | Not performed |
| Disposition | REPLACE |
| Reason | The current HTTP surface must be replaced with authenticated, trusted-device access. Keeping the open control routes would leave a safety and privacy hole |
| Phase | 1 |

### 31. Fake body

| Field | Assessment |
| --- | --- |
| Existing implementation | Present. In-memory body for tests and `--fake` |
| File paths | `pidog_mind/body/fake.py` |
| Classes and functions | `FakeBody` |
| Current capabilities | Records action history; honors stop/held/tipped; used by all Part 1 tests |
| Missing requirements | Whole three-service system runnable on a PC; print actions as the design describes |
| Known defects | Fake body is enough for the current monolith tests. It does not yet stand in for a body service. `FakeBody.lie_still` does not call `do_action`. `FakeBody.close` does not call `stop_and_lie` |
| Dependencies | None beyond Python |
| Test coverage | Used by the 75 passing tests |
| Hardware verification | Not applicable |
| Disposition | MODIFY |
| Reason | Fake body exists and already lets logic run without servos. It needs to follow the body-service interface |
| Phase | 1 |

### 32. Logging and replay

| Field | Assessment |
| --- | --- |
| Existing implementation | Event rows only. Diagnostic scripts read the live DB. No replay tool |
| File paths | `memory/store.py`, `scripts/inspect_*.py` |
| Classes and functions | `recent_events` |
| Current capabilities | Recent events on the debug page |
| Missing requirements | Record sensor events for PC replay; no raw audio or video in logs |
| Known defects | Not applicable as a replay system |
| Dependencies | Event log |
| Test coverage | None |
| Hardware verification | Not performed |
| Disposition | BUILD |
| Reason | Replay is absent. Event listing is not playback |
| Phase | 2 |

### 33. Fixed rules

| Field | Assessment |
| --- | --- |
| Existing implementation | Partial. Some rules are scattered through runtime, referee, and command parse |
| File paths | `runtime.py`, `referee.py`, `commands.py`, `llm/intents.py` |
| Classes and functions | Stop handling, walk checks, intent allow-list, quiet hours |
| Current capabilities | Stop beats later commands in Part 1 tests; walk blocked by a known close obstacle or a measured voltage below 7.6 V; mind cannot command walk; quiet hours reduce greet speech |
| Missing requirements | One immutable rule list checked on every referee and behavior choice; home/outing; no bark at sound; audio to a model only after the name; no raw A/V kept; strangers forgotten; learning cannot change safety |
| Known defects | Rules are not centralized. Several design rules are absent, including boot home mode, OS shutdown, and shutdown-without-move on tipped or close. Referee rejection of actions while stopped is present and must not be described as missing |
| Dependencies | All safety components |
| Test coverage | Partial, via stop/walk/intent tests |
| Hardware verification | Not performed |
| Disposition | MODIFY |
| Reason | Some fixed rules are already enforced in code. They need a single checked list and the missing rules |
| Phase | 1 |

---

## Later parts (not in the 33)

| Part | Disposition | Note |
| --- | --- | --- |
| Follow | BUILD, phase 8 | No follow controller |
| Games | BUILD, phase 8 | Vendor `13_ball_track.py` is an example, not a creature game |
| Looking where you point | BUILD, phase 8 | Absent |
| Room patrol | BUILD, phase 8 | Design defers this; IMU has no compass |

These four are listed only so they are not mistaken for Version 1 scope.
