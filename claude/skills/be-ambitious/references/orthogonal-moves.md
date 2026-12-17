# Orthogonal moves

Derived from DannyMac180/skills move-37 (MIT).

When the options in [set the bar](../SKILL.md#set-the-bar) share the same costly assumption, look for a way around it. Keep a straightforward repair if it already solves the problem.

Start with the outcome and the constraint. Which apparent requirement comes from the implementation? Try a direction that could remove it.

- **Timing.** Do immutable work at build time or defer work until someone needs it.
- **Representation.** Replace repeated reconstruction with a compact, reusable artifact.
- **Ownership.** Move lifetime or recovery to the component that survives a disconnect.
- **Contract.** Expose an operation that makes a round trip unnecessary while preserving caller obligations.
- **Transfer.** Borrow a mechanism such as double-entry accounting or compiler optimization. Identify where the analogy stops working.

Compare the strongest alternative with the direct move. Name the assumption it removes, its failure mode and what would show that it works. Build the consequential difference within the task's authority. Leave the rest alone.
