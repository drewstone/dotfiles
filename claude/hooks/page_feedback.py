#!/usr/bin/env python3
"""Take what the owner types or clicks on a stamped page (page_author.py) to the session that wrote the page, exactly once.

claude/install.sh runs this as a launchd agent on 127.0.0.1:PAGE_FEEDBACK_PORT. It takes only a POST to /feedback from a
file:// page (Origin: null) addressed to this host and port, at most 8 KB, carrying a token page_author.py minted. The token
is the guard: a website, or a sandboxed frame on one, also sends Origin: null, and without it could write to the owner's agents.
`page-feedback-send <session id>`, found on PATH, hands the message on its stdin to that live session and exits 0 once the
session's socket took it. A session in the middle of a step reads it when the step ends, which can be minutes later.
Each message carries an id and waits in STATE/inbox.jsonl until the author's transcript shows it read. The next session to
start in the author's directory (`page_feedback.py --session-start`, a SessionStart hook) drops the read ones, leaves the
ones a running author still holds, and prints the rest: those no session took, and those whose taker ended first.

A post carries one of:
  text                                           feedback, sent as typed
  decision, rec, answer (yes, no, stop), text    the answer to one decision, sent with its title and recommendation quoted.
      STATE/answers.jsonl keeps it, so the same decision on that page is sent again only when the page says `change`
  rating (1 to 10)                               one line in STATE/ratings.jsonl, and no message:
      {"at": ISO time, "page": path, "session": id, "name": author, "rating": 7, "auto": false}
  state                                          reads this page's answers and rating back, for a reload
`auto` marks an automated browser (navigator.webdriver). Its answers and ratings are kept apart from the owner's, and its
message says that the owner did not click.
"""
import datetime as dt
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
LIMIT = 8192
ANSWERS = {"yes": "YES. Do what the recommendation says.", "no": "NO, change it.",
           "stop": "STOP. Halt this work now, and say what state it is in."}
AUTOMATED = "An automated browser sent this. It is NOT the owner's answer."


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


def append(name, row):
    with os.fdopen(os.open(STATE / f"{name}.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600), "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)  # session_start rewrites the inbox under this lock
        fh.write(json.dumps(row) + "\n")


def rows(name):
    try:
        with open(STATE / f"{name}.jsonl") as fh:
            fcntl.flock(fh, fcntl.LOCK_SH)
            return [json.loads(line) for line in fh if line.strip()]
    except FileNotFoundError:
        return []


def deliver(record, text):
    """Send text to the page's author and queue it until read. (delivered, what to tell the owner, the message's id)"""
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
        append("inbox", row)
        for _ in range(10):
            if read(row):
                return True, f"Delivered to {record['name']}.", row["id"]
            time.sleep(0.2)
        return True, f"Sent to {record['name']}, which is mid-step: it reads this when that step ends.", row["id"]
    if run:
        why = (run.stderr.strip().splitlines() or [f"exit {run.returncode}"])[-1]
    append("inbox", row)
    return False, f"Not delivered to {record['name']} ({why}). The next session started in {record['cwd']} gets it.", row["id"]


def answers(record, auto):
    """The latest answer to each decision on this page, by its title and recommendation."""
    return {(r["decision"], r["rec"]): r for r in rows("answers") if r["page"] == record["page"] and r["auto"] == auto}


def outcome(answer, record):
    """What became of an answer by now, as the page shows it: its row, delivered or not, and the words for that."""
    waiting = next((r for r in rows("inbox") if r["id"] == answer["id"]), None)
    if waiting and not read(waiting) and not holds(waiting["pid"], waiting["sid"]):
        told = False, f"Not delivered yet: {record['name']} is not running. The next session started in {record['cwd']} gets it."
    elif waiting and not read(waiting):
        told = True, f"Sent to {record['name']}, which reads it when its step ends."
    else:  # out of the inbox: its author read it, or a later session in that directory was given it
        told = True, f"Delivered to {record['name']}." if answer["ok"] else f"Delivered to a later session in {record['cwd']}."
    return {**{k: answer[k] for k in ("decision", "rec", "answer", "text")}, "ok": told[0], "message": told[1]}


def decide(record, body, auto):
    """Send the answer to one decision, once: a second click, a second tab or a reload gets the first one's outcome."""
    decision, rec, text = (str(body.get(k) or "").strip() for k in ("decision", "rec", "text"))
    choice, earlier = body.get("answer"), answers(record, auto).get((decision, rec))
    if not decision or choice not in ANSWERS:
        return {"ok": False, "message": "Refused: an answer names its decision and is yes, no or stop."}
    if earlier and (not body.get("change") or (earlier["answer"], earlier["text"]) == (choice, text)):
        return outcome(earlier, record)
    who = AUTOMATED if auto else "The owner answered this decision with the button on the page."
    words = re.sub(r"(?i)^recommendation:\s*", "", rec)  # the kit's own label; the words under it stay exact
    ok, message, sent = deliver(record, "\n".join(filter(None, (
        who, f'Decision: "{decision}"', f'Recommendation: "{words}"' if rec else "Recommendation: the page states none.",
        f"Answer: {ANSWERS[choice]}", f'Words with it: "{text}"' if text else "",
        f"This replaces the earlier answer: {ANSWERS[earlier['answer']]}" if earlier else ""))))
    append("answers", {"at": now(), "page": record["page"], "session": record["sid"], "decision": decision, "rec": rec,
                       "answer": choice, "text": text, "auto": auto, "ok": ok, "id": sent})
    return {"decision": decision, "rec": rec, "answer": choice, "text": text, "ok": ok, "message": message}


def rate(record, rating, auto):
    if type(rating) is not int or not 1 <= rating <= 10:
        return {"ok": False, "message": "Refused: a rating is a whole number from 1 to 10."}
    if rating != rating_of(record, auto):
        append("ratings", {"at": now(), "page": record["page"], "session": record["sid"], "name": record["name"], "rating": rating, "auto": auto})
    return {"ok": True, "rating": rating, "message": f"Saved: {rating}/10."}


def rating_of(record, auto):
    return next((r["rating"] for r in reversed(rows("ratings")) if r["page"] == record["page"] and r["auto"] == auto), None)


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Feedback(BaseHTTPRequestHandler):
    def answer(self, code, reply):
        data = json.dumps(reply).encode()
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", "null")  # lets the file:// page read the answer
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if (self.headers.get("Origin") != "null" or self.path != "/feedback" or not 0 < size <= LIMIT
                or self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")):
            return self.answer(403, {"ok": False, "message": "Refused: only a stamped page on this computer can send feedback."})
        try:
            body = json.loads(self.rfile.read(size))
            token = str(body["token"])
            record = json.loads((STATE / "tokens" / f"{token}.json").read_text()) if re.fullmatch(r"[\w-]{24}", token) else None
        except (ValueError, KeyError, TypeError, OSError):
            record = None
        if not record:
            return self.answer(403, {"ok": False, "message": "Refused: unknown page token."})
        auto, text = body.get("auto") is True, str(body.get("text") or "").strip()
        if "decision" in body:
            return self.answer(200, decide(record, body, auto))
        if "rating" in body:
            return self.answer(200, rate(record, body["rating"], auto))
        if "state" in body:
            return self.answer(200, {"ok": True, "rating": rating_of(record, auto),
                                     "answers": [outcome(a, record) for a in answers(record, auto).values()]})
        if not text:
            return self.answer(403, {"ok": False, "message": "Not sent: no text."})
        ok, message, _ = deliver(record, f"{AUTOMATED}\n{text}" if auto else text)
        self.answer(200, {"ok": ok, "message": message})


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
        print("The owner left this feedback on review pages, and it never reached the session that wrote the page:\n\n"
              + "\n\n".join(r["message"] for r in lost))


if __name__ == "__main__":
    if sys.argv[1:] == ["--session-start"]:
        session_start()
    else:
        HTTPServer(("127.0.0.1", PORT), Feedback).serve_forever()
