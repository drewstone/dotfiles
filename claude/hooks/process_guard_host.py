"""Process-guard rules for the host itself: broad-scan (a recursive search over a sprawling tree), host-blast (a verb that
can freeze, wedge or unboot the host) and empty-var-rm (an rm an empty value widens to / or home). process_guard.py's docstring
states each; each judges one parsed command."""
import fnmatch
import os
import re

from secret_scan import guard_config

HOME = os.path.expanduser("~")
# ~/code holds every checkout and worktree with their node_modules; a scan there is a scan of all of them.
BROAD = {"/", "/home", "/mnt", "/mnt/traces", *(HOME + t for t in ("", "/.local", "/.local/state", "/.local/share", "/.config",
         "/.cache", "/Library", "/.codex", "/.claude", "/code", "/code/_wt")), *guard_config("scan-guard", {}).get("broad", [])}
SMALL = {HOME + t for t in ("/.config", "/.codex", "/.claude")}  # broad on the Mac only
ARCHIVE = {"/", "/mnt", "/mnt/traces"}
SCAN_VALUE = {"-e", "-f", "--regexp", "--file", "-m", "--max-count", "-A", "-B", "-C", "-g", "--glob", "-t", "--type", "-T",
              "--type-not", "-name", "-iname", "-path", "-ipath", "-type", "-maxdepth", "-mindepth", "-newer", "-size", "-mtime",
              "-mmin", "-user", "-perm", "-regex", "-exec", "-d", "--max-depth"}


def scan_path(word, base):
    path = word.replace("${HOME}", HOME).replace("$HOME", HOME)
    path = HOME + path[1:] if path == "~" or path.startswith("~/") else path
    path = os.path.normpath(os.path.join(base, path))
    if path != HOME and not path.startswith(HOME + "/"):  # this home can itself sit under /home/<user>: a gate's scratch home
        path = re.sub(r"^/home/[^/]+(?=/|$)", HOME, path)  # a remote home is judged as this one
    return path.rstrip("/") or "/"

SCAN = guard_config("scan-guard", {})  # broad, archive_roots, archive_hint
ARCHIVE_ROOTS = [r.rstrip("/") for r in SCAN.get("archive_roots", ["/mnt/traces"]) if r.strip("/")]
CHECKSUMS = {"sha1sum", "sha224sum", "sha256sum", "sha384sum", "sha512sum", "md5sum", "b2sum", "cksum", "shasum"}
GLOB = re.compile(r"[*?\[]")


def under_archive(path):
    return any(path == r or path.startswith(r + "/") for r in ARCHIVE_ROOTS)


def archive_path(path):
    """Under an archive root, a glob that can match one, and not an existing plain file (one file is a single read)."""
    if GLOB.search(path):
        return any(fnmatch.fnmatch(r, path) for r in ARCHIVE_ROOTS) or under_archive(re.split(r"[*?\[]", path)[0].rstrip("/"))
    return under_archive(path) and not os.path.isfile(path)


def rule_archive_sweep(cmd):
    """A whole-tree read rooted at or under an archive root (guard-config scan-guard `archive_roots`, default /mnt/traces,
    a slow USB drive): a recursive find, du, grep or rg, ls -R, tree, a checksum of a glob or a directory, tar, cp or rsync of a tree.
    A single file (cat, head, sha256sum, tar tf, cp of one file) and `ls` of one directory pass."""
    prog, words = cmd.prog, cmd.argv
    if not ARCHIVE_ROOTS or cmd.via_xargs or words[1:2] and words[1].startswith("=") or {"--help", "--version"} & set(words):
        return None
    flags = [w for w in words[1:] if w.startswith("-") and w != "--"]
    short = "".join(w[1:] for w in flags if not w.startswith("--"))
    long = {w for w in flags if w.startswith("--")}
    operands = [w for w in words[1:] if not w.startswith("-") or w == "--"]
    base = scan_path(cmd.cwd or "~", HOME)
    if prog == "find":
        depth = next((words[k + 1] for k, w in enumerate(words[:-1]) if w == "-maxdepth"), "")
        if depth.isdigit() and int(depth) <= 1 and not {"-exec", "-execdir", "-ok", "-okdir"} & set(words):
            return None
        operands = []
        for w in words[1:]:
            if w in ("-H", "-L", "-P"):
                continue
            if w.startswith("-") or w in ("(", "!"):
                break
            operands.append(w)
    elif prog in ("grep", "egrep", "fgrep", "zgrep", "ack", "ag", "rg", "fd", "du", "ls", "tree", "ncdu"):
        recursive = "--recursive" in long or "--dereference-recursive" in long or "--directories=recurse" in words or \
            any(a == "-d" and b == "recurse" for a, b in zip(words, words[1:])) or re.search(r"[rR]", short)
        if prog in ("grep", "egrep", "fgrep", "zgrep") and not recursive:
            return None
        if prog == "ls" and "R" not in short and "--recursive" not in long:
            return None
        if prog in ("grep", "egrep", "fgrep", "zgrep", "ack", "ag", "rg", "fd") and not {"-e", "-f", "--regexp", "--file", "--files"} & set(words):
            operands = operands[1:]  # the first operand is the pattern
        if prog == "ls":
            operands = [w for w in operands if w != "--"]
    elif prog in CHECKSUMS:
        operands = [w for w in operands if GLOB.search(w) or w.endswith("/") or scan_path(w, base) in ARCHIVE_ROOTS]
    elif prog == "tar":
        if not (re.search(r"c", words[1] if len(words) > 1 and not words[1].startswith("-") else "") or "c" in short and not ({"x", "t"} & set(short))
                or "--create" in long):
            return None
    elif prog in ("cp", "scp"):
        if not (re.search(r"[rRa]", short) or {"--recursive", "--archive"} & long):
            return None
    elif prog == "rsync":
        if not (re.search(r"[ra]", short) or {"--recursive", "--archive"} & long or any(o.endswith("/") for o in operands)):
            return None
    else:
        return None
    if not operands and prog in ("find", "du", "tree", "ncdu", "ls", "fd"):
        operands = ["."]  # no path: the current directory
    hits = sorted({p for p in (scan_path(o, base) for o in operands if o != "--" and "`" not in o and "$" not in o)
                   if archive_path(p)})
    if not hits:
        return None
    hint = SCAN.get("archive_hint") or "Read it through the tool that owns it, which reads under its own IO budget."
    return ("broad-scan", f"{prog} of a whole tree under {', '.join(hits)}",
            f"`{prog}` over {', '.join(hits)} reads a whole tree of a slow archive drive, and a sweep like it saturated the drive "
            f"(IO PSI, ssh transports failing). {hint} A single file (`cat`, `head`, `sha256sum <file>`, `tar tf`) and `ls <dir>` stay allowed.", None)


def rule_broad_scan(cmd, mac):
    """mac: the command runs on this Mac (a remote command is judged by a Linux host's rules)."""
    archive = rule_archive_sweep(cmd)
    if archive:
        return archive
    words = cmd.argv
    if cmd.prog not in ("grep", "rg", "find", "fd", "du") or words[1:2] and words[1].startswith("=") or \
            any(w.startswith("--files0-from") for w in words) or (cmd.cwd is None and not cmd.remote):
        return None  # `fd = os.open(...)` is an assignment, `du --files0-from` reads its list, an unknown cwd is no root
    if cmd.prog == "grep" and "--recursive" not in words and not any(re.match(r"-[^-]*[rR]", w) for w in words[1:]):
        return None
    takes = SCAN_VALUE | ({"-r", "--replace"} if cmd.prog == "rg" else set())  # rg's -r is a replacement, not recursion
    roots, skip, ended = [], False, False
    for w in words[1:]:  # operands: options and the value an option takes dropped, every word after `--` kept
        if skip:
            skip = False
        elif w in takes and not ended or w == "--" and not ended:
            skip, ended = w != "--", w == "--"
        elif w and (ended or w[0] != "-"):
            roots.append(w)
    if cmd.prog in ("grep", "rg", "fd") and roots and not {"-e", "-f", "--regexp", "--file", "--files"} & set(words):
        roots = roots[1:]  # the first operand is the pattern
    known = [r for r in roots if "`" not in r and "$" not in r.replace("${HOME}", "").replace("$HOME", "")]
    if roots and not known or {"--help", "--version"} & set(words) or \
            not roots and (cmd.via_xargs or cmd.prog == "rg" and (cmd.upstream or cmd.inputs or cmd.heredocs)):
        return None  # roots set by variables or by xargs' input are unknown; a piped rg with no path reads its stdin
    base = scan_path(cmd.cwd or "~", HOME)
    broad = BROAD - (set() if mac else SMALL)
    hits = [r for r in known or ["."] if scan_path(r, base) in broad]
    if cmd.prog == "du" and not mac and ("--one-file-system" in words or any(re.match(r"-[a-zA-Z]*x", w) for w in words[1:])):
        hits = [r for r in hits if scan_path(r, base) == "/mnt/traces"]  # on Linux -x keeps du off the archive drive
    if cmd.prog == "find" and hits:
        depth = next((words[k + 1] for k, w in enumerate(words[:-1]) if w == "-maxdepth"), "")
        depth, xdev = int(depth) if depth.isdigit() else None, "-xdev" in words or "-mount" in words
        if depth is not None and depth <= 3:
            return None
        hits = [r for r in hits if not (xdev and scan_path(r, base) == "/mnt") and (
            mac or depth is None or depth > 6 or scan_path(r, base) in ARCHIVE and not xdev)]
    if not hits:
        return None
    return ("broad-scan", f"recursive {cmd.prog} over {', '.join(sorted(set(hits)))}",
            f"A recursive {cmd.prog} over {', '.join(sorted(set(hits)))} walks every checkout, cache and state tree under it. "
            "On Linux a find with -maxdepth up to 6 passes (add -xdev on /), and so does du -x. Search the owning place instead: `qmd query` for "
            "the markdown docs, `fd <name> <path>` or `find <path> -maxdepth 3` on a named directory, or `git grep <pattern>` "
            "in the owning repo.", None)


UI_TARGET = re.compile(r"google\s*chrome|chromium|safari|system\s*events|keystroke|key\s*code|click\s+at|\.click\(|CGEvent", re.I)
UI_FIX = ("Drive a headless Playwright browser instead: launch it headless and open a context with recordVideo and a storage state "
          "(headless Playwright with recordVideo and a storage state), so the owner's browser, windows and screen are never touched.")


def rule_visible_ui(cmd, mac):
    """osascript that can address the owner's browser or keyboard, and any screencapture, on the Mac. An osascript script that
    cannot be read cannot be vetted, so it is refused too. Override CC_ALLOW_VISIBLE_UI, the owner's for the session."""
    if not mac or cmd.remote or cmd.prog not in ("osascript", "screencapture") or {"-h", "--help"} & set(cmd.argv[1:]):
        return None
    if cmd.prog == "screencapture":
        return ("visible-ui", "screencapture on the Mac", "`screencapture` captures a window or the screen the owner is using. " + UI_FIX, "CC_ALLOW_VISIBLE_UI")
    args, texts, files, k = cmd.argv[1:], list(cmd.heredocs), [], 0
    while k < len(args):
        if args[k] == "-e" and k + 1 < len(args):
            texts.append(args[k + 1])
            k += 2
        elif args[k] in ("-l", "-s"):
            k += 2
        elif args[k].startswith("-") and args[k] != "-":
            k += 1
        else:
            files.append(args[k])
            k += 1
    unknown = bool(cmd.upstream or cmd.inputs) or not (texts or files)  # a piped or redirected script, or stdin read to the end
    for f in files:
        try:
            with open(os.path.join(cmd.cwd or "", os.path.expanduser(f)), errors="replace") as fh:
                texts.append(fh.read(400000))
        except OSError:
            unknown = True
    if not unknown and not UI_TARGET.search("\n".join(texts)):
        return None
    return ("visible-ui", "osascript that can drive the owner's browser or keyboard",
            "`osascript` here can address Google Chrome, Safari or System Events, or its script cannot be read to show that it does not. "
            + UI_FIX, "CC_ALLOW_VISIBLE_UI")


HB = guard_config("host-blast-guard", {})  # vm_command (a regex), vm_hint, eraser_hint
VM_HINT = HB.get("vm_hint") or "Run it in a throwaway VM."
VM = re.compile(r"(^|[\s;&|(])(?:" + HB["vm_command"] + r")\b") if HB.get("vm_command") else None
KERNEL_DIR = r"/(?:proc|sys|dev|run|boot(?:/efi)?)/?(?=\s|$)"
DISK = r"/dev/(?:nvme\d+n\d+(?:p\d+)?|sd[a-z]+\d*|vd[a-z]+\d*|hd[a-z]+\d*|mmcblk\d+(?:p\d+)?)\b"
LVM = "pvcreate|vgcreate|lvcreate|lvremove|vgremove|pvremove|lvchange|vgchange|lvconvert|lvresize|lvextend|lvreduce|vgextend|vgreduce|pvresize|pvmove"
VERBS = (
    (r"fsfreeze\s+(?:\S+\s+)*(?:-f|--freeze)\b", "freezes the filesystem under the path; on a plain directory that is / itself"),
    (r"unshare\s+(?:-\S+\s+)*(?:-[a-zA-Z]*m[a-zA-Z]*\b|--mount(?:-proc)?\b)",
     "copies the mount table, not the disk; rmdir and writes inside it hit the real root"),
    (r"mount\s+(?:\S+\s+)*(?:--move|-M)\s+" + KERNEL_DIR, "moves a kernel filesystem"),
    (r"mount\s+(?:\S+\s+)*" + KERNEL_DIR + "$", "mounts over /, /proc, /sys, /dev, /run or /boot"),
    (r"umount\s+(?:-\S+\s+)*" + KERNEL_DIR, "unmounts a kernel filesystem"),
    (r"umount\s+(?:-\S+\s+)*(?:-a|--all)\b", "unmounts every filesystem"),
    (r"(?:rmdir|rm)\s+(?:-\S+\s+)*" + KERNEL_DIR, "removes a kernel filesystem mountpoint"),
    (r"dmsetup\s+(?:remove_all|suspend|remove|create|reload|load|message|clear|wipe_table|rename)\b", "mutates device-mapper on the host"),
    (r"(?:lvm\s+)?(?:" + LVM + r")\s+(?:\S+\s+)*" + DISK, "runs LVM on a real disk"),
    (r"(?:mkfs(?:\.\w+)?|mke2fs|mkswap|wipefs|blkdiscard|sgdisk|sfdisk|fdisk|parted)\s+(?:\S+\s+)*" + DISK, "writes a real disk"),
    (r"dd\s+(?:\S+\s+)*of=" + DISK, "writes a real disk"),
    (r"(?:systemctl\s+(?:reboot|poweroff|halt|kexec)|reboot|poweroff|halt|shutdown|init\s+[06])(?:\s|$)", "reboots or powers off the host"),
)
VERB = re.compile(r"fsfreeze|unshare|u?mount|rm|dmsetup|lvm|" + LVM + r"|mk(?:e2)?fs|mkswap|wipefs|blkdiscard|s?[gf]?disk|parted|dd|systemctl"
                  r"|reboot|poweroff|halt|shutdown|init")  # every VERBS pattern starts with one of these
LISTING = [(r"wipefs\b", r"\s(?:-a|--all|-o\S*|--offset)\b", True), (r"fdisk\b", r"\s-l\b", False),
           (r"sfdisk\b", r"\s(?:-l|-d|--list|--dump)\b", False), (r"parted\b", r"\s(?:-l|--list|print)\b", False)]
OWNER = "If it truly must run on the host, the owner runs it themselves (they prefix it with ! in the prompt); a wrapper (sh -c, env, python, an absolute path) is refused the same way. "


def listing(text):
    return any(re.match(verb, text) and bool(re.search(flags, text)) != invert for verb, flags, invert in LISTING)


def host_blast_command(command):
    """(eraser finding or None, whether the command is handed to the VM tool and its verbs pass)."""
    if "format-traces-drive" in command:  # fails closed: every narrower rule had a bypass (continuations, variables, ssh config)
        return ("host-blast", "a command naming format-traces-drive", "format-traces-drive erases a whole disk, so no Bash command "
                "may name it, read-only and VM forms included; only the owner runs it, in a terminal outside Claude. Read it with "
                f"the Read or Grep tool and commit with -F FILE. {HB.get('eraser_hint') or VM_HINT}", None), False
    return None, bool(VM and VM.search(command))


EXPANSION = re.compile(r"\$\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)|\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*|\$[0-9@*#?!$-]")
RM_FIX = ("Give each run its own directory and remove exactly that path: `T=$(mktemp -d); TMPDIR=$T <run>; rm -rf \"$T\"` (in a "
          "loop, a fresh T per iteration), or name one literal absolute path per rm. An empty $T leaves `rm -rf \"\"`, which removes "
          "nothing; for a path under it, guard it: `rm -rf \"${T:?}/out\"`. Rewrite the command yourself; do not ask the user to approve this one.")


INHERITED = {"USER", "LOGNAME", "TMPDIR"}  # login variables the lane's shell inherits from this process, when set here


def expansion_values(token, cmd):
    """The values an expansion can take; '' when it can be empty or unset."""
    m = re.match(r"^\$\{([A-Za-z_][A-Za-z0-9_]*)(?:(:?[?=+-])(.*))?\}$", token) or re.match(r"^\$([A-Za-z_][A-Za-z0-9_]*)()()$", token)
    if not m:
        # $$, $!, $# and $? are never empty; a command substitution, a positional, ${#x} or a ${x%y} trim can be
        return ["0"] if token in ("$$", "$!", "$#", "$?") else [""]
    name, op, word = m.group(1), m.group(2) or "", m.group(3) or ""
    if op in (":?", "?"):
        return ["?"]  # the shell stops before rm runs when it is empty or unset
    if op.endswith("+"):
        return ["", word]
    # `B=/x rm -rf $B/t` expands $B before its own prefix assignment applies: only the shell's variables count
    value = cmd.shell_vars.get(name) if name in cmd.shell_vars else None if cmd.remote or name not in INHERITED else os.environ.get(name)
    if name == "HOME":
        known = [HOME]
    elif name == "PWD" and cmd.cwd:
        known = [cmd.cwd]
    elif value and not re.search(r"[$`]", value):
        known = [value]
    elif name in cmd.loops and cmd.loops[name][0] == "words" and cmd.loops[name][1] and \
            all(w and not re.search(r"[$`*?\[]", w) for w in cmd.loops[name][1]):
        known = list(cmd.loops[name][1])
    else:
        known = [""]
    if op.endswith(("-", "=")):
        known = [v for v in known if v] + [word if word and not re.search(r"[$`]", word) else ""]
    return known


def widened_target(word, cmd):
    """The path an rm operand reaches when an expansion in it is empty, if that is /, a top-level path or home."""
    parts = EXPANSION.split(word)
    tokens = EXPANSION.findall(word)
    if not tokens:
        return None
    combos = [("", False)]
    for literal, token in zip(parts, tokens + [None]):
        combos = [(c + literal, e) for c, e in combos]
        if token is not None:
            combos = [(c + v, e or v == "") for c, e in combos for v in expansion_values(token, cmd)][:64]
    for path, emptied in combos:
        path = HOME + path[1:] if path == "~" or path.startswith("~/") else path
        if not emptied or not path.startswith("/"):
            continue
        names = os.path.normpath(re.sub(r"^/+", "/", path)).split("/")  # normpath keeps a leading `//`
        globbed = False
        while len(names) > 1 and GLOB.search(names[-1]):  # `/t/*` removes what /t holds
            names.pop()
            globbed = True
        reached = "/".join(names) or "/"
        if reached.count("/") <= 1 or reached == HOME:
            return f"what {reached} holds" if globbed else reached
    return None


def rule_empty_var_rm(cmd):
    """rm or rmdir whose target an empty variable or command substitution turns into /, a top-level path or the home directory."""
    if cmd.prog not in ("rm", "rmdir"):
        return None
    operands, options = [], True
    for a in cmd.argv[1:]:
        if options and a == "--":
            options = False
        elif not (options and a.startswith("-") and a != "-"):
            operands.append(a)
    for word in operands:
        reached = widened_target(word, cmd)
        if reached:
            return ("empty-var-rm", f"{cmd.prog} of {word}",
                    f"`{' '.join([cmd.prog, *cmd.argv[1:]])[:120]}` builds its target from a value that can be empty, and then it removes {reached}. Claude Code "
                    "holds a call like this at a menu only a person can answer. " + RM_FIX, None)
    return None


def rule_host_blast(cmd):
    if cmd.remote:
        return None
    if "HOST_BLAST_GUARD=off" in cmd.prefix:
        return ("host-blast", "HOST_BLAST_GUARD=off", "HOST_BLAST_GUARD=off is a bypass for a human at a terminal, never an agent. "
                + OWNER + VM_HINT, None)
    text = " ".join([cmd.prog, *cmd.argv[1:]])
    why = "triggers sysrq, which reboots or crashes the host" if "/proc/sysrq-trigger" in cmd.writes else next(
        (why for pattern, why in VERBS if re.match(pattern, text)), None) if VERB.match(text) or cmd.writes else None
    if not why or listing(text):
        return None
    return ("host-blast", f"{cmd.prog} on the host", f"`{text[:80]}` {why}. " + OWNER + VM_HINT, None)
