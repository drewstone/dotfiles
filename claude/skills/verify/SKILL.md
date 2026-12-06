---
name: verify
description: Verify local or PR behavior and report what the evidence covers.
---

# Verify

Identify the claim, revision, base and requested outcome. Inspect the full relevant diff, including staged and unstaged work, for changed behavior, exposed credentials and debug artifacts.

Use the [test-value policy](../simplify/SKILL.md#retire-low-value-tests) to choose a check that would fail if the claim were false. Run required checks where the repository specifies. Collect each exit status.

Check the actual consumer boundary. When the artifact has no test runner, use an appropriate structural, link or behavior check and state its limits. Keep a report-only request read-only.

Report the revision, evidence and uncovered behavior. Mark each check PASS, FAIL, UNCHECKED or N/A. For improvement claims, compare with the baseline. Deployment requires its own authority.

## Log the run

```bash
skill-run-log /verify --target "<what this run targeted>" --verdict <PASS|FAIL|PARTIAL|BLOCKED> [--pr <PR URL>] --next /<next-skill-or-stop>
```

## Then consider

Pass an unexplained failure and its reproduction to `/diagnose`. For a requested improvement that merely matches the baseline, use `/be-ambitious` to establish the next target.
