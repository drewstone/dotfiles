# Worked prompts

These are fictional examples. Use the actual project’s names, evidence, constraints and authority.

## One prompt for the person and the lead

The user says “Our imports disappear when I close the tab. Just fix it.” In this example they supplied a recording, a fixture and local edit authority. They want execution.

```text
I want to close the tab after an import is accepted, reopen the app and find the same import with its real progress and one final result. Use the disconnect recording and fixtures/orders.csv. The recording shows that progress vanishes. It doesn't tell us whether the job died.

Trace the accepted job ID across the disconnect. If work is tied to the browser, give the service ownership of its lifetime. If work survives, repair how the client finds and resumes it. You can change both sides locally. Keep old clients working, preserve cancellation and prevent another account from reading the result. Use only synthetic records. No deployment, paid services or external sends.

Run the import, close the tab midstream, reopen and compare IDs, row counts and final state. A second import that happens to succeed is a failure. Exercise cancellation and access from a second test account. Deliver the working change with the reproduction and what you could verify locally.
```

The lead starts with the supplied job ID and the code that owns it. A first trace showing that the job survives immediately narrows the implementation.

## One independent assignment

If the user also called for independent work, the lead can own the repair and send this task to an isolated reviewer with the fixture mounted. Include the real checkout and return channel at dispatch.

```text
Own the consumer reproduction for an accepted CSV import that disappears on tab close. Work in your isolated local checkout with fixtures/orders.csv and the provided disconnect recording. Use the existing local integration harness and synthetic accounts. Write only the reproduction under integration/imports. No production, spending, external calls or product edits.

Capture the accepted ID, close the tab while the import runs, reopen and look up that ID. Show whether it survives, whether rows duplicate, whether cancellation holds and whether another account can see the result. Return the reproduction, command, observed failures and any limits here. I own the repair, integration and final replay.
```

## Stop at a draft

The user says “Rewrite this for an agent. Don't run it. ‘Ship the new worker.’” The prompt can describe release work without authorizing any action in the current conversation.

```text
Release the worker revision I name through the project's approved path once release authority is confirmed. Keep queued jobs and in-flight work intact. Honor required reviews, gates and recovery procedures. Show which revision served a real job, what happened to the queue and which targets remain unverified. If the revision or release authority is missing, identify the missing input before acting.
```
