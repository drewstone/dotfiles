# Orthogonal moves

Derived from DannyMac180/skills move-37 (MIT).

Read this when every candidate mechanism for line 4 of [set the bar](../SKILL.md#set-the-bar), or for evolve step 4, is an answer any practitioner would give.

1. **Check for a direct-move trap.** A concrete bug, a standard security setting or a fixed outside protocol usually has a small, near-optimal conventional fix. Take it, add one upstream check so the class cannot recur (a lint rule, a library swap, a regression test), and stop searching.
2. **Separate the outcome from the proposal.** State the outcome and its measured pain without the proposed mechanism. Name the two or three assumptions the framing hides (timing, ownership, data model, trust boundary, who does the work), and ban the three or four answers an experienced engineer would give first.
3. **Search five directions,** one concrete candidate each:
   - **When:** move the work to another stage (build, write, ingest, deploy or an after-the-fact audit instead of request time, or the reverse).
   - **What it is made of:** change the representation or substrate so the hard part disappears (a service becomes a static artifact; a query becomes a pre-shaped log).
   - **Who acts:** flip who starts the work, who holds the state or which way authority flows.
   - **The contract:** change the product rule or boundary so the expensive requirement stops existing.
   - **Transplant:** borrow a proven mechanism from another field (double-entry ledgers, compilers, game engines, capability tokens, property proofs).
4. **Kill** a candidate that is a banned answer or a buzzword rewrite, that does not beat the direct move by a step change (a deleted subsystem, a removed failure class, about 10x on cost or time), or that cannot be tested within a day.
5. **Keep three moves:** the direct move, the move that removes the problem upstream, and the low-prior survivor. Give each the assumption it breaks, its sharpest failure mode and a first test of a day or less. Recommend one and continue with it under the task's authority; the requester chooses only when the choice touches an approval the owner reserves.
