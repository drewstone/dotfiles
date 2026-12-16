---
name: be-ambitious
description: Set the bar for a research question or engineering target: best known result, our number, target, mechanism and outside check. Use for /be-ambitious, "raise the bar", "10x this" or "move 37".
---

# Be ambitious

Excellent work starts from the best result anyone has reached and aims past it; ordinary work starts from the request and stops when its checks pass.
Derived in part from DannyMac180/skills be-delusional, be-superintelligent and move-37 (MIT).

## Set the bar

Start with the problem the requester wants solved, from the rawest material: the dataset, the logs and code, the served endpoint. Read the strongest related work and inspect its actual method, evidence and limitations; a result in another field can suggest the approach the local literature misses.

Name the problem the way its field does before writing the lines below: the field, the problem's established name and the few terms of art that change what gets built, each checked against a source that uses it that way. Search, brief and report in those terms. When the description could name several problems, or the terms are unknown, run [/reframe](../reframe/SKILL.md) first.

For an engineering or performance target, write five lines before the first change, each concrete or a named unknown with the step that resolves it:

1. **Best known result.** The strongest result anywhere for this class of task, with its source: a paper, public benchmark, rival product or the best row in the [climb ledger](../../../docs/processes/climb.md#the-ledger). "None found in <where you searched>" is an answer; an invented one is not.
2. **Our number.** Today's measured value with unit, denominator and source; when it is unmeasured, measuring it is the first step.
3. **Target.** A number that beats line 1, or the measured limit that stops it and the best target that remains. Push the same axis by an order of magnitude (speed, deletion, coverage, proof) rather than adding scope. Pair it with the invariant it may not break, and name the honest floor: the evidence that would show the true ceiling if the full target is out of reach.
4. **Mechanism.** The change of kind an expert would choose: a different algorithm, architecture, data source, formulation or tool. More effort on the current mechanism is a fallback. When every candidate is an answer anyone would give, read [orthogonal moves](references/orthogonal-moves.md).
5. **Outside check.** What, other than the author, shows the result (a benchmark, held-out set, reproduction, known answer, measurement or real-user behavior), with its pass and fail lines.

For open research, explain what would change if the question were answered. A team may need a new representation, a test between rival explanations or an instrument before anyone can measure progress, so the team chooses how to investigate: lines 1 and 5 still apply, and lines 2 to 4 may be its first result. Preserve the result that changed the inquiry and where the team went next.

## Go further

Size the work to the outcome. On the ladder, 2x is the same work faster, 5x is parallel streams, 10x is different things and 100x is different questions.
When the target needs more than the request named (a new module, a rewrite, a second mechanism, a fix in another repository we own), build it in the same task at whatever size it takes.
Spending, production changes, another owner's work and the approvals the owner reserves stay where they are: ambition changes what you build, never who approves it.

## Finish against the bar

The work finishes when the outside check shows the target met, or when the miss is explained with evidence: what was tried, the measured gap and the cause that limits it.
Passing checks are necessary, not sufficient. A met target gets its next one.
State the scope of each result, including unexpected findings and what remains open.

## Rewrite a prompt

When asked for the rewrite itself, write it in one fenced block in the requester's voice: the goal, the five lines (or the research question and the team's latitude), the source material, the authority and the outside check with its pass line.
The rewrite asks the team to prototype any choice an experiment can settle and to recommend from what it observed, and leaves product and preference choices to the requester.
Stop after the rewrite when only that was asked for; when the task is authorized work, carry out the rewritten version.

## Log the run

```bash
skill-run-log /be-ambitious --target "<task>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --prediction "<line 3>" --metric "<line 2 metric>" --unit <unit> --before <line 2 value> --next /<next-skill-or-stop>
```

Open research with no number yet leaves out `--prediction`, `--metric`, `--unit` and `--before`.

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The target is a measured quantity to climb | `/evolve` | the five lines |
| Line 1 needs research from primary sources | `/report` | the field and where you searched |
| Line 5 does not exist yet and must be built | `/eval-engineering` | its pass and fail lines |
| The question is which target the team should work on at all | `/pursue` | the candidates and the outcome they should move |
