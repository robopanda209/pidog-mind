# P0-01A — Deployment Risks

| Field | Value |
| --- | --- |
| Phase | 0 — Foundation |
| Task | P0-01A Live Installation Reconciliation |
| Date | 2026-12-25 |
| Deployment performed | No |
| Backup taken | No. This task was read-only |
| Rollback executed | No |

This document records the risks of changing the live robot software, and the backup and rollback procedure that must exist before any later deployment. It does not authorize deployment.

Companion document:

- [P0-01A-live-reconciliation.md](P0-01A-live-reconciliation.md)

## 1. Current deployment prohibition

Do not deploy yet.

A direct Part 1 copy, a GitHub `main` checkout, or a service restart is outside this task. The live robot is running, holding the camera and microphone, and keeping persistent memory in the application data directory.

## 2. Risks if Part 1 is deployed directly

### D1. Live battery recording and bypass would be overwritten

| | |
| --- | --- |
| Severity | HIGH |
| Evidence | Live `runtime.py`, `web/app.py`, `config/power.yaml`, and `tests/test_mind.py` differ from Part 1. Live sets `enforce_limits: false` |
| Consequence | Part 1 would restore low-battery lie-down and critical-battery stop. The live recorder and brain-page battery text would disappear |
| Note | Restoring enforcement may later be correct. Doing it by overwrite, without a telemetry review, is the risk |

### D2. Persistent memory and secrets can be lost

| | |
| --- | --- |
| Severity | CRITICAL |
| Evidence | Live memory is `data/mind.db` with events, faces, facts, preferences, and relationships. Face models and `config/secrets.yaml` also live in the application directory |
| Consequence | Replacing or deleting the application directory can erase learned faces, event history, and API keys |
| Required control | Copy source only. Never delete the live directory. Never copy the database or secrets into Git |

### D3. Part 1 changes stop and command behavior on hardware that has not been floor-tested

| | |
| --- | --- |
| Severity | HIGH |
| Evidence | Part 1 named-move release and sit/stand posture recovery are not on the live robot. P0-01 and later notes left the sit-then-stand check unverified |
| Consequence | After a Part 1 deploy, `stand` after `sit` may be blocked if sitting trips the held check. A named command could also clear a stop that the current live dog would keep |
| Required control | Floor-test only after a reviewed merge and an authorized restart. This task issued no movement commands |

### D4. Startup and shutdown still move the dog

| | |
| --- | --- |
| Severity | CRITICAL |
| Evidence | Live and Part 1 `HardwareBody` construct `Pidog()` and command `lie` at start. `close()` calls `stop_and_lie()` |
| Consequence | Any later service restart or deploy that restarts Mind will move the legs. A restart is a hardware action |
| Required control | Dog on the floor or home spot, body clear, and a person present before any authorized restart |

### D5. Battery telemetry is still not trustworthy enough for automatic shutdown policy

| | |
| --- | --- |
| Severity | CRITICAL |
| Evidence | Default 7.6 V, discarded reads below 5 V, no freshness timestamp, historical critical-battery stop flood, and a walk brownout recorded in earlier notes |
| Consequence | Enforced limits can stop the dog on a bad reading. Bypassed limits can let a truly empty pack brown out the Pi. Walk still depends on the same telemetry |
| Required control | Keep recording. Do not change enforcement in this task. Review telemetry before turning enforcement back on |

### D6. Walk can proceed when distance is unknown

| | |
| --- | --- |
| Severity | CRITICAL |
| Evidence | Live and Part 1 refuse walk only when `obstacle_cm` is not null and below 30. Unknown distance does not block |
| Consequence | A missing ultrasonic reading can allow a walk step |
| Required control | Do not treat a Part 1 deploy as a walk-safety fix. Do not walk as part of deployment |

### D7. Unauthenticated network control remains

| | |
| --- | --- |
| Severity | CRITICAL |
| Evidence | Live and Part 1 both bind the control pages on all interfaces, port 8765, with no login. POST routes can stop, clear stop, command, and speak |
| Consequence | Any host that can reach the page can move the dog |
| Required control | Do not expose the page beyond the trusted LAN. Access control remains a later Version 1 item |

### D8. Spoken stop can still be missed while speaking

| | |
| --- | --- |
| Severity | HIGH |
| Evidence | Both trees ignore heard text while Piper is speaking and for 1 second after |
| Consequence | A deploy of Part 1 does not make stop reliable during speech |
| Required control | Keep the web Stop button available. Do not claim Part 1 fixes speech-time stop |

### D9. Hearing false phrases and weak face names would remain

| | |
| --- | --- |
| Severity | MEDIUM |
| Evidence | Live event counts show hundreds of identical short `huh` recognitions. Live enrollment does not reject command words as names |
| Consequence | Part 1 would improve the command-word name check and would not stop the repeated recognition token |
| Required control | Preserve memory. Do not reset the database to hide bad enrollments. Clean names only in a later authorized memory task |

### D10. GitHub `main` is the wrong tree to deploy

| | |
| --- | --- |
| Severity | CRITICAL |
| Evidence | `main` at `b33c38f` has no `pidog_mind` application |
| Consequence | Treating the repository root as the live app would remove the creature software |
| Required control | Never rsync or checkout `main` over `~/pidog-mind` |

### D11. Camera and microphone ownership

| | |
| --- | --- |
| Severity | HIGH |
| Evidence | The running Mind process holds the USB microphone. Its camera child holds the camera. A second Vilib import failed because the camera was busy |
| Consequence | A second Mind process, a benchmark camera scenario, or a careless restart can fight for the same devices |
| Required control | One owner only. Do not start another camera or mic process while Mind is running |

### D12. P0-02 files on the robot are easy to confuse with a finished baseline

| | |
| --- | --- |
| Severity | MEDIUM |
| Evidence | A, G, and H result files exist on the robot. PR #2 still says no live measurements were taken |
| Consequence | A later deploy or benchmark resume could cite incomplete results as capacity proof |
| Required control | Leave PR #2 unchanged. Review those files only in a later authorized P0-02 resume |

## 3. Safe backup procedure before any eventual deployment

Do this only after a later task is authorized to prepare deployment. This P0-01A task did not take the backup, because copying the live database off the robot was outside the read-only assignment and because private memory must not enter Git.

1. Confirm the dog is on the floor or home spot and not being handled.
2. Do not stop the service until the backup method is ready. Prefer a SQLite-aware snapshot:
   - Use the SQLite backup API or `VACUUM INTO` against the live database.
   - If the service must be quiescent, stop it only in the later authorized window, then copy.
3. Store the backup outside the application directory and outside Git. Include:
   - `data/mind.db` snapshot
   - `data/models/`
   - `config/secrets.yaml`
   - `config/*.yaml`
   - the full current application source tree
   - the installed systemd unit
   - SHA-256 hashes of the source files being replaced
4. Verify the database snapshot opens read-only and that table counts match the live counts recorded at backup time.
5. Keep at least one offline copy. Do not put secrets, face embeddings, or speech logs into GitHub.
6. Record the backup location, time, and hashes in the private operations notes, not in this public repository.

## 4. Safe rollback procedure

If a later authorized deploy fails:

1. Stop the Mind service only in that authorized window, with the dog clear.
2. Restore the previous application source tree from the hashed backup.
3. Restore `config/secrets.yaml` from the private backup if it was touched.
4. Restore the SQLite snapshot only if the new process wrote a bad database. If the new process never started, leave the live database in place.
5. Restore the systemd unit if it changed.
6. Start the service and confirm the brain page loads, the camera still returns, and the dog is not stopped by a leftover deploy fault.
7. Do not roll forward by copying the Part 1 zip over the restored tree.

Rollback is source-and-memory restoration. It is not a Git checkout of `main`.

## 5. What must be true before a later deploy is even proposed

- This P0-01A PR has been reviewed.
- The backup in section 3 exists and has been verified.
- The candidate tree is a merge of live improvements and selected Part 1 behavior, not a raw zip overwrite.
- Battery enforcement policy is an explicit reviewed choice.
- A person is present for the restart and any later floor check.
- PR #2 remains a separate P0-02 review and is not used as deploy evidence.

## 6. Steve's next action

Review this pull request. Do not deploy Part 1, do not restart the dog for this task, and do not merge until the reconciliation and these risks are accepted. After review, the next authorized step would be a backup, then a merge plan, then a separate deployment task.
