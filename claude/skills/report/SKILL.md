---
name: report
description: Research questions, decisions, product bets, status, fleets and plays.
---

# Report

Start with the finding or decision the reader needs. Give the evidence that supports it and identify uncertainty that changes its interpretation.

## Get the evidence

Query the actual artifacts before concluding, recording source, dates, scope, command and units.
Recompute totals and reconcile parts with the whole, keeping denominators, zeros, nulls and exclusions, and unavailable data apart from inspected data with no event; report distributions with uncertainty when sampling matters ([multi-run analysis](references/multi-run-analysis.md)).

## Research a question

Derived from mattpocock/skills research (MIT).

Answer from primary sources (official documentation, source code, specifications, first-party APIs, papers' methods sections), citing the source that owns each claim; research a product exists to do belongs to that product ([AGENTS.md](../../AGENTS.md)).
For a product bet's ship, narrow, rebuild or kill decision, read [product bet review](references/product-bet.md).
For open research problems, separate what the source states from gaps you infer, and record for each candidate the decision its solution would change and the check that could reject it, after checking prior art.
Search preprint and data repositories such as Zenodo as well as arXiv and journals: AI-produced results often appear there first, unrefereed.
Rank candidates by what the field's leading researchers treat as central in recent work, sourced without the asker's own history; existing tooling and past wins may break ties but never select, and after a win the next pick comes from a different subfield.

## Explain a decision or catch someone up

Derived from [cursor/plugins pstack](https://github.com/cursor/plugins/tree/21fd23b108e61ccfbc99f48a07a3168dbec8e052/harness/pstack/claude-code/skills) why, recall and ketchup (MIT).

For “why did we choose this?”, find the original decision and the alternatives considered at the time. Follow amendments and reversals through to the current behavior. Cite the recorded reason separately from any inference. If the record is silent, say so. Today's implementation can show how a choice works without explaining who made it or why.

For “what changed?”, start at the reader's last known state. Check the handoff against the current shared record and what users can do today. Lead with changes that affect the next decision. Name who owns the next check and when it matters. For each choice still reserved to the reader, give a recommendation and the tradeoff. Omit resolved requests.

## Questions about active research and fleets

A registration establishes intent, a process establishes activity, a useful artifact establishes output, and an independent check establishes only the claim it tested.
Before saying a run is on track, compare outcomes with the target, including passing checks, measured scores and whether workers complete turns. Commits and tags alone show activity. Recommend the action with the largest effect and continue authorized work.
Read [active research and fleets](references/fleet-review.md) for what to inspect, recurring fleet reviews and broad research audits.

## Report a play

For a play, one press of start with several agents working one problem, start from its readout and keep its order; read [play reports](references/play.md) for the rules that separate the system's behavior from what the harness and operator did to it.

## State what the evidence supports

For an unexpected scientific result, explain what you observed, which explanation the observation supports and what remains uncertain. Use a chart when it reveals a pattern the reader would otherwise miss, such as two clusters hidden by a mean. Give the evidence that could distinguish rival mechanisms.

For a comparison, show the baseline, actual resources, selection and exclusions.

Before you build a page, write its question and pick the picture that answers it ([make the page answer its question](references/page-jobs.md)); look at the rendered page before you finish.
A project tracking a measured improvement can use [the climb](../../../docs/processes/climb.md). For a commissioned quantitative operator review, the [review standard](references/operator-review.md), [brief kit](references/brief-kit.md) and `brief-judge` are available. Use the judge when its assessment will inform a decision about the report.

## Log the run

For a project tracking reports, record the outcome with `skill-run-log /report --target "<question>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /stop`.

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| A result is null, surprising or suspect, or lacks observation of the actual path | `/diagnose` | the raw rows, computation and missing segment |
| A measured gap has an improvement to test, or a tested mechanism cannot meet the outcome | `/evolve` | the baseline, bar and evidence about the constraint |
