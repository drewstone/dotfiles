---
name: make-deck-brand-profile
description: What a brand profile must settle for decks, rule precedence and audience presets; part of make-deck.
---

# Brand profile

A brand profile is the one file a deck reads for every brand decision, so no slide picks a colour pair, a font size or a phrase by eye.
Every value names its source (a path and line, a pinned package version, or the owner's words), so a reader can tell a rule from a proposal.
The deck engine's profile schema owns the exact keys; this page says what each field must settle and how to write one.

## Precedence

When two rules conflict, the higher one wins:

1. Honesty: no claim stronger than its evidence, and no invented number, customer, quote or partner.
2. The brand's hard bans.
3. The requester's standing rules for this deck.
4. The brand's style.
5. The audience preset.
6. The engine's defaults.

Brand rules and requester rules are separate layers.
The profile holds what is true of every deck in the brand; the brief holds what this requester said for this deck.
A requester's rule enters the profile only when the brand's owner adopts it.

## Fields

| Field | Settles | Checked by |
|---|---|---|
| Identity | Name, product logo, a one-line persona from the brand's sources, a tagline only if the owner approved one | Logo files exist |
| Colour | Hex values per mode, because slides, PDF and picture exports cannot read CSS variables: surfaces, ink, accent split into a fill role and a text role, status colours for observed state only, category colours for identity only, chart ramps, code syntax, forbidden canvases and gradients | Ink contrast of at least 4.5:1 on every surface it can sit on; the brand's palette validator run on the actual surfaces |
| Chart ramps | An ordered categorical set with a stated maximum, a sequential ramp of one hue from surface to accent, a diverging ramp with a neutral midpoint that never relies on status red and green alone | Adjacent categorical pairs distinguishable; every step meets contrast on its surface |
| Type | Display, body and mono families with their files and licence, and a slide scale at the engine's stage size (title, heading, lede, body minimum, caption minimum, code, large number) derived from, never copied from, the product's screen scale | A font with an unverified licence blocks shipping; no rendered text under the caption minimum |
| Logos | Files per ground (dark, light, mono), minimum height, clear space, the never list (stretch, recolour, effects, outline), lockups (partner row order and size, the product as a diagram hub, co-brand limits), and the vendor logo set with its licence | Files exist at the stated grounds; partner order matches the rule |
| Imagery | What is allowed (real product screens, real traces and diagrams of a real system, research figures, the brand's own atmosphere art) and what is not (stock photos, decorative blobs, fake browser chrome, icon rows, pictures of text) | Residue scan for forbidden devices |
| Layout | Stage, safe margin, grid, word and bullet limits, and the slide layouts the brand uses | Overflow, clipping and word-budget checks |
| Motion | Whether slides animate, the durations and easing, and a static final state that carries the same information for print and picture exports | Exports render the final state |
| Voice | Register and reader, title style and length, banned words and patterns, the numbers policy (what may be counted, and that every number carries its method and source), the status words a claim may use, and where caveats go | Banned-word, title-length and count-pattern checks |
| Never | The hard-fail list: the rules a check refuses rather than warns about | Every check names the rule it enforces |
| Audiences | Presets, below | Inherited by the brief |

## Audience presets

A preset changes weight, never truth: every preset inherits the never list, the numbers policy and the claim rules.
No preset prints a deployment or build status, a kicker above the title or a line under the visual ([craft](craft.md#labels-and-small-text)).
Record the reason beside each preset rule, so a check that refuses a slide can explain the refusal.

| | Investor | Engineer | Customer | Hiring panel |
|---|---|---|---|---|
| The deck answers | Is this worth backing | Does it work, and how | Will it do my job | Can this person go deep and ship |
| Title | A claim with its fact | The mechanism's name | The reader's outcome | The mechanism or the decision |
| Evidence | Measured result, price, a market fact with its source | Real code, traces, measured before and after, decisions with reasons | A scene they can picture, a command they can run, the price | Real code, real data, decisions with reasons, what was built |
| Density | Low; one chart | High | Medium; product first | High, still plain |
| Gaps | Stage and date | Private study notes, never the deck | Never listed on a slide | Private study notes, never the deck |
| Must not appear | Traction the sources do not show | Marketing claims | Rival picks, roadmap | Asking for money, users or a job |

## Write a profile

Read the brand's sources at their published version or default branch, never a stale local checkout, and pin that version in the profile.
Generate values from the brand's own token source when it has one; a hex copied from a rendered page drifts the first time the brand changes.
Keep one owner per rule: the profile references the brand's copy guide and carries only the machine-checkable subset (banned words, patterns, limits), so a voice rule is never maintained in two places.
A product profile extends its parent and changes only what the parent's co-brand rule allows (usually logo, display name and accent); status and category meanings never change.
A brand guide that exists only as a PDF or a site goes through an extractor once, a person reviews its output, and the reviewed profile is committed; the extractor's guesses are never read at build time.
A field the sources do not settle is marked unsettled with the question for the brand's owner, the engine's default fills it until the owner answers, and the brief records which fields were defaulted.
Prove the profile before the first deck: render one slide of every layout with it, run the checks, and open each picture at full size.
When the brand is created for this deck, render two or three candidate profiles that way and let the requester pick before any version starts; a look chosen by judges alone was one the requester rejected.
