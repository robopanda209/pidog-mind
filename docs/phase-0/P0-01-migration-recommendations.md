# P0-01 — Migration Recommendations

This is a recommendation only. This task did not implement migration, import Part 1 into Git, change the robot, or copy the live database.

Evidence classes: source inspection of Part 1 and GitHub; fake-body automated tests; historical notes; physical hardware unverified.

## Goal

Keep the useful Part 1 creature logic and the SunFounder hardware driver, then move to the approved three-service layout:

- Pi 4 **body service** — only owner of servos, lights, speaker, raw sensors
- Pi 4 **life service** — perception, world, drives, behavior, memory, local voice, debug
- Pi 5 **brain service** — language model and later Hailo identity

The current GitHub `main` tree is the vendor library. The current creature is the untracked Part 1 application. Migration has to join those facts without mixing secrets or live memory into Git.

Approved delivery order that this recommendation follows:

- Phase 2: event log and memory backups, with perception, world model, and replay
- Phase 5: significance scoring, with learned preferences
- Phase 6: nightly summaries, with the brain link, the mind, and facts

Component 28 remains one combined “nightly summary and backups” part. Its backup half starts in Phase 2. Its summary half is Phase 6.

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
- Tipped `lie_still` and shutdown `stop_and_lie` that bypass referee stop checks
- Critical-battery handling that never shuts down, and that is skipped while held or tipped
- Walk authorization when obstacle distance is unknown or battery telemetry is unverified
- Speech-time discard of the stop word
- Debug Clear stop without an operator rule

Keep the Part 1 behavior that already rejects referee actions while `state.stopped` is true. The review correction is that a requested `lie` is not the same as an accepted command.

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
- battery freshness timeout and ultrasonic health
- body/life/brain endpoints

Stop reading legacy example key files once `secrets.yaml` is confirmed on the Pi. Never commit `secrets.yaml`.

Remove or implement unused keys (`timeout_s`, `home_posture`, `cable_expected_evenings`) so config matches behavior.

Future battery handling, not implemented here: unavailable, stale, or invalid voltage must not authorize walk or report power as ok. Future ultrasonic handling: unknown, stale, failed, or out-of-range distance must not authorize walk.

## 6. Existing persistent memory preservation

When the Pi is reachable, before any service rewrite, preserve `mind.db` with a consistent SQLite procedure. This correction task did not access, copy, or modify the live database.

Required procedure:

1. Identify the live database path and whether the Mind process is writing it. Do not assume journal mode. Record whether `mind.db-journal`, `mind.db-wal`, or `mind.db-shm` exist.
2. Prefer a SQLite-aware backup: `sqlite3` `.backup`, the SQLite backup API, or `VACUUM INTO`, against the live file or a connection that SQLite can snapshot consistently.
3. If a SQLite-aware backup is impossible, stop writers first and verify the database is quiescent: no Mind process holding the file, no active journal replay needed, and a stable file size and mtime across two checks. Then copy the database together with any applicable journal or WAL files. A lone copy of `mind.db` while writers are active is not a backup.
4. Journal considerations: Part 1 `MemoryStore` does not set `journal_mode`, so the default rollback journal is expected, but the live mode is unverified. If the live DB is in DELETE/TRUNCATE/PERSIST mode, include a hot journal if one is present, or checkpoint/close cleanly before copying. If the live DB is in WAL mode, copy must include a checkpointed main file or the `-wal` and `-shm` files from the same consistent snapshot. Never copy `-wal` from one moment and `mind.db` from another.
5. Run `PRAGMA integrity_check` on the backup copy and keep the output. The result must be `ok`.
6. Record SHA-256 checksums, byte size, and mtime for the backup database and any companion journal/WAL files. Record schema for `events`, `facts`, `relationships`, `preferences`, and `faces`.
7. Store the verified backup offline in private storage. Do not commit it, attach it to the public repository, or place it on a public share. Face embeddings are private biometric data.
8. Restore the backup into an isolated test location, never over the live path. Open that restored copy read-only if possible.
9. Verify important tables and records on the restored copy: table presence, row counts, a sample of recent events, confirmed facts, relationship rows, preference weights, and face embedding rows. Compare those counts with the backup notes.
10. Protect the live file: do not overwrite `mind.db` with an empty database, a failed restore, or an unverified copy. Keep the live file in place until the isolated restore has passed integrity and table checks.
11. Also copy `data/models` by ordinary file copy if those model files exist. They are not SQLite, but they are part of identity setup.
12. Keep the Part 1 schema readable until a deliberate migration adds fact kinds, significance, and relationship time.

If the live DB cannot be read, treat identity memory as at risk (R6) and do not recreate an empty DB over a live file.

Phase 2 then adds the ongoing event-log backup job. Phase 6 adds nightly summaries. Those later jobs must use the same consistent-backup rules and must never block the dog.

## 7. Testing strategy

Keep the Part 1 fake-body suite. On 2026-12-23 it ran on Windows without hardware or network: **75 passed**.

Add, without hardware:

- Body-service contract tests against `FakeBody`
- Stop during simulated speech
- Command expiry
- Auth rejection of unauthenticated POST
- Stale brain-reply discard
- Home mode refuses walk
- Critical battery while already stopped does not accept `lie`
- Tipped and close paths honor stop/held/tipped
- Unknown or failed ultrasonic distance refuses walk
- Default, stale, or invalid battery voltage refuses walk

Hardware tests remain supervised and out of CI. GitHub `test/*.py` stay vendor exercisers, not Version 1 acceptance tests.

Do not treat passing fake-body tests as hardware verification. Fake `lie_still` and fake `close` do not reproduce `HardwareBody.lie_still` or `stop_and_lie`.

## 8. Rollback considerations

Until the body service is proven:

- Keep the Part 1 zip and a hashed live-tree copy
- Keep the current systemd unit file from the archive
- Keep a verified offline copy of `mind.db` produced by the procedure in section 6
- Do not delete the vendor library trees on the Pi

Rollback means restore the previous tree and unit, then start the old process only with the dog on the floor. Because process start moves servos, rollback is a hardware event.

Memory rollback restores into a spare path first, re-runs integrity and table checks, and only then replaces a live file under a maintenance window. Never overwrite live memory from an unchecked copy.

Git rollback of this audit branch only removes documentation. It does not change the dog.

Vendor library rollback is a separate pin of `pidog` 1.4.0.

## 9. Suggested sequence after review

1. Reach the Pi. Hash live application files against Part 1. Record service status. Do not move the dog.
2. Backup `mind.db` with the consistent SQLite procedure in section 6, plus config secrets, offline.
3. Import Part 1 source into Git, still as the monolith, with vendor code separated.
4. Phase 1 then replaces the process model, stop gaps, home/outing, watchdog, fake body interface, debug auth, and fixed-rule checks.
5. Phase 2 adds perception work, the event log, and memory backups.
6. Phase 5 adds significance scoring.
7. Phase 6 adds nightly summaries with the brain link and mind.
8. Only after the body service is safe, move life and brain out of process.

## 10. What this task did not do

- No application source was modified
- No hardware settings were modified
- No physical movement was commanded
- Part 1 was not imported into Git
- Live memory was not accessed, copied, or modified
