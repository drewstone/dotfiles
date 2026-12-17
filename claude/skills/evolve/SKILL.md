---
name: evolve
description: Improve a measured outcome by testing changes against a matched baseline.
---

# Evolve

Improve the customer outcome. Keep required behavior, authority, budget and resource limits fixed. Correct a misleading metric before optimizing it.

## Choose what to change

Resume the current decision. Reuse the target, rejected approaches and baseline when the workload, timer, relevant code and resources still match. If the next move is clear, build it. Otherwise obtain the observation that would change the choice.

Before assigning optimization work, make the proposed step free on a real trace. Recompute the path through parallel work and joins. Work outside the timer saves zero inside it. For reliability, identify the failures the change could prevent. If the best case cannot justify the work, change the design. If you have no trace, use the cheapest bound that can discriminate or capture one representative path. Do this before spending on optimization, without blocking an unrelated repair.

An architecture change can be the right first experiment. Ask what would make the expensive work unnecessary across callers. Borrow an outside method when it could change the design. For a performance claim, use the [strongest comparable result](../be-ambitious/SKILL.md#set-the-bar), a matched baseline and an independent test. Carry forward a sourced answer. Mark unverified references and limits explicitly.

## Build and decide

Implement a complete reversible example through a real caller before committing broad resources. Use a failure or counterexample that distinguishes the proposed mechanism from the current one. Resolve risks to access, data, payments, concurrency and recovery in proportion to the change.

Keep the [comparison and regression criteria](references/STATS.md) fixed. Confirm that required checks reached the changed artifact. Retain failed and invalid attempts and protect hidden evaluation cases. For [production claims](references/live-system-hills.md), verify the served identity and affected customer operation through the authorized release path.

Choose KEEP, ITERATE, ABANDON or REGRESSION from the effect, uncertainty, cost and regressions. Change approach when evidence rejects it. If two attempts failed on the same premise, challenge that premise before trying again. For a failed gate, diagnose and fix the cause. Retry unchanged inputs once only for a demonstrated flake and record the follow-up. For experiments, rerun unchanged work only to resolve recorded uncertainty under the comparison plan.

Continue while a viable approach remains within scope. Stop when the requested outcome is demonstrated, a limit or cancellation intervenes, or evidence rules out the remaining approaches. Treat a further goal as a separate decision. Preserve other writers' changes.

## Preserve and report

Record each decision once in the project's [experiment history](schema.md). Use its prediction, result, revision, cost and limits to update existing status, scorecard and [shared ledger](../../../docs/processes/climb.md#the-ledger) views. Preserve [resume state](references/unattended-runs.md) for long operations.

For structural work use [/pursue](../pursue/SKILL.md). Test coupled changes together. Use [/multi-pursue](../multi-pursue/SKILL.md) when separate designs justify parallel work. Compare [independent variants](references/variant-state.md) at equal resources, including coordination costs. For [architecture comparisons](references/arena.md), retain the `/eval-engineering` pre-spend check. Use the guides to [constraints](references/constraint-options.md), [candidate tradeoffs](references/candidate-comparison.md) and [outside evidence](references/outside-claims.md) when those questions matter.

Report the outcome, baseline, denominator, uncertainty, regressions and limits. Label projected gains separately from measurements.

## Log the run

```bash
skill-run-log /evolve --target "<outcome and experiment scope>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --detail <KEEP|ITERATE|ABANDON|REGRESSION|ADOPT|ADAPT|REJECT|DEFER> \
  --prediction "<number to beat>" --metric "<metric>" --unit <unit> --before <baseline> --after <result> --source <experiment id> --next /<next-skill-or-stop>
```
