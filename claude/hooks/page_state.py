"""One line on what became of the change a review page shows, for its stamp (page_author.py). The listener (page_feedback.py)
calls read(page) when the page is opened; the page itself loads nothing from the network.

The page names its pull requests in <meta name="pull-requests" content="https://github.com/OWNER/REPO/pull/N ...">, or says
content="none" for a drawing only. Without the tag its links to pull requests count, and without links a second tag,
pull-requests-probably, for a match that the author did not make: the line then says "probably". Of several pull requests the
line tells the one furthest behind. What GitHub or a product does not answer is "not known", never a guess.

guard-config "page_author" can name two commands: `gh`, which asks GitHub (default gh), and `served`, which takes OWNER/REPO
and prints the commit that product serves, or nothing for a repository that serves none, and fails when it cannot tell."""
import functools
import json
import re
import shlex
import subprocess
import textwrap
import time
from pathlib import Path

PULL = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)")
TAG = re.compile(r'<meta name="(pull-requests(?:-probably)?)" content="([^"]*)"[^>]*>')
FIELDS = ("state isDraft mergeable body reviewDecision mergeCommit{oid} labels(first:20){nodes{name}} "
          "commits(last:1){nodes{commit{statusCheckRollup{state}}}}")
FRESH_S = 180
KEPT = {}  # the pull requests a page names: when GitHub answered, and the line
# How far a pull request is; the lowest is the furthest behind.
(UNKNOWN, HELD, CONFLICT, FAILED, CHANGES, UNTESTED, UNREVIEWED, GREEN, MERGED_SOMEWHERE, MERGED_NOT_LIVE, MERGED, LIVE, CLOSED) = range(13)


def named(text):
    """([(owner, repo, number)], whether this is only a probable match), or None for a page that is only a drawing."""
    tags = dict(TAG.findall(text))
    if tags.get("pull-requests", "").strip().lower() == "none":
        return None
    for source, probable in ((tags.get("pull-requests", ""), False), (TAG.sub("", text), False), (tags.get("pull-requests-probably", ""), True)):
        if found := sorted(set(PULL.findall(source))):
            return found, probable
    return [], False


def run(command, *args):
    """(exit code, what it printed): gh prints what it got also when it fails for one pull request of several."""
    done = subprocess.run([*shlex.split(command), *args], capture_output=True, text=True, timeout=20, cwd=Path.home())
    return done.returncode, done.stdout.strip()


def merged(gh, served, slug, commit):
    code, live = served(slug)
    if not code and not live:
        return MERGED, "Merged", ""
    if not code and re.fullmatch(r"[0-9a-f]{40}", live):
        code, place = run(gh, "api", f"repos/{slug}/compare/{commit}...{live}", "--jq", ".status")
        if not code and place in ("ahead", "identical"):
            return LIVE, "Live", ""
        if not code and place in ("behind", "diverged"):
            return MERGED_NOT_LIVE, "Merged, not on the site yet", ""
    return MERGED_SOMEWHERE, "Merged", "not known whether it is on the site"


def unmerged(pull):
    hold = re.search(r"(?im)^[\s>*_#-]*hold[*_]*:[*_\s]*(\S.*)$", pull["body"] or "")
    if hold or pull["isDraft"] or any("hold" in label["name"].lower() for label in pull["labels"]["nodes"]):
        reason = f': {textwrap.shorten(re.sub("[*_`]", "", hold[1]), 110, placeholder="…")}' if hold else ", no reason given"
        return HELD, "Open", ("still a draft" if pull["isDraft"] and not hold else "on hold") + reason
    if pull["mergeable"] == "CONFLICTING":
        return CONFLICT, "Open", "conflicts with its base branch"
    green = (GREEN, "Open", "checks are green, waits to be merged")
    checks = {"SUCCESS": green, "FAILURE": (FAILED, "Open", "a check failed"), "ERROR": (FAILED, "Open", "a check failed")}
    review = {"CHANGES_REQUESTED": (CHANGES, "Open", "a review asked for changes"), "REVIEW_REQUIRED": (UNREVIEWED, "Open", "waits for a review")}
    checked = (pull["commits"]["nodes"][0]["commit"]["statusCheckRollup"] or {}).get("state")
    return min(checks.get(checked, (UNTESTED, "Open", "waits for a test run")), review.get(pull["reviewDecision"], green))


def standings(pulls, gh, served):
    """(how far, head, why, pull request) of each."""
    query = " ".join(f'p{i}:repository(owner:"{owner}",name:"{repo}"){{pullRequest(number:{number}){{{FIELDS}}}}}'
                     for i, (owner, repo, number) in enumerate(pulls))
    got = json.loads(run(gh, "api", "graphql", "-f", f"query={{{query}}}")[1])["data"]
    site = functools.cache(lambda slug: run(served, slug) if served else (0, ""))
    for i, (owner, repo, number) in enumerate(pulls):
        pull = (got[f"p{i}"] or {}).get("pullRequest")
        yield (*((UNKNOWN, "State not known", "") if not pull else merged(gh, site, f"{owner}/{repo}", pull["mergeCommit"]["oid"])
                 if pull["state"] == "MERGED" else (CLOSED, "Closed without a merge", "") if pull["state"] == "CLOSED" else unmerged(pull)),
               (owner, repo, number))


def read(page):
    """{"said": the line, "state": drawing, open, merged, live or unknown, "url": the pull request it tells about}."""
    from secret_scan import guard_config
    config = guard_config("page_author", {})
    try:
        found = named(Path(page).read_text(errors="replace"))
        if not found:
            return {"said": "Only a drawing, nothing built", "state": "drawing"}
        pulls, probable = key = tuple(found[0]), found[1]
        if not pulls:
            return {"said": "Names no pull request: nothing here is known to be built", "state": "unknown"}
        at, line = KEPT.get(key, (0, None))
        if line and time.monotonic() - at < FRESH_S:
            return line
        every = sorted(standings(pulls, config.get("gh", "gh"), config.get("served")))
        far, head, why, (owner, repo, number) = every[0]
        counted = [one for one in every if one[0] != CLOSED] or every
        several = "" if len(counted) == 1 else f" (all {len(counted)})" if counted[-1][0] == far == LIVE else f" (furthest behind of {len(counted)})"
        line = {"said": f"{head}: {'probably ' if probable else ''}#{number}{why and ', '}{why}{several}",
                "state": head.split(",")[0].lower() if far not in (UNKNOWN, CLOSED) else "unknown", "url": f"https://github.com/{owner}/{repo}/pull/{number}"}
        if far != UNKNOWN:
            KEPT[key] = time.monotonic(), line
        return line
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError):
        return {"said": "State not known: GitHub did not answer", "state": "unknown"}
