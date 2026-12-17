---
name: pursue
description: Carry a design through delivery, or choose priorities when asked what to pursue.
---

# Pursue

`/pursue <goal>` owns a coherent change from idea to working result. `/pursue priorities`, “what should we work on?” or “when should we sell?” uses the [priority decision](references/priorities.md). Infer the question from context. A concrete engineering goal needs no portfolio review. A request for a decision alone ends with the decision.

## Find the change that matters

Resume the active design and reuse applicable evidence, earlier decisions and failed attempts. State what the caller should be able to do, what the current design prevents and what must survive. If the user has already chosen a sound design, implement it.

What if the slow step, fragile handoff or entire subsystem disappeared? Consider changing who owns the state, the interface, the algorithm or the representation. Contrast the strongest credible design with the present behavior. For speed work, bound the [maximum gain](../../../docs/anti-patterns/speed.md) before assigning it. For a reliability claim, show which observed failures the change can prevent. Discard options whose best case falls short. Keep the existing design if it satisfies the user better.

## Build through the caller

Choose the simplest complete experiment that exposes the difference. Define the contract, relevant resource limits, acceptable regressions and a recovery path that preserves data and other writers' work. Build a reversible version through one real caller. A correct result after a forced interruption can settle more than another design review.

If it works, finish the authorized delivery across callers, dependencies, migration and recovery. Follow the [work process](../../../docs/processes/agent-work.md#brief-template) for consequential risks and required review. Keep coupled changes together. Remove obsolete paths only when callers and retained behavior are covered. If the mechanism fails, use that result to change the design. Preserve completed work.

## Finish

Exercise the changed artifact through the real entry point and any required release path. For measured goals use the [same comparison](../evolve/SKILL.md#build-and-decide) and count failures and costs. Record the decision, consequential tradeoffs, evidence, rollback and any unresolved dependency in the existing task or design record. Reuse it on resume.

## Log the run

```bash
skill-run-log /pursue --target "<design or priority decision>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

Include the measured prediction and baseline when the decision makes one.

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| Several independent designs would change the outcome | `/multi-pursue` | the shared contract, evidence and resource ceiling |
| The best design leaves a measured gap | `/evolve` | the limiting cause and comparable baseline |
| An authorized priority needs several owners | `/orchestrate` | the chosen work, dependencies and stopping criteria |
