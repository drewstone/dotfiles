# Interaction directives

A directive governs voice, lead and ask behavior, and how a run is closed out. `CLAUDE.md` holds the rules; a directive holds
how a response is delivered.

- `active`: one line, the slug of the variant in use.
- `variants/<slug>.md`: one directive. Keep it tight: every context window carries one.

The `SessionStart` hook `hooks/inject-directive.sh` prints the active variant into each new context window and again after a
compaction. Codex does not read it.

The `directive` command shows (`directive`, `directive show`), lists (`list`), switches (`set <slug>`) and scaffolds
(`new <slug>`) variants.
