---
name: make-deck
description: Make a presentation, pitch, technical talk, or set of slides and charts that a demanding reader accepts, from cited research, several competing versions and calibrated judges, in any brand; use for decks, slides, talks, and deck reviews.
---

# Make a deck

An excellent deck changes what its reader believes or can do, in their chair, faster and more memorably than the best deck anyone has made on the subject; every slide shows something real (a mechanism, a measurement, real code, a decision with its evidence) in a form chosen for that idea, and the rendered slides prove it.

## Set the bar

Name the reader who decides, what they must believe or be able to do at the end, and the setting and length.
Then [set the bar](../be-ambitious/SKILL.md#set-the-bar): the strongest deck known for this subject or reader (earlier decks, the requester's favourite slides, the best public talk on the topic), what it does that ours must beat topic by topic, and the outside check that decides.
The outside check is the requester's acceptance, read through calibrated judges and deterministic render checks; a version's opinion of itself is not evidence, because self-scores ran against the judges' rankings in the decks that taught this skill.

## Load the standing rules before anything else

Read the requester's reviews, praised and rejected slides, and stated rules, and put every standing rule verbatim into the brief ([brief template](references/brief.md)).
A rule missing from the brief costs a full repair pass after the merge.
Read the [brand profile](references/brand-profile.md) for colour roles, type, marks, voice, bans and audience presets; a deck with no profile gets one written first, from the brand's own sources.
[Deck anti-patterns](../../../docs/anti-patterns/decks.md) are the default rules when the requester has stated none; the requester's own words win where they conflict.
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

When the layer names a maintained deck graph, run the tournament through it, since it owns the order, checks and limits; in-session orchestration repeats the same stages and must tolerate a failed or empty agent result.
Estimate tokens before launch from earlier runs of the same shape and stop at a stated budget; journal results so a limit resumes rather than restarts.

## Build

Each version takes its direction all the way: its own story spine, its own visual language grown from the subject's material, its own best slide for every topic.
Export one picture per slide with its notes for slide tools by default, because shape-based exports reflow wherever a font is missing; an editable file is a second export.
Use the deck engine's slide contract and checks (its `--help` owns them): render, check, open every slide image at full size, audit against the brief's question bank, fix, and repeat at least three times.
Craft rules for titles, density, visual forms, charts, code and candor live in [craft](references/craft.md); a chart plots only real data, and code is verbatim, with its path and lines in the notes, never on the slide.

## Judge, storyboard and merge

Judge per topic across all versions and per audience chair across all arcs; slide strength and arc strength differ.
Judges compare in forced pairs, start from negative controls drawn from the requester's rejected examples, and count for nothing when they fail to rank those controls last ([judging](references/judging.md)).
The storyboard picks one host visual language, one winning slide per topic, a companion only when the story needs it, and a list of rejected material that must not return; every slide from another version is rebuilt in the host's language from its data, never pasted.

## Review until the gate decides

Deterministic checks run before any reviewer: legible text at projector size, no clipping or overflow, the word budget, title length, cited paths and commits that exist, the privacy scan, layout variety, and residue of rejected devices.
Reviewers raise findings; one gate confirms or rejects each before anyone fixes it, and roughly a third of raised findings are usually wrong.
Fixes subtract: a defect, gap or not-yet item leaves the deck and moves to the requester's private study notes unless the slide is about what a measurement caught, a sentence that needs its caveat says less, and nothing becomes stronger by losing its caveat.
Stop when no confirmed high finding remains, at a plateau (the confirmed count did not fall after a round), or at the round cap; park when the sources cannot support the deck.

Before any owner review, run the [credibility pass](references/craft.md#credibility-pass) over every word and component, and run the deck engine's status gate, which reads all visible text, code and diagram text.

## Deliver and record

Export the formats the requester uses (a single-file HTML, PDF with and without notes, a short cut, one picture per slide with notes for slide tools, editable sources), keep the presenting copy apart from any review copy, and open the deck in a browser yourself before reporting.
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
