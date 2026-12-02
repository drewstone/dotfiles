---
name: make-deck-craft
description: Rules for slide titles, numbers, density, visual forms, charts, code, candor, marks and speaker notes; part of make-deck.
---

# Deck craft

Read this when building, merging or reviewing slides.
The requester's own rules win where they conflict with anything here.

## Titles

A title is 3 to 8 words, plain and literal, and names the object the slide shows.
Write it the way a strong engineer titles a conference slide.
No metaphor, idiom, wordplay, slogan, claim or count.

- Good: "How a prompt is built". "Switch to this month's best model by changing one string". "From an API key to a phone agent". "Check that each score can tell good from bad".
- Bad: "Honesty always gets the last word". "The champion has to win". "Three ways in". "Knowing when to stop talking is the hard part".

Read the titles in order: they must tell the argument.
No one-word label titles, no hedges, no "deep dive" on a slide, no orphaned last word.
A requester who asked for claim titles once scored them near zero within an hour; test any named style on three sample slides with the requester's judges before applying it to a deck.

## Numbers

A number appears only as:

1. a price;
2. a measured before and after, with its instrument and n, whose result the reader could not have predicted from the change alone;
3. an input or output of an algorithm the slide explains;
4. a picture of scale drawn from real data.

Never print an inventory count (tools, endpoints, packages, commands, loops, services, files), and never a count in a title or lede.
Counts rot within a day in a fast repository; a fact check of the first deck found 37 stale or wrong rows.
A headline number that cannot be verified is worse than none.
Each result has one home slide; other slides point to it.
Never draw two before-and-after pairs from different instruments as one trend.
A result that follows from the change by construction is not a finding: a prompt told "never admit you are an AI" stops admitting it once that line is removed. Ask what a staff engineer would have bet before seeing the number; if they would have bet right, cut the number and show the mechanism instead.
A model named on a slide is the vendor's current lineup, even where the code's default is older; an older name dates the slide within weeks. No slide is about choosing a model.

## Density

- Budget: about 110 visible words per slide on average, code counted. It is a hard gate at storyboard time.
- Prose goes in the speaker notes. Move caveats, motivation and detail there.
- Density grows at every merge and fact round: one deck went from 3,254 to 3,482 words in the fact rounds alone. Cut at the storyboard, and measure again after every round.
- The leanest versions scored best on story, slop-free and facts in the measured tournament.
- Text smaller than 18 px at 1600 px wide fails; check it by script, not by eye.
- A slide must be presentable: the presenter can say in what order to walk it. A diagram with more than three parts carries numbered markers (1, 2, 3 ...) in that order, and the notes follow the same numbers; a slide with no walk order is redrawn, not annotated.

## Visual forms

- Choose one focal visual for the idea the slide carries, and put the copy on the visual.
- Fewer cards, boxes and flowcharts. Cut tile rows, rails, stat strips and chips; a diagram of text is text.
- Layout variety is a merge gate: cap the share of slides on one layout, allow no two identical devices in a row, and let rhythm come from a few extreme slides (a full-bleed colour page, one very large number, a dark spread).
- A code slab with callouts is a device for about a third of the slides; elsewhere set code as plain mono, a diff strip or one line.
- Ask of every slide: would this look the same in any other company's deck? If yes, redraw it from this subject's data.
- Rebuild each grafted slide in the host language from its data. Pasting its markup leaves residue; check for the old kit's classes and shapes.
- Avoid text-slop diagrams, inventory walls, vendor lists and tables of decisions.

## Charts

- Plot only real data from a named source. Where no data exists, show the instrument, never a fake chart.
- Use the chart library's figure-or-refusal contract: a figure is drawn from rows or the call refuses, and a refusal means the slide changes.
- Recompute every plotted number in the build from the source rows, with a seeded generator where randomness is involved.
- Label the unit and the instrument; a bar that stops short of its label is a defect.
- Every axis carries its quantity, its unit and real tick values; a blank or unlabelled axis fails review, because the reader cannot tell a millisecond from a score.
- Size text for the projector: 18 px at 1600 px wide, set in the figure and not scaled afterwards.
- Forms that earned praise were distributions, before and after, per-case dot rows, dated ledgers and stage breakdowns; inventories did not.

## Code on slides

- Verbatim from the default branch, elided only with a visible "…", at most about 14 lines.
- Cite the path and lines in the notes only, and check that they exist; cited commits must be ancestors of the served release. The slide shows no file name, path, line number, commit or version: the audience cannot open them, and the code may be closed.
- Pseudocode is styled as pseudocode and never looks like real code.
- Show code a reader could type, with the request and its response.

## Candor

- Visible copy shows what exists and how it works.
- Never print a deployment or build status, in either direction, on a slide, a label or in the notes ("built", "in production", "not in production", "not deployed"): it reads as a hedge whichever way it points. Status belongs to the fact check; a thing that does not exist is simply not on the slide.
- A defect, gap or not-yet item goes to the requester's private study notes, never the slide, the speaker notes or the talk track; a direct question gets a true answer from the presenter's own preparation.
- In a talk where the presenter's own work is judged (an interview, a pitch, a review of their system), a failure appears only as a challenge the work overcame, drawn as problem and solution. Never build a slide whose point is that the presenter's own result is invalid, cheated or broken.
- An architecture may be drawn in its designed shape, the system as its owner means it to work; measured numbers and charts stay real, and a result that does not exist is produced by a real run or left out.
- Never make a claim stronger by dropping its caveat; if a sentence needs its caveat to be true, say less.
- Fact fixes subtract. Writing "append the caveat" adds words to the slide until it leads with gaps.
- Describe only what exists; never name a gap a pitch would not.

### Credibility pass

A deck exists to make its reader act in the presenter's favour, so run this pass before any owner review.
Read every word and every component (slide text, code comments, diagram labels, chart annotations, notes, talk track) and ask: does this make the presenter look less prepared, less real or less capable for the job, and is the deck being more forthcoming than the reader asked?
For each item that does, delete it, or make the thing real; never claim a part runs that does not, and never label a measurement with something unmeasured.
Ask of every count, date, interval, caveat and disclaimer: what is really needed here? If the reader cannot use it, cut it; a count a chart needs sits on the chart itself (n, k of N), not in a sentence.
The truth stays available to the presenter in private study notes, so a direct question gets a true answer.

## Labels and small text

Every small label is a cost; delete it unless the eye cannot get its meaning from the visual.

- No kicker or eyebrow above a title: no part name, section number or tag ("THE PRODUCT"). The title stands alone.
- Nothing under the visual: no footer sentence, source line, file citation, credit, method note ("Costs: vendor list prices, runtime readings and our estimates") or "how to read this" line. The page number is the only footer.
- No annotation that restates the visual or adds detail nobody asked for ("one string picks one adapter"; "every model our key serves, default <model>, billed as a 75/25 blend"). If deleting a label leaves the slide saying the same thing, delete it.
- A label names only what the eye cannot tell: an axis unit, a series name, the one number the slide is about.
- No slide about how the work was produced (commits, pull requests, days, how many agents). Show a process only when the process is the finding and a listener could reuse it, such as an automatic improvement loop.

## Marks and people

- The product's own mark is the hub wherever the product is a node; draw it one way across the deck, never as a box in one place and a pill in another.
- The lead partner comes first in every row of logos.
- Show every provider in a row, with its real logo.
- Show a real person only with their consent on record; otherwise use an invented persona. Never imply a price, share, partnership or consent. A photo whose licence requires a credit is credited in the notes and on the export's credits page, never on the slide.
- Run a scan script over every export; it lists personal strings, paths, hosts, emails and keys, and prints a total that must be zero.

## Speaker notes

Notes are what the presenter says aloud, in the presenter's voice, one slide at a time.
They carry the depth, the motivation and the answers to the questions the slide invites, never the state of the build.
They never address the requester ("you asked for both"), and they stay short enough to say in the slide's share of the talk.
