---
name: make-deck-judging
description: Calibrated forced-pair judging of deck slides and arcs, review confirmation and the stop rule; part of make-deck.
---

# Judging

Read this when setting up judges, reading their results, or reviewing a merged deck.
Judges rank slides and arcs; the gate decides what gets fixed; the requester's acceptance is the outside check.

## Judge units

- A topic unit holds every version's candidate slide for one topic, each with its image, source and notes. The judge ranks them and picks one winner, plus a companion only when the story needs two slides.
- A chair unit holds every version for one audience chair (the decision maker, a staff engineer, the requester, an art director). The judge ranks the arcs and names the visual language that could host every winner.
- Slide strength and arc strength differ. In a measured tournament the version with the best slide set ranked last as an arc, and the version chosen as host had the lowest self-score.
- Open every candidate image at full size; a judge that reads only titles and notes is judging the wrong object.

## Forced pairwise comparison

Compare candidates in pairs on one stated question ("which would the requester keep?"), then rank.
A sum over eight axes hides the one axis that decides a topic: totals compress, with winners near 35 of 40 and most others between 28 and 31.
Use the matrix for diagnosis after the ranking, never to produce it.
A judge that finds every topic beaten by the new slide is not discriminating; when all topics pass, add controls before trusting the result.
Compare a revised slide with the best earlier version of the same slide, not only with its parent: revisions add detail the requester then removes.

## Negative controls

Place two of the requester's rejected examples among the candidates, unlabelled, in every unit: a title they scored near zero, a slide they rejected, a densely worded slide.
A judge that does not rank every control last gets `sensitive: false`, and its judgment counts for nothing; the storyboard ignores it.
Add a positive control (a slide the requester praised) and require it in the top half.
Ask of every slide, before any other axis, whether its finding is something the reader could not have predicted from the design or the change alone; a slide whose result follows by construction scores lowest on Depth whatever its craft.
Test the sensitivity rule on the first run by inserting a control the judge should rank last; a rule that has never failed has not been shown to work.
Write each judge run's `sensitive` result beside the slides it judged; a judge run whose result no decision cites was not worth its tokens.

## Self-scores

Ignore every score a builder gives its own slides.
In the measured tournament the mean self-score of twelve versions correlated positively but weakly with an independent critic's beat rate and negatively with the arc scores of three audience chairs (about -0.2 to -0.3).
Builders do not score; critics who did not build, and judges, do.

## Chairs disagree

Arc scores across four chairs correlated from about 0.3 to 0.8; the chair that rewards evidence differs from the three that reward presentation.
Keep every chair, report each ranking, and never average them into one number.
Where chairs split on the best arc, choose the host by the art director and the requester, and take the rest as graft ideas.

## Stock findings

A reviewer, judge or predictor that raises the same standing rule (claim title, lede, density, counting) on most slides is applying a checklist, not reading the slide.
Raise a rule only where the slide carries that failure, and quote the string that fails it.
Of the points that predictions of a requester's review raised this way, fewer than one in five matched one of the requester's, and the predictions missed most of what the requester did raise: additions (more real engineering, the build story, definitions), finish defects at full size, and single phrases the requester could not parse.

## Judges invent evidence

Judges cited slide paths that do not exist and commit hashes that were never made.
Run an existence check on every path, commit and cited line a judge or reviewer supplies before anyone acts on it.

## The gate

Reviewers raise findings; the gate confirms or rejects each high and medium finding against its evidence before anyone fixes it.
About a third of raised findings are wrong, and fixing them adds churn.
The gate chooses:

- ship: the deterministic checks passed and no confirmed high finding remains;
- revise: the confirmed findings, sent to the fixer;
- park: the sources cannot support the deck the brief asks for.

A fix subtracts: it moves a defect to the notes, says less, or deletes; it adds no visible words without cutting as many.
After any compress pass, re-run the fact units; a compress pass once created seven new high findings by dropping caveats.

## Stop rule

Stop at the first of:

1. no confirmed high finding and the deterministic checks pass;
2. a plateau: the confirmed count did not fall after a round, so ship if no high remains and otherwise park;
3. the round cap, a safety limit and not a target, after which only ship or park remain.

Review rounds that find new problems at the same rate every round are not converging; in three measured rounds the counts of highs fell only slowly (24, 20, 18) while mediums stayed flat.
Freeze structure after the storyboard and merge, so later rounds cannot move slides and reopen findings.
Keep an issue ledger with state, so a finding that was rejected once is not raised again.

## Calibration set

A calibration set is a file of the requester's own judgments, used to test any judge before it gates a merge.
Build it from every review the requester writes:

- praised and rejected titles, verbatim, with the slide and the date;
- slide pairs with the requester's scores or remarks ("4 out of 10", "good diagram, bad title");
- density cases (a draft above the word budget);
- defect-on-slide cases (the same slide before and after a defect moved to the notes);
- merge-residue cases (a slide still drawn in a rejected kit);
- version picks from the side-by-side review: the winning and losing versions, with the requester's reason;
- direct edits from the engine's edit ledger (`deck import`): text before and after as rewrite examples, and deletions by role; they outrank any judge's verdict on the same slide;
- story verdicts, kept apart from slide verdicts, for any judge that ranks stories.

Keep the words unedited and date each entry; a paraphrase drifts.
Hold some entries back, unseen by the judge, as a blind test.

Test a judge: give it the unlabelled set and compare its ranking with the requester's.
Require a minimum rank agreement on the held-out entries before the judge's verdict gates a merge, and record the figure with the date.
A judge that was given the requester's review text agrees by construction and proves nothing; test it on entries it has not read.
After every deck, capture the requester's reaction slide by slide (a 0 to 10 score and one sentence), because without it no judge can be validated and the set stops growing.
A title linter built only from rejected titles is too strict, since a liked deck still contains some claim-like titles; include liked titles as positives.
