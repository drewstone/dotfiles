---
name: orchestrate
description: Coordinate dependent or parallel contributions into one tested deliverable.
---

# Orchestrate

Keep one owner for decisions the tracks must share. Give separate outcomes or competing approaches to workers when they can proceed independently. For measured work, give each the [target and comparison](../be-ambitious/SKILL.md#set-the-bar).

1. Reconcile existing owners and results before dispatch or recovery. When the execution tool is unfamiliar, prove one worker can return its artifact before scaling. Work locally if delegation is unavailable.
2. Use the [brief](../../../docs/processes/agent-work.md#brief-template) for inputs, authority, dependencies, writable files and completion evidence. Isolate concurrent writers. Leave implementation choices with each owner.
3. Use completion notifications while advancing independent work. Throttle observed contention. Keep successful artifacts and retry unfinished work once its cause is addressed. For cancellation, partial dependencies or failed returns, read [coordination cases](references/coordination.md).
4. Inspect results yourself, resolve disagreements against source or reproduction, and test where contributions interact. Deliver the integrated result and report its measured outcome and remaining gaps.

## Log the run

```bash
skill-run-log /orchestrate --target "<target>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

Use `/diagnose` for contradictory results, `/converge` for an integration check failure, or `/finalize` for mixed branches. Use `/reflect` when the run reveals a coordination failure worth correcting.
