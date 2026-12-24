#!/usr/bin/env python3
"""Stop a session that has been moved below the frontier model: the owner's standing order, 24 December 2026.

A safeguard flag, an overload fallback or an answered dialog can move a session to an older model, and the settings that
should prevent it can be changed by one keypress. So this looks at the model that is really answering:
  PreToolUse  refuses the tool call and ends the turn
  Stop        ends the turn after an answer that used no tool, so no goal or other Stop hook sends it back to work
Not UserPromptSubmit: it carries no model, and judging by the last reply locked out a session already put back on the frontier.
Moved means: the conversation holds a reply from a frontier model, or Claude Code's own notice of a switch. A session that
somebody started on another model, and a helper given a smaller one, are not moved and pass. An older Opus or Fable in a
helper never passes when its lead is on the frontier, because nobody picks one.
Each stop is one line in ~/.local/state/agent-work/model-stops.jsonl. Bad input passes silently.

It never works around a safeguard: the message says to leave the flagged part closed.
"""
import json
import os
import re
import sys
import time

FLOOR = {"opus": (5, 6), "fable": (5, 2)}  # raise this when a better model ships; newer versions pass by themselves
NAME = re.compile(r"claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?!\d)")
LOG = os.path.expanduser("~/.local/state/agent-work/model-stops.jsonl")


def frontier(model):
    """True or False for a model we can place, None for one we cannot."""
    m = NAME.search(model or "")
    if not m:
        return None
    floor = FLOOR.get(m[1])
    return floor is not None and (int(m[2]), int(m[3] or 0)) >= floor if m[1] in (*FLOOR, "sonnet", "haiku") else None


def from_the_end(path, block=1 << 22):
    """A file's lines, last first, read block by block."""
    with open(path, "rb") as f:
        at, rest = f.seek(0, 2), b""
        while at:
            step = min(block, at)
            at -= step
            f.seek(at)
            rest, *lines = (f.read(step) + rest).split(b"\n")
            yield from reversed(lines)
        yield rest


def history(path):
    """(had a frontier reply, last model that replied, last switch notice) from a transcript. It reads back only until one
    shows the session was moved: a whole 300 MB transcript took up to 14.6 s on a loaded host, past this hook's 10 s limit,
    and a hook that runs out of time lets the call through."""
    had, last, notice = False, "", None
    try:
        for line in from_the_end(path):
            if b'"model"' not in line and b"model_refusal_fallback" not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("subtype") == "model_refusal_fallback" and not notice:
                notice = {k: row.get(k) for k in ("timestamp", "originalModel", "fallbackModel", "apiRefusalCategory", "requestId")}
            model = (row.get("message") or {}).get("model") if row.get("type") == "assistant" else None
            if model and not model.startswith("<"):
                had, last = had or bool(frontier(model)), last or model
            if last and (had or notice):
                break
    except OSError:
        pass
    return had, last, notice


def main():
    event = json.load(sys.stdin)
    kind, model, helper = event.get("hook_event_name"), event.get("model") or "", event.get("agent_id")
    if frontier(model) or helper and frontier(model) is False and NAME.search(model)[1] not in FLOOR:
        return  # before the transcript is read: a small helper calls tools all day
    had, last, notice = history(event.get("transcript_path") or "")
    model = model or last
    if frontier(model) is not False or not (had or notice):
        return
    if helper and NAME.search(model)[1] not in FLOOR:
        return
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(os.open(LOG, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600), "a") as log:
        log.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": kind, "model": model,
                              "session": event.get("session_id"), "helper": helper, "cwd": event.get("cwd"),
                              "transcript": event.get("transcript_path"), "notice": notice}) + "\n")
    who = "This helper" if helper else "This session"
    why = f"{who} is answering on {model}, below the frontier model it was given, so it has been stopped."
    fix = ("Work done since the switch is unreviewed. To go on: /model claude-opus-5-6, or /clear and hand over from the last commit. "
           "If a safeguard flagged the work, leave that part closed and carry on with the rest.")
    out = {"continue": False, "stopReason": f"{why} {fix}"}
    if kind == "PreToolUse":
        out["hookSpecificOutput"] = {
            "hookEventName": kind, "permissionDecision": "deny", "permissionDecisionReason": f"{why} Do nothing more. {fix}"}
    print(json.dumps(out))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(0)
