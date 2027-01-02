#!/usr/bin/env -S python3 -S
"""The one PreToolUse Bash guard (also on Write/Edit, Read/Grep and browser calls). It refuses a command only for harm it would do.

  admin-merge   `gh pr merge --admin` (or through a `gh-<name>` wrapper) and branch-protection writes through `gh api`.
  raw-gh        A GitHub write or token read around the operator's gh wrapper; reads pass (process_guard_github.py).
  force-push    a force push to a shared branch (main, master, develop, production, staging, release*), to a branch the command
                does not name, or --mirror. An agent's own branch passes.
  hooks-bypass  a push that skips the global pre-push hook, which reads every commit it sends for secrets and personal details,
                and a change of core.hooksPath. A commit that skips its hooks passes: the push reads it.
  shared-stash  a bare `git stash pop` or `apply` that can take another session's entry (process_guard_git.py).
  mac-build     installs, builds, whole test suites and signoff on a Mac whose guard-config sets `mac_build` (the refusal's
                hint). Up to three test files pass. Override CC_ALLOW_MAC_BUILD=1. no-build-host: process_guard_builds.py.
  pattern-kill  `pkill`, `killall`, and a `kill` fed by `pgrep` or `pidof`, whose pattern names a program every session runs
                (node, chrome, claude, run.sh) or nothing. A pattern that names one job passes: its script, folder, port or id.
  broadcast-kill  `kill 0` and `kill -9 -1`. Both kill rules: override CC_ALLOW_BROADCAST_KILL=1, the owner's for the session.
  prod-d1-read  a SELECT that reads a whole production D1 table (process_guard_d1.py).
  xtrace-secrets  shell tracing (`bash -x`, `set -x`, BASH_XTRACEFD) while the command loads or expands a secret.
  env-dump      environment VALUES in the transcript: a bare `env`, `printenv`, `export -p` or `set`, `/proc/<pid>/environ`, a grep
                of one that can match a secret, `echo $X_TOKEN`, an inline program printing the whole environment, and a file under
                guard-config `secret_dirs`. Names, counts and non-secret variables pass. Override CC_ALLOW_ENV_DUMP=1, the owner's.
  credential-read  a credential file printed into the transcript by a command, the Read tool or the Grep tool
                (process_guard_secrets.py). The Read and Grep hook runs `--read`, which loads the rest of the guard only for a hit.
  refused-call  a call matching an operator rule in `refused_calls` (a purchase, say), and override-grant (process_guard_calls.py).
  archive-scan  a recursive read of a whole guard-config "scan-guard" `archive_roots` tree, a slow drive (process_guard_host.py).
  visible-ui    on the Mac, `screencapture`, and `osascript` that drives a browser or System Events: the owner's screen.
  host-blast    a local verb that can freeze, wedge or unboot the host, and any command naming the disk eraser.
  empty-var-rm  a local rm that an empty variable turns into / or a top-level path. Claude Code holds that call at a menu only a
                person answers, so the refusal names the fix instead.
  Private rules: each file in guard-config `rule_modules` defines process_guard_rule(command, payload) -> None or (rule,
                summary, reason); a module that fails to load or raises is logged and skipped.

The shell text is parsed, so words in a file body, a search pattern or a message are not commands. A wrapper's command (WRAPPERS)
is the command. Commands inside `ssh host '...'`, `bash -c`, `eval`, heredocs fed to a shell and `<runner> ... -- <command>` are
read too, and so is an ad-hoc script the command runs, when this command wrote it or it sits under a temp root. A repository's own
scripts are not. Every denial names the command that is allowed instead and adds one row to ~/.claude/logs/process-guard.log,
key-shaped values redacted. Only a payload that is not JSON passes unread; a command no rule can read is refused.
"""
import json
import os
import re
import shlex
import sys
import time

sys.pycache_prefix = os.path.join(os.path.expanduser("~"), ".cache", "claude-hooks")  # compiled modules, outside the checkout
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
# A deploy replaces these files one by one: a call that starts between two of them is refused, never let through.
sys.excepthook = lambda kind, error, _: (print(f"process-guard: its files are being updated ({error}); run the command again.", file=sys.stderr), os._exit(2))
from process_guard_secrets import flush_secret_read, grep_shows_no_secret, rule_credential_read, rule_credential_tool, rule_env_dump, track_secret_read  # noqa: E402
READ = None
if __name__ == "__main__" and sys.argv[1:] == ["--read"]:  # a Read or Grep call: one rule, and almost every call ends here
    try:
        READ = json.loads(sys.stdin.read())
    except ValueError:
        sys.exit(0)
    if not rule_credential_tool(READ):
        sys.exit(0)
from secret_scan import guard_config, redact  # noqa: E402
from process_guard_host import host_blast_command, rule_archive_scan, rule_empty_var_rm, rule_host_blast, rule_visible_ui  # noqa: E402
from process_guard_git import git_out, rule_shared_stash  # noqa: E402
from process_guard_builds import rule_no_build_host  # noqa: E402
from process_guard_github import rule_raw_gh  # noqa: E402
from process_guard_d1 import rule_prod_d1_read  # noqa: E402
from process_guard_calls import SESSION_ONLY, rule_grant_file, rule_override_grant, rule_refused_call, rule_refused_page  # noqa: E402
sys.excepthook = sys.__excepthook__

CONFIG = guard_config("process_guard", {})
HOME = os.path.expanduser("~")
LOG = os.path.join(HOME, ".claude", "logs", "process-guard.log")

# ---------------------------------------------------------------------------------------
# Shell lexing: a list of simple commands, each a list of words with quotes removed.
# Command substitutions become their own commands; heredoc bodies stay attached to the
# command that reads them.


class Segment:
    def __init__(self):
        self.words = []
        self.heredocs = []  # bodies, in order
        self.writes = []  # output redirection targets
        self.inputs = []  # `< file` input redirection sources
        self.pipe_in = False  # stdin comes from the previous segment through `|`
        self.substituted = False  # inside $( ): its stdout goes to the command holding it


def lex(src):
    segments = []
    _lex(src, 0, segments, stop_paren=False)
    return [s for s in segments if s.words or s.heredocs]


def _lex(src, i, out, stop_paren):
    n = len(src)
    seg = Segment()
    word = []
    started = False
    pending = []  # (delimiter, strip_tabs, segment) waiting for the next newline
    redirect_target = None  # "skip", "heredoc:<dash>", "herestring"
    depth = 0

    def end_word():
        nonlocal word, started, redirect_target
        if started:
            text = "".join(word)
            if redirect_target == "skip":
                seg.writes.append(text)
            elif redirect_target == "input":
                seg.inputs.append(text)
            elif redirect_target and redirect_target.startswith("heredoc"):
                pending.append((text, redirect_target.endswith("-"), seg))
            elif redirect_target == "herestring":
                seg.heredocs.append(text)
            else:
                seg.words.append(text)
            redirect_target = None
        word, started = [], False

    def end_segment():
        nonlocal seg
        end_word()
        if seg.words or seg.heredocs:
            out.append(seg)
        seg = Segment()

    def substitution(j):
        """Lex $( ... ) starting after the opening paren; keep its source in the word."""
        inner = []
        end = _lex(src, j, inner, stop_paren=True)
        for s in inner:
            s.substituted = True
        out.extend(s for s in inner if s.words or s.heredocs)
        word.append("$(" + src[j:end - 1] + ")")
        return end

    def expansion(i):
        """Consume $(( )), $( ) or a backquote at i into the word: the index after it, or None."""
        if src.startswith("$((", i):
            j = src.find("))", i)
            word.append(src[i:] if j < 0 else src[i:j + 2])
            return n if j < 0 else j + 2
        if src.startswith("$(", i):
            return substitution(i + 2)
        if src[i] != "`":
            return None
        j = src.find("`", i + 1)
        out.extend(lex(src[i + 1:n if j < 0 else j]))
        word.append("$(...)")
        return n + 1 if j < 0 else j + 1

    while i < n:
        ch = src[i]
        if ch == "\n":
            end_segment()
            i += 1
            for delim, strip_tabs, owner in pending:
                body = []
                while i < n:
                    j = src.find("\n", i)
                    line = src[i:] if j < 0 else src[i:j]
                    i = n if j < 0 else j + 1
                    if (line.lstrip("\t") if strip_tabs else line) == delim:
                        break
                    body.append(line)
                owner.heredocs.append("\n".join(body))
            pending = []
            continue
        if ch in " \t":
            end_word()
            i += 1
            continue
        if ch == "#" and not started:
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if ch == "\\":
            if i + 1 < n and src[i + 1] == "\n":
                i += 2
                continue
            word.append(src[i + 1] if i + 1 < n else "")
            started = True
            i += 2
            continue
        if ch == "'":
            j = src.find("'", i + 1)
            j = n if j < 0 else j
            word.append(src[i + 1:j])
            started = True
            i = j + 1
            continue
        if ch == '"':
            started = True
            i += 1
            while i < n and src[i] != '"':
                c = src[i]
                if c == "\\" and i + 1 < n and src[i + 1] in '"\\$`\n':
                    if src[i + 1] != "\n":
                        word.append(src[i + 1])
                    i += 2
                elif c in "$`" and (j := expansion(i)) is not None:
                    i = j
                else:
                    word.append(c)
                    i += 1
            i += 1
            continue
        if ch in "$`" and (j := expansion(i)) is not None:
            i, started = j, True
            continue
        if ch in "<>" and i + 1 < n and src[i + 1] == "(" :
            # process substitution <( ... ) / >( ... )
            i = substitution(i + 2)
            started = True
            continue
        if ch in "<>" or (ch == "&" and src.startswith("&>", i)):
            # a pure number just before the operator is a file descriptor
            if started and "".join(word).isdigit():
                word, started = [], False
            end_word()
            if src.startswith("<<<", i):
                redirect_target, i = "herestring", i + 3
            elif src.startswith("<<-", i):
                redirect_target, i = "heredoc-", i + 3
            elif src.startswith("<<", i):
                redirect_target, i = "heredoc", i + 2
            else:
                j = i + 1
                while j < n and src[j] in "<>&|":
                    j += 1
                redirect_target = "input" if src[i:j] == "<" else "skip"
                i = j
                # `>&2`, `2>&1`: the target is attached digits
                while i < n and src[i] in " \t":
                    i += 1
            continue
        if ch == "|" and not src.startswith("||", i) and not (i and src[i - 1] == "|"):
            end_segment()
            seg.pipe_in = True
            i += 2 if src.startswith("|&", i) else 1
            continue
        if ch in ";&|":
            end_segment()
            i += 1
            continue
        if ch == "(":
            end_segment()
            depth += 1
            i += 1
            continue
        if ch == ")":
            end_segment()
            i += 1
            if depth:
                depth -= 1
                continue
            if stop_paren:
                return i
            continue
        word.append(ch)
        started = True
        i += 1
    end_segment()
    for _delim, _strip, owner in pending:
        owner.heredocs.append("")
    return i


# Commands: words with prefixes stripped, the environment they run with, and where.

ASSIGN = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.S)
KEYWORDS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "for", "in", "!", "{", "}", "case", "esac"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}


class Command:
    def __init__(self, argv, env, ctx, seg, upstream, piped_from):
        self.argv, self.env, self.remote, self.cwd, self.ctx = argv, env, ctx.remote, ctx.cwd, ctx
        self.origin = ctx.origin  # the script file this command was read from, if any
        self.tainted = frozenset(ctx.tainted)  # taint as of this command, not the end of the script
        self.stream_tainted = upstream  # stdin carries pids from a pattern match
        self.loops = dict(ctx.loops)  # loop variables as of this command
        self.upstream = piped_from  # the argvs piped into this command
        self.prefix = seg.words[:len(seg.words) - len(argv)]  # env assignments and wrappers (sudo, env, command, xargs)
        self.via_xargs = "xargs" in self.prefix  # this command's arguments come from its stdin through xargs
        tee = [a for a in argv[1:] if not a.startswith("-")] if self.prog == "tee" else []
        self.writes = list(seg.writes) + tee  # files this command writes: redirection targets, and tee's arguments
        self.heredocs, self.inputs = seg.heredocs, seg.inputs  # heredoc and herestring bodies, and `< file` sources, fed to its stdin
        self.stashed = ctx.stashed  # this command pushed a stash before this point
        self.shell_vars = dict(ctx.vars)  # the shell's variables, without this command's own prefix assignments

    @property
    def prog(self):
        return os.path.basename(self.argv[0]) if self.argv else ""


class Context:
    """State shared by the commands of one shell: exported variables and cwd."""

    def __init__(self, cwd, remote, events=None, host=None):
        self.vars = {}
        self.cwd = cwd
        self.remote = remote
        self.host = host  # the ssh host a remote context runs on
        self.events = [] if events is None else events  # ("secret", what, traced), ("env-dump", what), ("credential-read", what)
        self.xtrace = False  # this shell prints each command with its expansions (set -x, bash -x)
        self.git_init = False
        self.scratch_package = False  # a package.json was created here (npm init, > package.json)
        self.written = {}  # path -> heredoc body written to it earlier in this command
        self.depth = 0  # nesting of scripts read from files
        self.origin = None
        self.tainted = set()  # variables holding pids from a pattern match (pgrep <pattern>, pidof)
        self.stream_tainted = False  # the previous pipeline stage emits such pids
        self.loops = {}  # loop variable -> ("words", words, cwd, vars) or ("chain", upstream argvs, cwd, vars)
        self.chain = []  # argvs of the pipeline so far, for what feeds `xargs` or `while read`
        self.env_pending = None  # an env dump upstream in this pipeline, cleared by a names-only stage
        self.secret_pending = None  # a secret file's bytes still flowing, see process_guard_secrets
        self.loaded = False  # a vault or a sourced file put values into this environment
        self.stashed = False  # a `git stash` / `stash push` ran earlier in this command


# Programs that run the command after their options, here, in a container or on a pod: the words they take first (a duration,
# profile, container or pod) and their options that take a value. `--` ends their options; `command -v` looks a name up.
WRAPPERS = {"env": (0, "-u -C -S"), "command": (0, ""), "exec": (0, "-a"), "setsid": (0, ""), "stdbuf": (0, "-i -o -e"),
            "watch": (0, "-n"), "sudo": (0, "-u -g -C -D -h -p -R -T -U"), "nice": (0, "-n"), "timeout": (1, "-s -k"),
            "rtk proxy": (0, ""), "rtk": (0, ""), "xargs": (0, "-I -n -P -L -s -E -d"), "npx": (0, "-p --package"),
            "corepack": (0, ""),
            "uv run": (0, "--with -p --python --project --directory --package --env-file"), "poetry run": (0, "-C -P --directory"),
            "dotenvx run": (0, "-f -fk --env-file --env-keys-file -e --env"), "op run": (0, "--env-file"), "doppler run": (0, "-p -c"),
            "infisical run": (0, "--env --path"), "aws-vault exec": (1, "-d --duration --region"),
            "docker exec": (1, "-e -u -w --env --env-file --user --workdir"), "docker compose exec": (1, "-e -u -w --env --user --workdir"),
            "kubectl exec": (1, "-n -c --namespace --container --context")}


def strip_prefix(words):
    env, i = {}, 0
    while i < len(words):
        w = words[i]
        m = ASSIGN.match(w)
        name = next((n for n in WRAPPERS if [os.path.basename(w)] + words[i + 1:i + len(n.split())] == n.split()), None)
        if m:
            env[m.group(1)] = m.group(2)
            i += 1
        elif w in KEYWORDS or w in ("nohup", "time", "builtin", "caffeinate", "noglob"):
            i += 1
        elif name:
            (before, values), i = WRAPPERS[name], i + len(name.split())
            while i < len(words) and words[i] != "--" and (words[i][:1] == "-" or before) and not (
                    name == "command" and words[i] in ("-v", "-V")):
                before -= words[i][:1] != "-"
                i += 2 if words[i] in values.split() else 1
            i += words[i:i + 1] == ["--"]
        else:
            break
    return env, words[i:]


VAR = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")


def expand_path(path, base, env=None):
    """Resolve a path the way the shell would, or None when it depends on something unknown."""
    if path is None:
        return None
    values = dict(env or {})
    values.setdefault("HOME", HOME)

    def var(m):
        value = values.get(m.group(1) or m.group(2))
        if value is None:
            return m.group(0)
        if value.startswith("$(mktemp"):
            return "/tmp/mktemp"
        return value

    path = VAR.sub(var, path)
    if path == "~" or path.startswith("~/"):
        path = HOME + path[1:]
    if "$" in path or "`" in path:
        return None
    if base is None and not path.startswith("/"):
        return None
    return os.path.normpath(os.path.join(base or "/", path))


SSH_VALUE = set("bcDEeFIiJLlmOopQRSWw")


def ssh_target(args):
    """Return (host, remote command words) of an ssh invocation."""
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            i += 1
            break
        if a.startswith("-") and len(a) > 1:
            for k, ch in enumerate(a[1:]):
                if ch in SSH_VALUE:
                    if k == len(a) - 2:
                        i += 1
                    break
            i += 1
            continue
        break
    return (args[i], args[i + 1:]) if i < len(args) else (None, [])


PGREP_VALUE = {"-P", "--parent", "-u", "--euid", "-U", "--uid", "-g", "--pgroup", "-G", "--group", "-s",
               "--session", "-t", "--terminal", "-F", "--pidfile", "-d", "--delimiter", "--ns", "--nslist",
               "-r", "--runstates", "--signal"}


def references(text, names):
    return any(m.group(1) in names or m.group(2) in names for m in VAR.finditer(text))


# Words that name no one job: programs every session runs, common script names, and the folders all their paths share. guard-config
# `shared_names` adds the operator's own.
SHARED = set("""node nodejs bun deno npm npx pnpm yarn corepack python python3 uv ruby perl java go cargo rustc bash sh zsh ssh sshd tmux
screen head sed awk jq rg ugrep xargs tee wc sort git gh claude codex opencode kimi pi chrome chromium google helper renderer headless headless_shell chrome-headless-shell
firefox safari webkit playwright playwright-core xvfb vite vitest jest tsc tsx esbuild turbo next wrangler workerd miniflare docker dockerd
containerd postgres redis caddy nginx uvicorn http.server ffmpeg curl rsync scp cat sleep tail grep find timeout nohup sudo finder dock warp
slack mcp server client dev start run serve test tests watch wait worker main index app build check verify gate loop job install fleet process script command args type user-data-dir users home code wt _wt worktrees tmp private var folders local share
state agent-work scratchpad applications library opt homebrew usr bin lib node_modules dist src scripts cache config the and
all""".split()) | {*CONFIG.get("shared_names", []), os.path.basename(HOME).lower()}


def names_one_job(pattern, env):
    """Whether a pgrep or pkill pattern holds a word that only one job's command line has: its script, folder, port or id. An
    unknown variable counts as empty, since that is what it can be; each `a|b` branch must name a job."""
    text = VAR.sub(lambda m: env.get(m.group(1) or m.group(2)) or " ", pattern)
    text = re.sub(r"\$\([^)]*\)", " ", re.sub(r"\[(\w)\]", r"\1", text)).replace("\\", "")
    text = re.sub(r"\[[^\]]*\]", "0", text)  # a class such as 876[567]

    def own(part):
        for word in re.findall(r"[\w.-]+", re.sub(r"(?:^|\s)--?[a-zA-Z][\w-]*", " ", part)):
            stem = re.sub(r"\.(?:[cm]?[jt]sx?|py|sh|log)$", "", word.strip(".-").lower())
            if len(stem) > 2 - (stem != word.lower()) and stem not in SHARED and not re.fullmatch(r"claude-\d+|python[\d.]*|\d{1,3}", stem):
                return True
        return False
    return all(own(part) for part in (text.split("|") if "(" not in text else [text]))


def pattern_pids(argv, tainted, env):
    """True when argv selects other sessions' pids: `pidof`, a `pgrep` whose pattern names no one job, `pgrep -u <user>`, or `pgrep -P`
    of 0, 1 (every orphan) or of a parent found that way. `pgrep -P <pid>` and `-F <pidfile>` select exactly."""
    if not argv:
        return False
    prog = os.path.basename(argv[0])
    if prog != "pgrep":
        return prog == "pidof"
    exact, shared, i = False, False, 1
    while i < len(argv):
        a = argv[i]
        name = a.split("=", 1)[0]
        if name in PGREP_VALUE:
            value = a.split("=", 1)[1] if "=" in a else (argv[i + 1] if i + 1 < len(argv) else "")
            if name in ("-P", "--parent", "-F", "--pidfile"):
                exact, shared = True, shared or references(value, tainted) or bool({"0", "1"} & set(value.split(",")))
            i += 1 if "=" in a else 2
        elif a.startswith("-"):
            i += 1
        else:  # on a Mac every word from here on is a pattern of its own, so `-P 1` after the pattern matches every "1"
            return not all(names_one_job(p, env) for p in argv[i:]) and (shared or not exact or i + 1 < len(argv))
    return shared or not exact


def pattern_source(text, tainted, env):
    """True when a word's value is such pids: a substitution that selects them, or a variable that holds them."""
    if references(text, tainted):
        return True
    return ("$(" in text or "`" in text) and any(pattern_pids(strip_prefix(seg.words)[1], tainted, env) for seg in lex(text))


SECRET_NAME = re.compile(r"(?:^|_)(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PAT|CREDENTIALS?)$", re.I)
SECRET_PATH = re.compile(r"(?:^|/)(?:\.env(?:\.[\w-]+)*|[\w.-]+\.env|\.envrc|[\w.-]+\.(?:key|pem|p12)|credentials(?:\.json)?"
                         r"|[\w.-]*tokens?(?:\.json|\.txt)?|secrets?(?:\.\w+)?)$|/secrets/|/job-keys/", re.I)
NOT_SECRET_PATH = re.compile(r"example|sample|template|\.pub$", re.I)
READERS = {"cat", "head", "tail", "less", "more", "base64", "tr", "xxd", "od", "strings", "jq", "sed", "awk", "grep"}
SECRET_PRINTERS = CONFIG.get("secret_printers", {})  # "<prog> <subcommand>" -> the option that writes it to a file instead
GH = re.compile(r"gh(?:-[\w.-]+)?$")  # gh, or a gh-<name> wrapper that runs it as another identity
MERGE_GH = CONFIG.get("gh") or "gh"  # the gh the operator merges with


def secret_path(word):
    return bool(SECRET_PATH.search(word)) and not NOT_SECRET_PATH.search(word)


def secret_load(argv):
    """What in this command reads or prints a secret, or None."""
    prog = os.path.basename(argv[0])
    args = argv[1:]
    pos = [a for a in args if not a.startswith("-")]
    if prog == "dotenvx" and pos[:1] and pos[0] in ("run", "get", "decrypt"):
        return f"dotenvx {pos[0]}"
    if prog in ("source", ".") and pos and secret_path(pos[0]):
        return f"{prog} {pos[0]}"
    if prog in READERS and any(secret_path(a) for a in pos):
        return f"{prog} {next(a for a in pos if secret_path(a))}"
    if GH.match(prog) and pos[:2] == ["auth", "token"]:
        return f"{prog} auth token"
    printer = " ".join([prog] + pos[:1])
    if printer in SECRET_PRINTERS and not (SECRET_PRINTERS[printer] and SECRET_PRINTERS[printer] in args):
        return printer
    if prog == "security" and pos[:1] and pos[0].startswith("find-") and "-w" in args:
        return f"security {pos[0]} -w"
    if prog in ("op", "pass", "vault") and pos[:1] and pos[0] in ("read", "show", "kv", "item"):
        return f"{prog} {pos[0]}"
    return None


def secret_assignment(name, value):
    """A secret-named variable set from an expansion: xtrace prints the expanded value."""
    return bool(SECRET_NAME.search(name)) and ("$" in value or "`" in value)


def secret_references(words):
    for word in words:
        for m in VAR.finditer(word):
            name = m.group(1) or m.group(2)
            if SECRET_NAME.search(name):
                return f"${name}"
    return None


def shell_xtrace(argv):
    """True when a shell is started with xtrace on (bash -x, sh -ex, bash -o xtrace)."""
    k = 1
    while k < len(argv):
        a = argv[k]
        if a in ("-o", "+o") and k + 1 < len(argv):
            if a == "-o" and argv[k + 1] == "xtrace":
                return True
            k += 2
            continue
        if a.startswith("-") and a not in ("-", "--") and not a.startswith("--"):
            if "x" in a[1:]:
                return True
            k += 1
            continue
        break
    return False


def set_xtrace(argv):
    """The xtrace state a `set` command leaves: True, False, or None when it does not change it."""
    state, args = None, argv[1:]
    for k, a in enumerate(args):
        if a == "--":
            break
        if a in ("-o", "+o") and k + 1 < len(args) and args[k + 1] == "xtrace":
            state = a == "-o"
        elif len(a) > 1 and a[0] in "-+" and a[1] != "-" and "x" in a[1:]:
            state = a[0] == "-"
    return state


def note(ctx, what):
    ctx.events.append(("secret", what, ctx.xtrace))


def read_local(path, cwd, env):
    resolved = expand_path(path, cwd, env)
    if not resolved:
        return None
    try:
        if os.path.getsize(resolved) > SCRIPT_LIMIT:
            return None
        with open(resolved, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    return None if b"\0" in data else data.decode("utf-8", "replace")


SCRIPT_LIMIT = 256 * 1024
SCRIPT_DEPTH = 3


def script_text(path, cmd_cwd, env, ctx):
    """The body of an ad-hoc script the command runs: one written by a heredoc earlier in the same
    command, or a file under a temp root (scratchpads, /tmp), where agents write throwaway
    scripts. A repository's own entrypoints (dx.sh, scripts/ship.sh) are not read: they are
    maintained, reviewed code, and the documented local flows run them on the Mac."""
    if ctx.remote or ctx.depth >= SCRIPT_DEPTH:
        return None
    resolved = expand_path(path, cmd_cwd, env)
    if not resolved:
        return None
    if resolved in ctx.written:
        return ctx.written[resolved]
    return read_local(resolved, None, env) if under_temp_root(resolved) else None  # None for a binary too


def nested(text, cwd, remote, ctx, origin):
    ctx.depth += 1
    outer, ctx.origin = ctx.origin, origin
    try:
        return commands(text, cwd, remote, ctx)
    finally:
        ctx.depth -= 1
        ctx.origin = outer


SECRET_SOURCE = re.compile(r"dotenvx|security |auth token|\.key\b|\.env\b|secret|token", re.I)
ENV_SECRET_VAR = re.compile(r"^(?!.*(?:_FILE|_PATH|_DIR|_SOCK|NAME)$).*(?:KEY|TOKEN|SECRET|PASSW|CREDENTIAL|AUTH|COOKIE)", re.I)
PROC_ENVIRON = re.compile(r"/proc/[^\s/]+/environ")
ENV_PASSTHROUGH = {"grep", "egrep", "fgrep", "rg", "sort", "uniq", "head", "tail", "tr", "cat", "column", "sed", "awk", "cut", "less", "more", "tee", "jq", "base64", "perl",
                   "xargs", "while", "read", "nl", "paste", "fold", "strings", "xxd", "od", "bat"}
ENV_WHOLE = re.compile(r"(?:\bp?print|console\.\w+|dumps|stringify|\.write)\s*\(\s*(?:(?:dict|json\.dumps|JSON\.stringify|str|repr)\s*\(\s*)?"
                       r"(?:os\.environ|process\.env)\s*[,)]|\bin\s+(?:sorted\s*\(\s*)?os\.environ\.items\(\)\)?\s*:\s*print\(|\bprint\((?:[^()]|\([^()]*\))*\)\s+for\b[^\n]*os\.environ"
                       r"|print\((?:sorted|list)\(os\.environ\.items\(\)|Object\.entries\(process\.env\)\)[^;]*console\.|^\s*process\.env\s*$", re.M)
ENV_NAMES = re.compile(r"s(.)=\.\*\1(?:(?!\1)[^&\\])*\1|-F\s*=.*\{\s*print \$1\s*\}|(?=.*-d\s*=).*-f\s*1\b")  # sed 's/=.*//', awk -F= '{print $1}', cut -d= -f1
NOT_SHELL = re.compile(r"#!(?![^\n]*\b(?:ba|z|da|k)?sh\b)")  # a shebang that names no shell


def env_dump(seg, argv, ctx):
    """What in this pipeline stage prints environment values, or None."""
    words = seg.words
    for w in words + seg.inputs:  # a path word, not prose that names one
        if PROC_ENVIRON.fullmatch(w) and argv and os.path.basename(argv[0]) in ENV_PASSTHROUGH and not env_names_only(argv, True):
            return shlex.join(argv) + "".join(" < " + i for i in seg.inputs)
    # `env` as the command (consumed by strip_prefix, or argv[0]) with none of its own prints everything.
    k = next((i for i, w in enumerate(words[:len(words) - len(argv)]) if os.path.basename(w) == "env" and "=" not in w),
             len(words) - len(argv) if argv and os.path.basename(argv[0]) == "env" else None)
    if k is not None:
        rest, j = words[k + 1:], 0
        while j < len(rest):
            if rest[j] in ("-u", "-C", "-S", "--unset", "--chdir", "--split-string"):
                j += 2
            elif rest[j].startswith("-") or ASSIGN.match(rest[j]):
                j += 1
            else:
                break
        if j >= len(rest):
            return "env"
    if not argv:
        return None
    prog = os.path.basename(argv[0])
    args = argv[1:]
    names = [a for a in args if not a.startswith("-")]
    if prog == "printenv":
        if not names:
            return "printenv"
        secret = [n for n in names if ENV_SECRET_VAR.search(n)]
        return f"printenv {secret[0]}" if secret else None
    if prog in ("export", "declare", "typeset") and not names and all(
            re.match(r"^-[a-zA-Z]*[px][a-zA-Z]*$", a) for a in args):
        return f"{prog} {' '.join(args)}".strip()
    if prog == "set" and not args:
        return "set with no arguments"
    if re.fullmatch(r"python[\d.]*|node|bun", prog) and ENV_WHOLE.search("\n".join(args + seg.heredocs)):
        return f"{prog} printing the environment"
    if prog in ("echo", "printf", "print"):
        for m in (m for a in args for m in VAR.finditer(re.sub(r"\$\((?:[^()]|\([^()]*\))*\)", "", a))):
            name = m.group(1) or m.group(2)
            held = ctx.vars.get(name)
            if not ENV_SECRET_VAR.search(name) or name in ctx.loops or held and not re.search(r"[$`]", held):
                continue  # no secret's name, or a value the command itself spells out
            if name.isupper() or SECRET_SOURCE.search(held or ""):
                return f"{prog} ${name}"
    return None


def env_names_only(argv, loaded):
    """A stage after which no secret value is left: a count, a fingerprint, the names, or a grep that can match no secret. loaded:
    the values are another process's or came from a vault, where a multi-line value's later lines hold no NAME= to cut at."""
    prog = os.path.basename(argv[0])
    if prog in ("sed", "awk", "cut"):
        one = re.search(r"-n\s+s(.)\^?(\w+)=\1\1p$", " ".join(argv))  # sed -n 's/^NAME=//p' prints one variable
        return bool(one and not ENV_SECRET_VAR.search(one.group(2))) or not loaded and bool(ENV_NAMES.search(" ".join(argv)))
    return prog in ("wc", "sha256sum", "shasum", "md5sum") or grep_shows_no_secret(argv, loaded)


def env_dump_flush(ctx):
    if ctx.env_pending:
        ctx.events.append(("env-dump", ctx.env_pending))
        ctx.env_pending = None


def commands(src, cwd, remote=False, ctx=None):
    """Flatten a shell command into Command objects, descending into nested shells."""
    ctx = ctx or Context(cwd, remote)
    result = []
    for seg in lex(src):
        upstream = ctx.stream_tainted if seg.pipe_in else False
        lead = [w for w in seg.words if w not in ("do", "then", "else", "{", "!", "(")]
        if len(lead) >= 3 and lead[0] == "for" and lead[2] == "in":
            if any(pattern_source(w, ctx.tainted, ctx.vars) for w in lead[3:]):
                ctx.tainted.add(lead[1])
            else:
                ctx.tainted.discard(lead[1])
        elif len(lead) >= 2 and lead[0] == "while" and lead[1] == "read":
            names = [w for w in lead[2:] if not w.startswith("-") and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", w)]
            for name in names:
                (ctx.tainted.add if upstream else ctx.tainted.discard)(name)
            if names and seg.pipe_in:
                ctx.loops[names[0]] = ("chain", list(ctx.chain), ctx.cwd, dict(ctx.vars))
        if len(lead) >= 3 and lead[0] == "for" and lead[2] == "in":
            ctx.loops[lead[1]] = ("words", lead[3:], ctx.cwd, dict(ctx.vars))
        env, argv = strip_prefix(seg.words)
        out = [w for w in seg.writes if w != "/dev/null" and not w.isdigit()]  # `2>/dev/null`, `2>&1` write no file
        if ctx.env_pending and seg.pipe_in and argv:
            loaded = ctx.loaded or "environ" in ctx.env_pending or any("\n" in v for v in os.environ.values())
            if out or os.path.basename(argv[0]) not in ENV_PASSTHROUGH or env_names_only(argv, loaded):
                ctx.env_pending = None  # a file or a program takes the values, or none is left
            else:
                ctx.env_pending += " | " + shlex.join(argv)
        elif ctx.env_pending:
            env_dump_flush(ctx)
        dumped = None if out else env_dump(seg, argv, ctx)
        if dumped:
            env_dump_flush(ctx)
            ctx.env_pending = dumped
            ctx.loaded |= bool({"dotenvx", "op", "doppler", "infisical", "aws-vault"} & set(map(os.path.basename, seg.words)))
        piped_from = list(ctx.chain) if seg.pipe_in else []
        track_secret_read(ctx, seg, argv)
        if dumped and seg.substituted and argv and os.path.basename(argv[0]) in ("echo", "printf", "print"):
            ctx.env_pending, ctx.secret_pending = None, ctx.secret_pending or (dumped, True, "env-dump")  # only a command that prints it shows it
        ctx.chain = (piped_from + [argv]) if argv else []
        for name, value in env.items():
            (ctx.tainted.add if pattern_source(value, ctx.tainted, ctx.vars) else ctx.tainted.discard)(name)
            if name == "BASH_XTRACEFD" or (name == "SHELLOPTS" and "xtrace" in value):
                ctx.xtrace = True
            if secret_assignment(name, value):
                note(ctx, f"{name}={value[:40]}")
        ctx.stream_tainted = bool(argv) and (pattern_pids(argv, ctx.tainted, ctx.vars) or (
            upstream and os.path.basename(argv[0]) in ("grep", "egrep", "head", "tail", "awk", "sort", "uniq", "cut", "tr", "sed", "cat")))
        if not argv:
            ctx.vars.update(env)
            continue
        prog = os.path.basename(argv[0])
        if prog in ("export", "declare", "typeset", "local", "readonly"):
            for w in argv[1:]:
                m = ASSIGN.match(w)
                if m:
                    ctx.vars[m.group(1)] = m.group(2)
                    (ctx.tainted.add if pattern_source(m.group(2), ctx.tainted, ctx.vars) else ctx.tainted.discard)(m.group(1))
                    if secret_assignment(m.group(1), m.group(2)):
                        note(ctx, f"{prog} {m.group(1)}={m.group(2)[:40]}")
            continue
        merged = dict(ctx.vars)
        merged.update(env)
        cmd = Command(argv, merged, ctx, seg, upstream, piped_from)
        result.append(cmd)
        g = git_split(argv) if prog == "git" else None
        ctx.stashed |= bool(g and g[2] == "stash" and next((a for a in g[3] if a[:1] != "-"), "push") in ("push", "save"))
        loaded = next(filter(None, map(secret_load, (seg.words[k:] for k in range(len(cmd.prefix) + 1)))), None) or (  # dotenvx run --
            secret_references(argv[1:]) if ctx.xtrace else None)
        if loaded:
            note(ctx, loaded)
            ctx.loaded |= loaded.split()[0] in ("dotenvx", "source", ".")
        if prog == "set":
            state = set_xtrace(argv)
            if state is not None:
                ctx.xtrace = state
        if prog in ("cd", "pushd"):
            target = next((a for a in argv[1:] if not a.startswith("-")), "~")
            # A remote path is kept as written (a relative one joined to the last remote cd) and never checked against the local disk.
            joined = os.path.normpath(os.path.join(ctx.cwd, target)) if ctx.cwd and target[:1] not in "/~$" else target
            ctx.cwd = joined if ctx.remote else expand_path(target, ctx.cwd, merged)
        elif prog == "git" and "init" in argv[1:3]:
            ctx.git_init = True
        elif prog in ("npm", "pnpm", "yarn", "bun") and "init" in argv[1:3]:
            ctx.scratch_package = True
        if any(os.path.basename(w) == "package.json" for w in seg.writes):
            ctx.scratch_package = True
        if seg.heredocs and not ctx.remote:
            targets = list(seg.writes) + ([a for a in argv[1:] if not a.startswith("-")] if prog == "tee" else [])
            for target in targets:
                resolved = expand_path(target, ctx.cwd, merged)
                if resolved:
                    ctx.written[resolved] = seg.heredocs[-1]
        # A script file run directly (`./x.sh`, `/tmp/x.sh`) or sourced (`source x.sh`, `. x.sh`).
        script_path = None
        if "/" in argv[0] and prog not in SHELLS:
            script_path = argv[0]
        elif prog in ("source", ".") and len(argv) > 1:
            script_path = argv[1]
        if script_path:
            body = script_text(script_path, ctx.cwd, merged, ctx)
            if body is not None and (prog in ("source", ".") or not NOT_SHELL.match(body)):  # a python script is no shell
                traced = ctx.xtrace
                if prog not in ("source", "."):
                    ctx.xtrace = False  # a child shell starts untraced
                result.extend(nested(body, ctx.cwd, ctx.remote, ctx, script_path))
                if prog not in ("source", "."):
                    ctx.xtrace = traced
        # Nested shells.
        if prog in SHELLS or prog == "script":  # `script -qc '<command>' /dev/null` runs its -c string like a shell
            script, has_c, noexec, positional, k = None, False, False, False, 1
            while k < len(argv):
                a = argv[k]
                if a in ("-o", "+o", "-O", "+O"):
                    noexec = noexec or (a == "-o" and k + 1 < len(argv) and argv[k + 1] == "noexec")
                    k += 2
                    continue
                if a.startswith("-") and a not in ("-", "--"):
                    has_c = has_c or "c" in a[1:]
                    noexec = noexec or "n" in a[1:]  # `bash -n x.sh` only checks syntax
                    k += 1
                    continue
                positional = True
                script = a if has_c else None
                break
            traced, ctx.xtrace = ctx.xtrace, shell_xtrace(argv)  # a child shell traces only with -x
            if script is not None:
                result.extend(commands(script, ctx.cwd, ctx.remote, ctx))
            elif noexec:
                pass
            elif positional:  # `bash script.sh`: read an ad-hoc script file
                body = script_text(argv[k], ctx.cwd, merged, ctx)
                if body is not None:
                    result.extend(nested(body, ctx.cwd, ctx.remote, ctx, argv[k]))
            else:  # `bash`, `bash -s`: the heredoc or the `< file` input is the script
                for body in seg.heredocs:
                    result.extend(commands(body, ctx.cwd, ctx.remote, ctx))
                for source in seg.inputs:
                    body = script_text(source, ctx.cwd, merged, ctx)
                    if body is not None:
                        result.extend(nested(body, ctx.cwd, ctx.remote, ctx, source))
            ctx.xtrace = traced
        elif prog == "ssh":
            host, words = ssh_target(argv[1:])
            sub = Context(None, True, events=ctx.events, host=host)
            sub.vars.update(merged)
            sub.tainted |= ctx.tainted  # `ssh host "kill $p"` expands $p before ssh runs
            if words:
                result.extend(commands(" ".join(words), None, True, sub))
            if not words or os.path.basename(words[0].split()[0] if words[0].split() else "") in SHELLS:
                for body in seg.heredocs:
                    result.extend(commands(body, None, True, sub))
                for source in seg.inputs:  # `ssh host bash -s < local.sh` runs the local file remotely
                    body = script_text(source, ctx.cwd, merged, ctx)
                    if body is not None:
                        result.extend(nested(body, None, True, sub, source))
        elif prog == "eval":
            result.extend(commands(" ".join(argv[1:]), ctx.cwd, ctx.remote, ctx))
        elif prog in CONFIG.get("remote_runners", []) and "--" in argv:
            sub = Context(None, True, events=ctx.events)
            sub.vars.update(merged)
            result.extend(commands(shlex.join(argv[argv.index("--") + 1:]), None, True, sub))
    env_dump_flush(ctx)
    flush_secret_read(ctx)
    return result


# Rules. Each returns None, or (rule, summary, reason, override_variable or None).


def flag_on(cmd, name):
    return (name not in SESSION_ONLY and cmd.env.get(name) == "1") or os.environ.get(name) == "1"


def gh_positionals(args):
    out, i = [], 0
    while i < len(args):
        a = args[i]
        if a in ("-R", "--repo", "-X", "--method", "-H", "--header", "-f", "-F", "--field", "--raw-field", "-q", "--jq", "-t", "--template", "--input", "--hostname"):
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        out.append(a)
        i += 1
    return out


def rule_admin_merge(cmd):
    if not GH.match(cmd.prog):
        return None
    args = cmd.argv[1:]
    pos = gh_positionals(args)
    if pos[:2] == ["pr", "merge"] and any(a == "--admin" or a.startswith("--admin=") for a in args):
        return ("admin-merge", "gh pr merge --admin",
                "`gh pr merge --admin` bypasses branch protection and is refused; only the owner runs an admin merge, from "
                "their own terminal, so tell them if protection itself is wrong. Fix a failing required check forward, and "
                f"merge through protection: `{MERGE_GH} pr merge <number> --repo <owner/repo> --squash --auto`.", None)
    if pos[:1] == ["api"] and len(pos) > 1:
        method = "GET"
        for k, a in enumerate(args):
            if a in ("-X", "--method") and k + 1 < len(args):
                method = args[k + 1].upper()
            elif a.startswith("--method="):
                method = a.split("=", 1)[1].upper()
        if re.search(r"/branches/[^/\s]+/protection|/rulesets\b", pos[1]) and method in ("PUT", "PATCH", "POST", "DELETE"):
            return ("admin-merge", "gh api write to branch protection",
                    "Changing branch protection or rulesets through `gh api` bypasses the merge gate it enforces and is "
                    f"refused; if a protection rule is wrong, tell the owner. Merge through protection: `{MERGE_GH} pr merge "
                    "<number> --squash --auto`.", None)
    return None


def git_split(argv):
    """Return (global config values, -C dir, subcommand, subcommand args) for a git argv."""
    configs, cdir, i = [], None, 1
    while i < len(argv):
        a = argv[i]
        if a == "-c" and i + 1 < len(argv):
            configs.append(argv[i + 1])
            i += 2
        elif a.startswith("--config-env="):
            configs.append(a.split("=", 1)[1])
            i += 1
        elif a == "--config-env" and i + 1 < len(argv):
            configs.append(argv[i + 1])
            i += 2
        elif a == "-C" and i + 1 < len(argv):
            cdir = argv[i + 1] if cdir is None or argv[i + 1].startswith("/") else os.path.join(cdir, argv[i + 1])
            i += 2
        elif a in ("--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix") and i + 1 < len(argv):
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            return configs, cdir, a, argv[i + 1:]
    return configs, cdir, None, []


def git_dir(cmd, cdir):
    if cmd.remote:
        return cdir or cmd.cwd
    return expand_path(cdir, cmd.cwd, cmd.env) if cdir else cmd.cwd


SHARED_BRANCH = re.compile(r"(?:refs/heads/)?(?:main|master|develop|production|staging|release(?:[/-].*)?|gh-pages)$")


def rule_force_push(cmd):
    if cmd.prog != "git":
        return None
    _, cdir, sub, args = git_split(cmd.argv)
    if sub != "push":
        return None
    hit, words, k = None, [], 0
    while k < len(args):
        a = args[k]
        name = a.split("=", 1)[0]
        if name in ("--force", "--force-with-lease", "--force-if-includes", "--mirror"):
            hit = name
        elif name in ("--push-option", "--repo", "--receive-pack", "--exec", "-o"):
            k += "=" not in a
        elif re.match(r"-[a-zA-Z]*f[a-zA-Z]*$", a):
            hit = "-f"
        elif a[:1] != "-":
            words.append(a)
        k += 1
    refs = [r for r in words[1:] if hit or r[:1] == "+"]
    if not hit and not refs:
        return None
    names = [VAR.sub(lambda m: cmd.env.get(m.group(1) or m.group(2)) or m.group(0), r.lstrip("+").rsplit(":", 1)[-1]) for r in refs]
    if not names or names == ["HEAD"]:  # the current branch, where this checkout can be asked
        directory = None if cmd.remote else git_dir(cmd, cdir)
        names = [(directory and git_out(directory, "symbolic-ref", "--short", "-q", "HEAD")) or "$branch"]
    shared = next((n for n in names if SHARED_BRANCH.match(n) or n[:1] in "$`"), None)
    if hit != "--mirror" and not shared:
        return None
    what = "every branch" if hit == "--mirror" else "a branch the command does not name" if shared[:1] in "$`" else shared
    return ("force-push", f"git push {hit or refs[0]}", f"This force push rewrites {what}, which other sessions may build on; only the owner "
            "does that, in their own terminal. On your own branch a force push passes when the command names the branch: `git push "
            "--force-with-lease origin HEAD:<your-branch>`.", None)


TEMP_ROOTS = ("/tmp/", "/private/tmp/", "/var/folders/", "/private/var/folders/")


def under_temp_root(path):
    if not path:
        return False
    real = os.path.realpath(path) + "/"
    tmp = os.path.realpath(os.environ.get("TMPDIR", "/tmp")) + "/"
    return real.startswith(TEMP_ROOTS) or real.startswith(tmp)


def is_fixture_repo(cmd, directory):
    """A throwaway repo: made by `git init` in this command, or under a temp dir with no remote."""
    if cmd.ctx.git_init:
        return True
    if cmd.remote or not under_temp_root(directory):
        return False
    try:
        import subprocess
        r = subprocess.run(["git", "-C", directory, "remote"], capture_output=True, text=True, timeout=5)
    except Exception:
        return False
    # Not a repository yet, or one with no remote: nothing it commits can reach GitHub.
    return r.returncode != 0 or not r.stdout.strip()


def same_hooks_path(cmd, cdir, value):
    """An override that names the hooks path the repo already uses changes nothing."""
    if re.match(r"^\$\(\s*git config (?:--get )?core\.hooks[Pp]ath\b", value):
        return True  # `-c core.hooksPath="$(git config core.hooksPath)"` restates the configured path
    if cmd.remote:
        # The remote repo's config is out of reach. `.githooks` is the repo-owned hook directory, so naming it restates it.
        return value == ".githooks"
    directory = git_dir(cmd, cdir)
    if not directory or not value:
        return False
    current = git_out(directory, "config", "--get", "core.hooksPath")
    top = git_out(directory, "rev-parse", "--show-toplevel")
    if not current or not top:
        return False
    resolve = lambda p: os.path.normpath(os.path.join(top, os.path.expanduser(p)))  # noqa: E731
    return resolve(current) == resolve(value)


def rule_hooks_bypass(cmd):
    if cmd.prog != "git":
        return None
    configs, cdir, sub, args = git_split(cmd.argv)
    if sub is None:
        return None
    what = None
    if sub == "push" and "--dry-run" not in args:
        overrides = [c.split("=", 1)[1] if "=" in c else "" for c in configs if c.lower().startswith("core.hookspath")]
        if overrides and not all(same_hooks_path(cmd, cdir, v) for v in overrides):
            what = "git -c core.hooksPath=..."
        elif "hookspath" in cmd.env.get("GIT_CONFIG_PARAMETERS", "").lower():
            what = "GIT_CONFIG_PARAMETERS with core.hooksPath"
        elif any(re.match(r"GIT_CONFIG_KEY_\d+$", k) and v.lower() == "core.hookspath" for k, v in cmd.env.items()):
            what = "GIT_CONFIG_KEY_n=core.hooksPath"
        elif "GIT_CONFIG_GLOBAL" in cmd.env:
            what = "GIT_CONFIG_GLOBAL (drops the global core.hooksPath)"
        elif "--no-verify" in args:
            what = "git push --no-verify"
        if what and is_fixture_repo(cmd, git_dir(cmd, cdir)):
            what = None
    elif sub == "config":
        lowered = [a.lower() for a in args]
        if "core.hookspath" in lowered:
            k = lowered.index("core.hookspath")
            value = args[k + 1] if k + 1 < len(args) else None
            unset = any(a in ("--unset", "--unset-all", "unset") for a in args)
            reading = any(a in ("--get", "--get-all", "--show-origin", "--list", "-l", "get") for a in args)
            scope_global = "--global" in args or "--system" in args
            if unset or (value is not None and not reading):
                allowed = (not unset and not scope_global and value == ".githooks") or \
                          (not unset and scope_global and value.rstrip("/").endswith("/git/hooks"))
                if not allowed and not is_fixture_repo(cmd, git_dir(cmd, cdir)):
                    what = f"git config {'--unset ' if unset else ''}core.hooksPath {value or ''}".strip()
    if not what:
        return None
    return ("hooks-bypass", what, f"`{what}` skips the hook that keeps secrets and personal details out of what is pushed. Commit however "
            "you like, then push without the override and fix what the hook names; a wrong hook is fixed in dotfiles git/hooks. Allowed: "
            "`git push origin HEAD:<your-branch>`.", None)


KILL_OVERRIDE = "CC_ALLOW_BROADCAST_KILL"
KILL_FIX = ("Name what only your job has in its command line, its script, folder, port or id: `pkill -f <your-folder>/<your-script>`. Or keep "
            "the pid when you start it (`cmd >log 2>&1 & echo $! >pidfile`); a port's listener is `kill $(lsof -tiTCP:<port> -sTCP:LISTEN)`. "
            f"The owner's override is {KILL_OVERRIDE}=1, session-wide.")


def kill_targets(args):
    """The targets of `kill <args>`, or None when it sends no signal (-l, -L, -0, -s 0, -n 0).
    The first dash argument is the signal; a dash argument after it is a target (a negative pid)."""
    signal, i = False, 0
    while i < len(args):
        a = args[i]
        if a in ("-l", "-L"):
            return None
        if a in ("-s", "-n"):
            if i + 1 < len(args) and args[i + 1] == "0":
                return None
            signal, i = True, i + 2
            continue
        if a == "--":
            return args[i + 1:]
        if a.startswith("-") and len(a) > 1 and not signal:
            if a == "-0":
                return None  # a liveness check sends no signal
            signal, i = True, i + 1
            continue
        return args[i:]
    return []


def rule_kill(cmd):
    """pkill, killall and a kill fed by pgrep or pidof whose pattern names no one job, and kill of 0 or -1. Commands run over ssh or
    in nested shells are included."""
    args, shown = cmd.argv[1:], shlex.join(cmd.argv)[:120]
    if cmd.prog in ("pkill", "killall"):
        if {"-0", "-l", "--list"} & set(args) or not pattern_pids(["pgrep", *args], cmd.tainted, cmd.env):
            return None  # sends no signal, or names one job
        return ("pattern-kill", cmd.prog, f"`{shown}` also matches processes of other sessions. {KILL_FIX}", KILL_OVERRIDE)
    targets = kill_targets(args) if cmd.prog == "kill" else None
    if targets is None:
        return None
    if {"0", "-1"} & set(targets):
        return ("broadcast-kill", "kill of every process", f"`{shown}` signals the caller's whole group or every process the user owns. "
                + KILL_FIX, KILL_OVERRIDE)
    if any(pattern_source(t, cmd.tainted, cmd.env) for t in targets) or (not targets and cmd.stream_tainted):
        return ("pattern-kill", "kill of pids from a pattern match", f"`{shown}` takes its pids from a pattern that other sessions' processes "
                f"match too. {KILL_FIX}", KILL_OVERRIDE)
    return None


def is_mac():
    return (os.environ.get("CC_GUARD_UNAME") or os.uname().sysname) == "Darwin"


def test_files(args, cmd):
    """Count the arguments that select specific test files (not directories or the whole suite).

    A variable (`$f`, `$(...)`) counts as one file: the command names its selection, which is
    what `for f in ...; do vitest run $f; done` loops do.
    """
    count, skip = 0, False
    value_opts = {"-t", "--testNamePattern", "--project", "-c", "--config", "-r", "--root", "--dir", "--reporter",
                  "--outputFile", "--pool", "--environment", "--testTimeout", "--hookTimeout", "--shard", "--maxWorkers",
                  "--minWorkers", "--mode", "--exclude", "--include", "--retry", "--bail", "--maxConcurrency",
                  "--test-name-pattern", "--grep", "-g", "--filter", "-F", "--workers", "-j"}
    for k, a in enumerate(args):
        if skip:
            skip = False
            continue
        if a == "--":
            continue
        if a.startswith("-"):
            skip = a in value_opts
            # `--dir <scratch dir>` runs only the tests written there, not the repo's suite.
            if a == "--dir" and k + 1 < len(args) and under_temp_root(expand_path(args[k + 1], cmd.cwd, cmd.env)):
                count += 1
            continue
        if "$" in a or re.search(r"[._](?:test|spec)\.|\.(?:c|m)?[jt]sx?$|\.py$", a):
            count += 1
        elif "/" in a and not a.endswith("/"):
            path = expand_path(a, cmd.cwd, cmd.env)
            if not (path and os.path.isdir(path)):
                count += 1
    return count


def selects_few_tests(args, cmd):
    return 1 <= test_files(args, cmd) <= MAX_TEST_FILES


MAX_TEST_FILES = 3
INSTALL = {"install", "i", "add", "update", "up", "upgrade", "dedupe", "fetch", "rebuild", "rb", "ci", "install-test", "it"}
TURBO_META = {"login", "logout", "link", "unlink", "prune", "gen", "generate", "daemon", "ls", "query", "info",
              "telemetry", "scan", "bin", "completion", "boundaries", "devtools"}


def classify_vitest(args, cmd):
    sub = args[0] if args and args[0] in ("run", "watch", "dev", "related", "bench", "list", "typecheck", "init") else None
    if sub in ("related", "init"):
        return None
    return None if selects_few_tests(args[1:] if sub else args, cmd) else "whole-suite vitest run"


def classify_turbo(args):
    pos = [a for a in args if not a.startswith("-")]
    if not pos or pos[0] in TURBO_META or any(a.startswith("--dry") for a in args):
        return None
    return "turbo run"


def classify_script(name, args, cmd):
    if name == "test" or name.startswith("test:") or name in ("t", "tst"):
        return None if selects_few_tests(args, cmd) else "whole-suite test run"
    if name == "build" or name.startswith("build:"):
        return "build"
    if name == "signoff" or name.startswith("signoff:"):
        return "signoff"
    return None


def in_scratch_dir(cmd):
    """A package.json made in this command, or a working directory under a temp root."""
    return cmd.ctx.scratch_package or under_temp_root(cmd.cwd)


def classify_pm(prog, args, cmd):
    """pnpm / npm / yarn / bun: install, build, test, signoff, or exec of vitest/turbo."""
    value_opts = {"-C", "--dir", "--filter", "-F", "--filter-prod", "--reporter", "--workspace-concurrency",
                  "--loglevel", "--prefix", "--workspace", "--cwd"}
    if prog != "pnpm":
        value_opts.add("-w")  # pnpm's -w is the workspace-root flag; npm's names a workspace
    i = 0
    while i < len(args):
        a = args[i]
        if a in value_opts:
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            break
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1:]
    if sub in INSTALL:
        if any(a in ("--lockfile-only", "--package-lock-only", "-g", "--global", "--dry-run") for a in args):
            return None
        # Probing a published package: named packages into a scratch directory.
        named = [a for a in rest if not a.startswith("-")]
        if sub in ("install", "i", "add") and named and in_scratch_dir(cmd):
            return None
        return "install"
    if sub in ("run", "run-script"):
        return classify_script(rest[0], rest[1:], cmd) if rest else None
    if sub in ("exec", "x", "dlx"):
        k = 0
        while k < len(rest) and rest[k].startswith("-"):
            k += 1
        return classify_tool(rest[k:], cmd) if k < len(rest) else None
    if sub in ("vitest", "turbo"):
        return classify_tool([sub] + rest, cmd)
    return classify_script(sub, rest, cmd)


def classify_tool(argv, cmd):
    prog = os.path.basename(argv[0])
    args = argv[1:]
    if {"--help", "-h", "--version", "-v", "-V"} & set(args):
        return None  # help and version print and exit: `turbo run --help | grep concurrency` was refused 11-03..09
    if prog == "vitest":
        return classify_vitest(args, cmd)
    if prog == "turbo":
        return classify_turbo(args)
    if prog in ("pnpm", "npm", "yarn", "bun"):
        return classify_pm(prog, args, cmd)
    docker_host = cmd.env.get("DOCKER_HOST") or os.environ.get("DOCKER_HOST") or ""
    if prog in ("docker", "docker-compose") and not docker_host.startswith(("ssh://", "tcp://")):
        return classify_docker(prog, args)
    return None


def classify_docker(prog, args):
    pos, i = [], 0
    remote = False
    while i < len(args):
        a = args[i]
        if a in ("--context", "-c", "-H", "--host"):
            remote = remote or (i + 1 < len(args) and args[i + 1] not in ("default", "desktop-linux", "colima"))
            i += 2
            continue
        if a in ("-f", "--file", "-p", "--project-name", "--profile", "--env-file", "--project-directory", "--log-level", "--config"):
            i += 2
            continue
        if not a.startswith("-"):
            pos.append(a)
        i += 1
    if remote:
        return None
    if prog == "docker-compose":
        pos = ["compose"] + pos
    if pos[:1] == ["build"] or pos[:2] in (["buildx", "build"], ["buildx", "bake"], ["image", "build"], ["builder", "build"],
                                           ["compose", "build"]):
        return "image build"
    if pos[:2] == ["compose", "up"] and "--build" in args:
        return "image build"
    return None


def rule_mac_build(cmd):
    if "mac_build" not in CONFIG or cmd.remote or not is_mac() or not cmd.argv:
        return None
    kind = classify_tool(cmd.argv, cmd)
    if not kind:
        return None
    return ("mac-build", f"{kind} on the Mac",
            f"`{' '.join(cmd.argv)[:80]}` is a {kind}, which this Mac does not run. Single test files stay local (`pnpm exec "
            f"vitest run path/to/file.test.ts`, up to {MAX_TEST_FILES} files); CC_ALLOW_MAC_BUILD=1 needs the owner's "
            f"authorization for this run. {CONFIG['mac_build'].replace('{command}', shlex.join(cmd.argv))}", "CC_ALLOW_MAC_BUILD")


def private_rules(command, payload):
    """Findings of the operator's rule modules (guard-config `rule_modules`); one that fails to load or raises is logged."""
    found = []
    for path in CONFIG.get("rule_modules", []):
        try:  # loaded through its compiled bytecode: compiling the source on every call cost 3.6 ms, this 0.2 ms
            import importlib.util
            from importlib.machinery import SourceFileLoader
            loader = SourceFileLoader("process_guard_rule", os.path.realpath(os.path.expanduser(path)))
            module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
            loader.exec_module(module)
            hit = module.process_guard_rule(command, payload)
        except Exception as exc:  # a broken private rule must not stop every command
            log("ERROR", f"{os.path.basename(path)}:{type(exc).__name__}", payload)
            continue
        found += [(*hit[:3], None)] if hit else []
    return found


def evaluate(payload):
    """The call's refusals, each (rule, summary, reason, override, bypassed)."""
    tool, inp = payload.get("tool_name"), payload.get("tool_input") or {}
    if tool in ("Read", "Grep"):
        hit = rule_credential_tool(payload)
        return [(*hit, os.environ.get(hit[3]) == "1")] if hit else []
    if tool not in (None, "Bash"):
        hits = (rule_refused_page(payload), rule_grant_file(payload))
        return [(*h, False) for h in hits if h]
    command = inp.get("command") or ""
    if isinstance(command, list):  # Codex can send argv: judge the script a shell is given
        shell = len(command) >= 3 and os.path.basename(command[0]) in SHELLS and command[1] in ("-c", "-lc", "-ilc")
        command = command[2] if shell else shlex.join(command)
    if not command:
        return []
    cwd = payload.get("cwd") or None
    findings, seen = [], set()
    root = Context(cwd, False)
    cmds = commands(command, cwd, False, root)
    eraser, vm = host_blast_command(command)
    for cmd in cmds:
        for hit in (rule_admin_merge(cmd), rule_force_push(cmd), rule_hooks_bypass(cmd),
                    rule_shared_stash(cmd, git_split, git_dir), rule_mac_build(cmd), rule_no_build_host(cmd, classify_tool), rule_kill(cmd),
                    rule_raw_gh(cmd), rule_override_grant(cmd),
                    rule_prod_d1_read(cmd, read_local, script_text), rule_refused_call(cmd, script_text),
                    None if is_mac() and not cmd.remote else rule_archive_scan(cmd), rule_visible_ui(cmd, is_mac()), None if vm else rule_host_blast(cmd), rule_empty_var_rm(cmd)):
            if not hit or hit[:2] in seen:
                continue
            seen.add(hit[:2])
            rule, summary, reason, override = hit
            if cmd.origin:
                summary += f" (in {cmd.origin})"
                reason = f"The script {cmd.origin}, which this command runs, contains it. " + reason
            findings.append((rule, summary, reason, override, bool(override and flag_on(cmd, override))))
    for hit in (eraser, rule_xtrace_secrets(root.events),
                *private_rules(command, payload)):
        findings += [(*hit, False)] if hit else []
    for hit in filter(None, (rule_env_dump(root.events), rule_credential_read(root.events))):
        findings.append((*hit, os.environ.get(hit[3]) == "1"))
    return findings


def rule_xtrace_secrets(events):
    """xtrace on while a secret is loaded or expanded: the trace prints the value into the transcript."""
    found = [e[1] for e in events if e[0] == "secret" and e[2]]
    if not found:
        return None
    return ("xtrace-secrets", "xtrace while loading a secret",
            f"This command turns on shell tracing (bash -x, sh -x, set -x, set -o xtrace or BASH_XTRACEFD) while it loads "
            f"or expands a secret ({found[0]}). The trace prints every expanded value, so the secret would land in the "
            "transcript. Run it without -x, or wrap only the non-secret part: `set +x` before the line that reads the key and "
            "`set -x` after it. Check a key by its length or fingerprint, never its value: `printf %s \"$KEY\" | wc -c`.", None)


def log(kind, rule, payload):
    """One row per denial, override or broken rule module: the whole command with key-shaped values redacted (a Write's path)."""
    try:
        inp = payload.get("tool_input") or {}
        command = inp["command"] if isinstance(inp.get("command"), str) else inp.get("file_path") or json.dumps(inp)[:2000]
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as fh:
            fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {kind} rule={rule} session={payload.get('session_id') or '-'} "
                     f"agent={payload.get('agent_id') or '-'} cwd={payload.get('cwd') or '-'} command={json.dumps(redact(command))}\n")
    except Exception:
        pass


def main():
    try:
        payload = READ if READ is not None else json.loads(sys.stdin.read())
        findings = evaluate(payload)
    except Exception as exc:  # refuse what no rule can read: failing open let one `$( )` nested 400 deep turn every rule off
        findings = [("unreadable", "", f"No rule can read this command ({type(exc).__name__}); run its parts as "
                                     "separate Bash calls.", None, False)] * ("payload" in locals())
    denied, bypassed = [f for f in findings if not f[4]], [f for f in findings if f[4]]
    for kind, rows in (("BYPASS", bypassed), ("DENY", denied)):
        for rule, *_ in rows:
            log(kind, rule, payload)
    if denied:
        reason = "\n\n".join(f"process-guard ({rule}): {reason}" for rule, _, reason, _, _ in denied)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": reason}}))
        return 0
    shown = [f"process-guard: allowed {', '.join(f'{s} via {o}=1' for _, s, _, o, _ in bypassed)}; logged to {LOG}."] if bypassed else []
    context, spec = [], {"hookEventName": "PreToolUse"}
    try:  # the stamp module loads only for a call naming a page, and nothing in it can fail the call
        spec.update(__import__("page_author").pre_tool_use(payload) if ".htm" in str(payload.get("tool_input")) else {})
    except Exception:
        pass
    try:  # one file check a call: the mark exists while a review page holds a note this session was not sent
        if not payload.get("agent_id") and os.path.exists(os.path.expanduser(f"~/.local/state/page-author/waiting/{payload['session_id']}")):
            context += filter(None, [__import__("page_feedback").pick_up(payload["session_id"])])
    except Exception:
        pass
    context += filter(None, [spec.pop("additionalContext", "")])
    spec.update({"additionalContext": "\n".join(context)} if context else {})
    out = {**({"systemMessage": "\n".join(shown)} if shown else {}), **({"hookSpecificOutput": spec} if len(spec) > 1 else {})}
    print(json.dumps(out) if out else "", end="\n" if out else "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
