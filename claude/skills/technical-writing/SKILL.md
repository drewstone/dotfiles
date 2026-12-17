---
name: technical-writing
description: Write or review developer guides, API introductions and quickstarts so a newcomer can choose the feature and verify a first result.
---

# Technical writing

Derived from [cursor/plugins pstack](https://github.com/cursor/plugins/tree/21fd23b108e61ccfbc99f48a07a3168dbec8e052/harness/pstack/claude-code/skills) technical-writing and teach (MIT).

## What can the reader do after this page?

Start at the point where a reader lands, including a link straight to the example. For an introduction, say what the feature does, when someone needs it and what they still have to do themselves. Define each unfamiliar role through its action. For a reference, put the lookup first and link to that explanation.

For example, “A queue holds jobs until a worker can run them. A worker is a process that takes a job, does the work and reports the result. Put a slow export in a queue so the customer can leave the page while the file is being built.”

## Follow one example all the way through

Choose a problem where the feature makes a visible difference. An export guide should show where to collect the file. A job ID proves only that the service accepted a request.

- Tell readers about access, cost and side effects before the step that needs them. Use the permissions a new reader can actually obtain.
- Make each supported language solve the same problem with the same input. Keep the expected result beside the example. Move alternate configurations to links.
- Explain how to recognize an incomplete result and what to do next. If retrying could repeat work or incur another charge, show how to check the first request.

Follow the published instructions from a clean start using the supported version. Check links, commands and the result against the running product where authorized. Distinguish a sample from captured output. Tell the requester which steps you could verify.

Cover the code. Can the reader explain why they need this and predict the result? Now follow just the steps. Can they tell whether the work finished?

## Log the run

```bash
skill-run-log /technical-writing --target "<guide or example>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /stop
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The documented steps fail in the product | `/diagnose` | First failing step, prerequisites and observed result |
