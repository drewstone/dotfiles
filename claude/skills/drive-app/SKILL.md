---
name: drive-app
description: Write or refresh a repository's project skill that launches, health-checks, drives and tears down its real app the way a user does; use when a repo has no scripted way to prove UI, CLI or service behavior, or its driver has drifted from the app.
---

# Drive app

An excellent driver lets a cold agent prove any mapped feature on the real app in minutes and leaves the evidence behind after cleanup.
Derived from cursor/plugins pstack create-verification-skill and maintain-verification-skill (MIT).

## Write the driver

Answer from the repository, asking only what it cannot show: the surface a user touches, the documented start command, how an agent can drive it (existing harnesses first), the evidence it can capture, and whether two instances can run side by side.
Write `.claude/skills/drive-<app>/SKILL.md` from those answers, with no placeholders:

- **Launch:** the command, the readiness signal that means usable (not merely started), and teardown.
- **Doctor:** one read-only check that the running instance is ours, current and usable.
- **Drive:** real selectors, commands and routes.
- **Evidence:** the real user path, the action and the resulting state, side effects, and where proof is kept.
- **Cleanup:** stop only what this run started; evidence survives.

Seed `features/` with one file per main user feature: how to reach it, how to drive it, the end state that proves it, and its gotchas. A journey missing a precondition fails with its reason; never weaken the journey to pass.

The driver is done when it has run once end to end (launch, doctor, one feature, evidence, cleanup) and the evidence still exists after cleanup.

## Refresh the driver

Read each feature file against source in parallel read-only passes, then drive every feature live from one doctored instance, running doctor again after any failed drive.
Fix documentation drift and harness gaps inside the driver's directory; report broken app behavior to its owner instead of documenting around it.

The refresh is done when every feature has source and live coverage and the outcome is clean, changed (one pull request) or blocked with its reason.

## Log the run

```bash
skill-run-log /drive-app --target "<repo and app>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| A mapped feature fails live | `/diagnose` | the drive command and its output |
| The app is an agent product whose flows need recorded journeys | `/prove-journeys` | the driver and its feature map |
