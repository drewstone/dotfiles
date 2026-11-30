import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import test from "node:test";

// Real pushes through the global pre-push hook. An optional `git-push-notify` on PATH (a private layer's: it names a push
// to another session's PR branch on that PR) gets git's arguments and ref lines, detached, so it never delays or blocks
// the push, while the hook's checks still read the same lines.
const hooksPath = resolve("git/hooks");
const noHooks = mkdtempSync(join(tmpdir(), "push-notify-nohooks-"));
const SYSTEM = [dirname(process.execPath), "/usr/local/bin", "/usr/bin", "/bin"].join(":");

function git(cwd, args, env = {}) {
  return spawnSync("git", args, { cwd, encoding: "utf8", env: { HOME: process.env.HOME, PATH: SYSTEM, AI_AGENT_HOOKS_GLOBAL_BASELINE: "1", ...env } });
}
const ok = (r) => { assert.equal(r.status, 0, r.stderr || r.stdout); return r; };

function setup(notify) {
  const root = mkdtempSync(join(tmpdir(), "push-notify-"));
  const remote = join(root, "remote.git"), repo = join(root, "repo"), bin = join(root, "bin");
  mkdirSync(repo); mkdirSync(bin);
  ok(git(root, ["init", "--bare", "-q", "-b", "main", remote]));
  ok(git(repo, ["init", "-q", "-b", "main"]));
  for (const [k, v] of [["user.name", "t"], ["user.email", "t@example.invalid"], ["commit.gpgsign", "false"]]) ok(git(repo, ["config", k, v]));
  ok(git(repo, ["remote", "add", "origin", remote]));
  writeFileSync(join(repo, "a.txt"), "a\n");
  ok(git(repo, ["add", "a.txt"]));
  ok(git(repo, ["-c", `core.hooksPath=${noHooks}`, "commit", "-q", "-m", "a"]));
  ok(git(repo, ["-c", `core.hooksPath=${noHooks}`, "push", "-q", "origin", "main", "main:refs/heads/feat"]));
  const old = ok(git(repo, ["rev-parse", "HEAD"])).stdout.trim();
  ok(git(repo, ["checkout", "-q", "-b", "feat"]));
  writeFileSync(join(repo, "a.txt"), "b\n");
  ok(git(repo, ["-c", `core.hooksPath=${noHooks}`, "commit", "-qam", "b"]));
  const sha = ok(git(repo, ["rev-parse", "HEAD"])).stdout.trim();
  ok(git(repo, ["config", "core.hooksPath", hooksPath]));
  if (notify) {
    writeFileSync(join(bin, "git-push-notify"), notify.replaceAll("RECORD", join(root, "record")));
    chmodSync(join(bin, "git-push-notify"), 0o755);
  }
  return { root, remote, repo, bin, old, sha, record: join(root, "record") };
}

// Records its arguments and stdin, then takes 3 s, as a GitHub lookup can.
const RECORDING = `#!/usr/bin/env bash
{ printf 'args %s\\n' "$*"; cat; } > RECORD.tmp && mv RECORD.tmp RECORD
sleep 3
echo late > RECORD.done
`;

function waitFor(file, ms = 5000) {
  const end = Date.now() + ms;
  while (!existsSync(file) && Date.now() < end) spawnSync("sleep", ["0.1"]);
  return existsSync(file);
}

test("a push hands git's arguments and ref lines to git-push-notify, detached, and lands without waiting for it", () => {
  const s = setup(RECORDING);
  const started = Date.now();
  const r = git(s.repo, ["push", "-q", "origin", "feat"], { PATH: `${s.bin}:${SYSTEM}` });
  const took = Date.now() - started;
  ok(r);
  assert.equal(ok(git(s.remote, ["rev-parse", "refs/heads/feat"])).stdout.trim(), s.sha, "the push landed");
  assert.ok(took < 3000, `the push waited ${took} ms for the notifier`);
  assert.ok(waitFor(s.record), "git-push-notify ran");
  assert.equal(readFileSync(s.record, "utf8"), `args origin ${s.remote}\nrefs/heads/feat ${s.sha} refs/heads/feat ${s.old}\n`);
  assert.ok(waitFor(`${s.record}.done`), "the notifier ran to its end after the push returned");
});

test("a notifier that fails is silent and blocks nothing; with none on PATH the push is as before", () => {
  const failing = setup(`#!/usr/bin/env bash\necho "notifier exploded" >&2\nexit 1\n`);
  const r = git(failing.repo, ["push", "-q", "origin", "feat"], { PATH: `${failing.bin}:${SYSTEM}` });
  ok(r);
  assert.doesNotMatch(r.stderr, /notifier exploded/u);
  assert.equal(ok(git(failing.remote, ["rev-parse", "refs/heads/feat"])).stdout.trim(), failing.sha);
  const none = setup(null);
  ok(git(none.repo, ["push", "-q", "origin", "feat"]));
  assert.equal(ok(git(none.remote, ["rev-parse", "refs/heads/feat"])).stdout.trim(), none.sha);
});
