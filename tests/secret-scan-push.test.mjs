import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import test from "node:test";

// secret-scan push scans only what the push sends that no remote-tracking ref already holds.
// A branch that merged its base since its last push must not rescan the base's commits.
const scanner = resolve("git/hooks/secret-scan");
const noHooks = mkdtempSync(join(tmpdir(), "secret-scan-push-nohooks-"));
const KEY = ["-----BEGIN", "RSA", "PRIVATE", "KEY-----"].join(" ");
const env = { ...process.env, GIT_AUTHOR_NAME: "t", GIT_AUTHOR_EMAIL: "t@example.com", GIT_COMMITTER_NAME: "t", GIT_COMMITTER_EMAIL: "t@example.com" };

function git(cwd, ...args) {
  const r = spawnSync("git", ["-c", `core.hooksPath=${noHooks}`, ...args], { cwd, encoding: "utf8", env });
  assert.equal(r.status, 0, r.stderr || r.stdout);
  return r.stdout.trim();
}

function commit(cwd, file, text) {
  writeFileSync(join(cwd, file), text);
  git(cwd, "add", file);
  git(cwd, "commit", "-q", "-m", file);
  return git(cwd, "rev-parse", "HEAD");
}

function scanPush(cwd, line) {
  return spawnSync("python3", [scanner, "push"], { cwd, encoding: "utf8", env, input: `${line}\n` });
}

test("push: a branch that merged its base scans its own commits, not the base's", () => {
  const root = mkdtempSync(join(tmpdir(), "secret-scan-push-"));
  const origin = join(root, "origin.git"), work = join(root, "work");
  git(root, "init", "-q", "--bare", "-b", "main", origin);
  git(root, "clone", "-q", origin, work);
  commit(work, "base.txt", "base\n");
  git(work, "push", "-q", "origin", "main");
  git(work, "checkout", "-q", "-b", "feat");
  const pushedFeat = commit(work, "feat.txt", "feature\n");
  git(work, "push", "-q", "origin", "feat");

  // The base gains a commit the scanner would refuse; it is already on the remote.
  git(work, "checkout", "-q", "main");
  commit(work, "held.pem", `${KEY}\nMIIEowIBAAKCAQEA0123456789abcdef\n`);
  git(work, "push", "-q", "origin", "main");

  git(work, "checkout", "-q", "feat");
  git(work, "merge", "-q", "--no-edit", "main");
  const merged = git(work, "rev-parse", "HEAD");
  const clean = scanPush(work, `refs/heads/feat ${merged} refs/heads/feat ${pushedFeat}`);
  assert.equal(clean.status, 0, `rescanned the merged base: ${clean.stderr}`);

  // A credential the push itself adds is still refused.
  const leaked = commit(work, "new.pem", `${KEY}\nMIIEpAIBAAKCAQEAfedcba9876543210\n`);
  const refused = scanPush(work, `refs/heads/feat ${leaked} refs/heads/feat ${pushedFeat}`);
  assert.equal(refused.status, 1, refused.stderr);
  assert.match(refused.stderr, /new\.pem:1 private-key/);
  assert.doesNotMatch(refused.stderr, /held\.pem/);
});
