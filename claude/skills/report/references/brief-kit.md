# Brief kit

The kit serves the `status` and `measure` [page jobs](page-jobs.md); name the job first, and give a pick, a design review or an explanation the form its job needs.
Write a JSON spec, check it with `viz brief <spec.json> --check`, look once, and build the page with `viz brief <spec.json> -o ~/reviews/<YYYY-MM-DD>-<slug>.html`; give its absolute path and `open` it. Never publish it as a claude.ai artifact.
A one-fact answer stays a sentence.

## The bar and the last three lessons

The bar is the last `rating` in [the record](#decisions-feedback-and-ratings). Read it, and the feedback that came with it, before you start; the page you write has to beat it.

1. A headline that filled a third of the first screen pushed the answer and the decisions out of it. The thesis is one sentence of at most 110 characters, and the kit refuses a longer one.
2. Decisions at the bottom were missed. The kit draws them beside the answer, wherever the spec puts them.
3. Eleven open sections of equal weight had no main picture. The first section is that picture, and the rest fold to one finding and one number each.

Replace the oldest lesson when a rating or a comment teaches a new one.

Draw every comparison, series, breakdown, distribution and timeline as a chart block; keep `table` for values a reader looks up, and cut the prose a chart already says.
The page hook ([page_split.py](../../../hooks/page_split.py)) owns the prose ceiling and chart floor, refuses a page Write past either with its measured split, and stamps the split on every page.

Start from [the example spec](../assets/brief-example.json), which uses every block.
The renderer is [brief-kit.html](../assets/brief-kit.html); extend it there instead of hand-writing charts in a page.
`viz brief` attaches each chart's computed model and fills the renderer, so a spec pasted into the renderer by hand draws empty charts; a top-level `description` becomes the page's description.
The page reads in this order: the answer and its decisions, the first section open as the main picture, then each other section as a closed row. `wide` pages keep every section open.
It draws each chart at its panel's real width, so labels stay legible on a phone, and takes every color from a theme token, so both themes read.

## Spec

Top level: `title` (a name, two to four words), `eyebrow` (window, owner, freshness), `thesis` (the answer in one sentence of at most 110 characters, drawn as the title), optional `thesisAlert` (its sharpest consequence), `decision` (the call the brief makes, in one plain sentence), `dek`, `hill` (`metric`, `baseline`, `now`, `target`, `owner`), `stats` (`v`, `l`, `tone` of `bad`/`ok`/`warn`), `learned` (each a mistake, its durable fix with its PR, and its status, as plain text: strings, or `text` with a status `tone`), `sections`, `method`, `caveats`.
A page that lives on a screen (a wall) may also set `theme` (`dark` or `light`), `wide` (the full window width instead of one reading column) and `refresh` (seconds until it reloads itself).

Each section has `key`, `title`, `lede` and `blocks`, an optional `value` (the one number shown on its closed row) and an optional `id`.
A section title states the finding ("Card payments held while Apple Pay fell"), because it is often all that is read.
When the subject is a path that work, money or a request takes, make the first section a `flow`: a stop with a `section` opens the section of that `id` in place.
Status tones are `good`, `warn`, `serious`, `crit`, `blind` (no signal) and `accent`; tiles and stats color their numbers with `bad`, `ok` or `warn`.

| Block | Shows | Fields |
|---|---|---|
| `flow` | a path of 2 to 6 stops, with the blocked ones filled | `items[]`: `title`, `value`, `text`, `flag` (such as "Runs out first"), `tone`, `icon` (`person`, `folder`, `test`, `ship`, `group`, `clock`, `money`, `server`; else its number), `section` (the `id` it opens) |
| `board` | open problems, worst first | `rows[]`: `tone`, `chip`, `when`, `title`, `text`, `owner`, `next` |
| `tiles` | scorecard against tiers | `items[]`: `name`, `value`, `unit`, `tiers[]`, `on` (index), `fine`, `tone` |
| `grouped` | several series per category, against a target | `rows[]`: `label`, optional `note` (such as `n=7`), one cell per series: a number, `null`, or a ratio `"33/36"`; `series[]` (`key`, `label`, at most 3), `unit`, `target`, `targetLabel`, `labels` (`all` or `none`) |
| `hbars` | ranked categories | `rows[]`: `[label, value, inner?, tip?]`, `hot[]`, `unit` or `suffix`, `total` (the whole they are parts of), `target`, `max` |
| `stack` | parts of one whole | `parts[]`: `[label, value, tone]` or `{label, value, group}`, `unit`, `total` |
| `waterfall` | where a span of time went | `rows[]`: `label`, `value`, `group`, `tone`; `unit: "m"`, `start` and `end` (`HH:MM`) |
| `strip` | pass or fail on a time axis | `rows[]`: `t`, `status` (`ok`, `fail`, `warn`, `skip`, `null` for no report), `note` |
| `events` | an incident timeline with the gap between events | `rows[]`: `t`, `status` (`good`, `bad`, `warn`, `info`), `text` (inline HTML); `columns` |
| `timeline` | incidents with detect, owner, cause and fix marks | `start`, `end`, `now`, `ticks[]`, `lanes[]`: `label`, `segments[]` (`from`, `to`, `tone`, `tip`), `marks[]` (`at`, `shape`), `note` |
| `hist` | a count over ordered buckets | `labels[]`, `values[]`, `every`, `highlightMax`, `hot[]`, `unit`, `note` |
| `dots` | events in time, optional height | `start`, `end`, `ticks[]`, `points[]` (`t`, `y`, `tone`, `tip`), `yMax`, `yUnit`, `legend` |
| `heatmap` | state per row over time | `cols`, `colLabels{}`, `rows[]` (`label`, `sub`, `cells[]` of `state`, `tip`), `marker`, `legend` |
| `steps` | a critical path | `items[]`: `state` (`done`/`wait`/`block`/`you`), `title`, `text`, `when` |
| `table` | comparable rows | `head[]`, `rows[][]` (cells may hold inline HTML) |
| `bets` | ranked improvements | `items[]`: `tag`, `title`, `why`, `build`, `premortem`, `target`, `lead` |
| `decisions` | what only the reader can decide, each with an answer button | `items[]`: `title`, `text`, `rec` (one sentence a Yes approves as it stands), `state` (`needs-yes`, the default, or `doing`) |
| `hills` | one row per hill: trend, position, target, gap, active move, last climb | `rows[]`: `title`, `sub`, `unitTip`, `tone`, `points[]` (`[iso, value, tip]`), `targetValue`, `now`, `unit`, `target`, `gap`, `open` (share of the first gap still open), `move` (`status` of `pending`/`kept`/`failed`/`planned`, `title`, `prediction`, `more`), `since`, `sinceTone` |
| `lines` | values per labelled step, on an axis that includes zero | `labels[]`, `series[]` (`name`, `tone`, `values[]` with `null` gaps, `tips[]`), `yUnit`, `every`, `note` |
| `cols` | side-by-side panels | `cols`, `blocks[]` |
| `text`, `callout` | prose or an emphasized finding | `html` |

## Rules that keep a brief honest

Every number comes from the queried population; name each source, query, window and denominator in `method`.
Give parts their whole: `total` on `hbars` and `stack`, and `start` and `end` on `waterfall`.
Give rates their denominators as ratios, so the page shows `33/36` beside 91.7%.
Give every `timeline`, `dots` and `heatmap` mark a `tip` with its exact value and unit; the model-drawn blocks write their own.
Use `blind` or a `null` status for periods without signal instead of coloring them as failures.
Keep the thesis to what the measurements support, and put projections in bets, labeled as targets, each with a pre-mortem.

## Decisions, feedback and ratings

`viz brief -o` stamps the page with its author ([page_author.py](../../../hooks/page_author.py)), and `open`, a page Write and any script that writes a page do the same.
Where the feedback listener runs, the stamp has a feedback box, a 1 to 10 rating, and buttons on each decision; elsewhere it names the author and how to reach it.
Each note the reader leaves stays on the page with its real state: saved, delivered, read, answered. Answer it with `page-reply <note id> "<what you did>"`; the note names its id.

A decision's `state` says what happens if the reader does nothing:

- `needs-yes`: nothing happens. Use it for anything that cannot be undone, spends money or is reserved to the reader. The page shows **Yes** and **No / change it**.
- `doing`: you have already started, and the work is reversible. The page shows **Stop** and **No / change it**. A page never starts work and never counts down to it.

The answer reaches your session as `[page feedback <id>] <page>` with the decision and recommendation quoted word for word, so write a `rec` that can stand alone as an instruction.
A message that says an automated browser clicked is not the reader's answer.
A hand-written page gets the same buttons on any element with `data-decision="<title>"`, `data-rec="<recommendation>"` and `data-state`.

Ratings are in `~/.local/state/page-author/ratings.jsonl`, one JSON object per line. The last line with a `rating` for a page is its current rating:

```json
{"at": "2026-12-22T20:31:07Z", "page": "/abs/path/page.html", "session": "<author session id>", "name": "<author name>", "rating": 7, "auto": false}
```

`auto` is true when an automated browser clicked; leave those out. Answers are beside it in `answers.jsonl`.
`brief-judge` adds its own score of a page to the same file as `judge` and `of`, with no `rating`, so one file shows whether the two agree.

## Judge the result

Look at the page yourself in light and dark, at 1440 and 390 px wide.
`brief-judge` finds a missing owner, source, baseline or target. It does not predict whether the reader will like the page: checked against the reactions one reader gave to 21 report pages, its rubric ranked them worse than chance. Use its list of gaps, and never report its score as proof that a page is good.

The judge reads the complete embedded JSON and static table rows, including content
a page renders with JavaScript. `--dump-input` shows the exact evidence supplied.
If the complete extracted input exceeds the judge's maintained bound, the command
refuses before inference rather than scoring a truncated report. Narrow the report
into independently reviewable artifacts while preserving the complete source.

```bash
~/.claude/skills/report/scripts/brief-judge brief.html --context "<what the reader asked>"   # add --no-ledger for trial runs
```
