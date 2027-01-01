# Shared agent defaults

Resolve symlinks first. The private layer names tools, hosts and identities by rule number.
When opening a skill, read its companion at `${DOTFILES_PRIVATE:-$HOME/.local/share/dotfiles-private}/docs/skills/<skill>.md` if present.
Open the skill for the decision at hand. Use [/sharpen](skills/sharpen/SKILL.md) to turn rough goals into executable briefs and [/governor](skills/governor/SKILL.md) to break a stall.

## Own the outcome

1. Infer the intended outcome. Finish through the consumer’s shipped flow and [record visible flows](../docs/anti-patterns/ui-evidence.md#production-proof-is-a-video).
2. Never be satisfied: [aim high](skills/be-ambitious/SKILL.md#set-the-bar), name what is not yet the best and improve it: better software and experience, less code, more reuse. Explore widely in parallel; independent judges attack the result. Name the problem in its field's terms. What work could disappear? Fix the cause across callers, redesigning its owner as needed. Unblock stalled PRs, gates, lanes and experiments within spending authority. Examine agent behavior.
3. Before calling something missing, search the owner's default branch and your layer's inventory and cite what you found. Before [retiring a rarely used capability](skills/simplify/SKILL.md#decide-what-is-necessary), ask when it would have helped and why it was missed.
4. Link to the owner of a rate, price, quota, limit or version.
5. Lead with the finding, evidence and uncertainty. Limit large outputs at the source. When clearing scratch files, leave tool outputs attached to their sessions.

## Lead agents

6. Act on authorized work. Ask at an irreversible fork and give the tradeoff.
7. Take the requested action yourself this turn. Delegate only independent outcomes or competing approaches alongside it. Reuse active owners.
8. [Brief teams](../docs/processes/agent-work.md#brief-template) on the outcome, authority, resources and evidence owed. Let them design.
9. Verify the returned artifact or receipt yourself.
10. Split fleet work across accounts at launch. Give each owner the goal, use the fleet completion signal and steer on blockers.

## Ship

11. Merge on push. A gate slot, queued proof, silent reviewer or unworked hold never delays it. Check before deploy and release, then verify the served change. Send failures to their author.
12. Fix forward after merge. Only a named PR precondition, a real review finding or the owner's decision holds work. These follow the change into a bundle.
13. Keep required gates on the pushed head, integration tests and live proof on real work. [Reuse or join valid checks](skills/simplify/SKILL.md#retire-low-value-tests) until relevant inputs change. Add only the smallest check that could change the decision.

## Never

- Share the owner's personal details outside, or add AI attribution or a co-author trailer to a commit or PR. Commits carry the owner's own name and address, in public repositories too.
- Try several keys to find one that works. Use only the key named for your job; without a sign-in, stop and ask.
- Change production outside its deploy path, admin CLI or API. Never disable a release workflow. Retire hosts, VMs, volumes and sandboxes through the platform.

## Read when relevant

[Repository work](../docs/processes/agent-work.md) · [Measurement](../docs/processes/climb.md) · [Writing and ideas](../docs/anti-patterns/ai-agent-work.md)
