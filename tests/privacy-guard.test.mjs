import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import test from "node:test";
import assert from "node:assert/strict";

const hook = resolve("git/hooks/pre-commit");
// Fictional detail: the real denylist is a local, untracked file and never appears here.
const DETAIL = "77 Fictional Test Lane";
// A Luhn-valid 16-digit run, assembled at runtime so this file never stages one itself.
const LUHN_DIGITS = ["4539", "1488", "0343", "6467"].join("");
const AMEX_DIGITS = ["3412", "345678", "90127"].join("");

function repoWith(content, { denylist = `# local only\n${DETAIL}\n` } = {}) {
  const dir = mkdtempSync(join(tmpdir(), "privacy-guard-"));
  const git = (...args) => spawnSync("git", args, { cwd: dir, encoding: "utf8" });
  git("init", "-q");
  git("config", "user.email", "owner@example.invalid");
  git("config", "user.name", "Fixture Owner");
  git("config", "core.hooksPath", dirname(hook));
  writeFileSync(join(dir, "file.txt"), content);
  git("add", "file.txt");
  const list = join(dir, "denylist");
  writeFileSync(list, denylist);
  try {
    return spawnSync("git", ["commit", "-qm", "test: privacy boundary fixture"], {
      cwd: dir,
      encoding: "utf8",
      env: { ...process.env, GIT_PRIVACY_DENYLIST: list, GIT_ALLOW_TEST_IDENTITY: "1" },
    });
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

test("refuses a staged personal detail from the local denylist, case-insensitively, without echoing it", () => {
  const result = repoWith(`footer: ${DETAIL.toUpperCase()}\n`);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /personal detail/);
  assert.doesNotMatch(result.stdout + result.stderr, /Fictional/i);
});

test("refuses a personal detail at the top of a commit larger than a pipe buffer", () => {
  const result = repoWith(`footer: ${DETAIL}\n` + "ordinary line of public data\n".repeat(20000));
  assert.equal(result.status, 1);
  assert.match(result.stderr, /personal detail/);
});

test("scans text that is not UTF-8 instead of reporting a card number", () => {
  const latin1 = (text) => Buffer.from(text, "latin1");
  assert.equal(repoWith(latin1("county: Do\u00f1a Ana\n")).status, 0);
  const result = repoWith(latin1(`county: Do\u00f1a Ana\ncard: ${LUHN_DIGITS}\n`));
  assert.equal(result.status, 1);
  assert.match(result.stderr, /payment card number/);
});

test("refuses a Luhn-valid card number in a card shape", () => {
  const result = repoWith("card: " + ["4539", "1488", "0343", "6467"].join(" ") + "\n")  // assembled so this file never holds the shape;
  assert.equal(result.status, 1);
  assert.match(result.stderr, /payment card number/);
});

test("accepts published processor test cards, timestamps and ordinary content", () => {
  for (const content of [
    "stripe test card 4242 4242 4242 4242\n",
    "created_at 1791416871000 and id 4539148803436467123\n",
    `cost_per_slot 0.${LUHN_DIGITS} and ${LUHN_DIGITS}.5 usd\n`,
    "nothing personal here\n",
  ]) {
    assert.equal(repoWith(content).status, 0, content);
  }
});

test("passes when no local denylist exists", () => {
  assert.equal(repoWith(`footer: ${DETAIL}\n`, { denylist: "" }).status, 0);
});


test("accepts card-shaped numeric spans only when they belong to an alphanumeric token", () => {
  for (const digits of [LUHN_DIGITS, AMEX_DIGITS]) {
    for (const token of [`a${digits}`, `${digits}B`, `f${digits}e`]) {
      const result = repoWith(`revision: ${token}\n`);
      assert.equal(result.status, 0, "an alphanumeric token was misclassified as a card");
    }
    const hex = `abc${digits}${"f".repeat(37 - digits.length)}`;
    assert.equal(hex.length, 40);
    assert.equal(repoWith(`revision: ${hex}\n`).status, 0, "a hexadecimal revision was misclassified as a card");
  }
});

test("still refuses unexempted compact and grouped PANs at punctuation boundaries without exposing them", () => {
  const grouped = [
    LUHN_DIGITS.match(/.{4}/g).join(" "),
    LUHN_DIGITS.match(/.{4}/g).join("-"),
    `${AMEX_DIGITS.slice(0, 4)} ${AMEX_DIGITS.slice(4, 10)} ${AMEX_DIGITS.slice(10)}`,
    `${AMEX_DIGITS.slice(0, 4)}-${AMEX_DIGITS.slice(4, 10)}-${AMEX_DIGITS.slice(10)}`,
  ];
  for (const digits of [LUHN_DIGITS, AMEX_DIGITS, ...grouped]) {
    for (const content of [digits, `card: "${digits}",`, `(${digits})`, `_${digits}_`, `${digits}.`]) {
      const result = repoWith(`${content}\n`);
      assert.equal(result.status, 1, "an unexempted delimited card was accepted");
      assert.match(result.stderr, /payment card number/);
      assert.ok(!result.stdout.includes(digits) && !result.stderr.includes(digits), "hook output exposed the card");
    }
  }
});

// A commit can skip its own hooks, so the push reads every line and message it sends.
test("a push is refused for a detail, a card, a key or a co-author in a commit that skipped its hooks, and passes without one", () => {
  const push = (content, message) => {
    const dir = mkdtempSync(join(tmpdir(), "privacy-push-"));
    try {
      const env = { ...process.env, HOME: dir, GIT_PRIVACY_DENYLIST: join(dir, "denylist"), GIT_CONFIG_GLOBAL: join(dir, "gitconfig") };
      writeFileSync(join(dir, "denylist"), `${DETAIL}\n`);
      writeFileSync(join(dir, "gitconfig"), "[user]\n\temail = owner@example.invalid\n\tname = Fixture Owner\n[core]\n\thooksPath = /dev/null\n");
      const git = (...args) => spawnSync("git", args, { cwd: dir, encoding: "utf8", env });
      git("init", "-q", "-b", "main");
      for (const [text, subject] of [[content, message], ["clean\n", "later: remove it"]]) {
        writeFileSync(join(dir, "sp \u00e9.txt"), text);
        git("add", "*.txt");
        git("commit", "-qm", subject);
      }
      const zero = "0".repeat(40);
      return spawnSync(resolve("git/hooks/secret-scan"), ["personal-push"], { cwd: dir, encoding: "utf8", env,
        input: `refs/heads/main ${git("rev-parse", "HEAD").stdout.trim()} refs/heads/main ${zero}\n` });
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  };
  assert.equal(push("ordinary\n", "feat: x").status, 0);
  for (const [content, message, why] of [[`at ${DETAIL}\n`, "x", /personal detail/], ["x\n", `x\n\nsent to ${DETAIL}`, /message:3 .*personal detail/],
    [`${LUHN_DIGITS}\n`, "x", /payment card number/], ["x\n", "x\n\nCo-Authored-By: A Model <a@example.invalid>", /co-author/]]) {
    const result = push(content, message);
    assert.equal(result.status, 1, message);
    assert.match(result.stderr, why);
    assert.doesNotMatch(result.stderr, /Fictional/i);
  }
});

// 25 Dec: a mirror without origin/<default> made the scan read a whole history into memory, 8 GB, and the kernel ended the agent.
test("a push of a whole history is refused with the fetch that shortens it, and one that cannot be read never passes", () => {
  const root = mkdtempSync(join(tmpdir(), "privacy-long-push-"));
  try {
    const env = { ...process.env, HOME: root, GIT_PRIVACY_DENYLIST: join(root, "denylist"), GIT_CONFIG_GLOBAL: join(root, "gitconfig") };
    writeFileSync(join(root, "denylist"), `${DETAIL}\n`);
    writeFileSync(join(root, "gitconfig"), "[user]\n\temail = owner@example.invalid\n\tname = Fixture Owner\n[core]\n\thooksPath = /dev/null\n");
    const git = (cwd, args, input) => spawnSync("git", ["-C", cwd, ...args], { encoding: "utf8", env, input });
    const origin = join(root, "origin.git"), mirror = join(root, "mirror.git");
    for (const dir of [origin, mirror]) git(root, ["init", "-q", "--bare", "-b", "main", dir]);
    const commit = (ref, text, from = "") => `commit refs/heads/${ref}\ncommitter A <a@example.invalid> 0 +0000\ndata 1\nx${from}\nM 100644 inline f.txt\ndata ${text.length}\n${text}\n`;
    const main = Array.from({ length: 5001 }, (_, i) => commit("main", `${i}\n`)).join("");
    assert.equal(git(origin, ["fast-import", "--quiet"], main).status, 0);
    git(mirror, ["fetch", "-q", origin, "main:refs/heads/feat"]);
    git(mirror, ["remote", "add", "origin", origin]);
    // The added line starts with "++ ", so the patch shows it as "+++ ", as it shows a file's name.
    git(mirror, ["fast-import", "--quiet"], commit("feat", `++ ${DETAIL}\n`, "\nfrom refs/heads/feat^0") + commit("feat", "clean\n"));
    const scan = (sha = git(mirror, ["rev-parse", "feat"]).stdout.trim()) => spawnSync(resolve("git/hooks/secret-scan"), ["personal-push"],
      { cwd: mirror, encoding: "utf8", env, input: `refs/heads/feat ${sha} refs/heads/feat ${"0".repeat(40)}\n` });
    const long = scan();
    assert.equal(long.status, 1);
    assert.match(long.stderr, /read 5,003 commits because origin\/main is missing here\. Run `git fetch origin main:refs\/remotes\/origin\/main`/);
    assert.equal(git(mirror, ["fetch", "-q", "origin", "main:refs/remotes/origin/main"]).status, 0);
    const caught = scan();
    assert.equal(caught.status, 1);
    assert.match(caught.stderr, /f\.txt:1 in \w{12}: a personal detail/);
    const broken = scan("1".repeat(40));
    assert.equal(broken.status, 1);
    assert.match(broken.stderr, /refused, not read to the end/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
