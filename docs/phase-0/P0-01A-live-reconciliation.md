# P0-01A — Application reconciliation

**Phase 0 · Documentation only · Deployment on hold**

Keep the existing application intact. Directly replacing it with Part 1 could lose useful changes and persistent state. The audited GitHub tree does not contain the complete application. The approved 33-component design remains the target.

## Evidence and limits

| Source | Evidence available for review |
| --- | --- |
| GitHub main at `b33c38f89bc608b5b01d264894c5c13952973223` | Vendor driver in `pidog/pidog.py`, [P0-01 source audit](P0-01-existing-code-audit.md), [risk register](P0-01-risk-register.md) and [component matrix](P0-01-component-matrix.md) |
| Part 1 archive | The earlier audit identifies `pidog-mind-part1.zip` by SHA-256 `1673dc355797fdcc68e3f2d4ddd3cf4b81e8ae078326c729f0e1203e1335337e`. Its source analysis and fake-body tests describe expected behavior. |
| Developer comparison | The original read-only inspection was within scope. The developer reported differences between two trees with the same package version, `0.1.0`. The installed source and private evidence are unavailable for independent verification here. |
| [PR #2](https://github.com/robopanda209/pidog-mind/pull/2) at `4a36c02c995554af058a9f2659d7a4e3692877cf` | `tools/benchmarks/p0_02/results/README.md` documents the absence of committed measurements at that revision. |

The original inventory attempt imported a module that tried to initialize the camera. The developer reported that acquisition failed and no movement command was issued. These are separate observations. Future inventory must read metadata or static files without importing modules that initialize devices. This revision used existing evidence only. It adds no device access, test execution, hardware validation or changes to PR #2.

**Privacy review for Steve.** Earlier revisions may retain operational details. Review their exposure separately. Updating these files leaves Git history intact.

## Reported file comparison

The developer identified nine changed files. The paths below are relative to the application root. The comparison describes source differences. It cannot establish the current state of a physical device.

| File | What the integration must reconcile |
| --- | --- |
| `README.md` | Document the Part 1 naming and Stop rules alongside the selected power policy. |
| `config/power.yaml` | Resolve the enforcement switch explicitly. Retaining battery event history does not justify bypassing protection. |
| `pidog_mind/runtime.py` | Preserve battery recording. Review Part 1 Stop generation, blocked command handling, named release, stale reply rejection and face-name filtering together. |
| `pidog_mind/voice/commands.py` | Compare substring matching with Part 1 whole-word, named motion requests. Check negation and Stop priority separately. |
| `pidog_mind/voice/engine.py` | Part 1 adds a way to discard waiting audio after Stop. Playback can still mask a spoken Stop. |
| `pidog_mind/mind/behavior.py` | Part 1 can clear pending commands and intents. Verify that earlier requests cannot resume after Stop. |
| `pidog_mind/body/hardware.py` | Part 1 marks interrupted posture as unknown. Test posture recovery with a fake body before any supervised proposal. |
| `pidog_mind/web/app.py` | Reconcile battery event display with the Part 1 Stop-release and blocked-move messages. |
| `tests/test_mind.py` | Preserve the reported bypass regression cases while reviewing the policy they exercise. |

The comparison also identified two archive-only entries. Preserve `tests/test_part1_commands.py` as test coverage. Compare `scripts/pidog-mind.service` with the separately installed unit before treating the file as missing. The developer reported matching startup scripts, power monitor, referee, vision, memory and language-model modules. Matching files alone do not establish runtime equivalence.

## Safety findings still open

**R3 — Stop and movement.** In the Part 1 audit, confirmed held or tipped protection returns before critical battery handling. Held freezes the legs. Tipped protection can independently issue `lie_still` even while stopped. Otherwise critical handling requests `lie` through the referee before requesting Stop. An existing Stop rejects the ordinary lie request. This path does not shut down the operating system. Those findings come from source and fake-body traces. Physical motion remains unverified.

Startup can request a posture. Shutdown can call `stop_and_lie()` outside the referee. Treat service stop, start, restart and rollback as possible motion events. A previous Stop does not establish restart safety.

**R26 — Battery and walking.** The audited measurement chain can reuse a cached value after a rejected sample. The monitor lacks a freshness guarantee and its default equals the walk threshold. Review raw and filtered readings, invalid and stale samples, enforcement, and power stability before new load tests. Bypassed enforcement remains a hazard. A single reported voltage cannot establish readiness. Separately, the distance guard can permit walking when the reading is absent. Walking is outside this task.

**Hearing, enrollment and state.** Clearing waiting audio does not resolve repeated recognitions or ensure that Stop is heard during playback. Rejecting command words as names improves enrollment but does not repair earlier records. Preserve SQLite state, matching face models, configuration and protected credentials together. Do not clean up records as part of migration.

**Capture ownership.** Preserve camera-before-microphone initialization order. Verify exclusive ownership through existing evidence before proposing any competing workload. Do not stop a service just to free devices.

## P0-02 benchmark history

The developer reported existing A, G and H artifacts from an earlier run. The reported manifests did not establish a source commit. The later unsuccessful collection attempt and an empty results directory in Git are compatible with that report. Treat A as an unverified idle baseline, G as silent synthesis without playback, and H as simulated requests rather than production dashboard validation. No full baseline, repeatability result or capacity conclusion follows.

## Proposed sequence

1. Plan a private, verified backup under separate authorization. Require the [isolated restore checks](P0-01A-deployment-risks.md) before any rollout.
2. Build a candidate from preserved source and selected Part 1 changes. Retain the diagnostic work and tests. Keep the approved architecture and [migration recommendations](P0-01-migration-recommendations.md).
3. Review R3, R26, capture ownership and access controls. Exercise prior Stop, missing sensors, interrupted posture and stale commands offline. Label simulation results explicitly.
4. Submit the exact candidate revision, rollback limits and supervised checks to Steve for separate release approval. Documentation acceptance grants no permission to deploy, restart services or move the robot.
