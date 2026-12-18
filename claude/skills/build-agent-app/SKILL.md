---
name: build-agent-app
description: Build, customize or migrate an agent app on shared components. Turn its user journey into a repeatable evaluation and recorded demo.
---

# Build Agent App

An excellent agent product does the user's whole job end to end, measurably better than the best tool they could use instead, and every write, charge and message it makes is one the user authorized.

## Set the bar

Before building, [set the bar](../be-ambitious/SKILL.md#set-the-bar): the best product or published system that does this job today with its source, the user's current number (time per task, share solved, quality on a test set), the target that beats it, and the customer-like journey that will show it.
When the target needs a capability the platform lacks (a connector, memory, better retrieval or planning), build it in its owning package as part of the work.

## Start with the handoff

Work through one representative request. Who starts it, what can they see, what does the agent do, and who acts on the saved result? Which new fact should change the next question or decision? Which fact must stay private? Resolve these from the product, its users' corrections and existing examples before asking.

For example, a reviewer sends back a disputed invoice. The supplier reopens it on a phone and attaches the corrected bill. The reviewer sees the changed line, can still open the original and can approve the correction once.

## Find the right implementation

Trace that path through the existing product and the platform's closest runnable example. Check installed exports and types. Reuse components, state transitions and the journey recorder. Extend the owner when multiple apps would need the same behavior. Keep domain rules, access, persistence and billing in the product.

For UI work, open the design system and [use the product design procedure](../product-design/SKILL.md) before choosing a layout. Customize the composition around the work each person recognizes, using the shared controls and the product's theme. A supplier needs a receipt. A reviewer needs the change beside its source.

- For a new product, use the current scaffolder when it supports the runtime and deployment target, installing only modules the flow needs.
- For infrastructure replacement, read [migration](references/migration.md) before choosing what to retain or delete.
- For connectors, grants, approvals or webhooks, read [tool integrations](references/integrations.md) first.
- For embedded apps, read [embedded app continuity](references/embedded-apps.md) before changing previews, storage or model switching.

## Build the complete flow

Drive the first request through the product before building out the rest. Give each role a separate session. Interrupt the work after a consequential step, resume from a fresh session, and verify the saved result and the next permitted action. Check denial, cancellation, retry and usage where they apply.

Preserve these invariants:

- Structured actions use validated tools; prose does not authorize writes.
- Side effects require user authorization or stored product policy.
- Credentials stay server-side and are redacted before export.
- Retries do not duplicate product writes or charges.
- Browser events do not establish completion or billable usage.
- Tenant, user, execution, and billing identities remain distinct.

## Verify the product

Use one scenario for the [recorded journey](../prove-journeys/SKILL.md) and [evaluation](../eval-engineering/SKILL.md). Drive the real controls. Check the persisted effect independently and reopen it as the recipient. A skipped send, stale revision or duplicate effect must fail the run. Label simulated steps in the recording and score. They prove only the parts actually exercised.

Check changed routes on desktop and phone, including loading, failure, retry and permission denial. Verify a saved setting, published profile or delivered message through its consumer on the served version before claiming it works live.

Use a failed step or user correction as a regression case. Fix the implementation or workspace context and rerun the scenario alongside a comparable control in fresh sessions. Record what changed, how it measured against the target and which evidence is still missing.

## Log the run

```bash
skill-run-log /build-agent-app --target "<target>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The journey reveals failures worth comparing across variants | `/eval-engineering` | the failed step, control and outcome check |
| Changed auth, billing or tenant boundaries need adversarial proof | `/harden` | the boundaries and invariants |
| The changed UI needs broader interaction or responsive coverage | `/product-design` | the flows and states |
| Every product flow must be proven by recorded real use | `/prove-journeys` | the flow list and test identities |
