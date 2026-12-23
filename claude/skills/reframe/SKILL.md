---
name: reframe
description: Find the distinction or term that changes how to solve a problem.
---

# Reframe

Derived from cursor/plugins pstack reframe (MIT).

Use when the user's words point to different problems, the proposed fix assumes a cause, or another field has a method worth borrowing. When the meaning is clear, keep working.

## Start from the material

Anchor the problem in what the user saw and what they want to be possible. Use their actual words, files and code. Separate observation from explanation. Name the competing readings in plain language, and [keep a second one](../../../docs/anti-patterns/ai-agent-work.md#thinking) until something rules it out. What would each make you build? Use the existing artifact or the smallest observation that separates them. Prefer a reversible first step that works under either reading when the answer is still unknown.

“Jobs die when I close the tab” might describe a worker that exits on disconnect or a browser that loses the handle to a running job. Look up the same accepted job ID after disconnect. The distinction changes who must own the fix. Restarting the job could duplicate the user's work.

On `/reframe` alone, give the stronger question, the distinction, the deciding observation and the implication for the design. Inside authorized work, or on “reframe and run”, carry the distinction straight into the brief or implementation. When paired with [/sharpen](../sharpen/SKILL.md), fold it into one prompt. A changed understanding never expands authority. Use the sections below only for `/reframe terms` or a requested terminology brief.

## Name the terms

Rank terms by what they change in the design. For each include

- the term and its meaning in one plain sentence;
- the part of the description it names;
- one real system, paper or standard that uses it that way, with a link you opened and confirmed;
- what it lets the requester ask an agent for.

Cut any term whose source you could not confirm; a plausible citation you did not open is a fabrication.

## Borrow from neighboring fields

When another field solved the same problem, explain what carries over and where the analogy breaks. A method that changes the plan is worth more than a list of synonyms.

## Name the gaps

Surface an overlooked hazard, standard, failure mode, metric or buyer's question when it changes the work.

## Restate

Rewrite the description with the new terms in one fenced block, keeping the requester's goal and scope.
When the task is authorized work, continue with the restated version and use its terms in briefs to agents, searches, designs and commit messages.

The run is done when every kept term has a confirmed source and the restated description names the problem, its parts and its checks in the field's terms.

## Log the run

```bash
skill-run-log /reframe --target "<what was reframed>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

Only when the user authorized the corresponding work, carry the result forward.

| Condition | Next skill | What to pass |
|---|---|---|
| A term opens research that a decision needs | `/report` | the term, its sources and the decision |
| The terms reshape a module, interface or domain model | `/codebase-design` | the terms as domain language for CONTEXT.md |
