---
name: reframe
description: Find the distinction or term that changes how to solve a problem.
---

# Reframe

Derived from cursor/plugins pstack reframe (MIT).

Use when the user's words point to different problems, the proposed fix assumes a cause, or another field has a method worth borrowing. When the meaning is clear, keep working.

## Find the consequential distinction

Anchor the problem in what the user saw and what they want to be possible. Separate observation from explanation. Name the competing readings in plain language. What would each make you build? Use the existing artifact or the smallest observation that separates them. Prefer a reversible first step that works under either reading when the answer is still unknown.

“Jobs die when I close the tab” might describe a worker that exits on disconnect or a browser that loses the handle to a running job. Look up the same accepted job ID after disconnect. The distinction changes who must own the fix. Restarting the job could duplicate the user's work.

## Give it back

On `/reframe` alone, give the stronger question, the distinction, the deciding observation and the implication for the design. Preserve the goal and constraints. When asked for a terminology brief, explain each useful term, tie it to the user's material, give a confirmed primary source and show what it lets them ask for. Make the limits of a borrowed analogy explicit.

Inside authorized work, or on “reframe and run”, carry the distinction straight into the brief or implementation. When paired with [/sharpen](../sharpen/SKILL.md), fold it into one prompt. Skip a separate glossary or another rewrite. A changed understanding never expands authority.

## Log the run

```bash
skill-run-log /reframe --target "<decision changed by the framing>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```
