---
name: multi-pursue
description: Integrate independent design tracks or compare rival implementations.
---

# Multi-pursue

Use `/multi-pursue integrate` for outcomes that all need to ship and `/multi-pursue compare` for different ways to solve the same problem. Infer the mode from the requested result. Keep tightly coupled work with one [/pursue](../pursue/SKILL.md) owner. Use a deterministic edit for a repeated transformation.

## Decide what is shared

One lead owns the outcome, common contracts, shared files and integration. Reuse the existing brief, owners and completed artifacts. Make the constraint, baseline, evidence, limits, prior failures and acceptance decision clear. Only split work when the result justifies the cost of coordination. Keep spending and concurrency within the total authorization, including the lead's work.

Give each real, authorized worker a complete [assignment](../../../docs/processes/agent-work.md#brief-template), an isolated workspace or disjoint write scope, and a way to return the artifact. Queue work that cannot fit. When running locally, label sequential attempts honestly. Never invent independent judgments.

## Integrate independent changes

Agree on the interface and failure behavior before parallel writes. Start dependent work as soon as its input is usable. Inspect each return, resolve contract conflicts, combine in dependency order and exercise the interactions. Keep successful work if another track fails. Recover only the failed part with corrected inputs. Name any remaining blocker per outcome.

For example, one worker makes the server keep a receipt for each turn within a chat. Another restores the chat, turn ID and original message on reconnect. The integrator drops the reply just after acceptance, then checks that the client finds a receipt for that exact message and the turn runs once. Reusing the turn ID in a new chat could run it twice.

## Compare alternatives

Give each contender the same problem, starting revision, workload, resource ceiling and rejection criteria. Isolate proposals to preserve independent ideas. Include the unchanged baseline. Agree in advance what result would justify switching, including correctness, maintainability, operating cost and regressions that disqualify a design. Stop a losing path when even its best case cannot win.

Compare the actual artifacts under matched conditions. Include failed attempts, uncertainty, coordination cost and tradeoffs that resist one score. If solutions differ, test the assumption that separates them. Keep the current design when none earns replacement. Treat a combination as a new candidate and test the combined behavior before accepting it.

Use [variant state](../evolve/references/variant-state.md) for stored variants. For a controlled comparison of agent organizations, apply the [/eval-engineering](../eval-engineering/SKILL.md) pre-spend check and [comparison protocol](../evolve/references/arena.md).

## Deliver once

The lead checks the integrated artifact, resolves findings and ships through the authorized path. For a comparison-only request, deliver the evidence and recommendation without promotion. Preserve decisions and resumable artifacts in the existing task record.
