import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import test from "node:test";

// Real pushes through the global pre-push hook. A release line leaves the default branch on purpose, so a branch built on one
// conflicts with the default branch by design: the push was refused unless the branch was itself named release/....
const root = mkdtempSync(join(tmpdir(), "mergeable-base-"));
test.after(() => rmSync(root, { recursive: true, force: true }));
const [bin, none, remote] = ["bin", "no-hooks", "remote"].map((name) => join(root, name));
const env = { ...process.env, PATH: `${bin}:${process.env.PATH}`, GIT_AUTHOR_NAME: "t", GIT_AUTHOR_EMAIL: "t@example.invalid",
  GIT_COMMITTER_NAME: "t", GIT_COMMITTER_EMAIL: "t@example.invalid", GIT_TERMINAL_PROMPT: "0" };
const git = (cwd, ...args) => spawnSync("git", args, { cwd, encoding: "utf8", env });
const quiet = (cwd, ...args) => {
  const result = git(cwd, "-c", `core.hooksPath=${none}`, ...args);
  assert.equal(result.status, 0, result.stderr || result.stdout);
  return result.stdout.trim();
};
/** What GitHub's open pull request for the pushed branch merges into. */
const pullRequestInto = (base) => { writeFileSync(join(bin, "gh"), `#!/bin/sh\necho '${base}'\n`); chmodSync(join(bin, "gh"), 0o755); };

for (const dir of [bin, none]) mkdirSync(dir);
quiet(root, "init", "-q", "--bare", "-b", "main", remote);
const author = join(root, "author");
quiet(root, "clone", "-q", remote, author);
/** Writes `value.txt` and `<branch>.txt` on a new branch and sends it. */
function branch(name, from, value) {
  quiet(author, "checkout", "-q", "-B", name, ...(from ? [from] : []));
  if (value) writeFileSync(join(author, "value.txt"), `${value}\n`);
  writeFileSync(join(author, `${name.replaceAll("/", "-")}.txt`), `${name} ${value}\n`);
  quiet(author, "add", ".");
  quiet(author, "commit", "-q", "-m", name);
  quiet(author, "push", "-q", "origin", name);
}
branch("main", "", "first");
branch("release/0.4.17", "main", "line");
branch("built-on-line", "release/0.4.17");
branch("built-on-main", "main", "clash");
branch("main", "main", "second");
branch("clean-on-main", "main");
branch("release/0.4.17", "release/0.4.17"); // the line moves on
branch("release/0.5.0", "main"); // a release pushed before its pull request, then given a second commit
branch("release/0.5.0", "release/0.5.0", "third");
branch("amended", "release/0.5.0~1");

/** Pushes `from` as `name` from a fresh clone, one that has not seen the line when `unseen`. */
function push(from, name, { unseen = false, edit } = {}) {
  const repo = mkdtempSync(join(root, "clone-"));
  quiet(root, "clone", "-q", "-b", from, remote, repo);
  if (unseen) quiet(repo, "update-ref", "-d", "refs/remotes/origin/release/0.4.17");
  if (edit) {
    writeFileSync(join(repo, edit), "ours\n");
    quiet(repo, "add", ".");
    quiet(repo, "commit", "-q", "-m", "edit");
  }
  writeFileSync(join(repo, ".ai-agent-hooks.json"), JSON.stringify({ hooks: { "pre-push": { checks: [
    { id: "mergeable-with-base", builtin: "mergeable-with-base", required: true }] } } }));
  const result = git(repo, "-c", `core.hooksPath=${resolve("git/hooks")}`, "push", "origin", `HEAD:refs/heads/${name}`);
  return { ...result, said: result.stdout + result.stderr };
}

test("a branch built on a release line pushes under its own name, though the default branch conflicts", () => {
  pullRequestInto("");
  for (const unseen of [false, true]) {
    const sent = push("built-on-line", `fix/line-${unseen}`, { unseen });
    assert.equal(sent.status, 0, sent.said);
  }
});

test("a branch that conflicts with the release line it was built on is refused, and the line is named", () => {
  pullRequestInto("");
  const sent = push("built-on-line", "fix/crossed", { edit: "release-0.4.17.txt" });
  assert.notEqual(sent.status, 0, sent.said);
  assert.match(sent.said, /does not merge cleanly into origin\/release\/0\.4\.17 \(the release line it was built from\)/);
});

test("an open pull request into the default branch is that branch's base, built on a line or not", () => {
  pullRequestInto("main");
  const sent = push("built-on-line", "fix/port");
  assert.notEqual(sent.status, 0, sent.said);
  assert.match(sent.said, /does not merge cleanly into origin\/main \(its open pull request merges into it\)/);
});

test("a branch built on the default branch is compared with it", () => {
  pullRequestInto("release/0.4.17");
  const clash = push("built-on-main", "fix/clash");
  assert.notEqual(clash.status, 0, clash.said);
  assert.match(clash.said, /does not merge cleanly into origin\/main\./);
  const clean = push("clean-on-main", "fix/clean");
  assert.equal(clean.status, 0, clean.said);
});

test("a commit amended since its release branch was pushed is compared with the default branch, not with its older version", () => {
  pullRequestInto("");
  const sent = push("amended", "fix/amended", { edit: "value.txt" });
  assert.equal(sent.status, 0, sent.said);
});
