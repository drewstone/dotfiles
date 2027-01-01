import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdtempSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative, resolve } from "node:path";
import test from "node:test";
import { setTimeout as sleep } from "node:timers/promises";

// Real pushes check sent commits, excluding history already held by the destination. The scan
// guards network remotes only, so remotes here are ext:: locations (network-shaped, served offline
// by a bare repository on this disk); `local` recovers that repository's path.
const hooksPath = resolve("git/hooks");
const env = { ...process.env, GIT_ALLOW_CROSS_NAME_DEFAULT_PUSH: "" };
delete env.GITHUB_ACTIONS;
const noHooks = mkdtempSync(join(tmpdir(), "push-files-nohooks-"));
const KEY = ["-----BEGIN", "RSA", "PRIVATE", "KEY-----"].join(" ");

const net = (path) => `ext::git %s ${path}`;
const local = (url) => url.replace(/^ext::git %s /, "");

function git(cwd, args, input) {
  return spawnSync("git", args, { cwd, encoding: "utf8", env, input });
}

function bare(cwd, args) {
  return git(cwd, ["-c", `core.hooksPath=${noHooks}`, ...args]);
}

function ok(result) {
  assert.equal(result.status, 0, result.stderr || result.stdout);
  return result;
}

function commit(repo, files, message) {
  for (const [name, content] of Object.entries(files)) writeFileSync(join(repo, name), content);
  ok(git(repo, ["add", "."]));
  ok(bare(repo, ["commit", "-q", "-m", message]));
}

/** A remote whose main gains a secret-shaped file after feat/x forks from it. */
function setup() {
  const remote = mkdtempSync(join(tmpdir(), "push-files-remote-"));
  ok(bare(remote, ["init", "--bare", "-q", "-b", "main"]));
  const repo = mkdtempSync(join(tmpdir(), "push-files-repo-"));
  ok(bare(repo, ["init", "-q", "-b", "main"]));
  for (const path of [repo, remote]) {
    for (const [k, v] of [["user.name", "t"], ["user.email", "t@example.invalid"], ["commit.gpgsign", "false"]]) {
      ok(git(path, ["config", k, v]));
    }
  }
  ok(git(repo, ["config", "protocol.ext.allow", "always"]));
  ok(git(repo, ["remote", "add", "origin", net(remote)]));
  commit(repo, { "a.txt": "a\n" }, "a");
  ok(bare(repo, ["switch", "-q", "-c", "feat/x"]));
  commit(repo, { "feature.txt": "feature\n" }, "feature");
  ok(bare(repo, ["push", "-q", "-u", "origin", "feat/x"]));
  ok(bare(repo, ["switch", "-q", "main"]));
  commit(repo, { "redact.ts": `const pattern = /${KEY}/;\n` }, "base adds a redaction pattern");
  ok(bare(repo, ["push", "-q", "origin", "main"]));
  ok(bare(repo, ["switch", "-q", "feat/x"]));
  ok(git(repo, ["config", "core.hooksPath", hooksPath]));
  return repo;
}

test("a branch that merges its base pushes without checking the base's files", () => {
  const repo = setup();
  ok(bare(repo, ["merge", "-q", "--no-edit", "main"]));
  const result = ok(git(repo, ["push", "origin", "feat/x"]));
  assert.doesNotMatch(result.stdout + result.stderr, /redact\.ts/);
});

test("a secret the branch adds itself is still refused after it merges its base", () => {
  const repo = setup();
  commit(repo, { "leak.txt": `${KEY}\n` }, "leak");
  ok(bare(repo, ["merge", "-q", "--no-edit", "main"]));
  const result = git(repo, ["push", "origin", "feat/x"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /leak\.txt:1 \(private-key\)/);
  assert.doesNotMatch(result.stdout + result.stderr, /redact\.ts/);
});

test("a secret a merge adds while resolving is refused", () => {
  const repo = setup();
  ok(bare(repo, ["merge", "-q", "--no-commit", "main"]));
  writeFileSync(join(repo, "feature.txt"), `feature\n${KEY}\n`);
  ok(git(repo, ["add", "feature.txt"]));
  ok(bare(repo, ["commit", "-q", "--no-edit"]));
  const result = git(repo, ["push", "origin", "feat/x"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /feature\.txt:2 \(private-key\)/);
});

function remoteNamed(repo, name) {
  const path = mkdtempSync(join(tmpdir(), `push-files-${name}-`));
  ok(bare(path, ["init", "--bare", "-q", "-b", "main"]));
  ok(git(repo, ["remote", "add", name, net(path)]));
  return path;
}

test("a merged branch only another remote holds is checked when it is sent", () => {
  const repo = setup();
  remoteNamed(repo, "fork");
  ok(bare(repo, ["switch", "-q", "-c", "evil", "main"]));
  commit(repo, { "fork.pem": `${KEY}\n` }, "fork adds a key");
  ok(bare(repo, ["push", "-q", "fork", "evil"]));
  ok(bare(repo, ["switch", "-q", "feat/x"]));
  ok(bare(repo, ["branch", "-q", "-D", "evil"]));
  ok(bare(repo, ["fetch", "-q", "fork"]));
  ok(bare(repo, ["merge", "-q", "--no-edit", "fork/evil"]));
  const result = git(repo, ["push", "origin", "feat/x"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /fork\.pem:1 \(private-key\)/);
});

test("a key header elided on its own line is a placeholder; a key block is still refused", () => {
  const repo = setup();
  const header = KEY.replace("RSA", "OPENSSH");
  commit(repo, { "README.md": `KEY="${header}..."\nKEY='${header}…'\n` }, "an outside repo documents a placeholder");
  ok(git(repo, ["push", "origin", "feat/x"]));
  commit(repo, { "id.pem": `${header}\nb3BlbnNzaC1rZXktdjEAAAAA\n-----END OPENSSH PRIVATE KEY-----\n` }, "a real key block");
  const result = git(repo, ["push", "origin", "feat/x"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /id\.pem:1 \(private-key\)/);
  assert.doesNotMatch(result.stdout + result.stderr, /README\.md/);
});

test("a pushed branch is read at its own commit, not from the working tree", () => {
  const repo = setup();
  commit(repo, { "feat.pem": `${KEY}\n` }, "feat adds a key");
  ok(bare(repo, ["switch", "-q", "main"]));
  const result = git(repo, ["push", "origin", "feat/x"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /feat\.pem:1 \(private-key\)/);
});

test("a key added and removed again in the pushed history is refused", () => {
  const repo = setup();
  commit(repo, { "gone.pem": `${KEY}\n` }, "add");
  ok(git(repo, ["rm", "-q", "gone.pem"]));
  ok(bare(repo, ["commit", "-q", "-m", "remove"]));
  const result = git(repo, ["push", "origin", "feat/x"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /gone\.pem:1 \(private-key\)/);
});

test("a commit one remote holds is checked when pushed to another", () => {
  const repo = setup();
  remoteNamed(repo, "public");
  ok(bare(repo, ["switch", "-q", "-c", "leak", "main"]));
  commit(repo, { "leak.pem": `${KEY}\n` }, "leak");
  ok(bare(repo, ["push", "-q", "origin", "leak"]));
  const result = git(repo, ["push", "public", "leak"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /leak\.pem:1 \(private-key\)/);
});

test("a push naming a commit this repository does not hold is refused, never checked as empty", () => {
  const repo = setup();
  const missing = "1".repeat(40);
  const result = spawnSync(
    process.execPath,
    [resolve("bin/ai-agent-hooks.mjs"), "run", "pre-push", "origin", "/nowhere"],
    { cwd: repo, encoding: "utf8", env, input: `refs/heads/feat/x ${missing} refs/heads/feat/x ${"0".repeat(40)}\n` },
  );
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /cannot read pushed commit/);
});

/** A branch `leak` adding a key, already on origin, so origin's tracking refs reach it. */
function leakOnOrigin(repo) {
  ok(bare(repo, ["switch", "-q", "-c", "leak", "main"]));
  commit(repo, { "leak.pem": `${KEY}\n` }, "leak");
  ok(bare(repo, ["push", "-q", "origin", "leak"]));
}

test("a remote that pushes to another repository than it fetches from vouches for nothing", () => {
  const repo = setup();
  leakOnOrigin(repo);
  const publicRepo = mkdtempSync(join(tmpdir(), "push-files-public-"));
  ok(bare(publicRepo, ["init", "--bare", "-q", "-b", "main"]));
  ok(git(repo, ["config", "remote.origin.pushurl", net(publicRepo)]));
  const result = git(repo, ["push", "origin", "leak"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /leak\.pem:1 \(private-key\)/);
});

test("a remote whose name is a glob matches no other remote's tracking refs", () => {
  const repo = setup();
  leakOnOrigin(repo);
  const other = mkdtempSync(join(tmpdir(), "push-files-glob-"));
  ok(bare(other, ["init", "--bare", "-q", "-b", "main"]));
  // `git remote add` refuses the name; a config section does not.
  ok(git(repo, ["config", "remote.o*.url", net(other)]));
  const result = git(repo, ["push", "o*", "leak"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /leak\.pem:1 \(private-key\)/);
});

test("a replace ref cannot make a sent commit read as another", () => {
  const repo = setup();
  commit(repo, { "real.pem": `${KEY}\n` }, "real");
  const real = ok(git(repo, ["rev-parse", "HEAD"])).stdout.trim();
  const clean = ok(git(repo, ["commit-tree", "-p", "HEAD~1", "-m", "clean", "HEAD~1^{tree}"])).stdout.trim();
  ok(git(repo, ["replace", real, clean]));
  const result = git(repo, ["push", "origin", "feat/x"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /real\.pem:1 \(private-key\)/);
});

test("a remote re-pointed at another repository keeps no say through its old tracking refs", () => {
  const repo = setup();
  leakOnOrigin(repo);
  const publicRepo = mkdtempSync(join(tmpdir(), "push-files-repointed-"));
  ok(bare(publicRepo, ["init", "--bare", "-q", "-b", "main"]));
  ok(git(repo, ["remote", "set-url", "origin", net(publicRepo)]));
  const result = git(repo, ["push", "origin", "leak"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /leak\.pem:1 \(private-key\)/);
});

test("a tracking ref left after its branch was deleted upstream vouches for nothing", () => {
  const repo = setup();
  leakOnOrigin(repo);
  const origin = local(ok(git(repo, ["remote", "get-url", "origin"])).stdout.trim());
  // Another clone deletes the branch; this one still holds refs/remotes/origin/leak.
  ok(bare(origin, ["update-ref", "-d", "refs/heads/leak"]));
  const result = git(repo, ["push", "origin", "leak:refs/heads/leak-again"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /leak\.pem:1 \(private-key\)/);
});

test("a branch built on a base that moved upstream since the last fetch pushes without checking the base", () => {
  const repo = setup();
  ok(bare(repo, ["merge", "-q", "--no-edit", "main"]));
  // Another clone advances main; this repository has not fetched it.
  const origin = local(ok(git(repo, ["remote", "get-url", "origin"])).stdout.trim());
  const other = mkdtempSync(join(tmpdir(), "push-files-other-"));
  ok(bare(tmpdir(), ["clone", "-q", origin, other]));
  for (const [k, v] of [["user.name", "t"], ["user.email", "t@example.invalid"], ["commit.gpgsign", "false"]])
    ok(git(other, ["config", k, v]));
  commit(other, { "later.txt": "later\n" }, "main moves on");
  ok(bare(other, ["push", "-q", "origin", "main"]));
  const result = ok(git(repo, ["push", "origin", "feat/x"]));
  assert.doesNotMatch(result.stdout + result.stderr, /redact\.ts/);
});

test("a blobless clone checks a push without fetching each destination tip it lacks", () => {
  const repo = setup();
  const origin = local(ok(git(repo, ["remote", "get-url", "origin"])).stdout.trim());
  ok(bare(origin, ["config", "uploadpack.allowFilter", "true"]));
  // 300 destination tips this clone has never seen, each its own commit.
  const tree = ok(bare(origin, ["rev-parse", "main^{tree}"])).stdout.trim();
  const refs = [];
  for (let i = 0; i < 300; i++) {
    const sha = ok(bare(origin, ["commit-tree", "-p", "main", "-m", `other ${i}`, tree])).stdout.trim();
    refs.push(`create refs/heads/other-${i} ${sha}`);
  }
  ok(spawnSync("git", ["update-ref", "--stdin"], { cwd: origin, encoding: "utf8", env, input: `${refs.join("\n")}\n` }));
  const partial = mkdtempSync(join(tmpdir(), "push-files-partial-"));
  ok(bare(tmpdir(), ["clone", "-q", "--filter=blob:none", "--single-branch", "-b", "feat/x", `file://${origin}`, partial]));
  for (const [k, v] of [["user.name", "t"], ["user.email", "t@example.invalid"], ["commit.gpgsign", "false"]])
    ok(git(partial, ["config", k, v]));
  ok(git(partial, ["config", "core.hooksPath", hooksPath]));
  ok(git(partial, ["config", "protocol.ext.allow", "always"]));
  ok(git(partial, ["config", "remote.origin.pushurl", net(origin)]));
  commit(partial, { "clean.txt": "clean\n" }, "clean");
  // Every git the push runs, the hook's own included, is traced: none may read every object of the clone. That
  // inventory ran over 26 min on a partial disco clone on a USB disk (2026-12-03), so its time scales with the clone.
  const trace = join(partial, ".git", "trace2.json");
  const started = Date.now();
  ok(spawnSync("git", ["push", "origin", "feat/x"], { cwd: partial, encoding: "utf8", env: { ...env, GIT_TRACE2_EVENT: trace } }));
  assert.ok(Date.now() - started < 20_000, `push took ${Date.now() - started} ms`);
  const argvs = readFileSync(trace, "utf8").split("\n").filter(Boolean).map((line) => JSON.parse(line)).filter((e) => e.event === "start").map((e) => e.argv.join(" "));
  assert.ok(argvs.some((argv) => / rev-list /.test(` ${argv} `)), `the hook's git calls were not traced: ${argvs.join("\n")}`);
  assert.deepEqual(argvs.filter((argv) => argv.includes("--batch-all-objects")), [], "the push inventoried every object");
  commit(partial, { "partial.pem": `${KEY}\n` }, "key");
  const refused = git(partial, ["push", "origin", "feat/x"]);
  assert.notEqual(refused.status, 0);
  assert.match(refused.stdout + refused.stderr, /partial\.pem:1 \(private-key\)/);
});

/** A clone of a main whose oldest commit holds a secret-shaped line, with a branch of its own. Then main moves on by `ahead` commits. */
function behind(ahead, ...cloneArgs) {
  const origin = mkdtempSync(join(tmpdir(), "push-files-long-"));
  ok(bare(origin, ["init", "--bare", "-q", "-b", "main"]));
  const grow = (from, count) => {
    let stream = "";
    for (let i = from; i < from + count; i++) {
      const [name, content] = i === 0 ? ["redact.ts", `const pattern = /${KEY}/;\n`] : ["count.txt", `${i}\n`];
      stream += `commit refs/heads/main\ncommitter t <t@example.invalid> ${1_700_000_000 + i} +0000\ndata 1\nm\n`;
      if (i === from && from > 0) stream += "from refs/heads/main^0\n";
      stream += `M 100644 inline ${name}\ndata ${content.length}\n${content}\n`;
    }
    ok(bare(origin, ["fast-import", "--quiet"], stream));
  };
  grow(0, 10);
  const repo = mkdtempSync(join(tmpdir(), "push-files-behind-"));
  ok(bare(tmpdir(), ["clone", "-q", ...cloneArgs, `file://${origin}`, repo]));
  for (const [k, v] of [["user.name", "t"], ["user.email", "t@example.invalid"], ["commit.gpgsign", "false"], ["core.hooksPath", hooksPath], ["protocol.ext.allow", "always"]])
    ok(git(repo, ["config", k, v]));
  ok(git(repo, ["remote", "set-url", "origin", net(origin)]));
  ok(bare(repo, ["switch", "-q", "-c", "feat/x"]));
  commit(repo, { "feature.txt": "feature\n" }, "feature");
  grow(10, ahead);
  return { repo, origin, tip: ok(bare(origin, ["rev-parse", "main"])).stdout.trim() };
}

/** A push and every fetch it ran. It leaves nothing in the temporary folder. */
function tracedPush(repo, branch = "feat/x") {
  const trace = join(mkdtempSync(join(tmpdir(), "push-files-trace-")), "trace.json");
  const temporary = mkdtempSync(join(tmpdir(), "push-files-tmp-"));
  const result = spawnSync("git", ["push", "origin", branch], { cwd: repo, encoding: "utf8", env: { ...env, GIT_TRACE2_EVENT: trace, TMPDIR: temporary } });
  assert.deepEqual(readdirSync(temporary).filter((name) => name.startsWith("pre-push-commits-")), []);
  const starts = readFileSync(trace, "utf8").split("\n").filter(Boolean).map((line) => JSON.parse(line)).filter((e) => e.event === "start");
  return { result, output: result.stdout + result.stderr, fetches: starts.map((e) => e.argv).filter((argv) => argv.includes("fetch")) };
}

const depths = (fetches) => fetches.map((argv) => argv.find((arg) => arg.startsWith("--depth=")) ?? "whole history");

for (const [name, ahead, steps] of [
  ["whose base moved on", 5, ["--depth=50"]],
  ["whose base is further back than the first look", 80, ["--depth=50", "--depth=1000"]],
]) test(`a shallow clone ${name} checks only its own commits and keeps its history as it is`, () => {
  const { repo, origin, tip } = behind(ahead, "--depth=3");
  ok(bare(origin, ["config", "uploadpack.allowFilter", "true"]));
  const shallow = readFileSync(join(repo, ".git", "shallow"), "utf8");
  const { result, output, fetches } = tracedPush(repo);
  assert.equal(result.status, 0, output);
  assert.doesNotMatch(output, /redact\.ts|may check more/);
  assert.deepEqual(depths(fetches), steps);
  assert.notEqual(git(repo, ["cat-file", "-e", tip]).status, 0, "the destination's tip was fetched into the clone");
  assert.equal(readFileSync(join(repo, ".git", "shallow"), "utf8"), shallow);
  commit(repo, { "leak.pem": `${KEY}\n` }, "leak");
  const refused = git(repo, ["push", "origin", "feat/x"]);
  assert.notEqual(refused.status, 0);
  assert.match(refused.stdout + refused.stderr, /leak\.pem:1 \(private-key\)/);
  assert.doesNotMatch(refused.stdout + refused.stderr, /redact\.ts/);
});

test("a shallow clone whose branch reaches the first commit of all looks further back too", () => {
  const { repo, origin } = behind(80, "--depth=3");
  // An old branch, fetched whole and since deleted there: its first commit has no parent, yet the clone's history was not cut at it.
  ok(bare(origin, ["update-ref", "refs/heads/old", "main~88"]));
  ok(bare(repo, ["fetch", "-q", "--depth=3", "origin", "old"]));
  ok(bare(origin, ["update-ref", "-d", "refs/heads/old"]));
  ok(bare(repo, ["switch", "-q", "-c", "feat/old", "FETCH_HEAD"]));
  commit(repo, { "feature.txt": "feature\n" }, "feature");
  assert.equal(ok(git(repo, ["rev-list", "--count", "HEAD"])).stdout.trim(), "3");
  const { result, output, fetches } = tracedPush(repo, "feat/old");
  assert.equal(result.status, 0, output);
  assert.doesNotMatch(output, /redact\.ts/);
  assert.deepEqual(depths(fetches), ["--depth=50", "--depth=1000"]);
});

test("a shallow clone that pushes to a relative address looks there too", () => {
  const { repo, origin } = behind(5, "--depth=3");
  ok(git(repo, ["remote", "set-url", "origin", net(relative(repo, origin))]));
  const { result, output } = tracedPush(repo);
  assert.equal(result.status, 0, output);
  assert.doesNotMatch(output, /redact\.ts|may check more/);
});

/** Let the destination answer the listing, and run `then` in place of the fetch. */
function fetchBecomes(repo, origin, then) {
  const dir = mkdtempSync(join(tmpdir(), "push-files-serve-")), script = join(dir, "serve.sh");
  writeFileSync(script, `if [ "$1" = upload-pack ]; then\n  if [ -e ${dir}/listed ]; then : > ${dir}/fetching; ${then}; fi\n  : > ${dir}/listed\nfi\nexec git "$@"\n`);
  ok(git(repo, ["remote", "set-url", "origin", `ext::sh ${script} %s ${origin}`]));
  return dir;
}

test("a push stopped during the fetch checks nothing more, leaves nothing behind and sends nothing", async () => {
  const { repo, origin } = behind(5, "--depth=3");
  const dir = fetchBecomes(repo, origin, "exec sleep 60");
  const temporary = mkdtempSync(join(tmpdir(), "push-files-tmp-"));
  const left = () => readdirSync(temporary).filter((name) => name.startsWith("pre-push-commits-"));
  const push = spawn("git", ["push", "origin", "feat/x"], { cwd: repo, detached: true, stdio: ["ignore", "pipe", "pipe"], env: { ...env, TMPDIR: temporary } });
  let output = "";
  for (const stream of [push.stdout, push.stderr]) stream.on("data", (chunk) => (output += chunk));
  const closed = once(push, "close");
  for (let i = 0; i < 300 && !existsSync(join(dir, "fetching")); i++) await sleep(100);
  assert.equal(left().length, 1, "the fetch did not run in a store of its own");
  process.kill(-push.pid, "SIGINT"); // what Ctrl-C does
  await closed;
  assert.doesNotMatch(output, /redact\.ts|may check more/);
  for (let i = 0; i < 100 && left().length > 0; i++) await sleep(100);
  assert.deepEqual(left(), []);
  assert.equal(ok(bare(origin, ["for-each-ref", "refs/heads/feat"])).stdout, "");
});

test("a shallow clone whose fetch fails says so and checks more, never less", () => {
  const { repo, origin } = behind(5, "--depth=3");
  const dir = fetchBecomes(repo, origin, "exit 1");
  const { result, output } = tracedPush(repo);
  assert.ok(existsSync(join(dir, "fetching")));
  assert.match(output, /cannot read which commits the destination holds \(the fetch failed\), so this may check more commits than you send/);
  assert.notEqual(result.status, 0, "the history the clone could not place was not checked");
  assert.match(output, /redact\.ts:1 \(private-key\)/);
});

test("a full clone fetches a tip it lacks into itself, as before", () => {
  const { repo, origin, tip } = behind(5);
  const { result, output, fetches } = tracedPush(repo);
  assert.equal(result.status, 0, output);
  assert.deepEqual(fetches, [["git", "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--", net(origin), tip]]);
  ok(git(repo, ["cat-file", "-e", tip]));
});

test("a commit the destination holds only under a hosting ref such as refs/pull vouches for nothing", () => {
  const repo = setup();
  ok(bare(repo, ["switch", "-q", "-c", "evil", "main"]));
  commit(repo, { "fork.pem": `${KEY}\n` }, "a fork's key");
  ok(bare(repo, ["push", "-q", "origin", "evil:refs/pull/7/head"]));
  ok(bare(repo, ["switch", "-q", "feat/x"]));
  ok(bare(repo, ["merge", "-q", "--no-edit", "evil"]));
  ok(bare(repo, ["branch", "-q", "-D", "evil"]));
  const result = git(repo, ["push", "origin", "feat/x:refs/heads/a5"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /fork\.pem:1 \(private-key\)/);
});

test("a push location an insteadOf lists as another repository vouches for nothing", () => {
  const repo = setup();
  leakOnOrigin(repo);
  const origin = ok(git(repo, ["remote", "get-url", "origin"])).stdout.trim();
  const publicRepo = net(mkdtempSync(join(tmpdir(), "push-files-rewrite-")));
  ok(bare(local(publicRepo), ["init", "--bare", "-q", "-b", "main"]));
  // Pushes go to the public repository; reads of it are rewritten back to origin.
  ok(git(repo, ["config", `url.${publicRepo}.pushInsteadOf`, origin]));
  ok(git(repo, ["config", `url.${origin}.insteadOf`, publicRepo]));
  const result = git(repo, ["push", "origin", "leak"]);
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /leak\.pem:1 \(private-key\)/);
});

test("a destination that cannot be listed refuses the push and says to retry", () => {
  const repo = setup();
  const sha = ok(git(repo, ["rev-parse", "HEAD"])).stdout.trim();
  const result = spawnSync(
    process.execPath,
    [resolve("bin/ai-agent-hooks.mjs"), "run", "pre-push", "origin", join(tmpdir(), "push-files-no-such-repo")],
    { cwd: repo, encoding: "utf8", env, input: `refs/heads/feat/x ${sha} refs/heads/feat/x ${"0".repeat(40)}\n` },
  );
  assert.notEqual(result.status, 0);
  assert.match(result.stdout + result.stderr, /destination could not be listed; retry the push/);
});

for (const kind of ["clean", "secret", "removed-secret"]) test(`a bare ${kind} root history is checked through the normal hook`, () => {
  const remote = mkdtempSync(join(tmpdir(), "push-bare-remote-")), repo = mkdtempSync(join(tmpdir(), "push-bare-client-"));
  for (const path of [remote, repo]) ok(git(path, ["init", "--bare", "-q", "-b", "main"]));
  for (const [key, value] of [["user.name", "t"], ["user.email", "t@example.invalid"], ["core.hooksPath", hooksPath], ["protocol.ext.allow", "always"]])
    ok(git(repo, ["config", key, value]));
  ok(git(repo, ["remote", "add", "origin", `ext::git %s ${remote}`]));
  const commitTree = (content, parent) => {
    const blob = ok(git(repo, ["hash-object", "-w", "--stdin"], content)).stdout.trim();
    const tree = ok(git(repo, ["mktree"], `100644 blob ${blob}\troot.pem\n`)).stdout.trim();
    return ok(git(repo, ["commit-tree", tree, ...(parent ? ["-p", parent] : []), "-m", "root history"])).stdout.trim();
  };
  const root = commitTree(kind === "clean" ? "clean\n" : `${KEY}\n`);
  const tip = kind === "removed-secret" ? commitTree("clean\n", root) : root;
  ok(git(repo, ["update-ref", "refs/heads/main", tip]));
  assert.equal(ok(git(repo, ["rev-list", "--parents", "-n", "1", root])).stdout.trim(), root);
  const result = git(repo, ["push", "origin", "refs/heads/main:refs/heads/main"]);
  if (kind === "clean") {
    ok(result);
    assert.equal(ok(git(remote, ["rev-parse", "main"])).stdout.trim(), root);
    const refused = git(repo, ["push", "origin", `${tip}:refs/heads/develop`]);
    assert.notEqual(refused.status, 0);
    assert.match(refused.stdout + refused.stderr, /Refused: a default branch is updated from a different ref/);
    assert.equal(ok(git(remote, ["for-each-ref", "refs/heads/develop"])).stdout, "");
  } else {
    assert.notEqual(result.status, 0);
    assert.match(result.stdout + result.stderr, /root\.pem:1 \(private-key\)/);
    assert.equal(ok(git(remote, ["for-each-ref"])).stdout, "");
  }
});

test("a secret pushed to a repository on this disk sends nothing, so it is not scanned", () => {
  for (const form of ["path", "file"]) {
    const remote = mkdtempSync(join(tmpdir(), "push-files-disk-"));
    ok(bare(remote, ["init", "--bare", "-q", "-b", "main"]));
    const repo = setup();
    commit(repo, { "fixture.pem": `${KEY}\n` }, "a test fixture shaped like a key");
    ok(git(repo, ["remote", "add", "disk", form === "path" ? remote : `file://${remote}`]));
    ok(git(repo, ["push", "-q", "disk", "feat/x"]));
    assert.equal(ok(git(remote, ["rev-parse", "feat/x"])).stdout, ok(git(repo, ["rev-parse", "HEAD"])).stdout);
  }
});

for (const location of ["git@github.com:example/repo.git", "https://github.com/example/repo.git"]) {
  test(`the same secret pushed to a network remote is refused (${location})`, () => {
    const repo = setup();
    commit(repo, { "fixture.pem": `${KEY}\n` }, "a test fixture shaped like a key");
    const sha = ok(git(repo, ["rev-parse", "HEAD"])).stdout.trim();
    // Reads of the location resolve to the fixture's origin, so the hook lists nothing over the
    // network and every sent commit is scanned.
    ok(git(repo, ["config", `url.${local(ok(git(repo, ["remote", "get-url", "origin"])).stdout.trim())}.insteadOf`, location]));
    const result = spawnSync(
      process.execPath,
      [resolve("bin/ai-agent-hooks.mjs"), "run", "pre-push", "origin", location],
      { cwd: repo, encoding: "utf8", env, input: `refs/heads/feat/x ${sha} refs/heads/feat/x ${"0".repeat(40)}\n` },
    );
    assert.notEqual(result.status, 0);
    assert.match(result.stdout + result.stderr, /fixture\.pem:1 \(private-key\)/);
  });
}
