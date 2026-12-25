"""Process-guard rule shared-stash (process_guard.py's docstring), and git_out, which hooks-bypass shares."""



def git_out(directory, *args):
    try:
        import subprocess
        r = subprocess.run(["git", "-C", directory, *args], capture_output=True, text=True, timeout=5)
    except Exception:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


STASH_WHY = "Every worktree of a repo shares one stash list, so the newest entry can be another session's work."


def rule_shared_stash(cmd, git_split, git_dir):
    """A bare `git stash pop` or `apply`. An entry the command names passes, and so does a pop that takes this command's own entry
    (it pushed one from a tree with changes) or has none to take."""
    if cmd.prog != "git":
        return None
    _, cdir, sub, args = git_split(cmd.argv)
    if sub != "stash" or args[:1] not in (["pop"], ["apply"]) or any(a[:1] != "-" for a in args[1:]):
        return None
    directory = None if cmd.remote else git_dir(cmd, cdir)
    if directory and (git_out(directory, "status", "--porcelain", "--untracked-files=no") if cmd.stashed else git_out(directory, "stash", "list") == ""):
        return None
    label = f"git stash {args[0]}"
    return ("shared-stash", f"bare {label}", f"Bare `{label}` is refused. {STASH_WHY} " + (
        "A push of a clean tree saves nothing, so the pop takes the newest entry, whoever made it. Carry your change off the shared list "
        "instead: `s=$(git stash create) && git reset -q --hard && <check>; git stash apply -q --index ${s:?}`." if cmd.stashed else
        f"Find your entry with `git stash list`, then name it: `git stash {args[0]} stash@{{N}}`."), None)
