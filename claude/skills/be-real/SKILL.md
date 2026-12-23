---
name: be-real
description: Build with real data and prove every claim where the reader can click it. Use for demos, prospect work, maps, dashboards, benchmarks and any "is this real?" challenge.
---

# Be real

A demo earns trust when a skeptic can click any part of it and land on evidence we did not write. Real and ambitious go together: the real version is usually harder, and that difficulty is what the reader is paying for.

## Find the real thing first

Before choosing a stand-in, try the real sources: the agency's file server, the operator's portal, public maps, filings, archives. Record each source you tried and what it returned. A restricted source often has a public neighbor that answers the same question.

Synthetic data is for testing mechanics. Keep it out of anything shown to the person you want to convince. When no real source exists, say what is missing, who holds it and what it would take to get it. That sentence is worth more than a convincing fake.

## Make every mark open its evidence

Each dot, bar, row and number links to the exact record behind it: the object, the file and page, the row id, the date. A link to a home page is a citation, not evidence. Beside each mark, keep three kinds of statement apart in plain words:

- **Published:** someone else recorded it. Link to their record.
- **Calculated:** we worked it out. Show the inputs and the rule.
- **Assumed:** we chose it. Say what would replace it.

Pick marks at random, open them yourself and check that the evidence says what the mark says. Report how many you opened and how many held.

## Prove skill against an answer key

Speed and polish show that something was built, not that it is right. Find outcomes the world has already published and test against them.

1. Before the first result exists, write the question, the score, the comparisons and what counts as a miss. Record a hash and the time.
2. Use one set of settings for every case.
3. Compare with the simplest method that could work, such as picking the nearest one.
4. Publish every case, misses included. If you change the method after seeing the score, show both scores and say which came second.
5. Say what the test cannot show, including any answers you had already read.

A bad score is a finding. Lead with it, then say what would fix it.

## Say why the buyer can't do it alone

Ask what one prompt from the buyer would produce, and run it when that is cheap. Whatever it produces is not the product. What remains is a record of being right, data that took work to join, access, upkeep and someone who answers for mistakes. Offer those, and say which you don't have yet.

## Finish

List everything the person needs to reach their outcome, including what you did not build. Mark each item done, possible with their data, or needs a person, and name the person. Deliver the artifact, its evidence and that list.

## Log the run

```bash
skill-run-log /be-real --target "<claim or artifact>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The real version needs a higher bar | `/be-ambitious` | the outcome and the strongest comparable result |
| The score is real and too low | `/evolve` | the locked test, the baseline and the misses |
| A skeptic should attack it | `/critical-audit` | the artifact, its sources and the answer key |
