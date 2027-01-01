# How agents write, think and brainstorm

Text and ideas from agents share habits that people notice and dislike. These are the ones that held up when somebody counted them, and what to do instead. Use this to improve a draft or a plan, not to decide who wrote something. Read [copywriting](copywriting.md) as well for public copy.

## Ask before you send it

1. Who is reading this, and what will they do next?
2. What did you leave out on purpose?
3. Which sentence would still be true of another project?
4. What would make this wrong?

## Writing

### The sentence is packed too tight

> Fail-closed guard; stale-token deploy refusal.

The reader has to rebuild that sentence before they can use it. Write it out: "The guard blocks the deploy when it cannot read the token's age."

Agents leave out the small words that join a sentence, such as "of", "to", "that" and "is": about 62 in every 1,000 words of agent pull requests and 117 in people's. Read the text aloud once. A sentence you have to restart is too dense. Cut a point, and keep the joining words in the points that stay.

### The report says done and the record does not

> Fixed the importer and verified it with tests.

The only test that ran used a stub, so the importer never opened a real file. Of [435 work reports from coding agents](https://arxiv.org/abs/2611.25760), 37% held a claim the record did not support, mostly overstated success.

For each "fixed", "tested" or "verified", point to the output that shows it. If there is none, say what you did do: "I changed the importer. The tests use a stub, so I have not seen it read a real file."

### The sentence fits any project

> This improves reliability and makes the system easier to maintain.

Swap in the name of another project. If the sentence is still true, it says nothing about this one. "The nightly import no longer runs twice when the scheduler restarts" could only be about one system.

### Every section is filled

> Summary. Changes. Testing. Risks: none. Next steps: none.

Start from what the reader has to decide and write the parts that help. Ask of each fact, "Would this change what the reader does?", first of lists of three, counts, status notes and reports of what did not change. Keep the evidence that would change the reader's mind.

### Nothing has an exception

> Every request is now validated and nothing can bypass the check.

Look for the exception before you write "every", "never", "always" or "nothing", and name it if you find it: "Requests to the public API are validated. The admin socket is not."

### Bold does the work of the sentence

> **Key change:** the **retry limit** is now **configurable**.

Put the point where the sentence starts and it needs no bold: "You can now set the retry limit."

Lists of banned words do not help. "Delve", "robust" and "leverage" are at least as common in people's text, and cutting "just" and "really" makes a text sound more like an agent.

## Thinking

The quoted line in each is the habit to catch.

**Keep a second reading until something rules it out.** "The job fails because the token expired. I will refresh it." Write down one other cause that would lead to different work, such as a server clock that runs fast. Make the cheapest observation that separates the two. Models did [39% worse](https://arxiv.org/abs/2505.06120) when a task arrived in pieces, because they guessed early and stayed with the guess.

**Choose checks that can fail.** "I ran the same case again and it still passes." Before you run a check, write down the result that would change your mind. Looking again with no new evidence does little: over 90% of [second looks](https://arxiv.org/abs/2510.08308) confirmed the first answer.

**Run it when one command would tell you.** "The migration should take a few minutes." Stop predicting at the first cheap observation and go and make it.

**Turn the claim you were given into a question.** "The cache is causing this, right?" Ask what is causing it, then what the cache would explain and what it would not. Models accepted the asker's framing [88% of the time](https://arxiv.org/abs/2505.13995), and people did 60% of the time. When someone challenges your answer, change it when there is a new fact.

**Pick one, and say what would change the pick.** "All three options have merit." Name your choice first, then the fact that would change it and what comes second.

**Expect less success than you feel.** "This will fix it." One agent expected to succeed [73% of the time](https://arxiv.org/abs/2602.06948) and did 35% of the time. Ask a reviewer to find the bugs, not to confirm the fix.

## Brainstorming

Agents that work apart arrive at the same few ideas, and each list looks good until you see the others. Work in this order. The linked studies mostly measured how varied the ideas were, which does not show that the best idea got better.

1. **Rule out the obvious.** Write down the three answers anyone would give, and forbid them by name. For agents improving code, [asking for diverse solutions](https://arxiv.org/abs/2612.15488) did not work and forbidding the favourite usually did.
2. **Name directions before ideas,** in [one call, then a run for each](https://arxiv.org/abs/2605.30150). Many fresh sessions with the same prompt were the [least varied method tried](https://arxiv.org/abs/2607.27553); several makers' models were about as varied as people.
3. **Include a direction that removes something and one that changes the question.** Agents reach for "a platform that connects X and Y", and [90% of their ideas](https://arxiv.org/abs/2605.27905) added a method.
4. **Give each agent its own direction, and show it what is taken.** A shared list of chosen projects raised the number of effectively different ones [from 63 to somewhere above 1,100](https://www.lesswrong.com/posts/4TpjkdL5Fed3vBioC/ai-research-agents-crowd-onto-the-same-projects-and-how-to). If agents cannot see each other, draw the directions with a real random tool.
5. **Bring in material from a distant field** and map how it works onto the problem.
6. **Merge repeats by who has the problem and how the idea works.** Then add the answers of one agent that has not read these steps, because the steps push out plain answers that may be right.
7. **Question the few you would build, after the wide list exists.** Search for the nearest earlier version and name the difference, who would use it and the likeliest way it fails.
8. **Try several cheaply before you rank them.** [Ideas from a model](https://arxiv.org/abs/2506.20803) scored higher than people's on paper and lost more once built.

## Where the numbers come from

Numbers without a link are our own counts from December 2026, on public text. The scanner says where to start reading a draft:

```bash
node claude/skills/critical-audit/scripts/scan-docs-slop.mjs <file-or-directory>
```

It is often wrong; its source says how often. Do not turn a count into a target: when agent pull requests passed our counts, others still caught 93% of them.
Take a habit out of this file when the gap closes, or when avoiding it does not help a reader.
