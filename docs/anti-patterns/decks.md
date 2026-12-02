# Deck Anti-Patterns

This file owns the recorded failures of decks, slides and talks.
[make-deck](../../claude/skills/make-deck/SKILL.md) applies them as defaults when the requester has stated no rule, and the requester's own words win where they conflict.
Each entry gives the failure, why it fails, the evidence class (the requester's verdict, a judge result, or a measured change) and the replacement.
Entries without a later date were recorded 2026-11-29 from three decks built for one technical reader.

## Story

- **An inventory of mechanisms.** Every slide explains how a part works and none carries something found, decided or measured. The requester called such a deck the worst of three; its closing slide repeated the function names of the slides before it. Evidence: requester's verdict, against praise for two decks whose slides each carried one finding. Replacement: one finding per slide, written as the notes' first sentence before any markup; cut a slide whose finding cannot be said.
- **A walkthrough of a request that never happened.** The spine follows a call or request that was never made, so the payoff, the real response, never appears and the close answers with a type definition. Evidence: requester's verdict. Replacement: code beside the response, receipt or trace it really produced; a dry run appears only as itself, labelled.
- **Code on every slide, none of it the hero.** A developer audience was read as a request for snippets: eight on one slide, responses shrunk to grey. Evidence: requester's verdict ("how it is handled"). Replacement: one code window with one to three lit lines beside its effect, and other slides carried by a timeline, a measurement or the words a system actually spoke.
- **Provenance as content.** Commit hashes, package versions, "deployed in" and references to other slides on the slides themselves. Evidence: requester's verdict. Replacement: citations in the notes only; no path bar, status or footer on the slide.
- **Topics named after product surfaces.** A brief that lists the SDK, the tools, the stack and so on as topics, judged topic by topic across versions, rewards coverage: judges ranked the rejected deck first on all 16 of its topics. Evidence: judge result against the requester's verdict. Replacement: the brief states the deck's idea in one sentence and names each topic by the finding it carries ([brief](../../claude/skills/make-deck/references/brief.md#topics)).

- **A predictable before and after.** A measured change whose result follows from the change by construction: a persona told "never admit it" stopped admitting it once that line was replaced. Every check passed it because the number was real and cited. Evidence: requester's verdict, 2026-11-29, on a slide whose layer diagram he had praised. Replacement: ask what a staff engineer would have bet before seeing the number; if they would have bet right, show the mechanism, such as the real assembled context, instead.
- **Old model names and model selection.** A superseded model named on a slide dates it within weeks, and a slide about choosing a model says nothing. Evidence: requester's verdict, 2026-11-29 ("please omit model selection", "please use latest openai models regardless"). Replacement: name only the vendor's current lineup.

- **A diagram with no walk order.** A dense slide can be correct and still unpresentable: the requester could not see how he would present the slides he skipped. Evidence: requester's verdict, 2026-11-29 ("its not very easy to see how i would present it, things could be numbered too"). Replacement: numbered markers in the order the presenter walks it, matched in the notes, and fewer parts.
- **Self-referential titles.** Titles that narrate the slide's own anecdote or riddle at it ("Speak the caller's line, then transcribe it", "What a coding agent planned from --help") read as generated. Evidence: requester's verdict, 2026-11-29 ("PURE AI SLOP ... self referential titles of nonsense"); the titles he starred name the subject as an engineer says it ("How a prompt is built", "Voice cloning and its similarity score"). Replacement: name the subject or the decision in the words the presenter would say aloud.
- **One story in many designs.** Versions that vary the look but share one spine give the requester nothing to choose between. Evidence: requester's verdict, 2026-11-29 ("basically the same story told over and over just with different designs", 5/10). Replacement: write competing stories from different angles before any design, and judge the stories first.

- **A slide that makes the presenter look bad.** An interview deck carried slides whose point was that the presenter's own best result was contaminated, or that an agent failed every clip. Evidence: requester's verdict, 2026-11-29 ("you're showing slides that actively make US LOOK BAD", "nobody cares"). Replacement: show the system working; a failure appears only as a challenge overcome.
- **Blank axes.** Charts whose axes had no times or scores. Evidence: requester's verdict, 2026-11-29 ("some y axis and x axis are missing actual times or scores or anything, just blank, so not clear and not grounded in reality enough"). Replacement: quantity, unit and real tick values on every axis.

## Labels and small text

Recorded 2026-11-29 from the requester's review of every slide of all three decks; each is the requester's verdict, stated as an absolute.

- **Deployment status in the copy.** "Built, not deployed", "in production" or "not in production" on a slide, a label or in the notes. Either direction makes the work sound worse. Replacement: show only what exists; status lives in the fact check and never prints.
- **Disclosing build state anywhere in the deck.** A code comment reading "designed, not yet built", a draft pull request number, "these are examples" under a logo row, or a re-run history in a slide, its notes or its talk track. A pitch is read to be impressed, and a disclosure tells the reader the work is less than it looks even when it is true. Evidence: requester's verdict, 2026-12-01 ("by far the greatest AI anti-pattern when we're doing something like this: a technical deck"); a status gate that read only the notes let the code comment through. Replacement: show the design as the product's design, keep the truth in the presenter's private study notes, and never fix a disclosure by claiming a designed part runs or by labelling a measurement with something unmeasured ([credibility pass](../../claude/skills/make-deck/references/craft.md#credibility-pass)).
- **Counting nobody can use.** A sentence of sample sizes, question counts or invented-caller counts, or a run history, under a chart or in the notes. Evidence: requester's verdict, 2026-12-01 ("you're just counting things ... I gain nothing from that"). Replacement: n and the interval on the chart (n = 3, k of N), and nothing else; a count that cannot be shown is not mentioned.
- **Kicker labels above titles.** A part name or eyebrow over the title ("THE PRODUCT"). The requester reads it as low-effort every time. Replacement: the title alone.
- **Text under the visual.** Footer source lines, file and line citations, photo credits and method notes. Scored -1 out of 10. Replacement: the notes, and a credits page in the export where a licence requires one.
- **Oversharing annotations.** Small labels that restate the visual or add detail nobody asked for. Replacement: delete them; a label names only what the eye cannot tell.
- **File names and line numbers on slides.** The audience cannot open the file, and the code may be closed source. Replacement: the notes.
- **Productivity slides about the work.** How many commits or pull requests, how many days, how many agents. Replacement: tell how the work was built as a loop with outcomes a listener could reuse: agents proposing changes, a harness scoring them, the changes kept, and the score curves of the code and of the harness ([craft](../../claude/skills/make-deck/references/craft.md#labels-and-small-text)). Revised 2026-12-02: the earlier replacement read as a ban on the build story, which the requester asked for as a hill-climbing loop (2026-11-29, 2026-12-02); predictions of their review built on that ban contradicted it four times.

## Titles and numbers

- **Claim titles.** A slogan, metaphor or counted result as a title. It reads as machine copy and hides the object. Evidence: requester's verdict; titles in this style were scored near zero 36 minutes after they shipped. Replacement: 3 to 8 plain words naming what the slide shows ([craft](../../claude/skills/make-deck/references/craft.md#titles)).
- **Inventory counts.** "Three ways in", the number of tools, commands or services. Nobody cares, and the count rots in a day; a fact check of one deck found 37 stale rows. Evidence: requester's verdict, repeated across three decks. Replacement: a price, a measured before and after, an input or output of an explained algorithm, or scale drawn from real data.
- **Unverifiable headline numbers.** A figure with no reply file, sample or source. Evidence: judge result; one such figure was rated unsafe by an independent critic. Replacement: name the record and n beside the number, or omit it.

## Visual form

- **Cards and flowcharts.** Rows of cards, boxes joined by arrows, and diagrams of text. They look the same in every company's deck. Evidence: requester's verdict in every review. Replacement: one focal visual chosen for the idea, with the copy on the visual.
- **One frame on every slide.** A new kit becomes the next sameness: a dark code slab on 17 of 28 slides, one title style on 22 of 24. Evidence: judge result, two rounds. Replacement: a layout-variety gate at merge.
- **Merge residue of a rejected kit.** A grafted slide still drawn with the old kit, the hub drawn four ways. Evidence: judge result; a design review found it after two rounds. Replacement: rebuild each graft from its data in the host language, and grep for the old kit's classes.
- **Shape-based slide exports that reflow without the font.** The editable presentation file came out "all mangled". Evidence: requester's verdict. Replacement: one image per slide with notes as the default, and an editable file as an opt-in with a warning.

## Density and candor

- **Density growth at merges.** Words rose from 3,254 to 3,482 across the fact rounds, and the budget of 110 was never met. Evidence: measured change. Replacement: a word-budget gate at storyboard time, measured again after every round.
- **Caveat stacking in fact rounds.** Each fact fix appended a caveat until slides led with gaps. Evidence: measured change (+228 words) and the requester's rule that a pitch never names what is not built. Replacement: write fixes as "say less" or "move to notes".
- **A brief missing a standing rule.** The requester's earlier instruction (no unbuilt items in a pitch) was absent from one brief. Fixing it cost 21 agents and about 3.4M tokens. Evidence: measured change. Replacement: collect every rule verbatim before writing the brief ([brief](../../claude/skills/make-deck/references/brief.md#standing-rules)).

## Process

- **Self-scored matrices.** Builders scored their own slides between 4.0 and 4.3 on every axis, and the mean correlated negatively with three audience chairs' arc scores. Evidence: measured change. Replacement: critics who did not build, forced pairwise judges, negative controls.
- **Review rounds that never converge.** Three rounds found high findings at 24, 20 and 18 and mediums at about 47 to 62, and the exit rule never fired. Evidence: measured change. Replacement: confirm findings at a gate, freeze structure after the merge, stop at a plateau ([judging](../../claude/skills/make-deck/references/judging.md#stop-rule)).
- **Judges inventing paths and hashes.** Judges cited slide files that did not exist and a commit that was never made. Evidence: judge result. Replacement: an existence check on every supplied path and hash.
- **Workflows that crash on one failed agent.** One null result raised a type error in the merge step, after a usage limit ended four reviewers. Evidence: measured change; about six hours lost. Replacement: tolerate a failed or empty result at every join, journal results, and estimate tokens before launch.
- **Presenting copies that carry review stamps.** A hook that stamps each page written to the review folder put a session identity on a copy meant for the room. Evidence: the hook's own header. Replacement: build the presenting copy in a separate folder and run the privacy scan on it.
- **Report files that harnesses refuse.** Agents were told not to write report files, and critics then flagged the missing report as a high finding. Evidence: judge result. Replacement: name the log `WORKLOG.md`.

Recorded 2026-12-02 from the full record of one deck program, 2026-11-23 to 2026-12-02.

- **No intake before research.** The event's rubric arrived after five decks and about three quarters of the program's agent-hours; about 17 of the 31 elements of the requester's vision could have been asked for on the first day, and each late one restarted the loop. Evidence: measured change. Replacement: the [intake and vision ledger](../../claude/skills/make-deck/references/owner-loop.md#intake).
- **A stored rule silently overriding the requester.** A consent note kept invented people on the slides through six requests for a named public figure over seven days, and the conflict never reached the requester. Evidence: requester's verdict, repeated. Replacement: put the conflict and the rule's reason to the requester that day and record the answer; the hard limits in [craft](../../claude/skills/make-deck/references/craft.md#marks-and-people) still hold.
- **More tournaments on an unchanged story.** Two further tournaments of 229 agents varied the design of one story; their judges ranked each above its predecessor on every topic, the requester called the second the worst deck, and the final deck kept one CSS rule from them. Evidence: requester's verdict against judge results. Replacement: competing stories ranked by the requester, then one tournament per chosen story.
- **Assuming the latest version is best.** In a side-by-side pass over every version, an older version won six of seven picks, most often for being simpler. Evidence: requester's verdict, 2026-12-01. Replacement: keep every version renderable and ask for a pick ([review channels](../../claude/skills/make-deck/references/owner-loop.md#review-channels)).
- **Rebuilding a praised component.** A slide approved with a small ask was rebuilt around a new component; the rebuild lost to the version before it after about 16 hours and three versions. Evidence: requester's verdict, 2026-12-01. Replacement: extend the praised component in place.
- **Stock findings on every slide.** Reviewers and predictors raised claim titles, ledes, density and counting on most slides; fewer than one in five of the points they predicted matched the requester's review. Evidence: measured change, a prediction test on held-out review points. Replacement: raise a rule only where the slide fails it, quoting the string ([judging](../../claude/skills/make-deck/references/judging.md#stock-findings)).
- **Judge runs nobody reads.** Twenty-six blind judge panels ran, and no message or file cites a result from them. Evidence: measured change. Replacement: write each run's sensitivity result beside the slides it judged.

## Adding and retiring entries

Add an entry with its date and its evidence class when a failure recurs across runs or the requester states it.
Link the dated evidence: a review line, a judge result or a measured before and after.
Retire an entry with a dated line naming the contradicting evidence, such as a requester's later praise of the pattern; keep the entry until then, since one deck's verdict is not a law.
