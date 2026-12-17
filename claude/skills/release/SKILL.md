---
name: release
description: Deploy a release or confirm what is live, including read-only regional checks.
---

# Release

For a read-only deployment check, go straight to [Prove it is live](#prove-it-is-live).

## Prepare and release

Identify the requested outcome, artifacts, destination, authorized [release path](../../../docs/processes/agent-work.md#deliver-through-github) and recovery procedure. Inspect the repository and deployment records to establish what will ship. Before expensive work, reuse an applicable result or choose a cheap check that could rule out the attempt.

Reuse valid verification, collect required check results and build and deploy in dependency order. Preserve signing, publishing and rollback controls. When rollback is incompatible with the data or protocol, prepare a compatible fix forward. Fix regressions. Track unrelated defects separately under the [shared release rules](../../AGENTS.md#ship).

For custom service or binary releases, read [service release checks](references/service-release.md). Record each artifact, command, result and outstanding action in the existing release record. Include credential locations only. Assign one waiter or completion signal per release. Inspect on failure, a missed expected transition, or completion. Use the interval for independent work.

## Prove it is live

1. Match the expected revision or digest from the release record to the artifact served at each requested target. Inspect deploy logs when the provider only acknowledges the request.
2. Exercise the changed customer operation with authorized data. Record the target, time, response and revision. If the rollout is in flight, use its completion signal and confirm the final state once. If it fails, use the documented recovery and prove the same operation works.
3. For caching, repeat requests and inspect cache or origin evidence. For speed, compare equivalent deployed requests and report sample counts and distributions.

Report each artifact as live, pending, failed or unverified, with its evidence or missing check.

## Log the run

```bash
skill-run-log /release --target "<what this run targeted>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --pr <released PR URL> --next /<next-skill-or-stop>
```

## Then consider

Use `/converge` for a failed deployment workflow, `/diagnose` for failing served behavior, or `/evolve` for a measured performance gap.
