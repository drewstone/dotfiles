"""Process-guard rules for the host itself: archive-scan (a recursive read of a whole archive drive), visible-ui, host-blast (a verb
that can freeze, wedge or unboot the host) and empty-var-rm (an rm an empty value widens to / or home). process_guard.py's docstring
states each; each judges one parsed command."""
import os
import re

from secret_scan import guard_config

HOME = os.path.expanduser("~")
SCAN = guard_config("scan-guard", {})  # archive_roots, archive_hosts (the ssh names of the machines that hold them), archive_hint
ARCHIVE_ROOTS = [r.rstrip("/") for r in SCAN.get("archive_roots", []) if r.strip("/")]
GLOB = re.compile(r"[*?\[]")
SCAN_VALUE = {"-e", "-f", "--regexp", "--file", "-m", "--max-count", "-A", "-B", "-C", "-g", "--glob", "-t", "--type", "-T", "--type-not",
              "-name", "-iname", "-path", "-ipath", "-type", "-maxdepth", "-mindepth", "-newer", "-size", "-mtime", "-mmin", "-user", "-perm",
              "-regex", "-exec", "-d", "--max-depth"}


def rule_archive_scan(cmd):
    """A recursive read that starts above an archive root, at it, or at one of its top-level collections (guard-config "scan-guard"
    `archive_roots`, a slow USB drive). One run's directory deeper down, one file, and a listing at most two levels into it pass."""
    prog, words = cmd.prog, cmd.argv
    recursive = prog in ("find", "rg", "fd", "du", "tree") or "--recursive" in words or "--archive" in words or any(re.match({
        "ls": r"-[a-zA-Z]*R", **dict.fromkeys(("grep", "egrep", "fgrep", "zgrep"), r"-[a-zA-Z]*[rR]|recurse$"), "cp": r"-[a-zA-Z]*[rRa]", "rsync": r"-[a-zA-Z]*[ra]",
        "tar": r"-?[a-zA-Z]*c"}.get(prog, r"(?!)"), w) for w in words[1:2 if prog == "tar" else None])
    if not ARCHIVE_ROOTS or not recursive or cmd.remote and cmd.ctx.host not in SCAN.get("archive_hosts", [cmd.ctx.host]) or {"--help", "--version"} & set(words):
        return None
    roots, skip = [], False
    for w in words[1:]:
        if skip or w in SCAN_VALUE:
            skip = not skip
        elif w[:1] != "-":
            roots.append(w)
    if prog in ("grep", "egrep", "fgrep", "zgrep", "rg", "fd") and not {"-e", "-f", "--regexp", "--file", "--files"} & set(words):
        roots = roots[1:]  # the first operand is the pattern
    depth = next((int(b) for a, b in zip(words, words[1:]) if a in ("-maxdepth", "--max-depth", "-L", "-d") and b.isdigit()), 99) if prog != "du" else 99
    stays = any(w in ("-xdev", "-mount", "--one-file-system") or prog == "du" and re.match(r"-[a-zA-Z]*x", w) for w in words[1:])

    def whole(path):
        path = re.sub(r"^/+", "/", os.path.normpath(os.path.join(cmd.cwd or HOME, path.rstrip("*"))))
        return any(depth > 2 and (path == r or os.path.dirname(path) == r) or not stays and r.startswith(path.rstrip("/") + "/") and
                   depth > 2 + r[len(path.rstrip("/")):].count("/") for r in ARCHIVE_ROOTS)
    hit = next((r for r in roots or ([] if cmd.via_xargs else ["."] if cmd.cwd else []) if whole(r)), None)
    return hit and ("archive-scan", f"recursive {prog} over {hit}", f"`{prog}` over {hit} reads the whole of a slow archive drive "
                    f"({', '.join(ARCHIVE_ROOTS)}); a sweep like it stalled the host's disk and its ssh. "
                    f"{SCAN.get('archive_hint') or 'Read it through the tool that owns it.'} Or name one run's directory, or stay off the "
                    "drive: `find / -xdev ...`, `du -x`.", None)


UI_TARGET = re.compile(r"google\s*chrome|chromium|safari|system\s*events|keystroke|key\s*code|click\s+at|\.click\(|CGEvent", re.I)
UI_FIX = ("Drive a headless Playwright browser instead: launch it headless and open a context with recordVideo and a storage state "
          "(headless Playwright with recordVideo and a storage state), so the owner's browser, windows and screen are never touched.")


def rule_visible_ui(cmd, mac):
    """osascript that addresses the owner's browser or keyboard, and any screencapture, on the Mac. Override CC_ALLOW_VISIBLE_UI, the
    owner's for the session."""
    if not mac or cmd.remote or cmd.prog not in ("osascript", "screencapture") or {"-h", "--help"} & set(cmd.argv[1:]):
        return None
    if cmd.prog == "screencapture":
        return ("visible-ui", "screencapture on the Mac", "`screencapture` captures a window or the screen the owner is using. " + UI_FIX, "CC_ALLOW_VISIBLE_UI")
    args, texts, files, k = cmd.argv[1:], cmd.heredocs + [" ".join(up) for up in cmd.upstream], [], 0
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
    for f in files + cmd.inputs:
        try:
            with open(os.path.join(cmd.cwd or "", os.path.expanduser(f)), errors="replace") as fh:
                texts.append(fh.read(400000))
        except OSError:
            continue
    if not UI_TARGET.search("\n".join(texts)):
        return None
    return ("visible-ui", "osascript that drives the owner's browser or keyboard", "`osascript` here addresses Google Chrome, Safari or System Events. "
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
    if cmd.prog not in ("rm", "rmdir") or cmd.remote or cmd.origin:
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
