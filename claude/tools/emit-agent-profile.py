#!/usr/bin/env -S python3 -S
"""Emit the default claude-code AgentProfile, every resource a GitHub ref pinned to one pushed commit.

Its name is PROFILE_NAME in the private layer's claude/config/emit-agent-profile.env, default dotfiles-default.
A version promoted in the local learned store keeps its mounted skills on each new base (see learned_version).
--into FILE refreshes the setup inside another AgentProfile, such as a Lab play root, in the form a sandbox runs (see portable)."""
import argparse
import hashlib
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = "drewstone/dotfiles"
CONFIG = Path(os.environ.get("DOTFILES_PRIVATE") or Path.home() / ".local/share/dotfiles-private") / "claude/config/emit-agent-profile.env"
NAME = next((line[13:].strip().strip("'\"") for line in (CONFIG.read_text().splitlines() if CONFIG.is_file() else [])
             if line.startswith("PROFILE_NAME=")), "dotfiles-default")
# Skills that need no Mac, fleet host or local CLI; each mounts with its sibling files.
SKILLS = ["be-ambitious", "critical-audit", "diagnose", "evolve", "finalize",
          "harden", "product-design", "reflect", "simplify", "writing-for-agents"]
ANTI_PATTERNS = "docs/anti-patterns/"
ANTI_PATTERNS_MOUNT = ".claude/dotfiles/" + ANTI_PATTERNS
ANTI_PATTERNS_GUIDE = (
    "For design, writing, research or review, consult the relevant public dotfiles reference in "
    f"`{ANTI_PATTERNS_MOUNT}` (start with README.md). Use it where it improves the work, not as a universal checklist."
)
HOOKS = ["secret_scan.py", "process_guard.py"]  # wired as settings.json wires them; process_guard's rule modules mount beside it
HOST_DOCS = ("# RTK", "# Claude Code")  # instruction files about this machine's own installation
PORTABLE = ("The rules below come from the owner's own machines. This computer has none of their fleet, accounts, build hosts or pull requests. "
            "Where a rule needs one, follow its intent with what you have. The goal, the commission and its limits come first.")
HOST_LINE = re.compile(r"private layer|DOTFILES_PRIVATE|skill-run-log")
HOST_SECTIONS = ("Read when relevant", "Log the run")  # links to files, and a command, that only a checkout has
HOST_HOOK = "process_guard"  # its rules protect the Mac, the build hosts and GitHub
PERMISSIONS = ["Bash", "Read", "Edit", "Write", "Glob", "Grep", "WebFetch", "WebSearch"]

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--out", help="Output JSON path; with --into, default that file")
parser.add_argument("--into", help="AgentProfile JSON to refresh: its instructions, skills, files and hooks become this setup's, inline; its other fields stay")
parser.add_argument("--from", dest="source", help="Take the setup from this AgentProfile JSON instead of this repository; needs --into")
parser.add_argument("--skip", action="append", default=[], metavar="SKILL", help="With --into: leave this skill out; repeatable")
parser.add_argument("--ref", default="origin/main", help="Pushed dotfiles commit the resources pin to")
parser.add_argument("--learned", help="Learned store whose promoted version to carry; default ~/.config/agent-profiles/learned/<name>")
args = parser.parse_args()
if not (args.out or args.into) or ((args.source or args.skip) and not args.into):
    parser.error("name --out or --into; --from and --skip need --into")
repo = Path(__file__).resolve().parents[2]
git = lambda *argv: subprocess.run(["git", "-C", str(repo), *argv], check=True, capture_output=True, text=True).stdout
sha = git("rev-parse", f"{args.ref}^{{commit}}").strip()
show = lambda path: git("show", f"{sha}:claude/{path}").strip()
ref = lambda path, **extra: {"kind": "github", "repository": REPOSITORY, "path": f"claude/{path}", "ref": sha, **extra}

# CLAUDE.md pulls AGENTS.md in with an @-line; Claude Code expands them, a profile cannot. An @~/ line is the host's private overlay.
claude = show("CLAUDE.md").splitlines()
included = [show(line[1:].strip()) for line in claude if line.startswith("@") and not line.startswith("@~/")]
instructions = [*included, "\n".join(line for line in claude if not line.startswith("@")).strip()]

files, skills = [], []
for skill in SKILLS:
    for path in git("ls-tree", "-r", "--name-only", sha, f"claude/skills/{skill}").split():
        rel = path.removeprefix("claude/")
        (skills.append(ref(rel, name=skill)) if rel.endswith(f"{skill}/SKILL.md")
         else files.append({"path": f".claude/{rel}", "resource": ref(rel)}))
# Keep the public reference library separate from both prompts and a project's own docs.
for path in git("ls-tree", "-r", "--name-only", sha, ANTI_PATTERNS).splitlines():
    if path.endswith(".md"):
        files.append({"path": ".claude/dotfiles/" + path,
                      "resource": {"kind": "github", "repository": REPOSITORY, "path": path, "ref": sha}})
if any(mount["path"].startswith(ANTI_PATTERNS_MOUNT) for mount in files):
    instructions.append(ANTI_PATTERNS_GUIDE)

files += [{"path": f".claude/{rel}", "resource": ref(rel), "executable": True} for rel in (path.removeprefix("claude/") for path in
          git("ls-tree", "--name-only", sha, "claude/hooks/").split()) if rel[6:] in HOOKS or rel.startswith("hooks/process_guard_")]

settings = json.loads(show("settings.json"))
hooks = {}
for event, group, hook in ((e, g, h) for e, gs in settings["hooks"].items() for g in gs for h in g["hooks"]):
    if (name := next((h for h in HOOKS if f"/.claude/hooks/{h}" in hook["command"]), None)) and "--read" not in hook["command"]:
        hooks.setdefault(event, []).append({"command": f"$CLAUDE_PROJECT_DIR/.claude/hooks/{name}", "matcher": group.get("matcher", "*"),
                                            **({"timeoutMs": hook["timeout"] * 1000} if "timeout" in hook else {})})

profile = {
    "name": NAME,
    "description": f"Claude Code defaults from {REPOSITORY}@{sha[:12]}.",
    "harness": "claude-code",
    "model": {"provider": "anthropic", "default": settings["model"], "reasoningEffort": settings["effortLevel"],
              "metadata": {"credentialSource": "subscription"}},
    "prompt": {"instructions": instructions},
    "permissions": {tool: "allow" for tool in PERMISSIONS},
    "resources": {"skills": skills, "files": files, "failOnError": True},
    "hooks": hooks,
}


def learned_version(store):
    """The version on top of the store's history and its mounted skills, or None.

    versions.jsonl is append-only: a `promoted` record names its profile file and version, and a
    `rolled back` record undoes the promotion before it. A promoted profile's mounted skills are its
    inline skills with a record in extensions[<name>].resourceProvenance; each must still hash to it.
    A record with a `skill` field is a file mounted beside that skill (agent-interface's
    mountSkillDirectory): its inline file mount must hash to it too, and it travels with its skill.
    Returns the version and one (skill, records, file mounts) triple per mounted skill.
    """
    history = store / "versions.jsonl"
    stack = []
    for line in history.read_text().splitlines() if history.is_file() else []:
        record = json.loads(line) if line.strip() else {}
        if record.get("action") == "promoted":
            stack.append(record)
        elif record.get("action") == "rolled back" and stack:
            stack.pop()
    if not stack:
        return None
    top = stack[-1]
    learned = json.loads(Path(top["profile"]).read_text())
    resources = learned.get("resources", {})
    inline = {skill.get("name"): skill for skill in resources.get("skills", []) if skill.get("kind") == "inline"}
    files = {mount["resource"].get("name"): mount for mount in resources.get("files", [])
             if mount.get("resource", {}).get("kind") == "inline"}
    sha256 = lambda text: hashlib.sha256(text.encode()).hexdigest()
    mounted, siblings = {}, []
    for record in learned.get("extensions", {}).get(NAME, {}).get("resourceProvenance", []):
        if record.get("skill") is not None:
            siblings.append(record)
            continue
        skill = inline.get(record.get("name"))
        if skill is None or sha256(skill["content"]) != record.get("sha256"):
            raise ValueError(f"{top['profile']}: inline skill {record.get('name')} does not hash to its provenance record")
        mounted[skill["name"]] = (skill, [record], [])
    for record in siblings:
        mount = files.get(record.get("name"))
        if record["skill"] not in mounted or mount is None or sha256(mount["resource"]["content"]) != record.get("sha256"):
            raise ValueError(f"{top['profile']}: file {record.get('name')} beside skill {record['skill']} does not hash to its provenance record")
        mounted[record["skill"]][1].append(record)
        mounted[record["skill"]][2].append(mount)
    return top["version"], list(mounted.values())


store = Path(args.learned).expanduser() if args.learned else Path.home() / ".config/agent-profiles/learned" / NAME
try:
    learned = learned_version(store)
except (OSError, ValueError, KeyError) as error:
    # The base is always safe to emit; a damaged learned store must not stop an install.
    print(f"emit-agent-profile: emitting the base without the learned version: {error}", file=sys.stderr)
    learned = None
if learned is not None:
    version, mounted = learned
    names = {skill.get("name") for skill in skills}
    carried = [unit for unit in mounted if unit[0]["name"] not in names]
    for skill, _, _ in mounted:
        if skill["name"] in names:
            print(f"emit-agent-profile: {version} skill {skill['name']} is now in the base; the base copy is kept", file=sys.stderr)
    profile["version"] = version
    profile["resources"]["skills"] += [skill for skill, _, _ in carried]
    profile["resources"]["files"] += [mount for _, _, mounts in carried for mount in mounts]
    if carried:
        profile["extensions"] = {NAME: {"resourceProvenance": [record for _, records, _ in carried for record in records]}}


def portable(setup, skip):
    """The setup's instructions, skills, files and hooks for a sandbox that has only the profile.

    Refs become inline bytes. Documents, lines, sections and hooks about this machine go, a sentence that points at a
    skill left out goes with it, and a link to a file the sandbox lacks keeps its words only.
    """
    def content(resource):
        if resource["kind"] == "inline":
            return resource["content"]
        if resource["kind"] != "github" or resource["repository"] != REPOSITORY:
            raise SystemExit(f"emit-agent-profile: {resource.get('path')} is not inline and not in {REPOSITORY}")
        return git("show", f"{resource['ref']}:{resource['path']}")

    resources = setup.get("resources", {})
    kept = [skill for skill in resources.get("skills", []) if skill["name"] not in skip]
    names = {skill["name"] for skill in kept}

    def trimmed(text):
        for title in HOST_SECTIONS:
            text = re.sub(rf"^## {title}\n.*?(?=^## |\Z)", "", text, flags=re.M | re.S)
        return "\n".join(line for line in text.splitlines() if not HOST_LINE.search(line)).strip() + "\n"

    def words(text):
        lost = lambda sentence: any(name not in names for name in re.findall(r"\]\(skills/([\w-]+)/", sentence))
        lines = [" ".join(part for part in re.split(r"(?<=[.!?]) ", line) if not lost(part)) for line in trimmed(text).splitlines()]
        named = re.sub(r"\[([^\]]+)\]\(skills/([\w-]+)/[^)]*\)", r"\1 (/\2)", "\n".join(lines))
        return re.sub(r"\[([^\]]+)\]\((?!https?:|#)[^)]*\)", r"\1", named).strip()

    def mounted(path):
        skill = re.match(r"\.claude/skills/([^/]+)/", path)
        return HOST_HOOK not in path and (skill is None or skill[1] in names)

    references = {mount["path"].removeprefix(ANTI_PATTERNS_MOUNT): mount["resource"]
                  for mount in resources.get("files", []) if mount["path"].startswith(ANTI_PATTERNS_MOUNT)}
    beside = {}

    def linked(text, path):
        # Skills are copied as whole folders to different harness paths and may
        # travel alone to a hire. Their references must travel beside them.
        folder = "/".join(path.split("/")[:3]) + "/references/dotfiles-anti-patterns/"
        def target(match):
            filename = match[1].split("#", 1)[0]
            if filename not in references:
                return match[0]
            # Follow links within the public library so its direct references can
            # still be read when only this skill directory is inherited.
            pending = [filename]
            while pending:
                name = pending.pop()
                dest = folder + name
                if dest in beside:
                    continue
                source = content(references[name])
                beside[dest] = {"path": dest, "resource": {"kind": "inline", "name": dest, "content": source}}
                pending.extend(link for link in re.findall(r"\]\(([^/#)]+\.md)(?:#[^)]*)?\)", source)
                               if link in references)
            ref_path = posixpath.relpath(folder + match[1], posixpath.dirname(path))
            return f"]({ref_path})"
        return re.sub(r"\]\((?:\.\./)+docs/anti-patterns/([^)]*)\)", target, text)

    def file(mount):
        path = mount["path"]
        text = content(mount["resource"])
        if path.endswith(".md") and not path.startswith(ANTI_PATTERNS_MOUNT):
            text = trimmed(text)
            if path.startswith(".claude/skills/"):
                text = linked(text, path)
        return {**mount, "resource": {"kind": "inline", "name": path, "content": text}}

    own = [*setup.get("prompt", {}).get("instructions", []), resources.get("instructions")]
    out = {"resources": {
        "instructions": "\n\n".join([PORTABLE, *(words(text) for text in own if text and not text.startswith(HOST_DOCS))]),
        "skills": [{"kind": "inline", "name": skill["name"], "content": linked(trimmed(content(skill)), f".claude/skills/{skill['name']}/SKILL.md")} for skill in kept],
        "files": [file(mount) for mount in resources.get("files", []) if mounted(mount["path"])],
        "failOnError": True,
    }}
    out["resources"]["files"].extend(beside.values())
    hooks = {event: [hook for hook in group if HOST_HOOK not in hook["command"]] for event, group in setup.get("hooks", {}).items()}
    return {**out, "hooks": {event: group for event, group in hooks.items() if group}}


if args.into:
    into = Path(args.into).expanduser()
    root = json.loads(into.read_text())
    root.update(portable(json.loads(Path(args.source).expanduser().read_text()) if args.source else profile, args.skip))
    model = root.get("model", {}).get("default", "")
    if root.get("harness") == "claude-code" and model.startswith("claude-"):
        # One model for the session, the helpers Claude Code starts and its background calls:
        # https://code.claude.com/docs/en/model-config#restrict-model-selection
        settings = {"availableModels": [model], "enforceAvailableModels": True, "env": {
            "CLAUDE_CODE_SUBAGENT_MODEL": model, "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1", "ANTHROPIC_DEFAULT_HAIKU_MODEL": model}}
        root["resources"]["files"].append({"path": ".claude/settings.local.json", "resource": {
            "kind": "inline", "name": ".claude/settings.local.json", "content": json.dumps(settings) + "\n"}})
    profile = root
Path(args.out or args.into).expanduser().write_text(json.dumps(profile, indent=2, ensure_ascii=not args.into) + "\n")
