---
name: governor
description: Break a stall, choose the next useful action and take it.
---

# Governor

Use on request or when the work is circling, blocked or split between competing next moves. Skip this pass when the next action is clear. A governor decides once and hands control back to the work.

## Recover the decision

Start with the latest live objective, corrections, authority and stopping condition. Distinguish advice, draft, execution and delegation. Keep explicit exclusions. Use the last useful artifact, failed attempt or active owner's result. Consult existing task records only for gaps that affect the decision. An old timestamp alone tells you little about a running job.

Ask what would change for the user if the proposed next step succeeded. If the answer is “we would know the same thing again”, skip it. A required gate, safety check or unresolved risk still matters.

## Choose and act

Choose the most consequential dependency you can move now. Prefer removing a cause across callers to making its symptom cheaper. Keep one lead responsible for delivery.

| Situation | Move now |
|---|---|
| A scope or safety boundary blocks one action | Protect the boundary. Continue independent work. Ask only for a material missing decision, with the tradeoff. |
| Two interpretations imply different designs | Use [/reframe](../reframe/SKILL.md) to find the distinguishing fact. Use [/sharpen](../sharpen/SKILL.md) once if a rough idea needs an executable brief. |
| The owner needs a choice of objectives | Use [/pursue priorities](../pursue/references/priorities.md) to recommend what to start, stop or continue. |
| The mechanism is clear | Make the change. Use [/pursue](../pursue/SKILL.md) for a structural redesign or [/multi-pursue](../multi-pursue/SKILL.md) for independent designs worth their coordination cost. |
| A failure blocks delivery | Use the matching failure record. Isolate the cause and repair it. For a measured gap, [bound the gain](../evolve/SKILL.md#choose-what-to-change) before committing resources. |
| A result is in flight | Join the existing owner or completion signal. Advance independent work. If all remaining work depends on it, wait for the event with a stop condition. |
| The artifact is ready | Integrate, release within authority and confirm the consumer outcome. Stop when the request is satisfied. |

If asked for a recommendation alone, give the decision and its reason. Otherwise start the action in this turn. A skill name, plan or assignment alone does not deliver the outcome.

## Break a loop

Compare the proposed action with the last attempt. What changed in the inputs, mechanism, environment or decision? If nothing changed, use the prior result. A required retry follows the [gate rule](../evolve/SKILL.md#build-and-decide). When the same premise fails twice, challenge the premise or change the mechanism. Do not bounce between skills.

For example, if a build timer starts after boot, eliminating boot saves zero measured build time. Take the slow build from the existing trace, find what the timer includes and change a cause inside that interval. Keep a separate startup issue separate.

If the goal is met, cancelled or outside remaining authority, stop that work. If no viable path remains, give the limiting evidence and the precise missing input. Keep the decision with the existing task. Log one choice without a second dispatch ledger.

## Log the run

```bash
skill-run-log /governor --target "<objective and choice>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<selected-skill-or-stop>
```

`--next` records a real skill transition. Use `/stop` when routing ends, including direct work. The verdict covers this decision. Claim delivery only from the resulting artifact.
