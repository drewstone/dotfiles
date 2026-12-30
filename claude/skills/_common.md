# Skill authoring

Read this when creating or changing a skill in this repository.
It is author guidance, not an automatically loaded skill.
Shared session behavior belongs in [AGENTS.md](../AGENTS.md).

## What earns a place

A skill holds what the agent cannot work out: our decisions, our systems, the owner's taste, an exact procedure for a fragile step. Current models already know how to test, design a module, split work or check it, and text that tells them how can make the result worse: of 98 public coding skills, 92 made no significant difference; the few that helped supplied a step the agent would have skipped, and the harmful ones pulled it onto their own template ([SWE-Skills-Bench](https://arxiv.org/abs/2603.15401)).

- Before adding or keeping general advice, run the same real tasks with and without it and compare the finished work blind. Without a gain, delete it.
- State the goal, the constraints and their reasons. Number steps only where the order matters.
- Write no instruction to double-check or log. Prefer a hook or script for anything that must happen every time ([Anthropic's rules for current models](https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models)).
- How to run and drive one product belongs in that product's own skill; [/drive-app](drive-app/SKILL.md) writes it.

## Structure

Keep the purpose, applicability, essential constraints, decision points, and completion criteria in `SKILL.md`.
State each requirement once.
Delete repeated policy, unsupported quotas, and instructions that do not affect a useful decision.
Keep a short procedure together when every invocation needs it.

Move substantial detail used by only some tasks into a named reference.
At the decision point, link that file and state when to read it and what it provides.
Keep the constraint that selects the branch visible in the main file.
A reference expands that branch; it does not introduce a competing procedure or widen the task.
Read and update callers before deleting or moving a reference.

Descriptions identify the capability and the user request it serves.
Keep them concise and distinguish nearby skills without copying a catalog of peers.
Preserve existing invocation settings unless the user requests a change.

## Current sources

Skills own durable decisions; the project that implements a capability owns its commands, APIs, models, and deployment facts.
Link the maintained source or identify the relevant project file at the point it is needed.
Read the relevant current exports, command help, or official documentation before relying on a changing fact.
For new work, use the current supported path.
For an existing project, check the path it actually runs before applying an upstream change.
Reuse that check within the task unless the dependency, source, or claim changes.
Keep revisions in experiment evidence when needed to reproduce a result; avoid routine version inventories in skill instructions.

## Ambition and boundaries

A skill names the outcome it serves. For a measured improvement, [set the bar](be-ambitious/SKILL.md#set-the-bar). For open research, state the question and the decisions a team owns.
Revisit the design when a check reveals an unmet goal. Stop when the requested behavior holds and required evidence is in hand.
The task is the outcome and the whole class of defect behind it ([AGENTS.md](../AGENTS.md) rule 1); write a limit as the authority it protects (spending, production changes, another owner's work, an approval the owner reserves), never as "within scope".
Choose parallel work from dependencies, risk, and available resources rather than a fixed number of workers.
Keep meaningful security and data-integrity constraints explicit.
A concrete failure needs a concrete check; an anecdote does not establish a universal threshold.

A skill may call a specific technique inline. Name another skill only at the point in the work that needs it. End without a list of next skills; the catalog already lists every skill.
A guard whose purpose is to validate a prerequisite may run before the guarded action.
Use `skills` to discover installed capabilities; do not maintain another full inventory.

## State and evidence

Use the project's existing records when resuming work.
Read the current task, recent results, and unresolved decisions relevant to that work.
Do not create a research-state directory for an unrelated small task.

When a skill needs new durable records and no project convention exists, use `.agent/`.
Use [the experiment schema](evolve/schema.md) when writing experiment rows consumed by these skills.
Keep decisions in append-only logs and link raw evidence instead of copying it.
Preserve interrupted work before context replacement and continue the authorized task.

Existing `.evolve/` records remain valid.
Migration is optional: check tracked files, compare collisions, and verify every source record survives before removing originals.
`git mv .evolve .agent` nests the source when the destination exists; it does not reject that collision.
