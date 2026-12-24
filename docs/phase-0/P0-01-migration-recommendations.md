# P0-01 — Migration Recommendations

This is a recommendation only. This task did not implement migration, import Part 1 into Git, or change the robot.

## Goal

Keep the useful Part 1 creature logic and the SunFounder hardware driver, then move to the approved three-service layout:

- Pi 4 **body service** — only owner of servos, lights, speaker, raw sensors
- Pi 4 **life service** — perception, world, drives, behavior, memory, local voice, debug
- Pi 5 **brain service** — language model and later Hailo identity

The current GitHub `main` tree is the vendor library. The current creature is the untracked Part 1 application. Migration has to join those facts without mixing secrets or live memory into Git.

## 1. Existing SunFounder library

Keep `pidog` 1.4.0 as a driver behind the body service.

Recommended treatment:

- Vendor the reviewed library in a clearly named directory, for example `vendor/pidog`, or depend on a pinned upstream commit. Do not leave the application repo pretending to *be* the vendor library.
- Body service calls a narrow adapter: move, look, lights, sound effect, read sensors, stop, close. Part 1 `HardwareBody` is the starting adapter.
- Do not run `examples/`, `basic_examples/`, or `pidog-control` on the dog while the body service owns `Pidog()`.
- Treat `Pidog.__init__`, `speak` (`killall pulseaudio`), `stop_and_lie`, and `close` as hardware operations that the body service must wrap with the boot-stopped rule.
- Leave servo calibration in `~/.config/pidog/pidog.conf`. Do not copy that file into Git if it is machine-specific.

`robot-hat` and `vilib` stay external Pi dependencies, pinned in a manifest.

## 2. Existing PiDog Mind application

Use Part 1 as the last known application snapshot, after hashing the live Pi tree against the zip.

Reuse with modification:

- `FakeBody` and the `Body` protocol
- `Referee` as the body-service core, extended to per-part ownership
- `SelfNoiseFilter`, `WorldModel`, `DriveSystem`, `BehaviorSelector`, `Expressions`
- `MemoryStore` schema as the starting SQLite layout
- `parse_command` and `parse_intents`
- Debug page content, after auth is added
- `start_mind.sh` device-wait sequence, after paths become config

Do not carry forward as-is:

- Single-process `Runtime.step` that calls the cloud model and `wait_all_done`
- Unauthenticated Flask control routes
- `HardwareBody(allow_walk=True)` with no home/outing
- Critical-battery and tipped motion
- Speech-time discard of the stop word
- Debug Clear stop without an operator rule

Import Part 1 into Git only after this audit is reviewed, and only as source. Do not import `__pycache__`, `.pytest_cache`, `data/`, models, or `secrets.yaml`.

## 3. Repository organization

Recommended end state, after review:

```
docs/phase-0/          audit and later Phase 0 notes
vendor/pidog/          SunFounder library 1.4.0, or a pinned submodule
body/                  body service
life/                  life service
brain/                 brain service, Pi 5
common/                messages, fixed rules, fake body
config/                non-secret YAML
tests/                 fake-body and contract tests
```

Until the split exists, a transitional layout can keep `pidog_mind/` as the imported Part 1 package, with vendor code no longer occupying the repository root.

GitHub `main` should stop being a silent copy of `sunfounder/pidog`. History of the vendor import can remain; the default branch description should say which tree is the application.

## 4. Dependency management

Add an application manifest before any Phase 1 code change. Pin at least:

- Python 3.11 on the Pi, if that is still the live interpreter (unverified today)
- `pidog` 1.4.0
- `robot_hat` 2.5.x
- `vilib`
- Flask, PyYAML, numpy, OpenCV
- Vosk / Piper helpers actually used by `voice/engine.py`
- Optional cloud SDKs, unused by the body service

Record the live `pip freeze` when the Pi is reachable. Do not invent versions that were not measured.

Windows/PC development uses the fake body and must not import `robot_hat`.

## 5. Configuration migration

Keep YAML for character, power, model, and retention. Add:

- bind address, trusted device policy, debug login
- device names now hardcoded in `start_mind.sh`
- home/outing and cable settings
- command expiry and watchdog timeouts
- body/life/brain endpoints

Stop reading legacy `gpt_examples` key files once `secrets.yaml` is confirmed on the Pi. Never commit `secrets.yaml`.

Remove or implement unused keys (`timeout_s`, `home_posture`, `cable_expected_evenings`) so config matches behavior.

## 6. Existing persistent memory preservation

When the Pi is reachable, before any service rewrite:

1. Stop writes if a safe maintenance window is available. This audit did not stop the live service.
2. Copy `~/pidog-mind/data/mind.db` and `data/models` to an offline backup. Do not commit them.
3. Record SHA-256, size, and schema (`events`, `facts`, `relationships`, `preferences`, `faces`).
4. Keep the Part 1 schema readable until a deliberate migration adds fact kinds, significance, and relationship time.
5. Face embeddings are private biometric data. Backups stay off GitHub.

If the live DB cannot be read, treat identity memory as at risk (R6) and do not recreate an empty DB over a live file.

## 7. Testing strategy

Keep the Part 1 fake-body suite. On 2026-12-23 it ran on Windows without hardware or network: **75 passed**.

Add, without hardware:

- Body-service contract tests against `FakeBody`
- Stop during simulated speech
- Command expiry
- Auth rejection of unauthenticated POST
- Stale brain-reply discard
- Home mode refuses walk

Hardware tests remain supervised and out of CI. GitHub `test/*.py` stay vendor exercisers, not Version 1 acceptance tests.

Do not treat passing fake-body tests as hardware verification.

## 8. Rollback considerations

Until the body service is proven:

- Keep the Part 1 zip and a hashed live-tree copy
- Keep the current systemd unit file from the archive
- Keep a copy of `mind.db`
- Do not delete `~/pidog`, `~/robot-hat`, or `~/vilib`

Rollback means restore the previous tree and unit, then start the old process only with the dog on the floor. Because process start moves servos, rollback is a hardware event.

Git rollback of this audit branch only removes documentation. It does not change the dog.

Vendor library rollback is a separate pin of `pidog` 1.4.0.

## 9. Suggested sequence after review

1. Reach the Pi. Hash live `~/pidog-mind` against Part 1. Record service status. Do not move the dog.
2. Backup `mind.db` and config secrets offline.
3. Import Part 1 source into Git, still as the monolith, with vendor code separated.
4. Phase 1 then replaces the process model, stop gaps, home/outing, watchdog, fake body interface, debug auth, and fixed-rule checks.
5. Only after the body service is safe, move life and brain out of process.

## 10. What this task did not do

- No application source was modified
- No hardware settings were modified
- No physical movement was commanded
- Part 1 was not imported into Git
- Live memory was not copied, because the Pi was unreachable
