# Semantic judges

Read this when an evaluation needs a model judge, and before building or changing one.

## Design the judgment

Use a model judge only for a semantic property code cannot decide, such as usefulness or faithfulness; a semantic score never overrides a deterministic failure.
State the judged artifact, the decision it controls, the allowed evidence, and the cost of false passes and false failures.

| Need | Judgment |
|---|---|
| Requirements met | Classification by named criteria |
| Preference between outputs | Pairwise comparison with randomized order |
| Source support | Claim-level support classification |
| Explanation of a multi-turn failure | Turn or outcome classification from recorded evidence |

Use separate dimensions only when they affect a decision, and avoid an unanchored quality score.
Label real acceptable, unacceptable and borderline examples from feedback, incidents, domain references and prior runs independently of the judge, with qualified human labels for consequential judgments, and keep disagreements.
Give the judge the evidence each criterion needs; never infer file changes, tool effects, citation support or execution success from the target's own assertions.
Require a structured decision, criterion results, evidence references, a short reason and an explicit cannot-judge outcome.

## Build it safely

- Delimit untrusted target content as data and test attempts to influence the judge.
- Limit input and reference sizes without silently dropping required evidence.
- Close the judge's own search, and prove it: ask it to search and compare the token count with a plain question. A judge that looks up a piece reads its fame, not its text.
  `grok` 1.0.122 keeps X search on despite `--tools ""`, `--disable-web-search` and `--disallowed-tools`; only `GROK_BACKEND_SEARCH=0` closes it. Same request with the first two flags, 1 January 2027: 47,043 tokens and a named post without the variable, 21,099 and no result with it. It also takes over Claude's and Cursor's tool servers, hooks, rules and skills: set `GROK_{CLAUDE,CURSOR}_{MCPS,HOOKS,RULES,SKILLS,AGENTS}_ENABLED=0` and `GROK_MANAGED_MCPS_ENABLED=0`. Measured on a two-letter prompt: 7 processes and 11,763 tokens before, 1 process and 5,688 tokens after.
  For `codex exec` pass `--web-search disabled --ignore-user-config --json` and drop any answer whose events show a tool.
- Show both texts of a pair at the same length. Two judges on 54 public pairs were right in 65% with whole texts and 76% with both cut to 900 words; where the better piece was the shorter one, 50% and then 67%. On 54 fresh pairs the same cut gave 69%.
- Remove secrets before model calls and persistence.
- Validate structured output; malformed or missing results cannot pass.
- Record the model and provider identity, prompt, input digest, evidence, raw and parsed results, errors, latency, tokens and cost, and reuse a cached judgment only when the input, evidence and judging configuration match.

Readiness depends on the decision's recorded error tolerance and required integrity checks, not a universal agreement percentage.

## Calibrate a semantic judge

Use this procedure when creating a judge or changing its decision, evidence, prompt, or model.
Keep calibration examples separate from the cases used for final comparison.

### Assemble labeled cases

Include acceptable examples, realistic fluent failures, borderline cases, missing evidence, irrelevant evidence, and target text that tries to instruct the judge.
For pairwise judgment, test both input orders without revealing the intended winner.
For claim support, include unsupported and contradicted claims as well as supported ones.
For trace judgment, include cases where narrated actions disagree with observed effects.

Record label sources, disagreements, and adjudication.
Do not use the proposed judge as its own reference labeler.
Set tolerable error types and the decision boundary before tuning.

### Exercise the actual path

Run the same input preparation, prompt construction, model call, parser, and decision logic used by the product or evaluation.
Check that omitted evidence produces cannot-judge or failure, rather than a default pass.
Inspect raw outputs as well as parsed decisions so parser failures cannot masquerade as model judgments.

| Judgment | Measurements to inspect |
|---|---|
| Classification | Confusion counts for each class, false-pass and false-fail rates, denominators, and cannot-judge outcomes |
| Pairwise preference | Agreement with independent labels, ties, and changes under order reversal |
| Claim support | Per-claim support errors and whether cited evidence supports the classification |
| Trace analysis | Agreement on the event and cause, including missing or contradictory execution evidence |

Measure repeated-run disagreement when judging variability could change the decision.
Choose additional repeats or independent judges from that evidence and the error cost.
Do not add judges simply to meet a quota.

Repair the cause of disagreement: labels, ambiguous criteria, missing evidence, prompt behavior, or parsing.
Confirm the correction on cases not used for that repair.
If no judge meets the required tolerance, report the unsupported decision scope rather than relaxing it after seeing results.

Retain all calibration outcomes and the exact command so later drift can be compared with the same evidence.
