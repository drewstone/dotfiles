---
name: make-deck
description: Make a presentation, pitch, technical talk, or set of slides and charts that a demanding reader accepts, from cited research, several competing versions and calibrated judges, in any brand; use for decks, slides, talks, and deck reviews.
---

# Make a deck

An excellent deck changes what its reader believes or can do, in their chair, faster and more memorably than the best deck anyone has made on the subject; every slide shows something real (a mechanism, a measurement, real code, a decision with its evidence) in a form chosen for that idea, and the rendered slides prove it.

## Draw out the vision first

Before any research, ask the requester the [intake questions](references/owner-loop.md#intake) and open the [vision ledger](references/owner-loop.md#vision-ledger); research starts when every question has an answer or a recorded "unknown", because each part of the vision that arrives late restarts the loop.
Add every later dictation or ruling to the ledger, verbatim, the moment it arrives; every brief, judge and reviewer reads it.
When a stored rule (a memory note, a policy, an earlier brief) blocks a ruling, put the conflict and the rule's reason to the requester that day, and record the answer.

## Set the bar

From the intake, name the reader who decides and what they must believe or be able to do at the end.
Then [set the bar](../be-ambitious/SKILL.md#set-the-bar): the strongest deck known for this subject or reader (earlier decks, the requester's favourite slides, the best public talk on the topic), what it does that ours must beat topic by topic, and the outside check that decides.
The outside check is the requester's acceptance, read through their reviews, calibrated judges and deterministic render checks; in the decks that taught this skill, quality rose only in rounds the requester ranked, walked through or edited.

## Load the standing rules

Put every standing rule from the ledger and from the requester's earlier reviews, praised and rejected slides into the brief, verbatim ([brief template](references/brief.md)); a rule missing from the brief costs a full repair pass after the merge.
Read the [brand profile](references/brand-profile.md); a deck with no profile gets one written first, from the brand's own sources.
[Deck anti-patterns](../../../docs/anti-patterns/decks.md) are the default rules when the requester has stated none; the requester's own words win where they conflict, except the hard limits on real people in [craft](references/craft.md#marks-and-people).
Treat each verdict as a signal of a failure: name its cause and the class of slide it condemns, and fix the class rather than the example; the requester's list of topics is a floor, and the story's depth is the deck's own job.

## Research before design

Split the subject into areas and write one cited dossier per area before any slide: facts with path, commit or record and their status (shipped, built and not shipped, specified only, measured with date, sample and conditions), verbatim code and configuration, real data tables, decisions with their rejected alternative and evidence, slide ideas, and a do-not-claim list.
Every version works from the same dossiers; a number or excerpt not in them gets its own citation.

## Choose the topology

| Situation | Topology |
|---|---|
| A small change to an existing deck, or the requester has fixed the story and look | One builder, the deterministic checks, one review round |
| A new deck, a new reader, or the requester wants it better than before | The tournament: several complete versions from different [directions](references/directions.md), a critic each, judges per topic and per audience chair, a storyboard, a merge into one host language, bounded review |
| Comparing models, harnesses or skill sets on deck work | The tournament with per-role seats, against the one-version control on the same brief |

Before a tournament, write 3 to 6 competing stories that differ in headline and argument, including the framings the ledger marks as floated, and have the requester rank them; judges that rank existing slides reproduce the existing story.
Run one tournament per chosen story, with the requester's latest review at the top of every brief; another tournament on an unchanged story adds volume, not picks.
When the layer names a maintained deck graph, run the tournament through it; in-session orchestration repeats its stages and tolerates a failed or empty agent result.
Estimate tokens before launch from earlier runs of the same shape and stop at a stated budget; journal results so a limit resumes rather than restarts.

## Build

Each version takes its direction all the way: its own story spine, its own visual language grown from the subject's material, its own best slide for every topic.
Export one picture per slide with its notes for slide tools by default, because shape-based exports reflow wherever a font is missing; an editable file is a second export.
Use the deck engine's slide contract and checks (its `--help` owns them): render, check, open every slide image at full size, audit against the brief's question bank, fix, and repeat at least three times.
[Craft](references/craft.md) holds the slide rules and the hard limits on real people; a chart plots only real data.

## Judge, storyboard and merge

Judge per topic across all versions and per audience chair across all arcs; slide strength and arc strength differ.
Judges compare in forced pairs, start from negative controls drawn from the requester's rejected examples, and count for nothing when they fail to rank those controls last ([judging](references/judging.md)).
The storyboard picks one host visual language, one winning slide per topic, a companion only when the story needs it, and a list of rejected material that must not return; every slide from another version is rebuilt in the host's language from its data, never pasted.

## Review until the gate decides

Deterministic checks run before any reviewer: legible text at projector size, no clipping or overflow, the word budget, title length, cited paths and commits that exist, the privacy scan, layout variety, and residue of rejected devices.
Reviewers raise findings; one gate confirms or rejects each before anyone fixes it, since about a third are wrong.
Fixes subtract, and a defect, gap or not-yet item moves to the presenter's private study notes ([the gate](references/judging.md#the-gate)).
Stop by the [stop rule](references/judging.md#stop-rule): no confirmed high finding, a plateau, or the round cap.

Before any owner review, run the [credibility pass](references/craft.md#credibility-pass) over every word and component and the deck engine's status gate, which reads all visible text, code and diagram text; then open every slide at full size from a fresh export, and only then ask the requester to look.

## Owner review

Give the requester the three [review channels](references/owner-loop.md#review-channels) (a gallery to star, every version of a slide side by side to pick from, the editable export to edit, send back and import with `deck import`), and log every entry, verbatim and dated, to the [calibration set](references/judging.md#calibration-set).
Rebuild from what they starred, picked, edited or said, one slide per brief, and extend a praised component in place rather than rebuild it.
Once the requester is satisfied, seat an [audience panel](references/owner-loop.md#audience-panel) and answer each finding with a real run, a product change or a cut.

## Deliver and record

Export the formats the requester uses (a single-file HTML, PDF with and without notes, a short cut, one picture per slide with notes for slide tools, editable sources), keep the presenting copy apart from any review copy, and open the deck in a browser yourself before reporting.
Write the presenter's [study guide](references/owner-loop.md#study-guide), one section per slide.
Record what the run taught: the directions tried and which topics each won, recurring findings, failed checks, and words per slide before and after, in the run's `LESSONS.md` and the [directions ledger](references/directions.md#the-ledger).
Promote a lesson into the anti-patterns or the craft reference only when it recurred across runs or the requester stated it, and retire a rule when later evidence contradicts it, with the date and the evidence.

## Log the run

```bash
skill-run-log /make-deck --target "<deck and reader>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --detail <ship|park> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| A claim on a slide rests on an unmeasured or suspect number | `/diagnose` | the claim, its source and the measurement it needs |
| The judges disagree with the requester, or a new judge needs calibration | `/eval-engineering` | the calibration set and the disputed slides |
| Recurring lessons across runs should change this skill or its references | `/reflect` | the runs' LESSONS.md files and the directions ledger |
