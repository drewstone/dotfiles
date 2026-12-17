---
name: diagnose
description: Find the cause of a failure, flake, slow path or suspect measurement.
---

# Diagnose

Reproduce the reported failure at the affected boundary or use a matching failure record. Follow the evidence to the earliest cause shared by affected callers. For performance work, reuse the [comparison target](../be-ambitious/SKILL.md#set-the-bar) and bound the possible gain before spending.

## Debug a bug or regression

Derived from mattpocock/skills diagnosing-bugs (MIT).

1. **Loop**. Use a failing test, fixture, replay, bisect or differential that reaches the actual defect. Reuse a reliable reproducer. If no safe loop exists, name the missing signal and work from the available failure record.
2. **Minimize**. Reduce the case when that would isolate the cause or make the test reliable.
3. **Hypothesize**. Start with the explanation that best fits the failure and the observation that would rule it out. When causes compete, use the cheapest check that separates them. If two fixes sharing a premise failed the same check, test that premise in the code, instrument, environment or reward before relying on it again.
4. **Instrument**. Change one variable per probe. Prefer a debugger and tag temporary logs. Use a baseline or bisect when it distinguishes the cause.
5. **Fix**. Use or add a failing integration case at the boundary that exposes the defect. Fix the earliest shared cause and its affected callers. Guard a legitimate state. For an invalid state, repair what produced it. Confirm the original failure is gone. Reuse the same run if it already proves this.
6. **Clean up**. Remove temporary logs and prototypes. State the cause in the change record. Keep a cheap diagnostic signal when it will shorten future incidents.

The premise, guard and signal tests are derived from cursor/plugins pstack principle-attack-the-premise and principle-fix-root-causes (MIT).

Redact secrets in every command and output you show.

## Measure a slow or unreliable live path

1. Start with a representative trace from the affected caller. Reuse a matching failure or timing record. Identify the timer, request, material stages and overlap.
2. Bound the gain before assigning work. On a single trace, give the candidate step zero cost and recompute the critical path, including joins and overlap. A step outside the measured interval saves zero there. For failures, count the affected outcomes this mechanism could recover. If the best case cannot justify the work, choose a different mechanism. Never add concurrent work or combine stage percentiles as sequential times.
3. Measure remaining segments when they could change the design or support the claim. Separate queueing, active work, external waits and retries. For comparisons record environment, observation point, warm or cold state, concurrency, sample count and command.

A local result supports a local claim until the real environment confirms it, and an unobserved segment is a gap, never charged to the nearest visible stage.
When the only test procedure needs unrepeatable shared edits, build a reversible test path on isolated resources first.

## Reconstruct what ran

Identify what actually ran (command, code, configuration, model, cases, seeds, environment, run IDs; missing fields recorded as unknown), and recompute the headline from raw rows, reconciling every outcome class with attempted totals and keeping service and measurement failures apart from agent failures.
Confirm the intended change reached the measured path: check for no-ops, cached output, missing backends, leakage, saturated scores and differences between groups.
For an evaluation score, or a null comparison that may not have tested its mechanism, read [evaluation results](references/eval-results.md) and find the first stage where raw rows disagree with the claim.

## Explain and test causes

Group cases by shared cause, not error wording, and compare failing with passing cases of the same behavior.
Run the smallest check whose outcomes distinguish the competing explanations, stating beforehand what would refute each ([discriminating checks](references/discriminating-checks.md) when the cause stays unclear); a fixed number of reruns is not proof of a root cause.

## Rank and correct

Rank confirmed causes by user consequence, scope, recurrence and dependencies; a cheap minor fix never outranks a severe integrity defect.
When fixes are authorized, correct the earliest shared cause across every path it reaches, reproduce the original failure, rerun the affected cases, and recompute every comparison the correction could change with cases and thresholds fixed, naming the conclusions it invalidates.

## Report

Verdicts: `ROOT_CAUSE_CONFIRMED` (a discriminating check supports the cause for the stated scope), `PARTIAL` (name what remains open), `INSUFFICIENT_DATA` (name the missing evidence and the check that resolves it).
Distinguish product, agent, execution, comparison design, measurement and service failures from a valid result; a null estimate alone does not prove an effect is absent.
For a batch investigation, include counts with zeros and unknowns, cause groups with case IDs, the relevant comparison and reproduction. For a single repair, the cause, change and confirming evidence suffice. Use an existing task record or `.agent/autopsies/YYYY-MM-DD-<run-slug>.md` when a durable autopsy is needed.

## Log the run

```bash
skill-run-log /diagnose --target "<failure set, run or path>" --verdict <PASS|PARTIAL|BLOCKED> --detail "<confirmed cause, or the missing data>" \
  --metric "<measured quantity>" --unit <unit> --before <baseline> --after <result> --source <evidence> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| Confirmed causes require driving CI to completion | `/converge` | the reproductions, branch and live checks |
| The cause is known and the target needs a new mechanism or an improvement experiment | `/evolve` | the breakdown, baseline, bar and testable change |
| Case design or scoring cannot distinguish required behavior | `/eval-engineering` | the affected cases and invalid assumptions |
| The correction belongs in the shared evaluation package | `/agent-eval`, in the agent-eval checkout | the module, consumers and failing path |
| The agent ignored state, tools or user intent | `/critical-audit` | the trace and missed requirement |
