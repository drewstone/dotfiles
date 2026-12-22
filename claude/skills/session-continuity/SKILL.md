---
name: session-continuity
description: Preserve a long task across context, process, provider or machine changes, write a handoff with checked state and next actions, or close a session down: settle each workstream and clean up what it started.
---

# Session continuity

An excellent handoff lets a fresh session take the next action within a minute, with the goal, the bar it was climbing toward and every needed identity checked, not remembered.
The active objective, its target and existing authorization survive until their completion or stop conditions apply.
An excellent close leaves a future reader nothing to rediscover: every workstream is finished, closed with its reason, accepted by an owner or filed, and nothing the session started still runs.

## Resume from the next action

Read the current brief and the latest user correction, and identify the next executable action and its completion check.
Recheck the state that action depends on: checkout and base before editing, current owner and target before a shared write, terminal receipt before consuming a run's output.
Reuse unaffected proof, widening inspection only when records are missing, contradictory or invalidated, then continue.

## Capture a handoff

Update the existing brief at a handoff or material state change, next action first; replace stale status while keeping its predecessor as history, and link supporting records rather than copying them.
With no existing brief, write the handoff to the OS temporary directory, tailored to what the next session will do and the skills it should load, with keys, passwords and personal data redacted.

- Next action, completion check, and exact blocker if any.
- Objective, the bar (best known result, our number, target), user corrections, authority, resource bounds and open choices.
- Checkout, revision, PR, uncommitted files, artifacts, proof and actual adoption state.
- For active execution: owner, run identity, authoritative status, account binding and supported recovery action.
- For cross-machine delivery: origin machine and native thread or session from receipts, with native and Runtime identities kept distinct; missing values stay unknown, and provenance grants no authority.

## Close a session down

When the owner ends a session, or what remains is not worth a successor, settle each workstream instead of handing all of it forward.
A handoff costs every later reader, so closing is often the best ending; offer it whenever you are asked how a session should end.

1. List the workstreams from live sources, not the transcript: open pull requests and branches, running and queued jobs, watchers and scheduled wakeups, worktrees, scratch hosts and sandboxes, and messages still awaiting an answer.
2. Give each one ending, checked against its live state:
   - **Done**: merged or served and verified; nothing carries forward.
   - **Closed**: superseded, lapsed, or worth less than resuming it costs; close it where the next reader looks (the pull request, issue or lane) with a one-line verdict and its evidence.
   - **Handed**: a named owner acknowledged it, with its next action and completion check.
   - **Filed**: work still worth doing with no owner goes into one issue for the session, an entry per item with its state, evidence link and next action.
3. Clean up what the session created: stop its jobs, watchers and wakeups, cancel queued checks nothing needs, remove each worktree whose files are committed and whose branch is merged or recorded, and retire scratch hosts and sandboxes through their platform.
   Before removing anything, read its state; keep or file what holds unmerged commits, uncommitted files or a live process, and send another owner's work to that owner.
4. Report each workstream with its ending, what was removed, and the issue or handoff link.

The close is complete when every workstream has an ending and nothing the session started still runs or holds storage, except what a handed or filed item needs.

## Preserve useful work

Keep required artifacts, tool sources, dependency identities and build instructions in durable workspace storage, and for a storage or machine move snapshot parent and worker traces with sizes and hashes.

## Recover missing execution

Reconcile recovered claims with current commits, live identities and task ownership; an old transcript or restored terminal does not establish a running worker.
Use Runtime's maintained recovery path for Runtime-owned assignments, resume a native session only when that harness owns the task and its resume contract permits it, reconcile an uncertain admission before issuing replacement work, and give a new experiment or changed profile an immutable successor.
When restoring a fleet, recover one worker first and verify it executes and uses a retained artifact before restoring authorized concurrency.

## Log the run

```bash
skill-run-log /session-continuity --target "<active goal>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| A research run needs recovery or a successor | `/operate` | The checked brief and execution owner's records |
| Two valid next actions compete | `/report` | The brief, active objective, and evidence for each action |
| A completion claim remains unproved | `/verify` | The claim and its consumer check |
| Repeated continuity failures need assessment | `/reflect` | The handoffs and retained evidence |
| Closing left mixed branches that must become pull requests | `/finalize` | The branch list and each one's intended ending |
