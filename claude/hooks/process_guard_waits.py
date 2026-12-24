"""Process-guard rule subagent-monitor: a subagent watching in-session (process_guard.py's docstring)."""


def rule_subagent_monitor(payload):
    """A subagent's call carries its agent id, and its transcript lives under <session>/subagents/."""
    if payload.get("tool_name") != "Monitor" or not (payload.get("agent_id") or "/subagents/" in (payload.get("transcript_path") or "")):
        return None
    return ("subagent-monitor", "Monitor in a subagent",
            "Subagents never watch in-session: each Monitor event wakes you and re-reads your context. Run the wait as one Bash "
            "call with run_in_background, whose exit notifies you once, or in the foreground when it ends within 10 minutes: "
            "`until grep -q '^exit=' <log>; do sleep 15; done; tail -40 <log>`.", None)
