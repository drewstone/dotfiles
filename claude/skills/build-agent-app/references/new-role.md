# From an occupation to a running app

Use this when the ask is a role ("property manager", "bookkeeper") and no app exists.
The first version does one whole piece of that person's work. Everything else waits.

Write down when each step starts and ends, and how much of it was waiting for machines. Waiting is usually the larger number: open one computer, keep it open, and start the next step while a check runs.

## Before step 1: what can stop you

Check each now, because each has stopped a build halfway: you can push to a repository; the model you will ship answers with the app's own key; the spending limit covers this build; a computer opens and gives you a web address. Send what is missing to the person who can grant it, and start step 1 meanwhile.

## 1. Pick the one job

Find what this person does every week that waits on somebody else: a missing document, an unanswered question, a wrong figure, a date.
Read three real public examples of the documents involved and one account of how people do the job today.
Write one page: who starts it, who outside must answer, what arrives, what must be right to the cent or the day, what is saved, what a mistake costs, and [the bar](../SKILL.md#set-the-bar).

Then get the check written: about ten things a stranger can do and see in the finished app, and at least five input files with known answers, one of them wrong on purpose and one unreadable. Someone who will not build the app writes it: the person who asked, another agent, or an outside check you were given. If nobody can, write it yourself before any code, and say so in the result.

Done when the page and the check exist.

## 2. Start from the shared app

Run the command in the library's `create-agent-app/README.md`, by its full package name, with `--work` and `--intent '<the one job, in a sentence>'`.
This gives a tested app: companies, people invited by link, kept files, one sample piece of work that code checks and a person approves, and chat that can see it. If `--help` does not list `--work`, leave it out and assemble the same from [the parts](../SKILL.md#take-the-shared-part-first).
Run the check against it now, unchanged. What fails is your list, and a check that passes here proves nothing about the job.

Done when a stranger can sign in at a web address, make a company and invite a colleague.

## 3. Build the job through once, thinly

`AGENTS.md` in the new app names the files to replace. Go in this order, because each step exposes the last one's mistakes:

1. The record, its states and its rules, as code with a test for each rule.
2. Reading what arrives, with "could not read this" as a result a person sees.
3. Asking the outside person by a copied link and by email, and filing what they send ([reach people](reach-people.md)).
4. What the person decides, and what happens next.
5. Chat that can see and start all of the above.

When the job needs something general that is missing, add it to the library on a branch, pack it, and install the packed file in the app; do not wait for its release.

Done when the whole job passes the check once, with the model that will ship.

## 4. Break it, then ship it

A fresh reviewer attacks money, consent and other companies' data. Fix those. List the rest.
Release through the app's own release command, then do the job on the served version with a new account and record it. That recording is also the public film.
Offer it to one real person for one real task. If you may not contact anyone, name who should be asked and what they should try, and hand that over.

Done when the check passes on the served version. If you may not release, it is done when the check passes at the preview address, reported as unreleased.

## 5. Give back what you learned

A fault another app would hit goes into the library with its test. A step you repeated by hand becomes a script.
Record time working, time waiting, tokens, cost, lines the app wrote for itself, and each time a person had to step in.
