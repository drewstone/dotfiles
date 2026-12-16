---
name: sharpen
description: Rewrite a prompt or brief to ask for a deeper version of the task, not a bigger one. Use for /sharpen, "rewrite this prompt", or before sending a brief to an agent team.
---

# Sharpen

Deeper means a higher standard for the same outcome: rawer sources, sharper methods and a check outside the author. Bigger means more deliverables; drop any suggestion that only makes the job bigger.
Derived from cursor/plugins pstack sharpen (MIT), after a prompt by Felix Rieseberg.

## Rewrite the prompt

Take the task that follows `/sharpen`, the brief you are about to send, or the latest request in the conversation.
Name the field and the problem's established name first; run [/reframe](../reframe/SKILL.md) when either is unclear. Then answer for that field:

1. What a top practitioner would do here that the prompt does not ask for.
2. The rawest material they would start from, in place of what has already been digested.
3. The specific methods and tools they would use.
4. What, other than the author or the agent, would show the result is right, with its pass line.

Write the rewritten prompt in one fenced block in the requester's voice.
It asks the agent to prototype any choice an experiment can settle and to recommend from what it observed, and it leaves product and preference choices that no experiment can settle to the requester.
It carries the goal, [the five lines of the bar](../be-ambitious/SKILL.md#set-the-bar) for a measured target (or the research question and the team's latitude for open research), the source material, the authority and the outside check with its pass line.

When a person asked for the rewrite, stop there; they decide whether to send it. When you are sharpening your own brief or authorized task, carry out the rewritten version.

## Log the run

```bash
skill-run-log /sharpen --target "<task>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The requester sends the rewrite and it climbs a measured target | `/evolve` | the rewritten prompt and its five lines |
| The rewrite exposed terms the requester lacks | `/reframe` | the original description |
