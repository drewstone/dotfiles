# Page jobs

A page does one job for one reader. Read the ask that prompted it, name the job, and declare it in the page head as `<meta name="page-job" content="<job>">`.
Build the form that job needs, never the form of the last page you wrote: a copied page answers the last question.

| Job | The reader asked | The page is | Success is the reader's next move |
|---|---|---|---|
| `status` | where are we, is it done, when | What changed since the reader last looked: shipped (with the served link), moving (with an estimate), stuck (with the cause), and at most three items that need the reader, each with the exact call. Under 300 words; one product per view. | no follow-up asking for status |
| `pick` | A or B, which looks better | The options side by side at full size, each with a control whose choice is saved where the author reads it. | the picks arrive |
| `decide` | what should we do | The options, the tradeoff, a recommendation, and the cost and path to reverse it; the brief kit's `decisions` block. | a decision |
| `explain` | how does it work, why did it happen | The mechanism in plain spoken words, as if said aloud, with one diagram of the real mechanism and each term defined where it first appears. | no follow-up saying it is still unclear |
| `verify` | are you sure, is this right | Each claim beside its source, the check run on it, the result, and what would prove it wrong, linked to the raw record. | no follow-up doubting the claim |
| `show` | show me, where is the proof | The work itself, large: screenshots, video, the live link, before and after, one line each. | a reaction to the work |
| `research` | what did we find | The finding's story sized to its impact, with the artifact (paper, proof, data) and how it was found. | the reader raises the bar or shares it |
| `measure` | how fast, how good, against what | The [brief kit](brief-kit.md): baseline, now, target, charts. | the next move is named |

The page hook ([page_split.py](../../../hooks/page_split.py)) owns the limits: every page has a prose ceiling, and a `status` or `measure` page with numbers, or a page that names no job, has a chart floor.
A bar chart does not make a pick, a design review or an explanation clearer, so those jobs owe no floor.

Why one form per question fails: a fixed rubric or format pulls every output toward one look (Anthropic, [harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps)), and "choosing a single approach for an entire product is the most common mistake" (LangChain, [generative UI overview](https://docs.langchain.com/oss/python/langchain/frontend/generative-ui-overview)).
