---
name: pursue
description: Choose what the team works on next and what it stops, from the outcome funnel, where effort goes and the decisions waiting on the owner; every call gets a metric, baseline, target, kill date and owner. Use for /pursue, "what next", "what do we stop", "are we on the right things" or "when do we stop building and start selling".
---

# Pursue

Excellent direction starts from the number the business is judged on, finds the step that loses most of it, moves effort there and stops work that no longer moves it.
Merges, lanes started and passing checks are activity; only outcome numbers are progress.
Derived in part from DannyMac180/skills be-superintelligent (MIT).

## 1. Read what the running programs already found

Read each running program's own reports, and each lane's latest report, status and asks, before calling any work open, unworked or dropped.
Finished work that waits on a decision is not open work, and a bet whose repository moved this month is not dropped.
Done when every program and lane you will rank has its latest report quoted with its date.

## 2. Read the outcome funnel

Read every step with its window, denominator and source: arrived, signed up, activated, paid, retained; revenue; and the success rate of each product sold.
Write the count in, the count out and the loss for every step, including arrival to sign-up, which a funnel tool can leave out of its own largest-loss line when the two counts come from different sources.
Exclude internal and test accounts and say how. When two sources disagree on a count, give both and the one you used.
Done when every step has a count, and every number you could not read is named unread, never zero.

## 3. Compare the largest loss with where effort goes

Map every running lane or owner to the step or bet it moves, or to "none", and compute each step's share of effort.
Name each lane's own measure: a lane judged by taste, merges or passing checks moves no funnel step until a funnel number says so.
When most effort sits on a step that holds little of the loss, that mismatch is the headline; quote the reason the program gave for its allocation beside it.
When the loss sits before the product (too few people arrive or sign up), more product work cannot move the outcome: name the reach or distribution bet that could.
Done when every lane maps to one step and the headline names the step, its loss and its share of effort.

## 4. Measure what waits on the owner

List every decision only the owner can make with the hours it has waited since the work it gates was finished, and the outcome step it blocks.
Rank by the outcome blocked, then by wait. Finished work waiting on a yes is usually the cheapest outcome change available; say so when it is.
Done when each waiting item has its finish time, its wait and the step it blocks.

## 5. Give every bet an outside judge

For each continuing or candidate bet, name who outside the team decides whether it worked: a public benchmark, a referee, a paying customer or a maintainer who merges.
The owner's taste and a model panel are inside judges. A bet with only inside judges gets an outside one before it gets more effort, or it becomes a stop candidate.
Done when every bet names its outside judge or "none".

## 6. Decide

Search earlier decisions for each candidate so a parked bet does not return without what changed.
Rank calls by expected outcome change per lane-day, in the outcome's own units, with the evidence for the odds ("unknown" is allowed; an invented probability is not) and the time until the first number as tie-break.
Ask what two people with frontier agents would build in two weeks to take our users, and say whether the top call answers it.

- **Continue** a bet whose last number is moving toward its target before its kill date.
- **Stop** a bet past its kill date that missed its threshold, or one with no outside judge and no path to one. Move its effort, and record the reason and what would reopen it. Stopping a goal the owner set is the owner's call: write it as an ask.
- **Start** at most three bets, each as a 48-hour plan: what is true at 6, 24 and 48 hours, the likeliest way it fails, and the rule that kills it.

Every call carries its metric, baseline with source and date, target, kill date (14 days unless the bet says why not), owner and outside judge.
End with **the one decision the owner must make**: the exact call to run on a yes, its cost, whether it can be undone and your recommendation.
Price, outside messages, spending and public statements are the owner's; make every other call yourself.
Done when the calls are ranked and the owner's decision is one paste away.

## 7. Record and score

Each run first scores the last run's predictions as met, missed or not measurable, quoting the measurement.
Write each start and continue as a prediction a program can check (metric, unit, comparison, value and confidence) with the kill date in its claim and in the owning task's done criteria; a text prediction cannot be scored.
Report the share of past predictions that held as this skill's calibration.

## Log the run

```bash
skill-run-log /pursue --target "<period and scope>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --prediction "<top call: number by date>" --metric "<outcome>" --unit <unit> --before <current value> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The calls need owners and coordinated work | `/orchestrate` | the continue, stop and start list with targets and kill dates |
| A started bet needs its bar set | `/be-ambitious` | the bet, its metric and its outside judge |
| A bet's ship, narrow, rebuild or kill call is in doubt | `/report` | the bet and its funnel numbers, for the [product bet review](../report/references/product-bet.md) |
| The period ended with the outcome flat | `/reflect` | the calls, their predictions and the results |
