---
name: build-agent-app
description: Build, improve or migrate an agent app on the shared library. Takes an occupation to a running app, improves an app people already use, and asks people outside it by link, email, text, WhatsApp or phone.
---

# Build Agent App

An excellent agent product does the user's whole job end to end, measurably better than the best tool they could use instead, and every write, charge and message it makes is one the user authorized.

| The ask | Start at |
|---|---|
| An occupation or role with no app yet | [New role](references/new-role.md) |
| An app people already use | [Improve an existing app](#improve-an-existing-app) |
| Asking someone outside the app for something | [Reach people](references/reach-people.md) |
| Replacing an app's own infrastructure with a shared part | [Migration](references/migration.md) |
| Connectors, grants or webhooks | [Tool integrations](references/integrations.md) |
| Apps shown inside a workspace | [Embedded apps](references/embedded-apps.md) |

## Set the bar

Write four lines before building: the best product that does this job today, with its source; the person's number now (time per task, share right, days waited); the number that beats it; and the one journey that will show it.
In chat, the first words appear within 3 seconds and say something about the request.

## Take the shared part first

The library is `agent-app`. Read Part I of its `docs/agent-app-lessons.md`, then "Where do I add X?" in its `ARCHITECTURE.md`. Find them in your workspace's `library/` folder; without one, in the repository that the installed package names, or in this skill's private companion.
The `exports` of the installed `package.json` say what your version has. A part it lacks may be in a newer version or an open pull request there: look before writing your own.

| The app needs | Take |
|---|---|
| A running app: sign-in, chat, uploads, history | The library's `create-agent-app`; with `--work` it adds companies, invited people, kept files and work a person approves |
| Companies, roles, invitations | `/teams/drizzle`, `/teams/members-api`; screens in `/settings-react` and `/teams-react` |
| Work that waits for days, an approval of exact content, proof before "done", a history | `/tasks`; screens in `/tasks-react` |
| An answer or a file from someone with no account | `/reach` |
| Files kept and opened safely | `/object-store` |
| Text out of a PDF or DOCX, with "this is a scan" as its own result | `/documents` |
| Chat that reads and starts all of this | `tools` in the turn's `produce` (`/chat-routes`) |
| A cap on what each company can cost | `/billing` for the AI key, `/spend` for computers |
| A phone call's written summary | `followUpCall` in `/voice` |

The app keeps its own records, rules, words, access decisions and prices. When a second app would need what you are writing, put it in the library with its test.
Compose screens from its shell and controls, and put the thing the person decides at the top. A button, picker or sidebar of your own is a fault.

## Keep these true

- The model copies, drafts and picks tools; code adds, compares, dates and routes. A figure code cannot confirm goes to a person beside its source.
- What could not be read or sent is reported as that, never as "nothing found" or "done".
- A person approves the exact content of anything that leaves the app, unless a stored rule already allows it. A change after that voids the approval. No chat tool approves.
- Tenant and user come from the session. Every list and write is filtered by tenant and tested with a second tenant signed in.
- A repeated press, webhook or retry makes one write, one message and one charge.
- "Done", "sent" and "paid" are read from the saved record, never from the model's sentence or a browser event.
- The badge, the list, the email and the chat answer count waiting work with one function.
- Credentials stay on the server and out of traces and exports.

## Improve an existing app

1. **Use it as its person.** Do their main job on the version they use, on a phone and a desktop, with a real input. Note the first step that failed, the time to first words, and everything they had to do that the app could have done. Done when you can name the one step that costs them most, with its number.
2. **Make it fail in a check.** Turn that step and its real input (names removed) into a test or a known-answer file. Done when it fails for the reason you saw.
3. **Find the owner.** Trace the step to its code. If the library has the behaviour, delete the app's copy and take it. If another app has the same fault, fix the library.
4. **Change it, and run only what the change touches.** Then do the whole job again as the person, including reopening it from a second account.
5. **Compare.** Give the number from step 1 before and after. Revert a change that did not move it.

Keep a library upgrade in its own change, so a fault has one possible cause.

## Verify

Check in three sizes, so waiting never outweighs working: types and the touched tests after each edit; all unit tests and the job once through after each step; everything once at the end.

- **Before it is released:** do the job against the app running locally or in a computer with a web address. Record it, and call it unreleased.
- **After it is released:** do the job on the served version, as a person with a new account. Only this supports "it works live".
- **With the model you will ship,** on inputs with known answers, before any release that changes what the agent reads or says. A person starts this run; CI uses invented replies, which cannot show a wrong figure, an empty answer or a loop.
- **By attack, once:** a fresh reviewer goes after money, consent and other companies' data. Ship when what is left is rare and visible to a person.

Use one scenario for the recording and the evaluation. A skipped send, a stale approval or a second write must fail it. Say in the recording which steps were simulated.

Finish with what changed, the number before and after, and what you did not check.

## Log the run

```bash
skill-run-log /build-agent-app --target "<target>" --verdict <PASS|FAIL|PARTIAL|BLOCKED|ABANDONED> --next /<next-skill-or-stop>
```

## Then consider

| Condition | Next skill | What to pass |
|---|---|---|
| The bar is a copy of a competitor's | `/be-ambitious` | the four lines and the person's number |
| The changed UI needs a layout decision or phone coverage | `/product-design` | the flows and states |
| Two versions of a prompt, model or tool need comparing | `/eval-engineering` | the failed step, control and outcome check |
| Changed auth, billing or tenant boundaries need attack | `/harden` | the boundaries and invariants |
| Every product flow must be proven by recorded real use | `/prove-journeys` | the flow list and test identities |
