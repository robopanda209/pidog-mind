# P0-01A — Deployment Risks

**2026-12-25 · Phase 0 · Planning only · Deployment on hold**

No backup, restore, deployment or hardware test was performed for this correction. The [reconciliation](P0-01A-live-reconciliation.md) identifies source versions, relative paths and evidence limits. Installed behavior and prior measurements come from the developer's original report. The [P0-01 risk register](P0-01-risk-register.md) documents source analysis and simulation. Physical outcomes remain unverified.

**Privacy review for Steve.** Prior revisions may retain operational details in Git history. The owner should review historical exposure privately. New commits leave prior versions accessible. Exclude diagnostics, private paths, secrets and personal data from public evidence.

## 1. Current deployment prohibition

Do not deploy Part 1 or replace the application with GitHub `main`. Documentation review grants no permission to access the device, take a backup, change a service or move the robot. The earlier read-only inspection is accepted as developer evidence. An inventory import separately attempted camera initialization. Use static package metadata and avoid imports with device side effects.

## 2. Risks of direct replacement

### D1. Battery recording and enforcement would change — HIGH

A direct overwrite could discard the recording and display logic, its regression tests and a policy choice that needs separate review. Under Part 1, confirmed held or tipped protection precedes battery handling. Otherwise a critical reading requests `lie` through the referee before Stop. An existing Stop blocks that ordinary lie request. Tipped protection can independently command `lie_still` even while stopped. The R3 fake-body traces do not establish a physical outcome. Preserve diagnostic coverage and review enforcement explicitly. Both bypassed protection and unreliable telemetry remain unresolved.

### D2. Persistent memory and secrets could be lost — CRITICAL

Whole-directory replacement could erase the SQLite database, face models, configuration and private keys. Keep private state outside the release payload and verify a matching recovery set before any rollout.

### D3. Stop and posture handling would change — HIGH

Part 1 adds named release, queue clearing and interrupted-pose recovery. Held detection may still block a posture transition. Require offline command and Stop regression checks. Physical posture changes require separate supervised approval.

### D4. Startup and shutdown can command movement — CRITICAL

The audited startup path constructs `Pidog()` and requests `lie`. Closing the body can call `stop_and_lie()` outside the referee. An existing Stop cannot guarantee immobility during service changes. Treat stop, restart and rollback as potential motion events. R3 remains open.

### D5. Voltage freshness is unresolved — CRITICAL

R26 describes cached readings, invalid samples and a default voltage equal to the walk threshold. A reported voltage alone cannot establish power readiness. Require review of freshness, fallback behavior, enforcement and power stability before any new load test or release.

### D6. Unknown distance can permit walking — CRITICAL

The Part 1 guard can admit missing distance measurements. Keep walking outside deployment checks. Resolve missing-sensor handling before any separate motion proposal.

### D7. Control access lacks authentication — CRITICAL

Review who can issue control actions. Do not broaden access. Require an explicit access-control review before release.

### D8. Spoken Stop can be missed — HIGH

Speech playback and its ignore window can suppress recognition. Require an independently reviewed means of intervention. Do not rely on voice alone during supervised checks.

### D9. Recognition noise and weak enrollment remain — MEDIUM

Part 1 adds a command-word filter but retains the listener. Preserve existing state. Any data cleanup requires a separate decision.

### D10. The audited GitHub tree lacks the application — CRITICAL

The cited `main` tree contains the vendor driver and audit material. A checkout cannot restore the installed application. Use the verified private recovery set.

### D11. Camera and microphone ownership can conflict — HIGH

Plan for a single capture owner. Avoid concurrent initialization and competing processes. Never stop the service merely to free devices during inventory.

### D12. Partial benchmarks cannot establish capacity — MEDIUM

A and G are reported runs with incomplete provenance. H represents a simulated dashboard workload. PR #2 carries no corresponding measurement files at the cited revision. Preserve the distinction between a reported run and a verified hardware baseline.

## 3. Proposed private backup and restore acceptance test

This is future work under separate authorization. A failed or incomplete check blocks deployment.

1. Record the source revision or source manifest, service configuration and prior Stop state privately. If the Stop state cannot be established or preserved through recovery, halt planning for a restart.
2. Use the SQLite online backup API or an equivalent consistent snapshot. Never copy an active database file in isolation. Capture matching source, configuration including protected secrets, models, startup scripts and installed service unit. Verify that related assets remained consistent across the snapshot window. If consistency requires a service change, defer to Steve for separate approval.
3. Keep the recovery set encrypted, access-restricted and outside Git and the application tree. Retain an offline copy. Produce a private SHA-256 manifest for all files and record permissions and ownership.
4. Open the snapshot read-only. Require SQLite `PRAGMA integrity_check` to return `ok` and record the schema and table counts privately from that snapshot. Do not compare with a changing live database.
5. Restore the complete set into an isolated staging area with no device access, service startup or application imports. Verify checksums, permissions, configuration references, source, service unit and model compatibility. Repeat the integrity check and compare the restored schema and counts to the same snapshot. Verify that the planned recovery preserves a latched Stop without issuing a release.
6. Record only a sanitized pass or failure and unresolved dependencies publicly. Missing assets, inconsistent state, a failed check or an unverified Stop block release. An isolated restore provides no evidence of motion safety.

## 4. Proposed rollback

1. On an abort condition, stop the rollout. Keep the area clear and follow the preapproved supervised contingency plan. Do not automatically restart, clear Stop or issue a movement command. Obtain Steve's approval for any service change outside the approved release scope.
2. Preserve the failed state privately before any destructive recovery. Identify any intervening writes. If private state has changed, obtain a data recovery decision before overwriting it.
3. Restore the verified source, startup scripts, unit and configuration. Preserve untouched compatible state. When recovery of persistent state is necessary, recover the matching database, models and configuration together from one verified set.
4. Recheck restored files against the manifest. For restored persistent state, compare integrity, schema and counts with the corresponding snapshot. For preserved newer state, verify compatibility and integrity separately. Confirm that prior Stop will be retained. If uncertain, block restart and escalate.
5. Only within an explicitly approved supervised window, verify service health, expected device ownership, access boundaries, state readability and prior Stop without sending movement commands. Any mismatch ends the attempt. No automatic retries.

## 5. Supervised release checklist for a later task

- [ ] Steve approves the exact candidate revision for the onboard Pi 4 in chat, including scope, service actions, possible motion, rollback limits and abort procedure. A merge alone grants no release approval.
- [ ] The private backup passes the isolated restore test. The candidate reconciles both source trees and excludes private data. Offline regression evidence distinguishes simulated tests from physical validation.
- [ ] R3 and R26 receive explicit review. Verify power readiness, telemetry freshness and enforcement policy. Resolve unsafe startup, shutdown and Stop behavior before proceeding.
- [ ] A supervisor is present with the robot on a stable clear surface, a reviewed intervention procedure and no conflicting device users. Confirm the prior Stop state. Do not proceed if prerequisites are uncertain.
- [ ] Abort on unexpected motion, lost supervision, power instability, missing or stale safety information, unexpected service behavior, device conflict, lost Stop, data mismatch or failed health checks. Follow §4 within the approved scope.
- [ ] Verify the installed revision, service health, preserved state, Stop status and ownership without requesting movement. Report the sanitized outcome. Physical tests require a separate approval.

## 6. Next decision

Review the documentation and prior-revision privacy concern. Plan private verified recovery first, then a candidate integration plan, then a separate supervised deployment proposal. Hardware benchmarking remains paused pending battery review.
