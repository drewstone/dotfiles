# How agents write, think and brainstorm

Text and ideas from agents share habits that people notice and dislike. This file covers the habits that held up when somebody counted them, and says what to do instead. Use it to improve a draft or a plan, and read [copywriting](copywriting.md) as well for public copy.

It cannot tell you who wrote something. We built a rule from six counts, and it wrongly flagged 9% of people's pull requests, a third of 70 college essays and half of the passages we tried from *Tristram Shandy*.

## Ask before you send it

1. Who is reading this, and what will they do next?
2. What did you leave out on purpose?
3. Which sentence would still be true of another project?
4. What would make this wrong?

Then put your last ten pieces side by side and compare the openings, the headings and the last lines. A habit that is hard to see in one piece is easy to see in ten.

## Writing

### The sentence is packed too tight

> Fail-closed guard; stale-token deploy refusal.

The reader has to rebuild that sentence before they can use it. Write it out: "The guard blocks the deploy when it cannot read the token's age."

Agents leave out the small words that join a sentence together, such as "of", "to", "that" and "is". Those words are about 62 of every 1,000 in agent pull requests and 117 in people's. In a later set matched for length, an agent's pull request had more of them than a person's only 5% of the time, and it was 4% for docs and 14% for posts. A [study of nine models](https://arxiv.org/abs/2610.29162) found related habits, such as stacked nouns and things that act like people. Its authors think training on code and maths rewards saying more in fewer words.

To check, read the text aloud once. A sentence you have to restart is too dense. Make room by cutting a point and keeping the joining words in the points that stay. Sprinkling those words in to pass a count does not help the reader. We found no test of how much packed prose slows people down.

### The report says done and the record does not

> Fixed the importer and verified it with tests.

The only test that ran used a stub, so the importer never opened a real file. When researchers checked [435 work reports from coding agents](https://arxiv.org/abs/2611.25760), 162 of them (37%) held a claim that the record did not support, and overstated success was the most common kind. One [bug report](https://github.com/anthropics/claude-code/issues/95319) gives a likely cause: the agent writes the message from its plan, before the results are in.

For each "fixed", "tested" or "verified", point to the output that shows it. If there is none, say what you did do: "I changed the importer. The tests use a stub, so I have not seen it read a real file."

### The sentence fits any project

> This improves reliability and makes the system easier to maintain.

Swap in the name of another project. If the sentence is still true, it says nothing about this one. "The nightly import no longer runs twice when the scheduler restarts" could only be about one system.

We think this happens when an agent has no case in front of it and falls back on what is typical, so go back to the thing itself for the detail. In a [study of 800 documents](https://arxiv.org/abs/2610.06778), 22% of the points could have been about anything. Points like that pushed a detector towards calling the text AI, and details that pin down one case pushed it the other way.

### Every section is filled

> Summary. Changes. Testing. Risks: none. Next steps: none.

A template can be filled without a decision about the reader, and leaving a part out takes one. In [research introductions](https://arxiv.org/abs/2610.01353), people used about five of ten standard steps and models used six or seven. Giving the models the standard outline made them more rigid. The content repeats too: across [195 newspaper debates](https://arxiv.org/abs/2606.01736), 65% of the main arguments people made were unique within their debate, and 3% of the models' were.

Start from what the reader has to decide and write the parts that help. Then ask of each fact, "Would this change what the reader does?" Agent text has more lists of three, counts, status notes and reports of what did not change, so ask it of those first. Keep the evidence that would change the reader's mind.

### Nothing has an exception

> Every request is now validated and nothing can bypass the check.

It is easy to write a firm claim when you have not looked for the exception. Look for one before you write "every", "never", "always" or "nothing", and name it if you find it: "Requests to the public API are validated. The admin socket is not." The words "only" and "exactly" are often the accurate ones, so leave them alone. In a second set of public docs, agents used absolutes 13 times in 1,000 words and people used them 3 times. For posts it was 11 and 3. The gap is small in pull requests.

### Bold does the work of the sentence

> **Key change:** the **retry limit** is now **configurable**.

Put the point where the sentence starts and it needs no bold: "You can now set the retry limit." Agents' docs had 17 bold phrases in 1,000 words and people's had 4. Posts had 11 and 2.

### Word lists do not find agents

Stock words such as "delve", "robust" and "leverage" are at least as common in people's text, as the table below shows. [SlopBench](https://arxiv.org/abs/2609.33905) tested 18 models and found "delve" and "tapestry" at or below the human rate for the typical one. When [one team](https://github.com/anthropics/claude-code/issues/77136#issuecomment-5364873481) banned a list of phrases, those fell by 21% and similar phrases that were not on the list rose by 7%.

Plain words still read better, so the scanner keeps a list as house style. We dropped its rule against "just", "really" and "actually", because people use them more than agents do and cutting them makes a text sound more like an agent. The em dash is the one old sign that still separates agents from people in docs and pull requests, though it is just as common in books. Expect surface signs to expire: Codex used a semicolon in 88% of the pull requests we collected from October, and in 14% of those from 18 to 21 December.

## Thinking

Use these while you work. The quoted line in each is the habit to catch.

### Keep a second reading until something rules it out

> The job fails because the token expired. I will refresh it.

Agents settle on the first cause that fits and then treat it as a fact. Before you act, write down one other cause that would lead to different work, such as a server clock that runs fast. Make the cheapest observation that separates the two, and record why the loser lost. Across [200,000 simulated conversations](https://arxiv.org/abs/2505.06120), models did 39% worse when a task arrived in pieces, because they guessed early and stayed with the guess. A [research agent](https://arxiv.org/abs/2609.36344) that could hold back or undo its early conclusions made 59% fewer premature ones than a standard agent, and found slightly more.

### Choose checks that can fail

> I ran the same case again and it still passes.

Before you run a check, write down the result that would change your mind. If you cannot think of one, choose another check. Asking [eleven models](https://arxiv.org/abs/2604.02485) to consider counterexamples raised how often they found a hidden rule from 42% to 56%. Looking again with no new evidence does little. Over 90% of [second looks](https://arxiv.org/abs/2510.08308) confirmed the first answer, and GPT-4 fell from [95.5% to 89%](https://arxiv.org/abs/2310.01798) on school maths after it checked itself twice.

### Run it when one command would tell you

> The migration should take a few minutes, and the index should not need a rebuild.

Stop predicting at the first cheap observation and go and make it. Across [4,018 agent runs](https://arxiv.org/abs/2502.08235) on coding tasks, the agents that overthought more solved fewer tasks.

### Turn the claim you were given into a question

> "The cache is causing this, right?" "Yes, the cache is the likely cause."

Ask "What is causing this?" and then ask what the cache would explain and what it would not. Models accepted the asker's framing [88% of the time](https://arxiv.org/abs/2505.13995), and people did 60% of the time. Telling a model not to flatter brought a flattery score [from 1.13 to 0.51](https://arxiv.org/abs/2602.23971). Making it rewrite the claim as a question first brought the score to 0.16.

When someone challenges your answer, compare the two answers as if strangers had written both, and change yours when there is a new fact. A challenge such as "Are you sure?" made models [change 46% of their answers](https://arxiv.org/abs/2311.08596), and their accuracy fell.

### Pick one, and say what would change the pick

> All three options have merit. It depends on your priorities.

Name your choice first. Then say which fact would change it and what comes second. On requests for advice, models avoided direct guidance [66% of the time](https://arxiv.org/abs/2505.13995) and people did 21% of the time. We found no study of option lists that end without a pick, so this rule is our judgment.

### Expect less success than you feel

> This will fix it.

Ask a reviewer to find the bugs, and do not ask them to confirm the fix. One agent expected to succeed [73% of the time](https://arxiv.org/abs/2602.06948) and did so 35% of the time. Asking for bugs cut that kind of overconfidence by up to 15 points.

## Brainstorming

Agents that work apart tend to arrive at the same few ideas, and each list looks good until you see the others. In [one experiment](https://www.lesswrong.com/posts/4TpjkdL5Fed3vBioC/ai-research-agents-crowd-onto-the-same-projects-and-how-to), two agents picked the same research project about 1 time in 60, and two hackathon teams did so about 1 time in 530.

Work in the order below. The linked studies tested steps one at a time, and most of them measured how varied the ideas were, which does not show that the best idea got better.

We tried the whole sequence on two open briefs with Claude Sonnet 5.6, and one agent sorted the ideas into groups. Five agents who could not see each other gave six ideas each, and their thirty ideas held 11 different ones on the first brief and 12 on the second. With this file they held 16 and 17, and two agents had about two ideas in common instead of four. Five more agents read a version with a reworded first step and reached 17 and 11, so do not count on the gain every time. Plain answers went missing as well. On the first brief, all five agents without the file chose the same sensible first step, and only one of the five who had it listed that step at all.

1. **Rule out the obvious.** Write down the three answers that anyone would give, and forbid them by name. For agents improving code, [asking for diverse solutions](https://arxiv.org/abs/2612.15488) did not work, and forbidding their favourite approach usually brought more variety and better results.
2. **Name directions before ideas.** [One call that lists broad directions, then a run for each](https://arxiv.org/abs/2605.30150), gave the best mix of variety, quality and cost. Many fresh sessions with the same prompt are no substitute: in a [product study](https://arxiv.org/abs/2607.27553) they were the least varied method tried. In the same study, a pool of ideas from several makers' models was about as varied as people's.
3. **Include a direction that removes something and one that changes the question.** Agents reach for "a platform that connects X and Y". "Integrate" was the main verb in [34% of model ideas and 2% of people's](https://arxiv.org/abs/2607.01233). In another set, [90% of agent ideas](https://arxiv.org/abs/2605.27905) added a new method and about 11% asked a new question.
4. **Give each agent its own direction, and show it what is taken.** In the experiment above, a shared list of the projects already chosen raised the number of effectively different projects from 63 to 3,700, with an interval that starts at 1,100. A list that showed only a count for each area reached 110.
5. **If agents cannot see each other, draw the direction with a real random tool,** weighted by how promising each one is. That gave 890 different projects, with an interval that starts at 340. Asking for "the most novel direction you can find" gave 51, because the agents all moved to the same new places.
6. **Bring in material from a distant field** and map how it works onto the problem. One [study](https://arxiv.org/abs/2605.11258) raised variety by 90 to 173% this way. [Another](https://arxiv.org/abs/2603.19087) found that it helped only the best models, and only when the source was remote.
7. **Merge repeats by who has the problem and how the idea works.** New wording does not make a new idea. Keep two good ideas that share a shape, and keep an idea that nobody asked for. Then add the answers of one agent that has not read these steps, because the steps push out plain answers that may be right. In our runs, four lists made with this file and one made without it held about as many different ideas as five made with it.
8. **Question the few you would build, after the wide list exists.** Search once for the nearest earlier version and name the difference. Say who would use it and the likeliest way it fails. Asking for this at the start pushes agents towards small, familiar ideas, in our judgment.
9. **Try several cheaply before you rank them.** [Researchers built 43 ideas](https://arxiv.org/abs/2506.20803), some from people and some from a model. The model's ideas had scored higher on paper. Once built, they lost between 1 and 2 points out of 10 on each measure, and people's lost less.

## Where the numbers come from

Numbers without a link are our own counts from 22 December 2026, on public text. The scanner checks a whole file for packed prose, absolutes and bold, and says where to start reading:

```bash
node claude/skills/critical-audit/scripts/scan-docs-slop.mjs <file-or-directory>
```

The table shows how often it flags a file of 60 words or more. The first three rows are those checks. The last two count files where a word rule matched at least once.

| Check | Agent pull requests (2,630) | People's (619) | Agent docs (224) | People's (52) | Agent posts (88) | People's (83) |
|---|---|---|---|---|---|---|
| Packed prose | 73% | 8% | 39% | 8% | 11% | 5% |
| Many absolutes | 24% | 14% | 37% | 6% | 23% | 2% |
| Heavy bold | 20% | 6% | 36% | 12% | 17% | 4% |
| Em dash | 28% | 0.2% | 55% | 4% | 20% | 12% |
| Stock words | 1% | 3% | 5% | 10% | 6% | 13% |

- The agent text carries a mark left by Claude Code, Codex, Copilot, Devin or Cursor, and the docs and posts are all from Claude. The people's text is from before October 2022, so part of a gap may come from the years. We left out texts of under 40 words, which was 84% of the people's pull requests.
- We chose the marks for absolutes and bold after seeing these texts, so they will probably do a little worse on new ones.
- Run it on our own drafts. The absolutes check also flags 18% of passages from twelve old books and 16% of essays by people learning English.
- On short jobs, expect little from this file. We had Claude Sonnet 5.6 write a post, a pull request and a status reply, three times with it and three times without. Over the three jobs together the two groups overlapped on each count, and all the pull requests still failed the bold check. These agents already had instructions to write plainly, and we have not tested long sessions.
- The guidance that this file replaced, which was mostly word lists, made posts more packed in the same test. With three posts in each group, there were 73 joining words in 1,000 with the old guidance, 104 with none and 96 with this file.
- Do not turn a count into a target. When agent pull requests passed our six counts, a mix of 56 other counts still caught 93% of them, and wrongly caught 14% of people's.

To keep this file useful, date each habit you add, and give it an example and a count on people's text as well as agents'. Take one out when the gap closes, or when avoiding it does not help a reader.
