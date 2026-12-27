import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import test from "node:test";

// Real worktrees with a real origin. The boxed one is listed as fleet lists it, and its config names a program, as a lane
// can write it. The folder is under the home, since /tmp can be noexec.
test("wt-save refuses a boxed lane's folder, runs no git in it, and saves the other one", (t) => {
  const root = realpathSync(mkdtempSync(join(homedir(), ".wt-save-boxed-")));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const env = { PATH: process.env.PATH, HOME: root, TMPDIR: root, GIT_CONFIG_NOSYSTEM: "1", WT_SAVE_POOLS: join(root, "pool"),
    FLEET_STATE: join(root, "fleet"), CLAUDE_CODE_SESSION_ID: "s1" };
  writeFileSync(join(root, ".gitconfig"), "[user]\n\tname = t\n\temail = t@example.invalid\n[init]\n\tdefaultBranch = main\n");
  const git = (cwd, ...args) => {
    const done = spawnSync("git", ["-C", cwd, ...args], { env, encoding: "utf8" });
    assert.equal(done.status, 0, done.stderr);
    return done.stdout.trim();
  };
  git(root, "init", "-q", "--bare", "origin");
  for (const name of ["boxed", "mine"]) {
    git(root, "clone", "-q", "origin", `pool/${name}`);
    git(join(root, "pool", name), "checkout", "-q", "-b", name);
    writeFileSync(join(root, "pool", name, "file"), name);
  }
  const boxed = join(root, "pool/boxed");
  writeFileSync(join(boxed, ".wt-owner"), "owner=s1\n");
  writeFileSync(join(root, "planted"), `#!/bin/sh\ntouch ${root}/ran\n`);
  chmodSync(join(root, "planted"), 0o755);
  git(boxed, "config", "core.fsmonitor", join(root, "planted"));
  mkdirSync(join(root, "fleet/box"), { recursive: true });
  writeFileSync(join(root, "fleet/box/dirs.jsonl"), `{"dir": "${boxed}", "run": "run_a"}\n`);
  const save = (...args) => spawnSync(resolve("claude/tools/wt-save"), args, { env, encoding: "utf8" });

  const named = save(boxed, join(root, "pool/mine"));
  assert.equal(named.status, 1);
  assert.match(named.stderr, /refused .*pool\/boxed: a boxed lane's folder/);
  assert.match(named.stdout, /mine .*committed, pushed/);
  assert.match(save("--all").stderr, /refused/); // its marker names this session, so a plain run says it too
  assert.equal(git(join(root, "origin"), "for-each-ref", "--format=%(refname)"), "refs/heads/mine");
  assert.ok(!existsSync(join(root, "ran")));
});
