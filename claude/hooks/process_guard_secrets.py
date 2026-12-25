"""Process-guard rules for files that hold secrets.

Secret directories: each file under a guard-config `process_guard.secret_dirs` directory (a path under home) holds one
raw value and no NAME=, so `cut -d= -f1`, which keeps the text before `=`, prints the secret. `secret_dir_public` is a
regex of the file names there that hold no secret.

Credential files: a file that holds credentials whole. CREDENTIAL_NAMES lists the common ones (dotenv files, tool and
cloud credential stores, private keys, vault exports); guard-config `credential_files` adds the operator's, as globs
under home (`.config/acme/**`), and `credential_hint` names the tool that uses them. `credential_public` is a regex of tracked
settings files that look like one and hold no secret, and a dotenv file on this machine passes when its lines hold none.

A read is refused only when its bytes reach the transcript: every stage they flow through is a filter that keeps
them. A program that consumes them passes (`KEY=$(cat f) cmd`, `curl -H "$(cat f)"`, `cat f | sha256sum`, `... | ssh`).
"""
import os
import re

from secret_scan import OPAQUE, find_secrets, guard_config

CONFIG = guard_config("process_guard", {})
SECRET_DIRS = [d.strip("/") for d in CONFIG.get("secret_dirs", [])]
STORE = re.compile(r"(?<![\w-])(?:" + "|".join(map(re.escape, SECRET_DIRS)) + ")/") if SECRET_DIRS else None
NOT_SECRET = re.compile(CONFIG.get("secret_dir_public") or r"(?!)")
VAR = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
GREPS = {"grep", "egrep", "fgrep", "rg"}
SILENT = re.compile(r"^-[a-zA-Z]*[clLq]")  # a grep reporting a count, file names or nothing
READERS = GREPS | {"cat", "cut", "sed", "awk", "gawk", "head", "tail", "less", "more", "strings", "xxd", "od", "hexdump",
                   "base64", "nl", "paste", "sort", "uniq", "tr", "column", "tee", "diff", "dd", "jq"}
FILTERS = READERS | {"echo", "printf", "print"}

CREDENTIAL_NAMES = (
    r"\.env(?:\.(?!example|sample|template|dist|defaults|schema)[\w-]+)*|[\w-]+\.env|\.envrc|\.netrc|\.git-credentials|\.pgpass"
    r"|\.aws/credentials|\.docker/config\.json|\.kube/config|\.config/gh/hosts\.yml|\.codex/auth\.json"
    r"|\.claude/\.credentials\.json|\.config/(?:[\w.@-]+/)*[\w.-]*credentials[\w.-]*|\.ssh/id_[\w-]+(?![\w.-]*\.pub)"
    r"|[\w.-]*vault[\w-]*[._-]export[\w-]*\.(?:json|ya?ml|env|txt|csv)")
CREDENTIAL_KIND = "credential-read"
OVERRIDE = "CC_ALLOW_ENV_DUMP"  # the owner's session switch for values in the transcript, shared with env-dump
CREDENTIAL_READERS = (READERS | {"bat", "batcat", "tac", "yq", "gron"}) - {"tee"}  # tee's file words are what it writes
PROGRAM_FIRST = GREPS | {"sed", "awk", "gawk", "jq", "yq", "tr"}  # their first word is a pattern or a program, not a file
INLINE = re.compile(r"^(?:python[\d.]*|node|nodejs|deno|bun|ruby|perl|php)$")
PRINTS = re.compile(r"\bprint|\bpp\(|sys\.std(?:out|err)|console\.\w+\(|process\.std(?:out|err)|\bputs\b|\bsay\b|\becho\b|\bwarn\b|var_dump")
OPENS = re.compile(r"\bopen\s*\(|\bread(?:File|FileSync|TextFile|_text|_bytes|lines)?\b|file_get_contents|\bslurp\b|Bun\.file|\bcat\b")
QUOTED = re.compile(r"""["']([^"'\n]{2,300})["']""")
NAMES = re.compile(r"^(?:\.\s*\|\s*)?(?:keys(?:_unsorted)?(?:\s*\[\])?|length|type)$")
EXAMPLE = re.compile(r"example|sample|template|readme|\.md$|^(?:process|meta)\.env$", re.I)
PUBLIC_FILE = re.compile(CONFIG.get("credential_public") or r"(?!)")
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASS|CREDENTIAL|AUTH|COOKIE|DSN|PRIVATE|(?:^|_)PAT(?:_|$)", re.I)
PUBLIC_NAME = re.compile(r"(?:_FILE|_PATH|_DIR|_SOCK|NAME|_IDS?|PUBLIC_KEY\w*)$", re.I)


def glob_regex(glob):
    """An operator glob under home as a regex: `**` crosses directories, `*` stays in one."""
    return "".join(".*" if part == "**" else "[^/]*" if part == "*" else re.escape(part) for part in re.split(r"(\*\*|\*)", glob.strip("/")))


CREDENTIAL = re.compile(r"(?:^|(?<=/))(?:" + "|".join([CREDENTIAL_NAMES, *map(glob_regex, CONFIG.get("credential_files", []))]) + r")(?![\w.-])")


def values(word, ctx):
    """The word, then the word with each variable replaced by what assignments and loops gave it."""
    found = [word]
    for m in VAR.finditer(word):
        name = m.group(1) or m.group(2)
        loop = ctx.loops.get(name)
        held = (loop[1] if loop[0] == "words" else [w for a in loop[1] for w in a]) if loop else []
        found += [word.replace(m.group(0), v) for v in held + [ctx.vars.get(name, "")]]
    return found


def stage_read(seg, argv, ctx):
    """The secret file this pipeline stage reads, or None."""
    if STORE is None or seg.writes or not argv:
        return None
    prog, args = os.path.basename(argv[0]), argv[1:]
    # Given the directory itself, only these reach its files; any other reader just fails on a directory.
    walks = prog == "rg" or (prog in GREPS and any(re.match(r"^-[a-zA-Z]*[rR]", a) for a in args))
    if prog not in READERS or (prog in GREPS and any(SILENT.match(a) for a in args)):
        return None
    for word in args + seg.inputs:
        for v in values(word, ctx):
            if STORE.search(v + "/" if walks else v) and not NOT_SECRET.search(v):
                return f"{prog} of {v}"
    relative = any(a and a[0] not in "-/~$" for a in args)
    return f"{prog} in {ctx.cwd}" if relative and ctx.cwd and STORE.search(ctx.cwd + "/") else None


def credential(word, cwd=None, walk=False):
    """Whether the word names a credential file: as written, or as a relative path under cwd. A walking reader
    (`grep -r`, the Grep tool) is also asked about the directory itself."""
    if not word or word[0] in "-!" or word[:2] == ":!":  # an option, or a file the search leaves out
        return False
    plain = word.replace("${HOME}", "~").replace("$HOME", "~").rstrip("/")
    forms = [plain] + ([os.path.normpath(os.path.join(cwd, plain))] if cwd and plain[:1] not in ("/", "~", "$") else [])
    return any(CREDENTIAL.search(form + "/" if walk else form) and not EXAMPLE.search(os.path.basename(form)) and not PUBLIC_FILE.search(form) for form in forms)


def holds_no_secret(word, cwd):
    """A dotenv file on this machine whose every line is a NAME=value with no secret in plain text: the names say none, or dotenvx
    encrypted it. A file that cannot be read, or that is no dotenv file, is judged by its name."""
    path = os.path.expanduser(word.replace("${HOME}", "~").replace("$HOME", "~"))
    path = path if path[:1] == "/" else os.path.join(cwd, path) if cwd else ""
    if not re.search(r"\.env(?:\.[\w-]+)*$|\.envrc$", path) or "$" in path:
        return False
    try:
        with open(path) as fh:
            text = fh.read(262145)
    except (OSError, ValueError):
        return False
    if len(text) > 262144 or next(find_secrets(text), None):
        return False
    for line in filter(None, map(str.strip, text.splitlines())):
        m = re.match(r"(?:export\s+)?([A-Za-z_]\w*)=(.*)$", line)
        value = m and m.group(2).strip().strip("\"'")
        if line[0] != "#" and (not m or re.search(r"://[^/\s:@]*:[^/\s@]+@", value) or value and not value.startswith(("encrypted:", "$")) and (
                               (re.fullmatch(OPAQUE, value) or SECRET_NAME.search(m.group(1))) and not PUBLIC_NAME.search(m.group(1)))):
            return False
    return True


def grep_shows_no_secret(argv, loaded):
    """Whether this grep over an environment can print no secret value: it counts, prints names, or matches no secret's line. loaded:
    the values are not this session's, so only whole non-secret names (`^PATH=`) show that."""
    prog, args = os.path.basename(argv[0]), argv[1:]
    if prog not in GREPS:
        return False
    flags = "".join(a[1:] for a in args if re.match(r"-[a-zA-Z]+$", a))
    if any(SILENT.match(a) for a in args) or names_only(prog, args):
        return True
    names = r"\^(?:[\w()*+\\-]|\[[\w-]+\]|\|(?=\^|[^()]*\)))+"  # -o of words anchored at the line's start stops before the `=`
    if "o" in flags and not loaded and any(re.fullmatch(names, a) for a in args):
        return True
    patterns = [b for a, b in zip(args, args[1:]) if a in ("-e", "--regexp")] or [a for a in args if a[:1] != "-"][:1]
    if not patterns or "v" in flags or "f" in flags or re.search(r"[ABC]\d*", flags) or any(a.startswith("--") and a not in (
            "--regexp", "--color=never", "--ignore-case") for a in args) or any(SECRET_NAME.search(p) or "$" in p for p in patterns):
        return False
    if loaded:
        return all(re.fullmatch(r"\^?\((?:\w{3,}\|?)+\)=.*", p) or all(re.match(r"\^?\w{3,}=", part) for part in p.replace("\\|", "|").split("|")) for p in patterns)
    try:
        found = [re.compile(p.replace("\\|", "|"), re.I) for p in patterns]
    except re.error:
        return False
    return not any(p.search(f"{k}={v}") for k, v in os.environ.items() if SECRET_NAME.search(k) and not PUBLIC_NAME.search(k) for p in found)


def names_only(prog, args):
    """A stage that prints names and no values: `grep -o '<names>='`, `jq keys`."""
    program = next((a for a in args if a[:1] != "-"), "")
    if prog in GREPS:
        return any(re.match(r"^-[a-zA-Z]*o", a) for a in args) and bool(re.search(r"=$|^\^?\[[\w-]+\](?:\[[\w-]+\])?[*+]$", program))
    return prog in ("jq", "yq") and bool(NAMES.match(program.strip()))


def credential_read(seg, argv, ctx):
    """The credential file this pipeline stage prints, or None. A reader given the file prints it; so does an inline
    program (`python3 -c`, `node -e`, a heredoc fed to one) that names the file in a string, opens or reads a file and
    prints anything. A script file, a tool given the path, and an inline program that only loads the file
    (`load_dotenv('.env')`) read it in their own process and pass."""
    if seg.writes or not argv:
        return None
    prog, args = os.path.basename(argv[0]), argv[1:]
    if INLINE.match(prog):
        flag = r"^-[a-zA-Z]*c$" if prog.startswith("python") else r"^-[a-zA-Z]*[epE]$|^--(?:eval|print)$"
        at = next((k for k, a in enumerate(args) if re.match(flag, a)), None)
        code = args[at + 1] if at is not None and at + 1 < len(args) else "\n".join(seg.heredocs) if all(a[:1] == "-" for a in args) else ""
        if OPENS.search(code) and (PRINTS.search(code) or (at is not None and "p" in args[at])):
            return next((f"{prog} read of {text}" for text in QUOTED.findall(code) if credential(text, ctx.cwd)
                         and (ctx.remote or not holds_no_secret(text, ctx.cwd))), None)
        return None
    if prog not in CREDENTIAL_READERS or (prog in GREPS and any(SILENT.match(a) for a in args)):
        return None
    if prog == "sed" and any(re.match(r"^-[a-zA-Z]*i|^--in-place", a) for a in args):  # edits in place and prints nothing
        return None
    words = [a[3:] for a in args if a.startswith("if=")] if prog == "dd" else [a for a in args if a[:1] != "-"]
    if prog in PROGRAM_FIRST and not any(re.match(r"^-[a-zA-Z]*[ef]$|^--(?:regexp|file|expression)\b", a) for a in args):
        if names_only(prog, args):
            return None
        words = words[1:]
    walks = prog == "rg" or (prog in GREPS and any(re.match(r"^-[a-zA-Z]*[rR]", a) for a in args))
    for word in words + seg.inputs:
        for v in values(word, ctx):
            if credential(v, ctx.cwd) and (ctx.remote or not holds_no_secret(v, ctx.cwd)) or walks and credential(v, ctx.cwd, True):
                return f"{prog} of {v}"
    return None


def track_secret_read(ctx, seg, argv):
    """Follow a secret read through the flat segment list; a $( )'s segments come just before the command holding it."""
    if ctx.secret_pending:
        label, from_substitution, kind = ctx.secret_pending
        prog = os.path.basename(argv[0]) if argv else ""
        keeps = bool(argv) and not seg.writes and prog in FILTERS and not (
            prog in GREPS and any(SILENT.match(a) for a in argv[1:])) and not (kind == CREDENTIAL_KIND and names_only(prog, argv[1:]))
        if seg.pipe_in or (from_substitution and not seg.substituted):  # the bytes flow into this stage
            ctx.secret_pending = (label, seg.substituted, kind) if keeps else None
        elif not from_substitution:
            flush_secret_read(ctx)
    read, kind = stage_read(seg, argv, ctx), "env-dump"
    if not read:
        read, kind = credential_read(seg, argv, ctx), CREDENTIAL_KIND
    if read and not ctx.secret_pending:
        ctx.secret_pending = (read, seg.substituted, kind)


def flush_secret_read(ctx):
    if ctx.secret_pending:
        ctx.events.append((ctx.secret_pending[2], ctx.secret_pending[0]))
        ctx.secret_pending = None


def rule_env_dump(events):
    """A command that prints environment values: environments carry live keys, and the transcript keeps them."""
    found = [e[1] for e in events if e[0] == "env-dump"]
    if not found:
        return None
    return ("env-dump", "print of environment values",
            f"This command prints environment values (`{found[0]}`), and the transcript keeps them; the owner can allow it for a "
            "session with CC_ALLOW_ENV_DUMP=1 (logged). `cut -d= -f1`, `sed` and `awk` print a multi-line value's later lines "
            "whole. A dotenvx file's names: `grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' <file>`; "
            "one non-secret variable: `printenv NAME`; a key by its length: `${#VAR}`. "
            + "".join(f"A ~/{d} file holds one raw value, which a filter prints: use `ls`, `wc -c` or `sha256sum`. " for d in SECRET_DIRS)
            + "Print the names instead (also after `dotenvx run -f <file> --`): `bash -c 'compgen -e'`.", "CC_ALLOW_ENV_DUMP")


def credential_refusal(read):
    hint = CONFIG.get("credential_hint") or ""
    return (CREDENTIAL_KIND, "print of a credential file",
            f"`{read}` prints a credential file, and the transcript keeps what a tool call prints. Run the tool that uses "
            f"the file instead: it reads the file in its own process. {hint + ' ' if hint else ''}To give the value to one "
            "command: `KEY=\"$(cat <file>)\" <command>`. To check the file without its values: `ls -l`, `wc -c`, `sha256sum`, "
            "`jq keys <file>`, or `grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' <file>` for a dotenv file's names. The owner can allow "
            f"it for a session with the same switch as an environment print, {OVERRIDE} (logged).", OVERRIDE)


def rule_credential_read(events):
    """A command that prints a credential file: a reader or an inline program whose output reaches the transcript."""
    found = [e[1] for e in events if e[0] == CREDENTIAL_KIND]
    return credential_refusal(found[0]) if found else None


def rule_credential_tool(payload):
    """The Read tool on a credential file, and the Grep tool printing matching lines from one or from a directory of them."""
    tool, inp = payload.get("tool_name"), payload.get("tool_input") or {}
    path = inp.get("file_path") if tool == "Read" else inp.get("path") if tool == "Grep" and inp.get("output_mode") == "content" else None
    if not isinstance(path, str) or not path:
        return None
    for form in dict.fromkeys((path, os.path.realpath(os.path.expanduser(path)))):  # as written, then with its links followed
        if credential(form, payload.get("cwd")) and not holds_no_secret(form, payload.get("cwd")) or (tool == "Grep" and credential(form, payload.get("cwd"), True)):
            return credential_refusal(f"{tool} of {path}")
    return None
