---
name: converge
description: Repair an open PR’s failed checks, review findings or merge conflicts.
---

# Converge

Identify the PR from the request or branch. Read its current head, base, required checks, failing logs and unresolved reviews. Follow the [repository’s delivery process](../../../docs/processes/agent-work.md#deliver-through-github). Full CI recovery requires a request.

## Repair the PR

- Trace each distinct failure to its first cause. Compare the base, reproduce through the affected path and fix the owning implementation across callers. For a dependency, verify the advisory and compatible release. Preserve hooks, thresholds and coverage.
- Read the commits behind each merge conflict and preserve both changes where compatible. Keep new behavior separate from conflict resolution. Run the affected formatter, typecheck and tests.
- Answer current findings with a fix or evidence. Reproduce a confirmed defect once to find its cause, then prove the fix at the affected boundary with one run; no gate of the old code. Send unrelated reds to their owner with the failing check.

## Deliver

Push through the repository’s checks. Reuse qualifying results for unchanged inputs and join an existing check for the same revision. Recheck affected behavior when the base changes. A newer blocking review or changed head needs fresh evidence. After a rebase, an earlier review verdict still covers the head when `git patch-id` of the reviewed range is unchanged; checks rerun when the base changed code the patch calls or depends on (after cursor/plugins pstack's shipping playbook, MIT).
Complete authorized delivery. Record the head, run IDs, remaining blockers and next action in the existing PR or progress record.

Merge-conflict guidance derives from mattpocock/skills (MIT).

## Log the run

```bash
skill-run-log /converge --target "<what this run targeted>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --pr <PR URL> --next /<next-skill-or-stop>
```

## Then consider

When the first reproduction leaves the cause unclear, pass its revision and failing output to `/diagnose`. If the user asked for an improvement, compare against the target in `/be-ambitious`.
