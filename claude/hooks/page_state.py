"""One line on what became of the change a review page shows, for its stamp (page_author.py). The listener (page_feedback.py)
calls read(page) when the page is opened; the page itself loads nothing from the network.

The page names its pull requests in <meta name="pull-requests" content="https://github.com/OWNER/REPO/pull/N ...">, or says
content="none" for a drawing only. Without that tag the line says "probably": it takes the page's links to pull requests, which
may be there as background, or else the tag pull-requests-probably, for a match that the author did not make. Of several pull
requests the line tells the one furthest behind. What GitHub or a product does not answer is "not known", never a guess. A
change that was merged and later taken back still reads as merged or live.

guard-config "page_author" can name two commands: `gh`, which asks GitHub (default gh), and `served`, which takes OWNER/REPO
and prints the commit that product serves, or nothing for a repository that serves none, and fails when it cannot tell."""
import json
import os
import re
import shlex
import signal
import subprocess
import textwrap
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PULL = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)")
META = re.compile(r"<meta\b[^>]*>", re.I)
PART = re.compile(r"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""")
FIELDS = ("state isDraft mergeable body reviewDecision mergeCommit{oid} labels(first:20){nodes{name}} "
          "commits(last:1){nodes{commit{statusCheckRollup{state}}}}")
FRESH_S = 180
FIRST_S, ANSWER_S = 30, 10  # the question for all states, which may have to read its sign-in first, and each later one
KEPT = {}  # the pull requests a page names: when GitHub answered, and the line
# How far a pull request is; the lowest is the furthest behind.
(UNKNOWN, HELD, CONFLICT, FAILED, CHANGES, UNTESTED, UNREVIEWED, GREEN, MERGED_SOMEWHERE, MERGED_NOT_LIVE, MERGED, LIVE, CLOSED) = range(13)


def named(text):
    """([(owner, repo, number)], whether this is only probable), or None for a page that is only a drawing."""
    tags = {"pull-requests": [], "pull-requests-probably": []}
    for meta in META.findall(text):
        parts = {key.lower(): a or b or c for key, a, b, c in PART.findall(meta)}
        if parts.get("name", "").lower() in tags:
            tags[parts["name"].lower()] += re.split(r"[\s,]+", parts.get("content", "").strip())
    if own := tags["pull-requests"]:
        if {word.lower() for word in own} == {"none"}:
            return None
        return sorted({PULL.fullmatch(word).groups() for word in own}), False
    found = set(PULL.findall(META.sub("", text))) or set(PULL.findall(" ".join(tags["pull-requests-probably"])))
    return sorted(found), bool(found)


def count(text):
    """How many pull requests the page names, for the words shown until their state is known."""
    try:
        return len((named(text) or ((), 0))[0])
    except AttributeError:  # a tag that names no pull request
        return 0


def run(command, *args, limit=ANSWER_S):
    """(exit code, what it printed): gh prints what it got also when it fails for one pull request of several."""
    try:
        with subprocess.Popen([*shlex.split(command), *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, cwd=Path.home(),
                              start_new_session=True) as asked:
            try:
                said = asked.communicate(timeout=limit)[0]
                return asked.returncode, said.strip()
            except subprocess.TimeoutExpired:
                os.killpg(asked.pid, signal.SIGKILL)  # with what it started, which would hold the pipe open
    except OSError:
        pass
    return 1, ""


def merged(gh, site, slug, commit):
    code, live = site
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
    held = re.search(r"(?m)^[ \t>*_#-]*(?:(?i:(?:on[ \t]+)?hold)[*_]*:|(?:On hold|Hold|HOLD|ON HOLD)[*_]*\.(?=[*_ \t\r]|$))[*_ \t]*(.*)$",
                     pull["body"] or "")
    reason = re.sub("[*_`]", "", held[1]).strip() if held else ""
    held = held and not re.fullmatch(r"(none|no)\W*", reason, re.I)
    if held or pull["isDraft"] or any(re.search(r"\bhold\b", label["name"], re.I) for label in pull["labels"]["nodes"]):
        return HELD, "Open", ("still a draft" if pull["isDraft"] and not held else "on hold") + (
            f': {textwrap.shorten(reason, 110, placeholder="…")}' if held and reason else ", no reason given")
    if pull["mergeable"] == "CONFLICTING":
        return CONFLICT, "Open", "conflicts with its base branch"
    green = (GREEN, "Open", "checks are green, not merged yet")
    failed, running = (FAILED, "Open", "a check failed"), (UNTESTED, "Open", "its test run is not finished")
    checks = {"SUCCESS": green, "FAILURE": failed, "ERROR": failed, "PENDING": running, "EXPECTED": running}
    review = {"CHANGES_REQUESTED": (CHANGES, "Open", "a review asked for changes"), "REVIEW_REQUIRED": (UNREVIEWED, "Open", "waits for a review")}
    checked = (pull["commits"]["nodes"][0]["commit"]["statusCheckRollup"] or {}).get("state")
    return min(checks.get(checked, (UNTESTED, "Open", "no test run has reported yet")), review.get(pull["reviewDecision"], green))


def standings(pulls, gh, served):
    """(how far, head, why, pull request) of each, and whether GitHub had worked out all of it."""
    query = " ".join(f'p{i}:repository(owner:"{owner}",name:"{repo}"){{pullRequest(number:{number}){{{FIELDS}}}}}'
                     for i, (owner, repo, number) in enumerate(pulls))
    with ThreadPoolExecutor(6) as side_by_side:  # the products first, so no later question waits for a place behind them
        sites = {slug: side_by_side.submit(run, served, slug) for slug in {f"{owner}/{repo}" for owner, repo, _ in pulls}} if served else {}
        got = json.loads(run(gh, "api", "graphql", "-f", f"query={{{query}}}", limit=FIRST_S)[1])["data"]

        def stands(i):
            slug, pull = "/".join(pulls[i][:2]), (got[f"p{i}"] or {}).get("pullRequest")
            if not pull:
                return (UNKNOWN, "State not known", "", pulls[i]), False
            if pull["state"] == "MERGED":
                one = merged(gh, sites[slug].result() if served else (0, ""), slug, pull["mergeCommit"]["oid"])
                return (*one, pulls[i]), one[0] != MERGED_SOMEWHERE
            if pull["state"] == "CLOSED":
                return (CLOSED, "Closed without a merge", "", pulls[i]), True
            return (*unmerged(pull), pulls[i]), pull["mergeable"] != "UNKNOWN"

        every = list(side_by_side.map(stands, range(len(pulls))))
    return sorted(one for one, _ in every), all(settled for _, settled in every)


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
        every, settled = standings(pulls, config.get("gh", "gh"), config.get("served"))
        far, head, why, (owner, repo, number) = every[0]
        closed = sum(one[0] == CLOSED for one in every) if far != CLOSED else 0
        counted = len(every) - closed
        others = [f"all {counted}" if every[counted - 1][0] == far == LIVE else f"furthest behind of {counted}"] * (counted > 1)
        others += [f"{closed} more closed without a merge"] * (closed > 0)
        line = {"said": f"{head}: {'probably ' if probable else ''}#{number}{why and ', '}{why}{others and ' (' + '; '.join(others) + ')' or ''}",
                "state": head.split(",")[0].lower() if far not in (UNKNOWN, CLOSED) else "unknown", "url": f"https://github.com/{owner}/{repo}/pull/{number}"}
        KEPT[key] = time.monotonic() - (0 if settled else FRESH_S - 30), line  # half a minute for an answer that may still change
        return line
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):  # also a tag that names no pull request
        return {"said": "State not known", "state": "unknown"}
