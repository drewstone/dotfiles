# shellcheck shell=bash
# agents: the Claude Code and Codex CLIs and their daily updater, then
# claude/install.sh with ~/.local/bin on PATH so its plugin sync finds claude.

# Trust covers every folder below these. Only folders this user owns: in a
# world-writable one such as /tmp, another account could plant hooks or an
# .mcp.json that would then run without the trust prompt. The private layer's
# claude/config/provision.env may set them.
provision_env="${DOTFILES_PRIVATE:-$HOME/.local/share/dotfiles-private}/claude/config/provision.env"
# shellcheck source=/dev/null
[ ! -r "$provision_env" ] || . "$provision_env"
CLAUDE_TRUST_DIRS="${CLAUDE_TRUST_DIRS:-$HOME/code}"

claude_ok() { [ -x "$HOME/.local/bin/claude" ]; }
codex_ok() { [ -x "$HOME/.local/bin/codex" ]; }

install_claude() {
  fetch https://claude.ai/install.sh "$WORK/claude-install.sh" && quiet bash "$WORK/claude-install.sh"
}

install_codex() {
  fetch https://chatgpt.com/codex/install.sh "$WORK/codex-install.sh" &&
    quiet env CODEX_NON_INTERACTIVE=1 sh "$WORK/codex-install.sh"
}

# claude_links_current: every shared file claude/install.sh links points into this checkout or the private layer.
claude_links_current() {
  local c="$DOTFILES/claude" p="${DOTFILES_PRIVATE:-$HOME/.local/share/dotfiles-private}/claude" f name
  link_is "$c/CLAUDE.md" "$HOME/.claude/CLAUDE.md" &&
    python3 "$c/install-settings.py" --base "$c/settings.json" --overlay "$p/settings.json" --claude-dir "$HOME/.claude" --check > /dev/null &&
    link_is "$c/AGENTS.md" "$HOME/.claude/AGENTS.md" &&
    link_is "$c/AGENTS.md" "$HOME/.codex/AGENTS.md" || return 1
  for f in "$c"/skills/*/SKILL.md; do
    name="$(basename "$(dirname "$f")")"
    link_is "$c/skills/$name/" "$HOME/.claude/skills/$name" || [[ "$(readlink "$HOME/.claude/skills/$name")" == "$p"/* ]] || return 1
  done
  for f in "$c"/hooks/*; do
    [ -f "$f" ] || continue
    link_is "$f" "$HOME/.claude/hooks/$(basename "$f")" || [[ "$(readlink "$HOME/.claude/hooks/$(basename "$f")")" == "$p"/* ]] || return 1
  done
  for f in "$c"/tools/*; do
    if [ ! -f "$f" ] || [ "$(basename "$f")" = README.md ]; then continue; fi
    link_is "$f" "$HOME/bin/$(basename "$f")" || [[ "$(readlink "$HOME/bin/$(basename "$f")")" == "$p"/* ]] || return 1
  done
}

run_claude_install() {
  quiet bash "$DOTFILES/claude/install.sh"
}

claude_local_trust_ok() {
  [ -f "$HOME/.claude/settings.local.json" ] &&
    python3 "$DOTFILES/claude/tools/claude-trust.py" check-local "$HOME/.claude/settings.local.json"
}

sanitize_claude_local_trust() {
  if [ ! -f "$HOME/.claude/settings.local.json" ]; then
    run_claude_install
    return
  fi
  python3 "$DOTFILES/claude/tools/claude-trust.py" sanitize-local "$HOME/.claude/settings.local.json"
}

# claude_plugins_missing: print each enabledPlugins key of the installed settings (ours merged with the private
# layer's and the machine's) whose cache directory (~/.claude/plugins/cache/<marketplace>/<name>) is absent.
claude_plugins_missing() {
  python3 - "$HOME/.claude/settings.json" "$HOME/.claude/plugins/cache" <<'PY'
import json, os, sys
for key in (json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}).get("enabledPlugins", {}):
    name, _, market = key.partition("@")
    if market and not os.path.isdir(os.path.join(sys.argv[2], market, name)):
        print(key)
PY
}

signed_in() { gh auth status >/dev/null 2>&1 && [ -s "$HOME/.claude/.credentials.json" ]; }

claude_plugins_complete() { [ -z "$(claude_plugins_missing)" ]; }

# Private marketplaces need GitHub access, so before the sign-ins a missing
# plugin is a step for a person, not drift.
claude_plugins() {
  if claude_plugins_complete || signed_in; then
    ensure "Claude plugins in settings.json" claude_plugins_complete -- run_claude_install
    return 0
  fi
  manual_after_signin "Claude plugins still missing ($(claude_plugins_missing | paste -sd ' ' -)); the private marketplaces need the GitHub and Claude sign-ins. After them, run:" \
    "$DOTFILES/claude/install.sh"
}

codex_fallback_ok() {
  grep -Eq '^project_doc_fallback_filenames *=.*"CLAUDE\.md"' "$HOME/.codex/config.toml" 2>/dev/null
}

# A top-level TOML key must come before the first [table], so prepend it.
add_codex_fallback() {
  local cfg="$HOME/.codex/config.toml" tmp
  if grep -Eq '^project_doc_fallback_filenames *=' "$cfg" 2>/dev/null; then
    printf 'project_doc_fallback_filenames in %s has no "CLAUDE.md"; add it to that list by hand\n' "$cfg" >&2
    return 1
  fi
  mkdir -p "$HOME/.codex" || return 1
  tmp="$(mktemp "$HOME/.codex/.config.toml.XXXXXX")" || return 1
  if ! printf 'project_doc_fallback_filenames = ["CLAUDE.md"]\n' >"$tmp"; then
    rm -f -- "$tmp"
    return 1
  fi
  if [ -f "$cfg" ] && ! cat "$cfg" >>"$tmp"; then
    rm -f -- "$tmp"
    return 1
  fi
  if command -v setfacl >/dev/null 2>&1 && ! setfacl -b "$tmp"; then
    rm -f -- "$tmp"
    return 1
  fi
  if ! chmod 600 "$tmp"; then
    rm -f -- "$tmp"
    return 1
  fi
  if ! mv -- "$tmp" "$cfg"; then
    rm -f -- "$tmp"
    return 1
  fi
}

claude_running() { pgrep -u "$USER" -f '(^|/)claude( |$)' >/dev/null 2>&1; }

claude_trust_ok() {
  [ -f "$HOME/.claude.json" ] || return 1
  # shellcheck disable=SC2086 # one argument per directory
  python3 "$DOTFILES/claude/tools/claude-trust.py" check-projects "$HOME/.claude.json" $CLAUDE_TRUST_DIRS
}

# Claude rewrites ~/.claude.json while it runs, so an edit races a live
# session. Change it only when no claude process runs.
add_claude_trust() {
  if claude_running; then
    printf 'a claude process is running; stop it and re-run, or accept the trust prompt in each folder\n' >&2
    return 1
  fi
  # shellcheck disable=SC2086
  python3 "$DOTFILES/claude/tools/claude-trust.py" set-projects "$HOME/.claude.json" $CLAUDE_TRUST_DIRS
}

# agent-cli-update.timer keeps Claude Code and Codex current (host/agents/agent-cli-update). Each user unit
# names this checkout's script, so it is rendered from its template rather than linked.
CLI_UPDATE_UNITS="$HOME/.config/systemd/user"

cli_update_unit() { sed "s#@DOTFILES@#$DOTFILES#g" "$DOTFILES/host/agents/$1"; }

cli_updater_on() {
  local unit
  for unit in agent-cli-update.service agent-cli-update.timer; do
    [ "$(cli_update_unit "$unit")" = "$(cat "$CLI_UPDATE_UNITS/$unit" 2>/dev/null)" ] || return 1
  done
  systemctl --user is-enabled --quiet agent-cli-update.timer 2>/dev/null &&
    systemctl --user is-active --quiet agent-cli-update.timer 2>/dev/null
}

install_cli_updater() {
  local unit
  user_bus || true
  mkdir -p "$CLI_UPDATE_UNITS" || return 1
  for unit in agent-cli-update.service agent-cli-update.timer; do
    cli_update_unit "$unit" >"$CLI_UPDATE_UNITS/$unit" || return 1
  done
  systemctl --user daemon-reload && systemctl --user enable --now agent-cli-update.timer >/dev/null
}

module_agents() {
  section "agents: Claude Code, Codex, claude/install.sh"
  ensure "Claude Code native install in ~/.local/bin" claude_ok -- install_claude
  ensure "Codex standalone install in ~/.local/bin" codex_ok -- install_codex
  # Both programs read settings for the whole machine there. Empty, a folder changes nothing; one that exists stays as it is.
  ensure "/etc/codex, the folder for machine-wide Codex settings" test -d /etc/codex -- as_root install -d -m 755 /etc/codex
  ensure "/etc/claude-code, the folder for machine-wide Claude Code settings" test -d /etc/claude-code -- \
    as_root install -d -m 755 /etc/claude-code
  ensure "agent-cli-update.timer updates Claude Code and Codex daily" cli_updater_on -- install_cli_updater
  ensure "claude/install.sh links (instructions, settings, skills, hooks, tools)" claude_links_current -- run_claude_install
  ensure "Claude local trust excludes temporary directories" claude_local_trust_ok -- sanitize_claude_local_trust
  claude_plugins
  ensure "Codex reads CLAUDE.md when a folder has no AGENTS.md" codex_fallback_ok -- add_codex_fallback
  ensure "Codex shared model defaults" python3 "$DOTFILES/claude/install-codex-config.py" --check -- \
    python3 "$DOTFILES/claude/install-codex-config.py"
  if [ -f "$HOME/.claude.json" ]; then
    ensure "Claude trusts $CLAUDE_TRUST_DIRS" claude_trust_ok -- add_claude_trust
  else
    skip "$HOME/.claude.json appears after the first claude run; re-run this module after sign-in to trust $CLAUDE_TRUST_DIRS"
  fi
}
