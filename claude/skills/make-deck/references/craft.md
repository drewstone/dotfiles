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
2. a measured before and after, with its instrument and n;
3. an input or output of an algorithm the slide explains;
4. a picture of scale drawn from real data.

Never print an inventory count (tools, endpoints, packages, commands, loops, services, files), and never a count in a title or lede.
Counts rot within a day in a fast repository; a fact check of the first deck found 37 stale or wrong rows.
A headline number that cannot be verified is worse than none.
Each result has one home slide; other slides point to it.
Never draw two before-and-after pairs from different instruments as one trend.

## Density

- Budget: about 110 visible words per slide on average, code counted. It is a hard gate at storyboard time.
- Prose goes in the speaker notes. Move caveats, motivation and detail there.
- Density grows at every merge and fact round: one deck went from 3,254 to 3,482 words in the fact rounds alone. Cut at the storyboard, and measure again after every round.
- The leanest versions scored best on story, slop-free and facts in the measured tournament.
- Text smaller than 18 px at 1600 px wide fails; check it by script, not by eye.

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
- Size text for the projector: 18 px at 1600 px wide, set in the figure and not scaled afterwards.
- Forms that earned praise were distributions, before and after, per-case dot rows, dated ledgers and stage breakdowns; inventories did not.

## Code on slides

- Verbatim from the default branch, elided only with a visible "…", at most about 14 lines.
- Cite the path and lines on the slide or in the notes, and check that they exist. Cited commits must be ancestors of the served release.
- Tag status in small type: built, in production, specified. Tag code that the published package does not yet contain.
- Pseudocode is styled as pseudocode and never looks like real code.
- Show code a reader could type, with the request and its response.

## Candor

- Visible copy shows what is built and how it works.
- Status is a small tag or a footer phrase.
- A defect, gap or not-yet item goes to the notes as "If asked:", unless the slide is about something a measurement caught.
- Never make a claim stronger by dropping its caveat; if a sentence needs its caveat to be true, say less.
- Fact fixes subtract. Writing "append the caveat" adds words to the slide until it leads with gaps.
- Describe only what exists; never name a gap a pitch would not.

## Marks and people

- The product's own mark is the hub wherever the product is a node; draw it one way across the deck, never as a box in one place and a pill in another.
- The lead partner comes first in every row of logos.
- Show every provider in a row, with its real logo.
- A real person appears only as a labelled illustration, with the credit, and with no price, share, partnership or consent implied.
- Run a scan script over every export; it lists personal strings, paths, hosts, emails and keys, and prints a total that must be zero.

## Speaker notes

Notes are what the presenter says aloud, in the presenter's voice, one slide at a time.
They carry the depth, the motivation and the "If asked:" answers to the questions the slide invites.
They never address the requester ("you asked for both"), and they stay short enough to say in the slide's share of the talk.
