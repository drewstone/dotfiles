---
name: make-deck-owner-loop
description: The intake interview, the vision ledger, the requester's review channels, the audience panel and the presenter's study guide; part of make-deck.
---

# The requester in the loop

Read this at intake, whenever the requester reviews or edits the deck, and before delivery.
In the decks that taught this skill, every round that raised quality had the requester in it: a first tournament that started from their review, a gallery they starred, rebuilds from their spoken walkthroughs, and their picks among versions of a slide.
Rounds without them, ranked by judges alone, produced volume ([anti-patterns](../../../../docs/anti-patterns/decks.md#process)).

## Intake

Ask these before any research, and write each answer into the vision ledger in the requester's words; an answer they cannot give yet is recorded as a question, never guessed.

1. Paste the interview, pitch or event guidance verbatim. Who decides, in which seats, and what does each assess?
2. How long is the talk, how many main slides, and is there an appendix for questions?
3. In one sentence, what is the headline? Which two ideas support it, and what does the subject optimize?
4. Where the code is behind the design, does the deck draw the design as the product, wait for the build, or drive it?
5. Which real public figures may appear as examples, with faces?
6. Which one example runs through every slide?
7. How was the work itself built? Is that process part of the story, and with which measured outcomes?
8. What must the presenter be able to say and defend unaided, and who will try to break it?
9. Where will the requester edit the deck, and will they send the edited file back?
10. Which two slides or diagrams, from anywhere, do they love? Which three mechanisms would they most like to be asked about, and which three measured results matter most?
11. Which checkpoints do they want to see: stories, gallery picks, finals?

Then tell the story back to the requester and rank the candidate story elements with them before any draft.
The answers to 4, 5 and 7 still pass the [credibility pass](craft.md#credibility-pass) and the hard limits in [marks and people](craft.md#marks-and-people).

## Vision ledger

One file per deck, appended for the whole run, read by every brief, judge and reviewer.
Save each dictation or long message verbatim the moment it arrives, because transcripts and trace tools truncate long messages, then split it into entries:

```json
{"id": "V07", "at": "<UTC time>", "words": "<the requester's words, verbatim>", "kind": "ruling|preference|floated|question", "supersedes": ["V03"], "source": "<message, review file or edit ledger line>"}
```

Tag each part of a message by its own firmness, since one spoken dictation mixes rulings with hedged framings ("maybe", "you can disagree").
A ruling binds every brief that follows; a preference weights choices; a floated framing becomes a candidate story or direction; a question goes back to the requester.
A ruling the requester repeats or escalates means a stored rule kept their wording and missed the class: rewrite the rule as the class, with the new example.

## Review channels

Log every entry from every channel, verbatim and dated, to the [calibration set](judging.md#calibration-set), and give the next round's builders the entries for their slides.

- **Gallery and stars.** Render every slide from every version onto one page, the round the requester has not yet seen first, and let them star what to keep. Rendering is cheap and their time is the cost: one partial pass gave a deck its strongest positives and the subjects of the next two decks. The next build starts from the starred slides, rebuilt in one host language.
- **Versions side by side.** Keep every version of every slide renderable, show them side by side, and ask for a pick. An older version won six of seven such picks, most often for being simpler, and the history let the requester roll back regressions that would otherwise have shipped as the latest.
- **Direct edits.** The requester's own edits are the highest-signal feedback in the loop: each deleted label or rewritten phrase is a rule with its example, and edits that skip this round trip never reach the builders. Run it every review; `deck export --help` and `deck import --help` own the flags.
  1. Export with the editable file (`deck export <dir> --out <folder>` writes `deck-editable.pptx` beside the picture `deck.pptx`) and send it, asking the requester to clean up copy, delete components, move or resize in Keynote, PowerPoint or LibreOffice and send the saved .pptx back.
  2. Import the returned file with `deck import <dir> <edited.pptx> --dry-run`, read the edit list, then import it: the engine applies the edits to `slides/*.frag`, re-renders, checks, and appends every edit to `<dir>/feedback/edits.jsonl`.
  3. Review the source diff and every changed slide at full size. An edit the engine did not apply names its reason (locked, stale, a held guess, a new line in a diagram label); make it by hand in the source, or ask, and never drop it.
  4. Read `deck edits <dir>` before the next round, log the ledger's entries to the calibration set, and give each builder the entries for its slides; fix the class an edit shows on every slide, not only the slide the requester touched.
  5. For further edits, export again and send the new file. Importing the same file twice applies only what is new; where the engine has no import, diff the returned file against the export it came from.
- **Spoken walkthroughs.** Turn each into one rebuild brief per slide, carrying the requester's words for that slide, with one rebuild agent per slide, then a full-size audit and a fresh export. This took a deck from "6 out of 10" to praise in about three hours with ten rebuild agents, where an earlier tournament of ninety-nine agents had produced the deck the requester called the worst.

Extend a slide approved with a small ask in place, keeping the component the requester praised; a rebuild of a praised component lost to the version before it and cost most of a day.
A slide whose goal the requester cannot state goes back to a framing question with them, not to another draft.

## Audience panel

Once the requester is satisfied, seat three to five members of the real audience (the decision maker and the seats from intake question 1), once per release of the deck.
A panel finds what the requester does not: one voted "lean no" half an hour after the requester called the slides great, because the headline claims were bigger than what ran.
Answer each finding with a real run, a product change or a cut. The panel's usual remedy, admitting on the slide what does not run, fails the credibility pass: make the claim true or leave it out.

## Study guide

When someone will present the deck, write one section per slide in the presenter's voice: the walk in order, how each number on it is computed, what the presenter decided and why, the definitions and schemas the slide leaves out, and the hard questions with true answers.
It is the private study notes that every gap, status and caveat moves to, so a direct question gets a true answer; it never ships with the presenting copy.
