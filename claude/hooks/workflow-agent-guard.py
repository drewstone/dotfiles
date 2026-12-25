#!/usr/bin/env python3
"""PreToolUse guard on SendMessage: a message to an agent that a running Workflow owns starts a second copy of it, writing the same tree.

An agent has ended when its transcript's last turn is an end_turn reply, a StructuredOutput result (toolEndsTurn), an API error such as a
usage limit, or an interruption. Fail-open: bad input exits 0 silently.
"""
import json
import re
import sys
from pathlib import Path

ENDS = (b'"toolEndsTurn":true', b'"stop_reason":"end_turn"', b'"isApiErrorMessage":true')


def finished(path: Path) -> bool:
    with path.open("rb") as f:
        f.seek(max(0, path.stat().st_size - 262_144))
        lines = f.read().splitlines()
    for line in reversed(lines):
        if b'"toolEndsTurn":true' in line or b'"type":"assistant"' in line:
            return any(end in line for end in ENDS)
        if b'"type":"user"' in line and re.search(rb'"(?:content|text)":\s*"\[Request interrupted by user', line):
            return True
    return False


def main() -> None:
    payload = json.loads(sys.stdin.read())
    target = str(payload["tool_input"].get("to") or "").split(" [")[0].strip()
    transcript = Path(payload["transcript_path"])  # <session>.jsonl, or <session>/subagents/[workflows/<run>/]agent-<id>.jsonl
    parts = transcript.parts
    session = Path(*parts[:parts.index("subagents")]) if "subagents" in parts[:-1] else transcript.with_suffix("")
    if re.fullmatch(r"a[0-9a-f]+", target) and any(
            not finished(p) for p in session.glob(f"subagents/workflows/*/agent-{target}.jsonl")):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason":
              "workflow-agent-guard: a running Workflow owns this agent, and SendMessage would start a second copy writing the same tree. "
              "Wait for its result, or stop the workflow and resume it with an edited script."}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
