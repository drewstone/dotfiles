#!/usr/bin/env python3
"""Take what the owner types or clicks on a stamped page (page_author.py) to the session that wrote the page, exactly once.

claude/install.sh runs this as a launchd agent on 127.0.0.1:PAGE_FEEDBACK_PORT. It takes only a POST to /feedback from a
file:// page (Origin: null) addressed to this host and port, at most 8 KB, carrying a token page_author.py minted. The token
is the guard: a website, or a sandboxed frame on one, also sends Origin: null, and without it could write to the owner's agents.
Each note is kept in STATE/inbox.jsonl for KEEP_DAYS with the time of every step the page shows: saved (at), delivered
(sentAt), read (readAt), and the author's replies. Two routes take it to its author, and a note goes by one of them once:
  the socket   `page-feedback-send <session id>`, found on PATH, hands the message on its stdin to that live session and
               exits 0 once the session's socket took it. carry() tries again, with growing pauses, until the author's
               transcript shows the note read; a session in the middle of a step reads it when the step ends.
  a hook       process_guard.py gives the author the notes no send has reached it with, on its next tool call. It looks for
               STATE/waiting/<session id>, one file check, which exists only while there is such a note.
A note whose author ended goes to the next session to start in the author's directory (`page_feedback.py --session-start`).
`page-reply <note id> <text>` (`page_feedback.py --reply`) shows the author's answer under the note.

A post carries one of:
  text                                           feedback, sent as typed
  decision, rec, answer (yes, no, stop), text    the answer to one decision, sent with its title and recommendation quoted.
      STATE/answers.jsonl keeps it, so the same decision on that page is sent again only when the page says `change`
  rating (1 to 10)                               one line in STATE/ratings.jsonl, and no message:
      {"at": ISO time, "page": path, "session": id, "name": author, "rating": 7, "auto": false}
  state                                          reads this page's notes, answers and rating back
  pulls                                          what became of the change the page shows (page_state.py)
`auto` marks an automated browser (navigator.webdriver). Its notes, answers and ratings are kept apart from the owner's,
and its message says that the owner did not click.
"""
import contextlib
import datetime as dt
import fcntl
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import page_state
from page_author import PORT, STATE

CLAUDE = Path.home() / ".claude"
LIMIT = 8192
KEEP_DAYS = 30
UNIT_S = float(os.environ.get("PAGE_FEEDBACK_UNIT_S") or 5)  # the first pause between two tries
ANSWERS = {"yes": "YES. Do what the recommendation says.", "no": "NO, change it.",
           "stop": "STOP. Halt this work now, and say what state it is in."}
TURN = threading.Lock()  # one post at a time, but for the one that asks GitHub
AUTOMATED = "An automated browser sent this. It is NOT the owner's answer."


def transcript(sid):
    found = sorted(CLAUDE.glob(f"projects/*/{sid}.jsonl"), key=lambda p: p.stat().st_mtime)
    return found[-1] if found else None


def trace(note):
    """"read" once the author's transcript shows the note as a prompt, or taken in when a step ended; "queued" once it
    shows the note waiting for that; else None. A tool result that quotes the inbox is neither."""
    marker, path, seen = f"[page feedback {note['id']}]", transcript(note["sid"]), None
    if not path:
        return None
    with open(path, "rb") as fh:
        fh.seek(note.get("offset", 0))
        lines = [line for line in fh.read().splitlines() if marker.encode() in line]
    for line in lines:
        try:
            entry = json.loads(line)
            if (entry["type"] == "user" and isinstance(entry["message"]["content"], str)
                    or entry["type"] == "attachment" and entry["attachment"]["type"] == "queued_command"):
                return "read"
            seen = "queued" if entry["type"] == "queue-operation" and entry.get("operation") == "enqueue" else seen
        except (ValueError, KeyError, TypeError):
            pass
    return seen


def session_of(pid):
    """The id of the Claude Code session that process pid runs, "" when it runs none, or None for a session file met half
    written: Claude Code rewrites it in place."""
    for _ in range(3):
        try:
            return json.JSONDecoder().raw_decode((CLAUDE / "sessions" / f"{pid}.json").read_text().lstrip())[0]["sessionId"]
        except (ValueError, KeyError, TypeError):
            time.sleep(0.05)
        except OSError:
            return ""
    return None


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except (OSError, TypeError):
        return False


def running(sid):
    """The pid of the process that is session sid now, or None."""
    pids = (int(p.stem) for p in (CLAUDE / "sessions").glob("*.json") if p.stem.isdigit())
    return next((pid for pid in pids if session_of(pid) == sid and alive(pid)), None)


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


@contextlib.contextmanager
def inbox():
    """Every kept note, locked, and written back with the waiting marks when the caller is done with them."""
    with os.fdopen(os.open(STATE / "inbox.jsonl", os.O_RDWR | os.O_CREAT, 0o600), "r+") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        before = fh.read()
        notes = [json.loads(line) for line in before.splitlines() if line.strip()]
        yield notes
        after = "".join(json.dumps(n) + "\n" for n in notes)
        if after != before:
            fh.seek(0)
            fh.truncate()
            fh.write(after)
            fh.flush()
        waiting, marks = {n["sid"] for n in notes if unsent(n)}, STATE / "waiting"
        marks.mkdir(mode=0o700, exist_ok=True)
        for sid in waiting:
            (marks / sid).touch()
        for mark in marks.iterdir():
            if mark.name not in waiting:
                mark.unlink(missing_ok=True)


def unsent(note):
    """True while no route has the note: it is not read, not in its author's queue, and no send is under way."""
    return not (note.get("readAt") or note.get("sentAt") or note.get("trying"))


def update(note_id, when=lambda note: True, **fields):
    """The note with these fields set, or None when it is gone or `when` says no."""
    with inbox() as notes:
        note = next((n for n in notes if n["id"] == note_id and when(n)), None)
        if note:
            note.update(fields)
        return note and dict(note)


def deliver(record, text, auto):
    """Keep a note for the page's author and start taking it there."""
    path, note_id = transcript(record["sid"]), secrets.token_hex(6)
    said = f"{AUTOMATED}\n{text}" if auto else text
    note = {"id": note_id, "sid": record["sid"], "name": record["name"], "cwd": record["cwd"], "page": record["page"], "text": text,
            "auto": auto, "at": time.time(), "offset": path.stat().st_size if path else 0,  # a read shows after this offset
            "message": f"[page feedback {note_id}] {record['page']}\n{said}\n"
                       f"(Your answer shows on the page under this note when you run: page-reply {note_id} \"<what you did>\")"}
    with inbox() as notes:
        notes[:] = [n for n in notes if n["at"] > time.time() - KEEP_DAYS * 86400] + [note]
    threading.Thread(target=carry, args=(note_id,), daemon=True).start()
    return note


def carry(note_id):
    """Send a note to its author's session and watch the transcript until it is read. The pause between
    two sends doubles from UNIT_S, up to 12 of them while the author runs and 720 once it ended: that session may be resumed."""
    pause, sender = UNIT_S, shutil.which("page-feedback-send")
    while note := next((n for n in rows("inbox") if n["id"] == note_id and not n.get("readAt")), None):
        pid = running(note["sid"])  # before the transcript: one that ended has written all it will
        seen = trace(note)
        if seen == "read":
            update(note_id, readAt=time.time(), sentAt=note.get("sentAt") or time.time(), trying=None)
            return
        if note.get("sentAt") and not (alive(note.get("pid")) and session_of(note["pid"]) in (None, note["sid"])):
            # its session ended with the note still in the queue
            path = transcript(note["sid"])
            update(note_id, sentAt=None, pid=None, offset=path.stat().st_size if path else 0)
        elif pid and seen == "queued" and not note.get("sentAt"):  # a send cut off after the socket took the note
            update(note_id, sentAt=time.time(), pid=pid, trying=None)
        elif note.get("trying"):  # that send left no trace, so the note may go again, by either route
            update(note_id, trying=None)
            continue
        elif pid and sender and not note.get("sentAt") and update(note_id, unsent, trying=time.time(), tries=note.get("tries", 0) + 1):
            try:
                run = subprocess.run([sender, note["sid"]], input=note["message"], capture_output=True, text=True, timeout=4 * pause)
                update(note_id, trying=None, **({"sentAt": time.time(), "pid": pid} if run.returncode == 0 else {}))
            except (OSError, subprocess.SubprocessError):
                pass  # `trying` stays until the transcript is read again: the socket may have the note
        pause = UNIT_S if seen == "queued" else pause  # nothing left to send: the page shows the read soon after it happens
        time.sleep(pause)
        pause = min(pause * 2, (12 if pid else 720) * UNIT_S)


def view(note):
    """What the page shows of a note: its words, the time of each step, the replies, and where it is now."""
    name, later = note.get("name") or "its author", f"the next session started in {note['cwd']}"
    if note.get("readAt"):
        said = f"Read by {name}." if note.get("by") in (None, note["sid"]) else f"Read by a later session in {note['cwd']}."
    elif note.get("sentAt"):
        said = f"Delivered to {name}, which reads it when its step ends."
    elif running(note["sid"]):
        tries = note.get("tries", 0)
        said = f"Saved. {name} has not taken it in {tries} tries; trying again by itself." if tries > 1 else f"Saved. Sending it to {name}."
    else:
        said = f"Saved. {name} is not running, so {later} gets it."
    return {**{k: note.get(k) for k in ("id", "text", "at", "sentAt", "readAt")}, "replies": note.get("replies", []), "message": said,
            "ok": not said.endswith("gets it.")}


def answers(record, auto):
    """The latest answer to each decision on this page, by its title and recommendation."""
    return {(r["decision"], r["rec"]): r for r in rows("answers") if r["page"] == record["page"] and r["auto"] == auto}


def outcome(answer):
    """An answer as the page shows it: its row, and what became of the note that carries it."""
    note = next((n for n in rows("inbox") if n["id"] == answer["id"]), None)
    went = view(note) if note else {"ok": True, "message": "Delivered.", "replies": []}  # older than KEEP_DAYS
    return {**went, **{k: answer[k] for k in ("decision", "rec", "answer", "text")}}


def decide(record, body, auto):
    """Send the answer to one decision, once: a second click, a second tab or a reload gets the first one's outcome."""
    decision, rec, text = (str(body.get(k) or "").strip() for k in ("decision", "rec", "text"))
    choice, earlier = body.get("answer"), answers(record, auto).get((decision, rec))
    if not decision or choice not in ANSWERS:
        return {"ok": False, "message": "Refused: an answer names its decision and is yes, no or stop."}
    if earlier and (not body.get("change") or (earlier["answer"], earlier["text"]) == (choice, text)):
        return outcome(earlier)
    who = "" if auto else "The owner answered this decision with the button on the page."
    words = re.sub(r"(?i)^recommendation:\s*", "", rec)  # the kit's own label; the words under it stay exact
    note = deliver(record, "\n".join(filter(None, (
        who, f'Decision: "{decision}"', f'Recommendation: "{words}"' if rec else "Recommendation: the page states none.",
        f"Answer: {ANSWERS[choice]}", f'Words with it: "{text}"' if text else "",
        f"This replaces the earlier answer: {ANSWERS[earlier['answer']]}" if earlier else ""))), auto)
    given = {"at": now(), "page": record["page"], "session": record["sid"], "decision": decision, "rec": rec,
             "answer": choice, "text": text, "auto": auto, "id": note["id"]}
    append("answers", given)
    return outcome(given)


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
        if "pulls" in body:
            return self.answer(200, page_state.read(record["page"]))
        with TURN:
            self.take(record, body)

    def take(self, record, body):
        if not record["sid"]:
            return self.answer(403, {"ok": False, "message": "Refused: no session takes feedback for this page."})
        auto, text = body.get("auto") is True, str(body.get("text") or "").strip()
        if "decision" in body:
            return self.answer(200, decide(record, body, auto))
        if "rating" in body:
            return self.answer(200, rate(record, body["rating"], auto))
        if "state" in body:
            asked = {r["id"] for r in rows("answers")}  # an answer shows beside its decision
            return self.answer(200, {"ok": True, "rating": rating_of(record, auto),
                                     "answers": [outcome(a) for a in answers(record, auto).values()],
                                     "notes": [view(n) for n in rows("inbox") if n.get("page") == record["page"]
                                               and n["auto"] == auto and n["id"] not in asked]})
        if not text:
            return self.answer(403, {"ok": False, "message": "Not sent: no text."})
        self.answer(200, view(deliver(record, text, auto)))


def pick_up(sid):
    """The notes this running author was not sent, as context for the tool call it is making."""
    with inbox() as notes:
        mine = [n for n in notes if n["sid"] == sid and unsent(n)]
        for note in mine:
            note["readAt"] = time.time()
        return "\n\n".join(n["message"] for n in mine)


def session_start():
    """Print the notes for this session's directory that its author did not read before it ended, or was not sent yet."""
    start = json.load(sys.stdin)
    cwd, sid, lost = start.get("cwd"), start.get("session_id"), []
    if not (STATE / "inbox.jsonl").exists():
        return
    with inbox() as notes:
        for note in notes:
            if note["cwd"] != cwd or note.get("readAt") or not (unsent(note) if note["sid"] == sid else not running(note["sid"])):
                continue
            if trace(note) != "read":
                lost.append(note["message"])
                note["by"] = sid
            note["readAt"] = time.time()
    if lost:
        print("The owner left this feedback on review pages, and it never reached the session that wrote the page:\n\n" + "\n\n".join(lost))


def reply(note_id, text):
    """Show the author's answer under its note. A reply is also proof that the note was read."""
    with inbox() as notes:
        note = next((n for n in notes if n["id"] == note_id), None)
        if not note or not text.strip():
            sys.exit(f"page-reply: no note {note_id}" if not note else "page-reply: no text")
        note["readAt"] = note.get("readAt") or time.time()
        note["replies"] = [*note.get("replies", []), {"at": time.time(), "text": text.strip()}]
        print(f"shown under the note on {note.get('page')}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--session-start"]:
        session_start()
    elif sys.argv[1:2] == ["--reply"]:
        reply(sys.argv[2] if len(sys.argv) > 2 else "", " ".join(sys.argv[3:]))
    else:
        STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        for kept in rows("inbox"):  # a restart takes up every note again
            if not kept.get("readAt"):
                threading.Thread(target=carry, args=(kept["id"],), daemon=True).start()
        ThreadingHTTPServer(("127.0.0.1", PORT), Feedback).serve_forever()
