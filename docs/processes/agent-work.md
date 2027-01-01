# Agent work process

[Shared defaults](../../claude/AGENTS.md) own the universal rules. This page holds the brief, and what has gone wrong in checkouts, pull requests and on hosts.

## Delegation

Give each worker a complete outcome and expect it finished in one go: design, merge and proof. Do not slice it into small PRs, line quotas or hourly check-ins. Reconcile overlapping scope first. The integrating agent owns delivery and consumer proof.
Message another owner only when something changes their next action, with the evidence and what they should do.

### Brief template

Write it with [/sharpen](../../claude/skills/sharpen/SKILL.md). Omit fields that do not apply. Keep the constraints, and the whole safety block whenever a boundary in it applies.

```text
Outcome:  <the user-visible result, in the requester's words>
Context:  <evidence and prior decisions that affect the design, with links>
Metric:   <when measured, baseline and source → target, with the behavior to preserve>
Scope:    <repo and worktree>; files you own: <...>; out of scope: <...>
Constraints, all binding:
  [ ] no force-push to a shared branch, no `gh pr merge --admin`, no push that skips the hooks, no change to Git identity
  [ ] never print, log or paste a secret; read keys from their vault
  [ ] the repo's gate runs before a deploy, never before a merge
  [ ] no new unit or mock tests; delete one that a new API breaks; prove with integration tests and a live proof
  [ ] gate the fixed commit once; no paired run of the old code
  [ ] <this task's limits: spend, production state, who approves what>
Safety, required when the change can delete data, send bytes off a box, or change a release gate:
  Invariants:   <each law the change must keep, e.g. "no box deleted without a whole-workspace export">
  Do not undo:  <earlier decisions this change must not reverse, each with its link>
  Failures:     <each failure the change must prevent>; one run of the fixed code is the proof
  Review:       opens with `hold` and a comment naming the review and its owner; an independent adversarial review passes before `hold` comes off
Time box: <if set, UTC end; save state and report partial at the limit>
Done when: <observable condition>, proven by <command and output, URL, receipt or SHA>
Report back: <result and evidence, any broken constraint, open risks and owner>
```

## Checkouts and other people's work

Reuse the owning clone and worktree. New Linux checkouts belong under ~/code, worktrees under ~/code/_wt.
Check status, base and owner before editing. Edits or commits you did not make belong to someone: preserve active merges, rebases and dirty detached checkouts.
Delete a branch or worktree only after proving its work is kept or abandoned; ignored files may contain work.
A checkout holds only files its next pull request commits, and a main checkout stays clean on its default branch. Scratch, logs and evidence go to `~/.local/state/agent-work/<repo>/`, the session's scratch directory or /tmp.

## Deliver through GitHub

Use Conventional Commits and the repository's hooks. Pass a multi-line message as a file (`git commit -F`, `--body-file`): an inline `-m` with unbalanced quotes ran message text as shell commands.
One owner carries each PR through review, merge, release and consumer proof. Related outcomes can share a PR.
Before merge, answer each comment and review finding with a fix or the evidence that it does not apply. Read late audits on merged changes and fix forward.
When ready PRs wait on one decision, ask once as soon as the first is ready and name every PR: one such decision held 7 PRs for 22 hours.
Deleting a live path requires independent review and one live proof.
To prove something once, run it and paste the output; do not push a workflow for it, on any branch.
Before claiming completion, check GitHub state and `git rev-list --count HEAD --not --remotes`. Every PR of yours ends merged or closed the same day unless a named hold stands.

## Evidence

Reproduce a defect through the affected user's path. Say whether the evidence is local, published, installed or served.
Unknowns remain unknown: a failed instrument calls for another instrument, and a negative verdict needs a check that could have detected improvement. A live controller proves no progress.
Use [speed evidence](../anti-patterns/speed.md) for performance, [UI evidence](../anti-patterns/ui-evidence.md) for visible changes, the [test-value policy](../../claude/skills/simplify/SKILL.md#retire-low-value-tests) for tests, and the [pattern guides](../anti-patterns/README.md) and [engineering writing](../green-patterns/engineering-writing.md) for text and design.
Default security and data integrity to fail-closed.
A test that maps a remote URL to a local repository with `insteadOf` runs its git with `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`. Otherwise a `pushInsteadOf` in the host's config sends the fixture's push to the real remote.

## Protect the host

For unattended monitoring, use a script with an explicit stop condition. After each exit before that condition, verify the script is re-armed and report any gap in coverage.
Start unattended jobs and watchers through `unattended --name <lane> -- <command>`, with `--watch` for one that only polls. Give I/O heavy jobs their own limit (`rsync --bwlimit`), because the disk schedulers ignore `ionice`.
Run root storage or host experiments in a throwaway VM: fsfreeze, dmsetup, real-disk LVM, mount --move, unshare --mount, mkfs, wipefs, reboot and shutdown. Mount namespaces do not isolate file operations.
Resolve a guard refusal through the supported path, never another shell, interpreter, executable path or guard-disable variable.
