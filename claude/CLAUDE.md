# Claude Code

@AGENTS.md
@~/.claude/AGENTS.private.md

Shared behavior belongs in `AGENTS.md`.
`claude/install.sh` owns every installation path. Install from a durable checkout, and preserve unrelated settings and external skills.
Portable settings live in the source `claude/settings.json`. `~/.claude/settings.json` is that file merged with this machine's `~/.claude/settings.machine.json`.
