---
name: make-deck-directions
description: Story spines, visual languages, the originality rules and the directions ledger for deck tournaments; part of make-deck.
---

# Directions

Read this when writing the versions' directions for the brief, or when a tournament needs more or fewer directions than the last one.
A direction is a story spine paired with a visual language.
Each version takes its direction all the way, so the pair must be complete enough that a builder needs no further choice.

## Grow directions from the subject

A direction grows from the subject's own material: its traces, transcripts, code, data, interfaces and history.
Open each dossier and ask what real object a deck could be built around: a request and its response, a call transcript, a commit graph, a trace, a scorecard, a configuration file, a failure log.
A spine that could be pasted onto a different subject unchanged is a template; rewrite it until it names this subject's objects.
Derive at least half of the directions from the subject's own artifacts.
The catalogs below are a floor, never a menu: at least half of a tournament's directions name a spine or a language the catalog lacks, and a new one that wins a topic joins the catalog in the same change as the ledger line.

## Rules

- No two versions in a tournament share a spine or a visual language.
- Never repeat a ledger pair for the same reader; a pair that lost for one reader may be tried for another.
- Include one wildcard: a pair the writer expects to lose, because the winners of earlier tournaments were not predicted.
- Write the direction as one paragraph: the story in order, what each part shows, then "Visual language:" with the form of the frame, the type, the colour logic and the one device that repeats.
- State the real material the language is drawn from, so a version cannot fall back on cards.

## Story spines

| Spine | Fits | Risks |
|---|---|---|
| Build along: the reader's own file grows slide by slide while the system lights up beside it | Developers, hands-on talks | Becomes a tutorial; the later topics get thin |
| Real cases: three or four real uses traced through their transcripts and tool calls | Readers who ask "does it work for anything real" | Needs real transcripts; a use case with no real users must say "test call" |
| The users are agents: docs, command line, protocol, agents building agents | Agent-platform readers | Overclaims what is deployed; protocol frames need real traffic |
| The stack: layer by layer, decisions as the spine | Engineering leads, hiring panels | Reads as a vendor list; the decisions must carry it |
| Solo at scale: how one person builds and proves a system this size | Hiring and credibility | Counts things; scale must be a picture of real history |
| Design review: the hard questions a staff engineer asks, each answered with mechanism and code | Probing technical readers | Same frame on every slide |
| The API end to end: one developer journey as real requests and responses | Developer adoption | Documentation in disguise |
| One unit unfolded: a call or request zoomed through every layer | Systems with a clear path | The path hides decisions and measurements |
| Changelog: dated releases, each with code and effect | Shipping credibility | Reads as a feature list |
| The artifacts: one real object followed through its files | Subjects with durable files | Files are dull unless annotated with what the system does |
| Source-anchored: each slide starts from one verbatim excerpt | Code-literate readers | Code slabs become the new panel |
| Lab notebook: a question, the instrument built, the measured answer | Measurement-heavy subjects | Needs real data on every slide |
| One drawing, zoomed: a whole-system drawing, each slide a region | Complex architectures | Detail that only shows at scale can be unreadable at projector size |
| What broke: each part opens with a real failure and the mechanism that prevents it | Readers who value rigor | Slows a buyer; defects on slides breach the candor rule |
| Follow the money: metering, price, receipt, share | Investors, marketplaces | Prices change; cite the owner of the rate |
| The algorithms: each mechanism shown exactly | Research-leaning readers | Dense; needs one picture per idea |
| Bets and decisions: bet, fastest prototype, measurement, outcome | Product-exploration roles | Needs decision records |
| Motion: the story told in builds | Live talks | Static exports lose it; every slide needs a complete final state |
| Magazine feature: big openers, pull quotes, figures as sidebars | Public and mixed audiences | Style can outrun substance |
| Descent: from the person at the top to the proof at the bottom, then back up | Layered products | Layers become inventory |

## Visual languages

| Language | Fits | Risks |
|---|---|---|
| Split stage: dark editor beside a light system drawing | Build along, API | Two panes on every slide |
| Transcript as the hero object, with timelines and chips on warm paper | Real cases | Text-heavy |
| Protocol frames as art: message sequences on a dark terminal | Agent surfaces | Needs real frames |
| Core sample or cross-section | Stack | Decorative if the layers are not real |
| Commit graph: lanes, merges, dated tags | Shipping | Looks like a map unless the data is real |
| Engineering design document: numbered sections, margin notes, captions | Design review | Sameness |
| API documentation: request and response panes, server traces as thin timelines | API journey | A plain two-column template |
| Flame graph or call stack from real function names | One unit unfolded | Fine labels under the floor |
| Release notes: version tags, dates, launch visuals | Changelog | Marketing tone |
| Artifacts as documents on a surface, with stamps and margin notes | Artifacts | Kitsch |
| Editor panes with syntax colour and margin callouts | Source-anchored | Dark slab on most slides |
| Lab notebook: graph paper, real plots | Lab notebook | Fake charts when data is missing |
| Blueprint: drafting line work, dimension lines, a minimap | One drawing | Legibility |
| Incident report: forensic highlights, red-line diffs | What broke | Reads as a liability |
| Financial terminal and receipt | Money | Narrow subject |
| Academic: math typography, styled pseudocode, white space | Algorithms | Cold |
| Decision log with a running strip | Bets | Strip eats space |
| Kinetic motion on a dark stage | Motion | Export |
| Editorial: display type, portraits, pull quotes | Magazine | Real-person rules apply to every portrait |
| Whiteboard: hand-drawn strokes in marker colours | Design review | Cute if data is drawn badly |
| Isometric stack with a persistent marker for the current layer | Descent | Ornament |
| One time axis through the whole deck | One unit unfolded | Same frame on every slide |

A language that won as a host is a host candidate for the next tournament; keep it.

## The ledger

One JSON line per direction, appended after every run, in `directions.jsonl` beside the lessons the run wrote:

```json
{"reader": "engineering lead on a hiring panel", "spine": "Design review", "language": "Engineering design document", "won": ["T04", "T09"]}
```

- `reader`: the role in the brief's chair, specific enough that two readers can differ.
- `spine` and `language`: the catalog names, or a new name added to the catalog in the same change.
- `won`: the topics whose winning slide came from this version; empty when unknown.

Read the ledger before writing directions, and list the pairs it holds for this reader in the brief so judges can see what is new.

## Expand

Make more or different directions by changing one axis of a recorded pair:

- Combine axes: pair a spine that won topics with a language that has not been tried with it.
- Change the audience chair: a spine built for an investor, rewritten for a staff engineer, is a new direction; the pair is new for that reader.
- Change the depth level: the same spine at the level of one unit (a single request) or of the whole system.
- Take an artifact from the dossiers that no earlier direction used and build a spine on it.

## Compress

- Keep each language that won as a host candidate, with the reason it hosted well (a small token system, one colour per meaning).
- Retire a spine that has not won a topic in three tournaments, and record the date and runs.
- Keep a spine that wins topics but never an arc; its slides graft into hosts.
- Count winners by topic, not by deck: slide strength and arc strength differ.
