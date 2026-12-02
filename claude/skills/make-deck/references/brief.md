---
name: make-deck-brief
description: Template and rules for the frozen brief every deck version, judge and reviewer works from; part of make-deck.
---

# Deck brief template

Read this when writing the brief that every version, judge and reviewer works from.
Fill each section; a section that has nothing to say gets one line saying so, never a deletion.
Freeze the file before any version starts, because a change after the build forces every version to redo work.
Point to the dossiers and earlier decks; do not copy them in.

## Skeleton

```markdown
# Brief: <deck name>, one of <N> versions

## Request (verbatim)
> <the requester's words, unedited, with date>

## Vision ledger
<path to the ledger; the rulings that bind this brief, by entry id>

## Reader and outcome
Reader who decides: <role, what they already know, what they fear>
After the last slide they believe or can: <one sentence>
Setting and length: <room, screen, minutes, live or read alone>
Never mention: <topics the reader must not hear, for example users or traction when none exist>

## Standing rules (verbatim, binding)
1. <rule, in the requester's words> (<date, source>)

## Facts that are easy to get wrong
- <status, date, version, name or number that earlier decks or agents misstated, with the source>

## Topics
T01 <name> (<what the slide must show>) ...

## Matrix and questions
<axes; deck questions D1..; slide questions S1..>

## What earlier decks did, per topic
T01: <deck, slide, form, verdict>. A version wins this topic only by being deeper, more useful and more inventive, and at least as clear.

## Deliverables and hard rules
<files, word budget, label floor, code and chart rules, where to work, what never to touch>
```

## Request, reader and outcome

Paste the request unedited; a paraphrase drops the clause that matters later.
Name one reader who decides.
"The audience" is not a reader; "the engineering lead who reads the deck before the interview" is.
Write the outcome as a belief or an ability: what the reader repeats afterwards, or can do after the code slides.

## Standing rules

Collect every ruling in the [vision ledger](owner-loop.md#vision-ledger) and every rule the requester has stated in reviews, messages and rejected slides, and paste each in their words with its date.
A rule missing here costs a full repair pass after the merge, so search all earlier reviews before writing.
Add the rules the anti-patterns file records as defaults when the requester has stated none, and mark them as defaults.
Rules that bind the brand (logo order, accent meaning, the mark as the hub) come from the brand profile and keep their source.

## Facts that are easy to get wrong

Take these from the dossiers' do-not-claim lists, and from every correction an earlier fact check made.
Cover at least:

- what is shipped, built and not shipped, and specified only;
- versions that differ between registry and repository;
- what a feature does not do, stated exactly ("the routes that exist are X and Y");
- dates that order the story, such as which change came before which measurement;
- who may appear: the real public figures the requester ruled at intake, within the hard limits in [marks and people](craft.md#marks-and-people);
- what must never print, on a slide or in the notes: a deployment or build status in either direction, file names, paths, line numbers, commits and versions, counts of the work (commits, pull requests, days), author names, hosts, credentials.

## Topics

State the deck's idea in one sentence first; the topics are the findings that prove it.
A topic is the unit judges compare: one question the deck must answer, such as the opening, a developer's first call, a mechanism, a decision, a measurement, shipping, the close.
Name each topic by the finding it carries ("a write may already have committed when the caller interrupts"), never by a product surface ("tools", "the SDK", "the stack"): topics named after surfaces are answered with an inventory of mechanisms, and judges reward it because each slide covers its topic.
Tag each T01, T02 and so on, in the order a story could take, and aim for 12 to 18.
Every version must produce its best slide for every topic, because a slide can win its topic even when its deck loses.
Give each topic one line on what a winning slide shows (a real request beside its real response, a measured before and after, a decision and its rejected alternative).

## Matrix and question bank

Score each slide 1 to 5 on these axes; judges score, builders do not.

| Axis | Definition |
|---|---|
| Story | A plain title that moves the argument. |
| Clarity | The point lands in ten seconds. |
| Depth | An engineer learns something real. |
| Useful | Real code, a real use case or a real decision the reader can act on. |
| Invention | A visual form chosen for this idea; it would not look the same in another company's deck. |
| Craft | Hierarchy, fit, legibility, contrast. |
| Slop-free | No word or number that could go; no counts. |
| Facts | Cited in the notes, nothing overclaimed, no status printed. |

Deck questions (adapt to the reader):

- D1 Read only the titles: does the reader believe the thesis?
- D2 What will they repeat afterwards?
- D3 Within five slides, do they see something real working?
- D4 Where does it go deep enough that a probing reader asks, and do the notes answer?
- D5 Is scale visible without counting?
- D6 Does the rhythm vary?
- D7 Does it end on something memorable, not "Questions" and not a roadmap?
- D8 Total visible words; which three slides are wordiest?

Slide questions:

- S1 Plain short title?
- S2 One focal visual carrying the copy?
- S3 Real code, data or artifact, or a labelled schematic?
- S4 Would the reader find it useful?
- S5 Is every number a price, a measured before and after, part of an explained algorithm, or scale drawn from real data? Would the reader have predicted the result from the change alone? Then it is not a finding.
- S6 Clipping, overflow, text under the label floor, contrast?
- S7 Overclaimed, or a defect on the slide that belongs in the notes?
- S8 Does it follow from the previous slide?
- S9 Which word could go?
- S10 Is there a kicker above the title, a line under the visual, a path, a status or a label the eye did not need? Each one goes.

Each version adds at least ten questions of its own.

## What earlier decks did, per topic

For each topic list the best earlier slide: deck, file, form, title, and the verdict the requester or a judge gave it.
Add the diagnosed sameness of earlier decks (one frame on every slide, one panel style, one chart form) so versions know what to avoid.
This section is what makes "beats the earlier deck" testable; a version that never saw it cannot beat it.

## Deliverables and hard rules

- Visible words per slide on average (default 110), code counted; prose goes in speaker notes written as what the presenter says aloud.
- Label floor: no text under 18 px at 1600 px wide.
- Code verbatim, at most about 14 lines; its path and lines go in the notes.
- Charts plot real data only; where no data exists, show the instrument.
- Each version logs its work in `WORKLOG.md`; a file named like a report is refused by some harnesses.
- Where to work, which folders and branches are off limits, and the rule that nothing is installed, built or tested outside the renderer the engine names.
- Outputs: the single-file deck, one image per slide, contact sheets, the log.
- No personal details, host names or author names anywhere.
