---
name: sales-writing
description: Turn a buying decision into a sales offer, landing page or campaign test. Check buyer evidence, the claim and how to tell if the offer worked.
---

# Sales writing

Derived from [cursor/plugins pstack](https://github.com/cursor/plugins/tree/21fd23b108e61ccfbc99f48a07a3168dbec8e052/harness/pstack/claude-code/skills) experience-first, attack-the-premise and explain-the-number (MIT). The sales applications are original.

## Find the decision

Look for a specific moment when someone has to choose. Who does the work today, what do they use, what changed, and who can approve paying to change it? A public complaint can identify a problem. A buyer committing their own time, data or money tells you more about the offer. Label any assumptions in the private brief.

## Write the offer

Lead with what the buyer will get done. Give them one way to check the claim on a job they recognize. State any material commitment before they make it. Match the next step to the channel and the person who can take it.

For example, a warehouse lead deciding whether to replace a stock spreadsheet might try “Compare last night’s count with your shipping log. Upload two sample files and see which orders explain the difference.” Use this only if the product can actually trace each difference back to an order.

Check [public copy](../../../docs/anti-patterns/copywriting.md) for a seller’s page. Keep internal reasoning and private evidence out of anything meant for a buyer. Drafting gives no authority to send, publish or spend.

## When planning or judging a campaign

Record where the buyer encounters the offer, the action that would justify continuing, the observation window and what would make you stop. Keep that test separate from the copy.

- If nobody eligible saw the offer, check placement and measurement before rewriting it.
- If people try it but never get the promised result, reproduce the failed step.
- If people get the result but never pay or return, revisit who needs it often enough to switch. When several attempts stall at the same point, test the assumption they share.

Count distinct buyers across the steps. Separate sponsored use, staff trials and demonstrations from customer-funded work. If you cannot link a purchase to the campaign, leave attribution unknown.

## Log the run

```bash
skill-run-log /sales-writing --target "<buyer and offer>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /stop
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The evidence changes whether the product is worth pursuing | `/report` | Buyer, substitute, observed actions and competing explanations |
