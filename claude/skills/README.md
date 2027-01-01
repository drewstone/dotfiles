# Shared agent skills

This repository owns the skill directories beside this file.
The current `SKILL.md` descriptions define their capabilities.
Run `skills` to discover the installed collection, including skills owned by sibling repositories and plugins.

Read [the authoring guidance](_common.md) before creating or changing a skill.
It defines conditional references, current source ownership, and task boundaries.

## From an idea to a result

Try `/sharpen run My imports disappear when I close the tab. Make them survive reconnects.` You get one prompt in the chat and work starts immediately. A bare `/sharpen` with a task does the same. See [worked prompts](sharpen/references/examples.md).

| What you want | How to ask |
|---|---|
| A prompt you can edit or paste elsewhere | `/sharpen draft …` |
| Help choosing what matters before execution | `/sharpen with me …` |
| A better question or the term that changes the design | `/reframe …` |
| A sourced vocabulary and a restated problem | `/reframe terms …` |
| A lead to brief authorized agents, integrate and deliver | `/sharpen delegate …` |
| One design built through its real callers | `/pursue …` |
| A decision about where effort belongs | `/pursue priorities …` |
| Independent changes that all need to work together | `/multi-pursue integrate …` |
| Competing solutions compared under the same constraints | `/multi-pursue compare …` |
| Work as good as an example you point at, checked by agents that do not know which is which | `/yoink …` |
| An agent stuck in a loop to choose a move and take it | `/governor …` |

These are instructions to the agent. They confer no extra access, budget or authority. Use the task directly when the goal and method are clear.

## Installation

From the repository root, run `bash claude/install.sh` to install the configuration.
[The installer](../install.sh) owns the destination paths and the conversation subset. Claude Code and Codex receive the full shared set. The Pi conversation profile also includes the prompt, design and coordination skills when Pi is present.
Resolve existing links before updating an installation; local settings or skills can point into a different working tree.
Preserve unrelated edits and external skills.

Skills owned by another maintained repository, such as the Runtime skills from a published package, stay linked to that source.
A skill adapted from outside work is rewritten here in our own words and credits it in one line ("Derived from <repo> (MIT)").

## Validation

Run `node --test tests/skills.test.mjs` for discovery, installation and local-reference checks.
Run `npm test` for the repository's complete checks.
Structural checks do not establish whether a skill helps with real work; use independent task checks for substantial instruction changes.
