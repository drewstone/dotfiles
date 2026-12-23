---
name: be-ambitious
description: Raise the bar for a design, engineering target or research question.
---

# Be ambitious

Derived in part from DannyMac180/skills be-delusional, be-superintelligent and move-37 (MIT).

## Set the bar

Start with the problem the requester wants solved. What becomes possible if you solve it well? Which assumption makes the current approach expensive or fragile? Design the strongest answer you can defend. Use the brief and existing results. Read the original method or borrow from another field when it could change the design.

An architecture change can be the right first experiment. A faster retry loop still loses a job when its worker dies. Giving the job a durable identity and a safe way to resume changes what failure means to the caller. Build the smallest complete example that exposes the difference, then finish across the affected callers. When all options share the same assumption, try an [orthogonal move](references/orthogonal-moves.md). When you need many ideas, or several agents to find them, follow the [brainstorming steps](../../../docs/anti-patterns/ai-agent-work.md#brainstorming) so they do not all arrive at the same few.

For a repair, the failing operation and the behavior the customer needs can set the bar. For open research, say what the answer would change. A new representation, a test between rival explanations or an instrument may be the first useful result. Keep a reusable instrument with its conditions of use. Invest in a shared implementation when future teams need it. Preserve the result that changed the inquiry and where the team went next.

For a measured improvement, relate the goal to our baseline and the strongest comparable result with its source. Choose a mechanism capable of closing the gap and say what independent observation would show a win or a regression. Match resources and denominators. Identify unknowns and material differences. Get missing measurements when they affect the choice or support a claim. A sketch or a reversible experiment can supply them.

## Go further

Size the change to the outcome, including another owned module or repository when necessary. Honor the user's boundaries on scope, spending, production and approvals. A larger design grants no extra authority.

## Finish against the bar

Deliver the usable artifact or discovery. State the reach of the result, the unexpected findings and what remains uncertain. Support a claimed gain against the named comparison. If the goal remains unmet, give the limiting evidence and what can still be done within the mandate. A fresh goal needs its own decision.

## Rewrite a prompt

Use [/sharpen](../sharpen/SKILL.md) for a prompt or team brief. Keep the requester's voice and the design freedom the problem deserves.

## Log the run

```bash
skill-run-log /be-ambitious --target "<question or outcome>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

For a measured target include the known prediction, metric, unit and baseline as described in [the run log](../_common.md#run-log).

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| A structural change can meet the goal | `/pursue` | the outcome and the assumption to remove |
| A measured gap remains | `/evolve` | the comparable result, constraints and evidence |
| The decision depends on an instrument | `/eval-engineering` | the claims it must distinguish |
