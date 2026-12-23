"""Stamp each page under PAGE_AUTHOR_DIR (default ~/reviews) with the agent that wrote it: its name, how to reach it, and,
where the listener runs, a feedback box, a 1 to 10 rating and an answer button on every decision.

One stamp, put on where the page is written:
  Write         process_guard.py imports this for a call naming an .htm(l) file. The stamp goes in through updatedInput, so
                the harness records the stamped file and the next Edit sees no outside change.
  a command     `page_author.py <page>...` stamps files in place. `viz brief -o` runs it on its output, and tools/open runs
                it on the pages it opens, so a page written and opened in one call shows its stamp in that first tab.
  any script    change-ledger.sh pipes each Claude or Codex call that names a page to `page_author.py --post-tool-use`: a page
                the call wrote and nothing opened gets its stamp then.
The author is the Claude session behind the process (a subagent shares its lead's CLAUDE_PID, so the stamp names the lead),
the lane it runs in (guard-config "page_author"), or its Codex thread. The box posts to page_feedback.py on 127.0.0.1 with a
token minted here: STATE/tokens/<token>.json (0600) names the session the feedback goes to. A page whose author is no Claude
session, or whose machine runs no listener, says how to reach its author and shows no box.
"""
import datetime as dt
import html
import json
import os
import re
import secrets
import socket
import sys
import time
from pathlib import Path
from urllib.parse import unquote

import page_split

STATE = Path.home() / ".local/state/page-author"
PORT = int(os.environ.get("PAGE_FEEDBACK_PORT") or 47219)
LISTENER_JOB = Path.home() / "Library/LaunchAgents/com.dotfiles.page-feedback.plist"  # install.sh writes it

BEGIN, END, BOX = "<!-- page-author -->", "<!-- /page-author -->", 'id="pa-send"'
BLOCK = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", re.S)
PAGE_NAME = re.compile(r"""[^\s"'`<>|;&(){}=,]+\.html?\b""", re.I)
FRESH_S = 120  # a page this call wrote changed this recently, or within the call when the harness gives its duration
HERE = Path(__file__).resolve().parent


def page_path(word):
    """The file a command's word names: ~, $VARS and a file:// URL resolved."""
    word = unquote(re.sub(r"[?#].*$", "", word[7:])) if word.startswith("file://") else word
    return Path(os.path.expanduser(os.path.expandvars(word)))


def is_page(path):
    p = page_path(str(path))
    pages = Path(os.path.expanduser(os.environ.get("PAGE_AUTHOR_DIR") or "~/reviews")).resolve()
    return p.suffix.lower() in (".html", ".htm") and p.parent.resolve().is_relative_to(pages)


def lane():
    """(name, how to reach it) of the lane this process runs in, or None. guard-config "page_author" names the variable that
    holds the lane's status file, <operator>--<lane>.md, and the command that messages a lane, with {lane} in it."""
    from secret_scan import guard_config
    config = guard_config("page_author", {})
    owner, dash, name = Path(os.environ.get(config.get("lane_env", ""), "")).stem.partition("--")
    return (f"{owner}:{name}", config["reach"].replace("{lane}", f"{owner}:{name}")) if dash and config.get("reach") else None


def author():
    """{name, reach, sid, focus, cwd} of the agent this process works for; sid only for a Claude session. None outside one."""
    env, session, lead = os.environ, {}, lane()
    codex = env.get("CODEX_THREAD_ID", "")
    if not (lead and codex):  # a Codex lane inherits the variables of the Claude session that launched it
        try:
            session = json.loads((Path.home() / ".claude" / "sessions" / f"{env['CLAUDE_PID']}.json").read_text())
        except (KeyError, OSError, ValueError):
            pass
    sid, name = session.get("sessionId", ""), session.get("name")
    if not (sid or lead or codex):
        return None
    reach = f'SendMessage to "{name}"' if name else f"claude --resume {sid}" if sid else f"codex resume {codex}"
    known = {"name": name or (sid[:8] if sid else f"Codex {codex[:8]}"), "reach": reach}
    return {**known, **(dict(zip(("name", "reach"), lead)) if lead else {}), "sid": sid, "id": sid or codex,
            "focus": env.get("WARP_FOCUS_URL", "") if sid else "", "cwd": session.get("cwd", "")}


def listening():
    """True where page_feedback.py runs: its launchd job is installed (a restart is no reason to drop a box), or its port answers."""
    try:
        return LISTENER_JOB.exists() or not socket.create_connection(("127.0.0.1", PORT), timeout=0.5).close()
    except OSError:
        return False


def mint(who, page):
    token = secrets.token_urlsafe(18)
    for private in (STATE, STATE / "tokens"):  # tokens and queued feedback are the owner's alone
        private.mkdir(mode=0o700, parents=True, exist_ok=True)
    with os.fdopen(os.open(STATE / "tokens" / f"{token}.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as fh:
        json.dump({"sid": who["sid"], "name": who["name"], "cwd": who["cwd"], "page": str(Path(page).resolve())}, fh)
    return token


def stamp(text, page):
    """text with its author's stamp after <body> in place of any earlier one; None when no agent is behind this process."""
    who = author()
    text = BLOCK.sub("", text)
    at = body_start(text)  # the meta tags ride in the one block: every HTML parser reads them there
    if not who or at is None:
        return None
    e = lambda s: html.escape(str(s), quote=True)
    metas = "".join(f'<meta name="author-{k}" content="{e(v)}">' for k, v in
                    (("session", who["id"]), ("name", who["name"]), ("focus", who["focus"])))
    try:
        shape = f" · {e(page_split.line(page_split.split(text)))}"
    except Exception:  # the split is a label; the stamp never depends on it
        shape = ""
    tab = f' · <a href="{e(who["focus"])}">Open tab</a>' if who["focus"] else ""
    when = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%MZ")
    line = (f'<div>Written by <b>{e(who["name"])}</b>{tab} · Message: <code>{e(who["reach"])}</code> · {e(who["id"][:8])} · '
            f'{e(socket.gethostname().split(".")[0])} · {when}{shape}</div>')
    box = ""
    if who["sid"] and listening():
        scores = "".join(f'<button type="button" data-score="{n}" aria-pressed="false">{n}</button>' for n in range(1, 11))
        config = json.dumps({"url": f"http://127.0.0.1:{PORT}/feedback", "token": mint(who, page), "name": who["name"]}).replace("<", "\\u003c")
        box = (f'<div class="pa-row"><textarea id="pa-text" rows="1" maxlength="6000" aria-label="Feedback" placeholder="Feedback to '
               f'{e(who["name"])}"></textarea><button {BOX} type="button">Send</button><span id="pa-status" role="status"></span></div>'
               f'<div class="pa-row" id="pa-rate" role="group" aria-label="Rate this page from 1 to 10"><span>Rate this page</span>'
               f'<span class="pa-scores">{scores}</span><span id="pa-rated" role="status"></span></div>'
               f'<script>{(HERE / "page_author.js").read_text().replace("__CONFIG__", config)}</script>')
    style = (HERE / "page_author.css").read_text()
    return f'{text[:at]}{BEGIN}{metas}<style>{style}</style><div id="page-author">{line}{box}</div>{END}\n{text[at:]}'


def own(text):
    """True when this agent stamped the page: it may add the box a stamp from before the listener lacks."""
    who = author()
    return bool(who) and f'<meta name="author-session" content="{html.escape(who["id"], quote=True)}">' in text


def body_start(text):
    """Where the visible page begins: after <body>, else before the first tag a head cannot hold (a page may omit <body>)."""
    body = re.search(r"<body\b[^>]*>\n?", text, re.I)
    if body:
        return body.end()
    for tag in re.finditer(r"<style\b.*?</style\s*>|<script\b.*?</script\s*>|<!--.*?-->|<(/?[a-z!]+)", text, re.I | re.S):
        if tag[1] and tag[1].lower() not in ("html", "head", "/head", "meta", "title", "/title", "link", "base", "!doctype"):
            return tag.start()
    return None


def stamp_file(word):
    """Stamp the page a word names, in place, unless it carries another agent's stamp or this agent's with its box.
    Returns what happened, or None when the word names no page."""
    page = page_path(word)
    if not is_page(word) or not page.is_file():
        return None
    with open(page, encoding="utf-8", errors="surrogateescape", newline="") as fh:  # every other byte goes back as it was
        text = fh.read()
    if BEGIN in text and (BOX in text or not own(text) or not listening()):
        return "already stamped"
    stamped = stamp(text, page)
    if not stamped:
        return "not stamped: no agent session, lane or thread in the environment"
    with open(page, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
        fh.write(stamped)
    return "stamped with its author and a feedback box" if BOX in stamped else "stamped with its author; no feedback listener reaches it"


def pre_tool_use(payload):
    """{"updatedInput": stamped input} for a Write of a page, a denial for a page mostly of prose, else {}. Never raises."""
    inp = payload.get("tool_input") or {}
    try:
        if payload.get("tool_name") == "Write" and isinstance(inp.get("content"), str) and is_page(inp.get("file_path") or ""):
            refused = page_split.verdict(inp["content"])  # a page mostly of prose goes back to its author (page_split.py)
            if refused:
                return {"permissionDecision": "deny", "permissionDecisionReason": f"page-split: {refused}"}
            content = stamp(inp["content"], inp["file_path"])
            return {"updatedInput": {**inp, "content": content}} if content else {}
    except Exception:  # a stamp never blocks or breaks a call
        pass
    return {}


def post_tool_use(payload):
    """Stamp the pages this call wrote: each one its command names, or its output when that names at most three (a listing
    names many), or whose folder ~/reviews/<page>/ the command or its directory names (a build run there), that changed
    during the call. A page the call only read keeps its bytes."""
    if os.environ.get("CHANGE_LEDGER_HARNESS") == "codex" and payload.get("session_id"):
        os.environ.setdefault("CODEX_THREAD_ID", payload["session_id"])
    said, printed = (json.dumps(payload.get(k), ensure_ascii=False).replace("\\n", "\n") for k in ("tool_input", "tool_response"))
    listed = set(PAGE_NAME.findall(printed))
    pages = Path(os.path.expanduser(os.environ.get("PAGE_AUTHOR_DIR") or "~/reviews"))
    since = time.time() - max(FRESH_S, float(payload.get("duration_ms") or 0) / 1000 + 5)
    where = f"{said} {payload.get('cwd')}"
    built = {str(p) for p in pages.glob("*.htm*") if re.search(rf"/{re.escape(f'{pages.name}/{p.stem}')}(?![\w.-])", where)}
    os.chdir(payload.get("cwd") or ".")
    for word in set(PAGE_NAME.findall(said)) | (listed if len(listed) <= 3 else set()) | built:
        for page in {page_path(word), pages / page_path(word).name}:  # "$DIR/x.html": the variable is gone by now
            if is_page(page) and page.is_file() and page.stat().st_mtime >= since:
                stamp_file(str(page))


if __name__ == "__main__":
    if sys.argv[1:] == ["--post-tool-use"]:
        post_tool_use(json.load(sys.stdin))
    else:
        for name in sys.argv[1:]:
            told = stamp_file(name)
            if told:
                print(f"{name}: {told}")
