---
name: reframe
description: Name what is being built in its field's expert terms, borrow terms from neighboring fields, and restate the request with them. Use for /reframe, or before researching, briefing or designing a problem whose field terms are not yet named.
---

# Reframe

Excellent work names the problem the way the field that solved it does, so searches reach the right literature, designs reuse proven parts and agents are asked for the right thing; work described only in the requester's words re-derives what a field already knows.
Derived from cursor/plugins pstack reframe (MIT).

## Start from the material

Read the requester's own files, code and words, not a summary of them.
When the description could name more than one problem, list the two or three it could be, each with the term that names it and the observation that would tell it apart, then pick the likeliest and say why.

## Name the terms

Give 8 to 12 terms, ranked by how much each would change what gets built. For each, write:

- the term and its meaning in one plain sentence;
- the part of the description it names;
- one real system, paper or standard that uses it that way, with a link you opened and confirmed;
- what it lets the requester ask an agent for.

Cut any term whose source you could not confirm; a plausible citation you did not open is a fabrication.

## Borrow from neighboring fields

Name 2 or 3 fields that solved the same shape of problem under other names. For each, say what carries over, where the analogy breaks and which terms it brings back.

## Name the gaps

Name what the description leaves out that the field treats as essential: a hazard, a standard, a failure mode, a metric or a buyer's question.

## Restate

Rewrite the description with the new terms in one fenced block, keeping the requester's goal and scope.
When the task is authorized work, continue with the restated version and use its terms in briefs to agents, searches, designs and commit messages.
In writing for the owner, a customer or the public, keep the plain-language rule: define each term in one plain sentence where it first appears.

The run is done when every kept term has a confirmed source and the restated description names the problem, its parts and its checks in the field's terms.

## Log the run

```bash
skill-run-log /reframe --target "<what was reframed>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The restated problem has a measured target | `/be-ambitious` | the restated description and its terms |
| A term opens research that a decision needs | `/report` | the term, its sources and the decision |
| The terms reshape a module, interface or domain model | `/codebase-design` | the terms as domain language for CONTEXT.md |
