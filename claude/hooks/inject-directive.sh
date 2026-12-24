#!/bin/sh
# SessionStart hook: prints the active interaction directive into each new context window, and again after a compaction
# drops it. install.sh links ~/.claude/directives/active and variants/<slug>.md. Any missing file prints nothing.
dir=$HOME/.claude/directives
read -r slug <"$dir/active" && [ -f "$dir/variants/$slug.md" ] || exit 0
printf '<interaction-directive variant="%s">\n' "$slug"
cat "$dir/variants/$slug.md"
printf '\n</interaction-directive>\n'
