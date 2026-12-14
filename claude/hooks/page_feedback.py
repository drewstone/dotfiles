#!/usr/bin/env python3
"""Take feedback the owner types on a stamped page (page_author.py) to the session that wrote the page, exactly once.

claude/install.sh runs this as a launchd agent on 127.0.0.1:PAGE_FEEDBACK_PORT. It takes only a POST to /feedback from a
file:// page (Origin: null) addressed to this host and port, at most 8 KB, carrying a token page_author.py minted. The token
is the guard: a website, or a sandboxed frame on one, also sends Origin: null, and without it could write to the owner's agents.
`page-feedback-send <session id>`, found on PATH, hands the message on its stdin to that live session and exits 0 once the
session's socket took it. A session in the middle of a step reads it when the step ends, which can be minutes later.
Each message carries an id and waits in STATE/inbox.jsonl until the author's transcript shows it read. The next session to
start in the author's directory (`page_feedback.py --session-start`, a SessionStart hook) drops the read ones, leaves the
ones a running author still holds, and prints the rest: those no session took, and those whose taker ended first.
"""
import fcntl
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from page_author import PORT, STATE

CLAUDE = Path.home() / ".claude"


def transcript(sid):
    found = sorted(CLAUDE.glob(f"projects/*/{sid}.jsonl"), key=lambda p: p.stat().st_mtime)
    return found[-1] if found else None


def read(row):
    """True once the author's transcript shows the message read: as a prompt, or taken in when a step ended. The line
    Claude Code writes when it queues the message, or a tool result that quotes the inbox, is not a read."""
    marker, path = f"[page feedback {row.get('id')}]", transcript(row.get("sid"))
    if not path:
        return False
    with open(path, "rb") as fh:
        fh.seek(row.get("offset", 0))
        lines = [line for line in fh.read().splitlines() if marker.encode() in line]
    for line in lines:
        try:
            entry = json.loads(line)
            if (entry["type"] == "user" and isinstance(entry["message"]["content"], str)
                    or entry["type"] == "attachment" and entry["attachment"]["type"] == "queued_command"):
                return True
        except (ValueError, KeyError, TypeError):
            pass
    return False


def holds(pid, sid):
    """True while process pid is still Claude Code session sid: a message its socket took waits in its queue."""
    try:
        os.kill(pid, 0)
        return json.JSONDecoder().raw_decode((CLAUDE / "sessions" / f"{pid}.json").read_text().lstrip())[0]["sessionId"] == sid
    except (OSError, ValueError, KeyError, TypeError):
        return False


def queue(row):
    with os.fdopen(os.open(STATE / "inbox.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600), "a") as inbox:
        fcntl.flock(inbox, fcntl.LOCK_EX)  # session_start rewrites the inbox under this lock
        inbox.write(json.dumps(row) + "\n")


class Feedback(BaseHTTPRequestHandler):
    def answer(self, code, ok, message):
        data = json.dumps({"ok": ok, "message": message}).encode()
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", "null")  # lets the file:// page read the answer
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if (self.headers.get("Origin") != "null" or self.path != "/feedback" or not 0 < size <= 8192
                or self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")):
            return self.answer(403, False, "Refused: only a stamped page on this computer can send feedback.")
        try:
            body = json.loads(self.rfile.read(size))
            token, text = str(body["token"]), str(body["text"]).strip()
            record = json.loads((STATE / "tokens" / f"{token}.json").read_text()) if re.fullmatch(r"[\w-]{24}", token) else None
        except (ValueError, KeyError, TypeError, OSError):
            record, text = None, ""
        if not record or not text:
            return self.answer(403, False, "Refused: unknown page token, or no text.")
        path, sid = transcript(record["sid"]), record["sid"]
        row = {"id": secrets.token_hex(6), "sid": sid, "cwd": record["cwd"], "at": time.time(), "pid": None,
               "offset": path.stat().st_size if path else 0}  # a read shows after this offset
        row["message"] = f"[page feedback {row['id']}] {record['page']}\n{text}"
        sender, run, why = shutil.which("page-feedback-send"), None, "no page-feedback-send on PATH"
        try:
            run = sender and subprocess.run([sender, sid], input=row["message"], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.SubprocessError) as error:  # a hung or broken sender still queues
            why = f"page-feedback-send: {type(error).__name__}"
        if run and run.returncode == 0:
            # The session took it; the inbox keeps a copy until its transcript shows it read, for a session that ends first.
            row["pid"] = next((int(p.stem) for p in (CLAUDE / "sessions").glob("*.json") if p.stem.isdigit() and holds(int(p.stem), sid)), None)
            queue(row)
            for _ in range(10):
                if read(row):
                    return self.answer(200, True, f"Delivered to {record['name']}.")
                time.sleep(0.2)
            return self.answer(200, True, f"Sent to {record['name']}, which is mid-step: it reads this when that step ends.")
        if run:
            why = (run.stderr.strip().splitlines() or [f"exit {run.returncode}"])[-1]
        queue(row)
        self.answer(200, False, f"Not delivered to {record['name']} ({why}). The next session started in {record['cwd']} gets it.")


def session_start():
    """Print the feedback for this session's directory that never reached its author, as this session's context, and take
    it out of the inbox. Feedback the author read goes unprinted; feedback a running author still holds stays queued."""
    cwd, path = json.load(sys.stdin).get("cwd"), STATE / "inbox.jsonl"
    if not path.exists():
        return
    with open(path, "r+") as inbox:
        fcntl.flock(inbox, fcntl.LOCK_EX)
        rows = [json.loads(line) for line in inbox if line.strip()]
        mine = [r for r in rows if r["cwd"] == cwd and not read(r)]
        lost = [r for r in mine if not holds(r.get("pid"), r.get("sid"))]
        inbox.seek(0)
        inbox.truncate()
        inbox.writelines(json.dumps(r) + "\n" for r in rows if r["cwd"] != cwd or r in mine and r not in lost)
    if lost:
        print("The owner typed this feedback on review pages, and it never reached the session that wrote the page:\n\n"
              + "\n\n".join(r["message"] for r in lost))


if __name__ == "__main__":
    if sys.argv[1:] == ["--session-start"]:
        session_start()
    else:
        HTTPServer(("127.0.0.1", PORT), Feedback).serve_forever()
