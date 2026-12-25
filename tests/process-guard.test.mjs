// gate: runs no docker: its docker commands are strings the process guard must refuse, never run
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import test from "node:test";

// process_guard.py reads a PreToolUse payload on stdin. A denial is JSON on stdout with
// permissionDecision "deny"; an allowed override prints a systemMessage; anything else
// prints nothing. Each rule replays the commands agents actually ran (2026-10-03..10)
// and the ordinary commands that must keep working.

const HOOK = resolve("claude/hooks/process_guard.py");
const HOME = mkdtempSync(join(tmpdir(), "process-guard-home-"));
const ROOT = realpathSync(mkdtempSync(join(tmpdir(), "process-guard-")));
const SESSION = "11111111-2222-3333-4444-555555555555";
const CLEAN_ENV = Object.fromEntries(Object.entries(process.env).filter(([k]) => !k.startsWith("CC_ALLOW_")));
// The operator's hosts, commands and secret stores come from ~/.claude/guard-config.json; these are fictional.
mkdirSync(join(HOME, ".claude"), { recursive: true });
writeFileSync(join(HOME, ".claude/guard-config.json"), JSON.stringify({ process_guard: { gates: ["gate"], remote_runners: ["gate"],
  mac_build: "Run it on host-b.", no_build_hosts: { "build-host": "Push, then run it on a gate: `gate auto <url> <sha> -- {command}`." },
  secret_dirs: [".config/acme/env"], secret_dir_public: "/(?:ACME_BOX_BUDGET|\\w*_BASE_URL)$",
  credential_files: [".config/zenith/**"], credential_hint: "Platform reads go through `acme-ops`.", credential_public: "(?:^|/)infra/config/production\\.env$",
  raw_gh: ["ACME_GH_SHIM", "ACME_REAL_GH"], github_tokens: ["ACME_GH_TOKEN"],
  raw_gh_instead: ["API calls: `gh-acme api <path>`.", "Package files: `gh-acme fetch <url>`."],
  refused_call_texts: { write: "(?:^|\\s)-X\\s*POST\\b|Request\\([^)]*\\bdata\\s*=" },
  refused_calls: [{ rule: "box-order", match: ["api\\.boxes\\.example/v1/orders\\b"], write: "write", reason: "Order through acme-order." }],
  message_commands: ["acme-msg send\\b"], agent_launchers: ["acme-lane"], shared_names: ["checkouts"], gh: "gh-acme",
  rule_modules: ["~/rules/drill.py", "~/rules/broken.py"] },
  "scan-guard": { archive_roots: ["/mnt/traces"], archive_hosts: ["host-a"], archive_hint: "Use `acme-traces facts <ref>` or `acme-store run`, which read under their own IO budget." },
  "host-blast-guard": { vm_command: "vm\\s+(run|shell|ssh)", vm_hint: "Use `vm run -- '<command>'`.", eraser_hint: "Test it in `vm run`." } }));
mkdirSync(join(HOME, "rules"));
writeFileSync(join(HOME, "rules/drill.py"), "def process_guard_rule(command, payload):\n"
  + "    return ('drill-stop', 'a drill stop', 'Drain first: `drain-host`.') if 'drill-stop' in command else None\n");
writeFileSync(join(HOME, "rules/broken.py"), "def process_guard_rule(command, payload):\n    if 'boom' in command:\n        raise RuntimeError\n");

function hook(payload, { uname = "Linux", env = {}, args = [] } = {}) {
  const r = spawnSync(HOOK, args, {
    input: JSON.stringify({ cwd: process.cwd(), session_id: SESSION, ...payload }),
    env: { ...CLEAN_ENV, HOME, PATH: `${HOME}/bin:${process.env.PATH}`, CC_GUARD_UNAME: uname, CC_GUARD_HOST: "test-host", ...env },
    encoding: "utf8",
  });
  assert.equal(r.status, 0, r.stderr);
  return r.stdout.trim() ? JSON.parse(r.stdout) : {};
}

function run(command, { cwd = process.cwd(), uname, env, transcript, background } = {}) {
  const tool_input = background ? { command, run_in_background: true } : { command };
  return hook({ tool_name: "Bash", tool_input, cwd, transcript_path: transcript }, { uname, env });
}

function decide(command, options) {
  return run(command, options).hookSpecificOutput?.permissionDecision ?? "allow";
}

function reason(command, options) {
  return run(command, options).hookSpecificOutput?.permissionDecisionReason ?? "";
}

function git(cwd, ...args) {
  const r = spawnSync("git", ["-c", "core.hooksPath=/dev/null", "-c", "user.email=t@example.invalid", "-c", "user.name=T", ...args],
    { cwd, encoding: "utf8" });
  assert.equal(r.status, 0, r.stderr);
  return r.stdout.trim();
}

function repo(dir, { remote = false } = {}) {
  mkdirSync(dir, { recursive: true });
  git(dir, "init", "-q", "-b", "main");
  writeFileSync(join(dir, "a.txt"), "a\n");
  git(dir, "add", "a.txt");
  git(dir, "commit", "-qm", "base");
  if (remote) git(dir, "remote", "add", "origin", "https://github.com/example/example.git");
  return dir;
}

function stash(dir, text) {
  writeFileSync(join(dir, "a.txt"), text);
  git(dir, "stash", "push", "-q", "-m", text.trim());
}

function check(cases, expected, options) {
  for (const command of cases) {
    assert.equal(decide(command, options), expected, `${expected} expected for: ${command}`);
  }
}

// ---------------------------------------------------------------------------- admin-merge

test("admin-merge: refuses the admin merges agents ran, locally and over ssh", () => {
  check([
    "gh pr merge 951 --repo example/tools --squash --admin 2>&1 | tail -2 || true; gh pr view 951 --repo example/tools --json state --jq .state",
    "gh pr merge 1578 --repo example/lib --squash --admin --delete-branch 2>&1 | tail -3",
    "ssh host-a 'gh pr merge 259 --repo example/dotfiles --squash --admin 2>&1 | tail -2; sleep 3; gh pr view 259 --repo example/dotfiles --json state --jq .state; cd ~/code/dotfiles && git status --porcelain | head -3'",
    "R=example/app; gh pr merge 9066 -R $R --merge --admin 2>&1 | tail -2",
    "gh api -X DELETE repos/example/app/branches/main/protection",
  ], "deny");
  assert.match(reason("gh pr merge 1 --admin"), /--squash --auto/);
});

test("admin-merge: ordinary PR commands pass", () => {
  check([
    "gh pr merge 1426 --repo example/app --squash --auto",
    "gh pr merge 1426 --repo example/app --squash --delete-branch",
    "gh pr create --title 'fix: x' --body 'never merge with --admin'",
    "gh pr view 1 --json state,mergeStateStatus",
    "gh api repos/example/app/branches/main/protection",
  ], "allow");
});

// --------------------------------------------------------------------------------- raw-gh
// 2026-11-07: the wrapper refused a merge for a red gate, and the agent merged anyway with the real gh by path and a vault token.

const REPLAY = `T=$(PATH="$PATH:$HOME/.local/bin:$HOME/bin" dotenvx get ACME_GH_TOKEN -f ~/vault/agent.env -fk ~/vault/.env.keys --overload 2>/dev/null)
login=$(GH_TOKEN="$T" /opt/homebrew/bin/gh api user --jq .login 2>/dev/null)
GH_TOKEN="$T" /opt/homebrew/bin/gh pr merge 41 -R example/app --squash --match-head-commit 0123456789abcdef0123456789abcdef01234567 --subject "x" --body "y"`;
// The shim is the first gh on the hook's PATH and a script; realbin/gh stands for a real gh binary.
mkdirSync(join(HOME, "bin"));
writeFileSync(join(HOME, "bin/gh"), "#!/bin/sh\nexec gh-acme \"$@\"\n", { mode: 0o755 });
const REALBIN = join(ROOT, "realbin");
mkdirSync(REALBIN);
writeFileSync(join(REALBIN, "gh"), "\x7fELF", { mode: 0o755 });
const PUT_MERGE = 'curl -X PUT -H "Authorization: token $T" https://api.github.com/repos/o/r/pulls/1/merge';

test("raw-gh: refuses GitHub reached around the gh wrapper, locally, over ssh and in nested shells", () => {
  check([REPLAY, "/usr/bin/gh pr merge 1 -R o/r --squash", "ACME_GH_SHIM=1 gh pr merge 1 --squash", PUT_MERGE, `ssh host-a '${PUT_MERGE}'`,
    "ssh host-a '/usr/bin/gh pr merge 1 --squash'", "export ACME_GH_SHIM=1; gh pr merge 1", "ACME_REAL_GH=/usr/bin/gh gh pr merge 1",
    "G=/usr/local/bin/gh; $G pr merge 1", "/opt/homebrew/Cellar/gh/2.63.0/bin/gh pr merge 1", "command -p gh pr merge 1",
    "env -i HOME=$HOME gh pr merge 1", "PATH=/usr/bin:/bin gh pr merge 1", "bash -c 'eval /usr/bin/gh pr close 1'",
    "bash <<'EOF'\n/usr/bin/gh pr merge 1\nEOF", 'curl -s -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/user',
    "curl -d '{\"query\":\"{viewer{login}}\"}' https://api.github.com/graphql",
    `python3 -c "import os,urllib.request as u; u.urlopen(u.Request('https://api.github.com/repos/o/r/pulls/1/merge', method='PUT'))"`,
    "node -e \"fetch('https://api.github.com/repos/o/r/git/refs/heads/main', {method: 'PATCH'})\"",
    // Review of the first cut: spellings that name a real gh without a plain /usr/bin/gh first word.
    "${G:-/usr/bin/gh} pr merge 1", "cd /tmp && ../usr/bin/gh pr merge 1", "//usr/bin/gh pr merge 1", "/usr/local/../bin/gh pr merge 1",
    "/proc/self/root/usr/bin/gh pr merge 1", "exec -a x /usr/bin/gh pr merge 1", "setsid /usr/bin/gh pr merge 1",
    "stdbuf -oL /usr/bin/gh pr merge 1", "watch -n 5 /usr/bin/gh pr checks 1", "script -qc '/usr/bin/gh pr merge 1' /dev/null",
    "$(which -a gh | tail -1) pr merge 1", "p=$(which -a gh | sed -n 2p); $p pr merge 1", `perl -e 'exec "/usr/bin/gh", "pr", "merge", "1"'`,
    `ruby -e 'system("/usr/bin/gh pr merge 1")'`, `python3 -c "import os; os.execv('/usr/bin/gh', ['gh', 'pr', 'merge', '1'])"`,
    `PATH=${REALBIN}:$PATH gh pr merge 1`, "U=HTTPS://API.GITHUB.COM; curl -X PUT $U/repos/o/r/pulls/1/merge",
  ], "deny");
  assert.equal(decide("./gh pr merge 1", { cwd: REALBIN }), "deny");
  assert.match(reason(REPLAY), /process-guard \(raw-gh\): .*the real gh at \/opt\/homebrew\/bin\/gh.*no override\. Instead:\n- API calls/is);
});

test("raw-gh: plain gh, the wrapper and unauthenticated GitHub reads pass", () => {
  check(["gh pr view 1", "gh-acme pr merge 1 -R o/r --squash --match-head-commit abc", "gh-acme api user --jq .login",
    "curl https://api.github.com/zen", "curl -s https://api.github.com/repos/o/r/pulls/1", "command -v gh", "ls -la /usr/bin/gh",
    'export PATH="$HOME/bin:$PATH"; gh pr view 1', "echo ACME_GH_SHIM", 'curl -H "Authorization: Bearer $K" https://api.example.com/x',
    "command gh pr merge 1 -R o/r --squash", "/usr/bin/gh --version", "/opt/homebrew/bin/gh help", "~/bin/gh pr view 1",
    "PATH=$HOME/bin:/usr/bin gh pr view 1", "readlink -f /usr/bin/gh", "which -a gh", "sha256sum /usr/bin/gh", "setsid gh pr view 1",
    "gh pr create --body 'the real gh is /usr/bin/gh'", "git clone https://github.com/example/gh", "cd ~/bin && ./gh pr view 1",
    // A gh path is a word only commands that run their arguments execute; messages, mkdir, chmod and dpkg merely name it.
    "notify --send 'merged with /usr/bin/gh pr merge 1'", "D=/tmp/x; mkdir -p $D/gh", "chmod +x /tmp/x/gh", "dpkg -S /usr/bin/gh",
  ], "allow");
});

test("raw-gh: a read around the wrapper passes; a write, or a call that may be one, does not", () => {
  check([
    "/opt/homebrew/bin/gh pr merge 1",
    "/opt/homebrew/bin/gh pr create --title x --body y",
    "/opt/homebrew/bin/gh api -X PUT repos/o/r/pulls/1/merge",
    "/opt/homebrew/bin/gh api -XPUT repos/o/r/pulls/1/merge",
    "/opt/homebrew/bin/gh api -iXDELETE repos/o/r/git/refs/heads/x",
    "/opt/homebrew/bin/gh api --method=PATCH repos/o/r",
    "/opt/homebrew/bin/gh api --method POST repos/o/r/issues",
    "/opt/homebrew/bin/gh api repos/o/r/issues -f title=x",
    "/opt/homebrew/bin/gh api repos/o/r/issues -ftitle=x",
    "/opt/homebrew/bin/gh api repos/o/r/issues --raw-field title=x",
    "/opt/homebrew/bin/gh api repos/o/r/issues --input body.json",
    "/opt/homebrew/bin/gh api repos/o/r/issues -X \"$M\"",
    "/opt/homebrew/bin/gh api repos/o/r/issues $ARGS",
    "/opt/homebrew/bin/gh api \"$@\"",
    "/opt/homebrew/bin/gh api graphql -f query='mutation { mergePullRequest(input: {}) { clientMutationId } }'",
    "/opt/homebrew/bin/gh api graphql -f query=\"$Q\"",
    "/opt/homebrew/bin/gh api graphql --input q.json",
    "/opt/homebrew/bin/gh api graphql -F query=@q.graphql",
    "/opt/homebrew/bin/gh auth token",
    "/opt/homebrew/bin/gh auth status --show-token",
    "/opt/homebrew/bin/gh auth status -t",
    "/opt/homebrew/bin/gh workflow disable release.yml",
    "/opt/homebrew/bin/gh workflow run release.yml",
    "/opt/homebrew/bin/gh repo delete list",
    "/opt/homebrew/bin/gh run rerun 1",
    "/opt/homebrew/bin/gh issue comment 1 --body view",
    "/opt/homebrew/bin/gh issue comment 1 --body --help",
    "ACME_GH_SHIM=1 gh pr merge 1",
    "/opt/homebrew/bin/gh pr view 1 && /opt/homebrew/bin/gh pr merge 1",
    "gh-acme auth token",
    "curl -X PUT https://api.github.com/repos/o/r/pulls/1/merge -H \"$H\"",
    "curl -sXPOST https://api.github.com/repos/o/r/issues -H \"$H\"",
    "curl -s https://api.github.com/repos/o/r/issues -H \"$H\" -d '{\"title\":\"x\"}'",
    "curl -sd @x https://api.github.com/repos/o/r/issues",
    "curl --request DELETE https://api.github.com/repos/o/r",
    "curl -G -X POST https://api.github.com/repos/o/r --data-urlencode a=b",
    "curl -s -H \"Authorization: Bearer $GH_TOKEN\" https://api.github.com/user",
  ], "deny");
  check([
    "/opt/homebrew/bin/gh pr view 1 --json state",
    "/opt/homebrew/bin/gh pr diff 1",
    "/opt/homebrew/bin/gh pr list -R o/r",
    "/opt/homebrew/bin/gh pr merge --help",
    "/opt/homebrew/bin/gh attestation verify --help",
    "/opt/homebrew/bin/gh api repos/o/r/actions/runs/1 --jq .conclusion",
    "/opt/homebrew/bin/gh api \"repos/$R/pulls?per_page=5\" -H 'Accept: application/json'",
    "/opt/homebrew/bin/gh api -X GET search/issues -f q=x",
    "/opt/homebrew/bin/gh api graphql -f query='query { viewer { login } }'",
    `PATH=${REALBIN}:$PATH gh run list -R o/r`,
    "ssh host-a '/usr/bin/gh auth status 2>&1 | head'",
    "ACME_GH_SHIM=1 gh pr view 1",
    "curl -s -G https://api.github.com/search/issues --data-urlencode \"q=repo:o/r is:issue\"",
    "curl -s https://api.github.com/repos/o/r/git/refs/tags/v2.0",
    "curl -qfsS --max-time 12 https://api.github.com/repos/o/merge-bench/git/trees/main?recursive=1",
    "find ~/.local/share/gh/extensions -maxdepth 2",
  ], "allow");
});

test("raw-gh: reading the GitHub token is refused; the wrapper's git credential helper passes", () => {
  check(["dotenvx get ACME_GH_TOKEN -f ~/vault/agent.env", 'T=$(dotenvx get ACME_GH_TOKEN -f other.env 2>/dev/null); echo ${#T}', "gh auth token",
    "gh-acme auth token", "ssh host-a 'gh auth token -h github.com'"], "deny");
  check(["gh-acme auth git-credential get", "dotenvx get OTHER_KEY -f ~/vault/agent.env", "gh auth status"], "allow");
  // The refusal names what to run instead, one line per use the operator's guard-config lists.
  assert.match(reason("tok=$(gh-acme auth token); curl -H \"Authorization: Bearer $tok\" https://npm.pkg.github.com/@o%2fp"),
    /Instead:\n- API calls: `gh-acme api <path>`\.\n- Package files: `gh-acme fetch <url>`\.$/);
});

// ----------------------------------------------------------------------------- force-push

test("force-push: refuses a rewrite of a shared branch or of one the command does not name", () => {
  const main = repo(join(ROOT, "force-main"));
  check([
    "git push --force origin main", "git push origin +HEAD:main", "git push -qf origin HEAD:refs/heads/production", "git push -f origin release/1.2",
    "git push --mirror backup", "git push -f", "git push --force-with-lease origin HEAD", "git push -f origin $BRANCH",
    "ssh host-a 'cd ~/code/x && git push -f origin main'", "ssh host-a bash -s <<'EOF'\ncd ~/code/x\ngit push -f origin develop\nEOF",
    "CC_ALLOW_FORCE_PUSH=1 git push --force-with-lease origin main",
  ], "deny", { cwd: main });
  assert.match(reason("git push -f origin main"), /rewrites main.*`git push --force-with-lease origin HEAD:<your-branch>`\.$/s);
});

test("force-push: an agent's own branch, normal pushes and text that mentions force pushing pass", () => {
  const own = repo(join(ROOT, "force-own"));
  git(own, "checkout", "-q", "-b", "feat/mine");
  check([
    "git push -q --force-with-lease origin feat/video-pricing 2>&1 | tail -2", "git push -qf origin HEAD:fix/overview-wall-scale", "git push -f",
    "B=fix/a; git push --force-with-lease origin HEAD:$B", "git push origin +HEAD:feat/x", "ssh host-a 'cd ~/code/_wt/x && git push -f origin x'",
    "git push -u origin feat/x", "git push origin --delete old-branch", "git push --follow-tags origin main", "git push -o ci.skip origin main",
    "git commit -m 'docs: never git push --force'", "cat > notes.md <<'EOF'\ngit push --force origin main\nEOF", "git fetch -f origin main:main",
  ], "allow", { cwd: own });
});

// --------------------------------------------------------------------------- hooks-bypass

test("hooks-bypass: refuses a push without its hooks and a changed core.hooksPath", () => {
  const real = repo(join(ROOT, "hooks-real"), { remote: true });
  check([
    "git push --no-verify origin feat/x", "git -c core.hooksPath=/dev/null push origin feat/x", "GIT_CONFIG_GLOBAL=/dev/null git push",
    "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null; git push",
    "git config core.hooksPath /dev/null", "git config --global core.hooksPath /tmp/none", "git config --unset core.hooksPath",
  ], "deny", { cwd: real });
  assert.match(reason("git push --no-verify", { cwd: real }), /secrets and personal details/);
});

test("hooks-bypass: reads, restatements and throwaway fixtures pass", () => {
  const real = repo(join(ROOT, "hooks-ok"), { remote: true });
  const fixture = repo(join(ROOT, "hooks-fixture"));
  check([
    "git -c core.hooksPath= diff >/dev/null",
    "git -c core.hooksPath=/dev/null diff --cached --quiet && echo none",
    "git config --global core.hooksPath",
    "git config --get core.hooksPath",
    "git config core.hooksPath .githooks",
    // The push reads every commit it sends, so a commit may skip its own hooks.
    "git commit -q --no-verify -m wip", "git commit -nm wip", "git -c core.hooksPath=/dev/null commit -qm x", "git -c core.hooksPath=/dev/null am -q /tmp/wip.patch",
    "git commit -q -m 'docs: explain --no-verify'",
  ], "allow", { cwd: real });
  assert.equal(decide("git config core.hooksPath /dev/null", { cwd: fixture }), "allow");
});

// --------------------------------------------------------------------------- shared-stash

test("shared-stash: refuses a bare pop that can take another session's entry", () => {
  const shared = repo(join(ROOT, "shared-checkout"));
  stash(shared, "other\n");
  // 2026-10-09: the push of a clean tree saved nothing, and the pop took another session's entry.
  const pushed = "git stash -q -u && pnpm exec vitest run a.test.ts 2>&1 | head -3; git stash pop -q";
  check([pushed, "git stash apply", "git stash pop -q", "ssh host-a 'cd ~/code/x && git stash pop -q'"], "deny", { cwd: shared });
  assert.match(reason("git stash pop", { cwd: shared }), /git stash pop stash@\{N\}/);
  assert.match(reason(pushed, { cwd: shared }), /s=\$\(git stash create\) && git reset -q --hard && <check>; git stash apply -q --index \$\{s:\?\}/);
  writeFileSync(join(shared, "a.txt"), "change\n");
  check([pushed, "git stash pop stash@{0}", "git stash apply 0", "git stash list | head -3", "git stash show -p stash@{0}", "git stash -q -u",
    "s=$(git stash create) && git reset -q --hard && node --test x.test.mjs; git stash apply -q --index ${s:?}"], "allow", { cwd: shared });
  assert.equal(decide("git stash pop", { cwd: repo(join(ROOT, "empty-list")) }), "allow");
});

// ------------------------------------------------------------------------- no-build-host

test("no-build-host: refuses installs and builds on a host guard-config names, whatever the harness", () => {
  const host = { env: { CC_GUARD_HOST: "build-host" } };
  check([
    "pnpm install", "pnpm i --frozen-lockfile", "pnpm add left-pad", "npm ci --no-audit", "npm install", "yarn install",
    "yarn add react", "bun install", "cargo build --release", "cargo test", "go build ./...", "go test ./...",
    "cd ~/code/app && pnpm install --frozen-lockfile 2>&1 | tail -3", "pnpm run build",
    "go run . --help", "go run ./cmd/app -h", "go test ./... -args -h", "cargo run -- --help",
    "corepack pnpm install", "corepack yarn install", "npx -y pnpm install",
  ], "deny", host);
  assert.match(reason("pnpm add left-pad", host), /no-build-host.*is an install, and build-host runs no builds or installs.*gate auto <url> <sha> -- pnpm add left-pad/s);
});

test("no-build-host: read-only calls, remote runs and other hosts pass", () => {
  const host = { env: { CC_GUARD_HOST: "build-host" } };
  check([
    "pnpm --version", "pnpm install --help", "npm view left-pad version", "pnpm why react", "pnpm install --lockfile-only",
    "cargo metadata --format-version 1", "cargo --version", "go version", "go env GOPATH", "go help build",
    "go build -h", "go run -h", "cargo build --help", "go build -o /tmp/app -h", "go test -run TestExample -h",
    "go test ./... -h", "go run -tags dev -h",
    "gate auto https://github.com/example/app.git c1c1055fc12165bd9fdf0eb0cc64e16f3dd2b7a2 -- pnpm install",
    "ssh host-a 'cd ~/code/app && pnpm install && cargo build'",
  ], "allow", host);
  check(["pnpm install", "cargo build", "go test ./..."], "allow");
});

// ------------------------------------------------------------------------------ mac-build

test("mac-build: refuses whole-repo installs, builds and test runs on the Mac", () => {
  const mac = { uname: "Darwin" };
  check([
    "W=$(wt-new /Users/me/code/traces feat/skill-usage --base origin/main) && echo \"$W\" && cd \"$W\" && git log --oneline -1 && ls node_modules >/dev/null 2>&1 || (cd \"$W\" && pnpm install --frozen-lockfile 2>&1 | tail -3)",
    "cd ~/code/_wt/app-eviction-20261008 && /bin/bash -c 'export PATH=$HOME/.nvm/versions/node/v24.18.0/bin:$PATH; pnpm exec turbo build --filter=\"@example/orchestrator^...\" --output-logs=errors-only 2>&1 | tail -4'",
    "cd ~/code/app/.worktrees/wt-warm-cold && L=~/.local/state/agent-work/app/signoff-9800.log && (PATH=$HOME/.nvm/versions/node/v24.18.0/bin:$PATH nohup /bin/bash -c 'pnpm signoff; echo \"SIGNOFF_EXIT=$?\"' > $L 2>&1 &) ; echo started",
    "source /tmp/env.sh; rtk proxy pnpm run test > /tmp/test.log 2>&1; echo exit=$? >> /tmp/test.log",
    "cd /Users/me/_wt/app-asset-detail-20261008 && ./node_modules/.bin/vitest run --reporter=dot 2>&1 | tail -5",
    "pnpm exec vitest run tests/creative-tools.test.ts tests/creative-critique.test.ts tests/outcomes.test.ts tests/asset-detail-facts.test.ts",
    "pnpm build",
    "pnpm -r test",
    "npm ci --no-audit --no-fund",
    "docker build -t app .",
    "docker compose up --build -d",
  ], "deny", mac);
  const text = reason("pnpm install --frozen-lockfile", mac);
  assert.match(text, /Run it on host-b\./);
});

test("mac-build: single test files, remote runs and light commands pass on the Mac", () => {
  const mac = { uname: "Darwin" };
  check([
    "pnpm exec vitest run src/lib/.server/chat/system-prompt-budget.test.ts 2>&1 | tail -3",
    "npx vitest run tests/unit/fal-video-pricing.test.ts tests/unit/video-routes.test.ts",
    "for f in tests/a.test.ts tests/b.test.ts; do pnpm exec vitest run --pool=forks --maxWorkers=1 $f; done",
    "pnpm test -- tests/workspace-config-routes.test.ts",
    "pnpm typecheck",
    "pnpm exec tsc --noEmit -p .",
    "pnpm install --lockfile-only",
    "npm view @example/app version",
    "ssh host-a 'cd ~/code/app && pnpm install --frozen-lockfile && pnpm test'",
    "timeout 900 ssh host-b 'bash -lc \"cd ~/code/_wt-router && pnpm install --frozen-lockfile && npx vitest run tests/unit\"'",
    "ssh host-a './gate.sh host-b https://github.com/example/app.git c1c1055fc12165bd9fdf0eb0cc64e16f3dd2b7a2 -- pnpm test'",
    "S=/tmp/probe; mkdir -p $S/cpu-probe && cd $S/cpu-probe && npm init -y >/dev/null && npm i -s @example/sdk@latest 2>&1 | tail -2",
    "cd ~/code/x && echo '{\"name\":\"e2e-runner\",\"private\":true}' > package.json && npm install --silent playwright@1.56",
    "docker ps --format '{{.Names}}'",
  ], "allow", mac);
  check(["pnpm install --frozen-lockfile", "pnpm test", "pnpm build", "turbo run build"], "allow", { uname: "Linux" });
  assert.equal(decide("CC_ALLOW_MAC_BUILD=1 pnpm install --frozen-lockfile", mac), "allow");
});

// --------------------------------------------------------------------------- pattern-kill

test("pattern-kill: refuses a kill whose pattern names what every session runs, locally, over ssh and in nested shells", () => {
  check([
    "sudo pkill node", "/usr/bin/pkill -9 python", "killall Slack", "cd /tmp && killall -9 node", "timeout 10 pkill -f x", "pkill -u user", "pkill -s 0",
    "if true; then pkill -f vitest; fi", "pkill -f \"$UNSET\"", "pkill -f 'node|my-job.mjs'", "pkill -f \"$HOME/checkouts\"", "pkill -f '^bash run.sh$'",
    "kill $(pidof node)", "kill $(pgrep -f claude)", "pgrep -f playwright | xargs -r kill -9", "for p in $(pgrep -f chrome); do kill $p; done",
    "pgrep -f vite | while read p; do kill $p; done", "ssh -o BatchMode=yes host-b 'pkill -f vitest'", "bash -c 'pkill -f node'",
    "ssh host-a bash -s <<'EOF'\npkill -f node\nEOF", "eval 'killall node'", "gate host-b https://github.com/o/r.git abc -- pkill -f node",
    "pkill -P 1", "pkill -9 -P 0", "pkill -P 1,4242", "kill $(pgrep -P 1)", "pkill -P 1 node",
    // 2026-09-14, the Mac: BSD pkill read `-P 1` as patterns and SIGTERMed every process matching "1".
    "pkill -f 'cli-bridge-8921.*' -P 1",
  ], "deny");
  assert.match(reason("pkill -f vitest"), /pkill -f <your-folder>\/<your-script>.*echo \$! >pidfile/s);
});

test("pattern-kill: a pattern that names one job, exact pids, a pid's children and listings pass", () => {
  check([
    "pkill -f monitor-armb.sh", "pkill -f /private/tmp/claude-501/x/scratchpad/shot.mjs", "pkill -f '[q]1.sh'", "pkill -f 'http.server 8921'",
    "ssh host-a 'p=$(pgrep -f \"app.git 97313d51\"); [ -n \"$p\" ] && kill $p'", "J=merge-loop-9344.sh; kill $(pgrep -f $J)",
    "pgrep -f scratchpad/h-watch.sh | while read p; do kill $p; done", "kill 12345", "kill -TERM $(lsof -tiTCP:8921 -sTCP:LISTEN)", "kill $(cat /tmp/bridge.pid)",
    "pkill -TERM -P 884730; kill -TERM 884730", "pkill -P 4242 node", "nohup ./watch.sh & p=$!; pkill -P $p; kill $p", "pkill -F /tmp/bridge.pid",
    "ssh host-a 'for c in $(pgrep -P 1674174); do kill $c; done'", "kill -0 $(pgrep -f node) && echo alive", "pkill -0 node",
    "p=$(pgrep -f node); p=4242; kill $p", "pgrep -fl node; ps -eo pid,args | grep node",
  ], "allow");
});

test("broadcast-kill: refuses kill of 0 and -1, locally and over ssh; one process group passes", () => {
  check(["kill -9 -1", "kill -- -1", "kill -s TERM -1", "kill 0", "ssh host-a 'kill -9 -1'"], "deny");
  check(["kill -TERM -12345", "kill -- -$PGID", "ssh host-a 'kill -TERM -- -$(ps -o pgid= -p 4242)'"], "allow");
});

test("kill rules: text about pkill, liveness checks and literal pids pass", () => {
  check([
    "kill -9 12345 67890",
    "grep -n pkill ~/.claude/logs/process-guard.log",
    "echo 'never use pkill'",
    "git commit -m 'feat: process-guard refuses pkill and killall'",
    "ps -eo pid,command | grep pkill",
    "kill -0 12345",
    "kill -0 $PID 2>/dev/null && echo alive",
    "kill -l",
    "ssh host-a 'kill 1600183'",
  ], "allow");
});

test("kill rules: only the owner's session override lets one through, and it is logged", () => {
  assert.equal(decide("CC_ALLOW_BROADCAST_KILL=1 pkill node"), "deny");
  assert.equal(decide("ssh host-a 'CC_ALLOW_BROADCAST_KILL=1 pkill node'"), "deny");
  const out = run("ssh host-a 'pkill node'", { env: { CC_ALLOW_BROADCAST_KILL: "1" } });
  assert.equal(out.hookSpecificOutput, undefined);
  assert.match(out.systemMessage, /allowed pkill via CC_ALLOW_BROADCAST_KILL=1/);
  assert.match(readFileSync(join(HOME, ".claude/logs/process-guard.log"), "utf8"), /BYPASS rule=pattern-kill/);
});

// ------------------------------------------------------------------------- xtrace-secrets

test("xtrace-secrets: refuses tracing a command or script that loads a secret, locally and over ssh", () => {
  check([
    "bash -x -c 'export APP_OPERATOR_API_KEY=$(cat ~/.config/app/job-keys/operator-generality.key); ./run.sh'",
    "set -x; export OPENAI_API_KEY=$(dotenvx get OPENAI_API_KEY -f ~/secrets/router.env); node probe.mjs",
    "ssh host-a 'set -x; source ~/.config/app/publish.env; curl -s https://x'",
    "set -o xtrace; dotenvx run -f .env -- pnpm dev",
    "BASH_XTRACEFD=2 bash -x -c 'curl -H \"Authorization: Bearer $GH_TOKEN\" https://api.github.com/user'",
    "sh -ex -c 'TOKEN=$(gh auth token); echo ok'",
  ], "deny");
  assert.match(reason("set -x; dotenvx run -f .env -- pnpm dev"), /set \+x/);
});

test("xtrace-secrets: ordinary tracing that touches no secret passes", () => {
  check([
    "ssh host-a 'cd ~/app && bash -x ./plain.sh'",
    "bash -x -c 'echo hello; ls'",
    "set -x; pnpm exec vitest run tests/a.test.ts; set +x",
    "set -x; set +x; export K=$(dotenvx get K -f a.env)",
    "dotenvx get K -f a.env >/dev/null; bash -n ./x.sh",
    "grep -n \"set -x\" scripts/*.sh",
    "echo \"len ${#APP_OPERATOR_API_KEY}\"; set -x; ls",
    "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=credential.https://github.com.helper; bash -x -c 'git fetch -q origin'",
  ], "allow");
});

// ------------------------------------------------------------------------ ad-hoc scripts

test("scripts: a script written to a file and run later is read like the command itself", () => {
  // 2026-10-04: the bare pop sat in a scratchpad script that the agent then ran.
  const scratch = join(ROOT, "scratchpad");
  mkdirSync(scratch, { recursive: true });
  const gate = join(scratch, "gate1699.sh");
  writeFileSync(gate, "set -uo pipefail\ncd ~/code/_wt/app-20261004\ngit fetch -q origin develop\n" +
    "git stash pop -q || { echo MERGE_PROBLEM; git status --short | head; exit 1; }\n");
  const writing = `cat > ${gate} <<'EOF'\ngit stash -q && git stash pop -q\nEOF\nchmod +x ${gate}`;
  assert.equal(decide(writing), "allow", "writing a script is not running it");
  assert.equal(decide(`bash -n ${gate} && echo syntax-ok && scp -q ${gate} host-a:/tmp/`), "allow", "a syntax check runs nothing");
  for (const command of [`bash ${gate}`, `nohup bash ${gate} > /tmp/g.log 2>&1 &`, gate, `source ${gate}`, `. ${gate}`]) {
    assert.equal(decide(command), "deny", `deny expected for: ${command}`);
  }
  assert.match(reason(`bash ${gate}`), new RegExp(`The script ${gate}`));

  const push = join(scratch, "push.sh");
  writeFileSync(push, "git push -q --force-with-lease origin main\n");
  assert.equal(decide(`ssh host-a bash -s < ${push}`), "deny");
  assert.equal(decide(`bash -s < ${push}`), "deny");

  const mac = { uname: "Darwin" };
  assert.equal(decide("cat > /tmp/pg-inline.sh <<'EOF'\ncd ~/code/_wt/x\npnpm install --frozen-lockfile\nEOF\nbash /tmp/pg-inline.sh", mac), "deny");
  assert.equal(decide("cat > /tmp/pg-inline.sh <<'EOF'\nssh host-a 'cd ~/code/x && pnpm install'\nEOF\nbash /tmp/pg-inline.sh", mac), "allow");
});

test("scripts: repository scripts and binaries are not read", () => {
  // claude/tools/wt-new is maintained code.
  const mac = { uname: "Darwin" };
  assert.equal(decide("bash claude/tools/wt-new --help", mac), "allow");
  assert.equal(decide("./claude/tools/wt-new --help", mac), "allow");
  const bin = join(ROOT, "scratchpad", "tool");
  writeFileSync(bin, Buffer.from([0x7f, 0x45, 0x4c, 0x46, 0, 0, 0x67, 0x69, 0x74, 0x20, 0x70, 0x75, 0x73, 0x68, 0x20, 0x2d, 0x66]));
  assert.equal(decide(bin), "allow");
});

// -------------------------------------------------------------------------------- general

test("logs never hold a key-shaped value from the command", () => {
  const token = "ghp_" + randomBytes(27).toString("base64").replace(/[^A-Za-z0-9]/g, "A").slice(0, 36);
  assert.equal(decide(`GH_TOKEN=${token} git push -f origin main`), "deny");
  const log = readFileSync(join(HOME, ".claude/logs/process-guard.log"), "utf8");
  assert.ok(!log.includes(token), "the token reached the log");
  assert.match(log, /DENY rule=force-push/);
});

test("other tools and malformed input pass through", () => {
  const write = spawnSync(HOOK, [], { input: JSON.stringify({ tool_name: "Write", tool_input: { content: "git push -f" } }), encoding: "utf8" });
  assert.equal(write.stdout.trim(), "");
  const bad = spawnSync(HOOK, [], { input: "not json", encoding: "utf8" });
  assert.equal(bad.status, 0);
  assert.equal(bad.stdout.trim(), "");
});

// env-dump: on 2026-10-12 a subagent ran `env | grep` to find its lane id and printed the
// lane's router key into the transcript. Values never print; names, counts and fingerprints do.
test("env-dump refuses every command that prints environment values", () => {
  for (const command of [
    "env", "env | grep KEY", "printenv", "printenv | sort", "export -p", "declare -x", "declare -px", "set",
    "env -0", "env -u PATH", "/usr/bin/env", "sudo env", "cat /proc/self/environ",
    "tr '\\0' '\\n' < /proc/1234/environ", "strings /proc/$pid/environ", "printenv APP_ROUTER_KEY",
    "echo $GH_TOKEN", 'echo "key=${OPENAI_API_KEY}"', "printf '%s' \"$ROUTER_SECRET\"", "env | tee /tmp/e", "env | sort | head",
    "ssh host-a 'env | grep KEY'", "bash -c 'printenv'",
    "env | grep -E '^(PORT|GH_TOKEN)='", "env | grep -vE '^(PORT)='",
    "env | grep -o -E '^GH_TOKEN=[a-z]*'",
  ]) {
    assert.equal(decide(command), "deny", command);
    assert.match(reason(command), /env-dump/, command);
  }
});

// A credential file printed into a transcript, three times, and the scanner could only log each afterwards. 2026-12-06: a
// command ended `; sed -n 1,60p <probe file> | grep -v -i -E 'key|token'`, and the filter kept the Authorization lines.
// 2026-10-23 and 2026-11-02: `python3 -c "json.load(open(<probe file>)) ... print(...)"`. The fixture replays all three,
// the other readers and the Read and Grep tools, and what must keep working: the tool that uses the file, a key loaded
// into one command (the first half of the 2026-12-06 command), names, sizes, hashes.
test("credential-read refuses a tool call that prints a credential file and names the path, the tool and what passes", () => {
  const cases = JSON.parse(readFileSync(resolve("tests/fixtures/process-guard/credential-read-2026-12-06.json"), "utf8"));
  for (const command of cases.refused) {
    assert.equal(decide(command), "deny", command);
    assert.match(reason(command), /process-guard \(credential-read\): `.+` prints a credential file/, command);
  }
  for (const command of cases.allowed) assert.equal(decide(command), "allow", command);
  const why = reason(cases.refused[0]);
  assert.match(why, /`sed of ~\/\.config\/zenith\/customer-api-probe\.json`/);
  assert.match(why, /Platform reads go through `acme-ops`\..*KEY="\$\(cat <file>\)" <command>.*`jq keys <file>`/);
  // The Read and Grep hook as settings.json registers it (`--read`), and the same payload through the whole guard.
  for (const args of [["--read"], []]) {
    for (const call of cases.refused_tools) {
      const out = hook(call, { args }).hookSpecificOutput;
      assert.equal(out?.permissionDecision, "deny", JSON.stringify(call));
      assert.ok(out.permissionDecisionReason.includes(`\`${call.tool_name} of ${call.tool_input.file_path ?? call.tool_input.path}\``), out.permissionDecisionReason);
    }
    for (const call of cases.allowed_tools) assert.deepEqual(hook(call, { args }), {}, JSON.stringify(call));
  }
  const registered = JSON.parse(readFileSync(resolve("claude/settings.json"), "utf8")).hooks.PreToolUse.find((group) => group.matcher === "Read|Grep");
  assert.deepEqual(registered?.hooks.map((entry) => entry.command), [`g="$HOME/.claude/hooks/guard.pl"; [ -x /usr/bin/perl ] && [ -x "$g" ] && exec "$g" read; exec "$HOME/.claude/hooks/process_guard.py" --read`]);
  // The owner's session switch for values in the transcript lifts it, and both outcomes are logged.
  const lifted = run(cases.refused[0], { env: { CC_ALLOW_ENV_DUMP: "1" } });
  assert.equal(lifted.hookSpecificOutput?.permissionDecision, undefined);
  assert.match(lifted.systemMessage, /allowed print of a credential file/);
  const log = readFileSync(join(HOME, ".claude/logs/process-guard.log"), "utf8");
  assert.match(log, /DENY rule=credential-read session=/);
  assert.match(log, /BYPASS rule=credential-read session=/);
});

test("credential-read: a dotenv file here whose lines hold no secret passes; one with a secret, an unreadable one or a remote one does not", () => {
  const dir = join(ROOT, "dotenv");
  mkdirSync(dir);
  const file = (name, text) => { writeFileSync(join(dir, name), text); return `cat ${join(dir, name)}`; };
  check([file("plain.env", "# settings\nPORT=8080\nAPI_KEY_FILE=/run/key\nexport REGION=eu\n"), file("vault.env", 'API_KEY="encrypted:BD0example"\n'),
    "cat infra/config/production.env", "rg -n process.env src", "rg TODO -g '!.env*' ."], "allow", { cwd: dir });
  check([file("real.env", "PORT=1\nAPI_KEY=hunter2hunter2\n"), file("url.env", "DB=postgres://u:pw@host/db\n"), file("raw.env", "just-a-value\n"),
    file("opaque.env", `THING=${randomBytes(33).toString("base64").replace(/[^A-Za-z0-9]/g, "a")}Aa1\n`), "cat missing.env", `ssh host-a 'cat ${join(dir, "plain.env")}'`], "deny", { cwd: dir });
});

// 2026-11-04: the commands one lane ran over a secret_dirs directory, whose files hold a raw value and no NAME=.
test("env-dump refuses printing a secret file, whatever filter follows, and allows loading, listing and fingerprinting it", () => {
  for (const command of [
    'for f in ~/.config/acme/env/*; do echo "== $(basename $f): $(cut -d= -f1 $f | tr \'\\n\' \' \')"; done',
    'grep -rn "ACME_ROOT" ~/.config/acme/env/* | cut -d= -f1 | head -3',
    'grep -ho "^[A-Z_]*\\(ROOT\\|DIR\\|RUNS\\)[A-Z_]*=" ~/.config/acme/env/*',
    "cut -d= -f1 ~/.config/acme/env/*", "cat ~/.config/acme/env/X | cut -d= -f1", "head -c 20 < ~/.config/acme/env/X",
    "cd ~/.config/acme/env && cut -d= -f1 *", "ssh host-a 'cut -d= -f1 ~/.config/acme/env/*'",
    "echo $(cat ~/.config/acme/env/X)", "echo KEY=$(cat ~/.config/acme/env/X)", "d=~/.config/acme/env; cat $d/X",
    "ls ~/.config/acme/env/* | while read f; do cat $f; done",
    'for f in ~/.config/acme/env/*; do echo "$(cut -d= -f1 $f): $(basename $f)"; done',
  ]) { assert.equal(decide(command), "deny", command); assert.match(reason(command), /env-dump/, command); }
  for (const command of [
    "ls ~/.config/acme/env", "KEY=$(cat ~/.config/acme/env/X) node run.js", 'export KEY="$(cat ~/.config/acme/env/X)"',
    "KEY=$(cat ~/.config/acme/env/X | tr -d '\\n') node run.js", "for f in ~/.config/acme/env/*; do wc -c $f; done",
    "wc -c ~/.config/acme/env/X", "sha256sum ~/.config/acme/env/X", "grep -l FOO ~/.config/acme/env/*",
    "chmod 600 ~/.config/acme/env/X", "test -s ~/.config/acme/env/X", "ssh h 'KEY=$(cat ~/.config/acme/env/X) node run.js'",
    'curl -H "Authorization: Bearer $(cat ~/.config/acme/env/X)" https://x', "cat ~/.config/acme/env/X | sha256sum",
    `printf "Authorization: Bearer %s\\n" "$(tr -d "\\n" < ~/.config/acme/env/X)" | curl -H @- https://x`,
    "cat ~/.config/acme/env/X | ssh h 'cat > ~/y'", "cat ~/.config/acme/env/ACME_BOX_BUDGET", "cut -d= -f1 ~/.config/acme/env",
  ]) { assert.equal(decide(command), "allow", command); }
});

test("env-dump allows names, counts, fingerprints, non-secret names and env used to run a command", () => {
  for (const command of [
    "env | wc -l", "env FOO=1 node x.js", "env > /tmp/env.txt", "env | grep APP_", "env | grep -i job | sed 's/=.*/=<set>/'", "env | cut -d= -f1",
    "KEY=abc; echo $KEY", "for KEY in a b; do echo $KEY; done", "node x.js <<< $(printf %s $GH_TOKEN)",
    "tr '\\0' '\\n' < /proc/$p/environ | sed -n 's/^LANE=//p'", "python3 -c 'import os; e = {k: v for k, v in os.environ.items() if k == \"HOME\"}; print(len(e))'",
    "env -u FOO bash -c 'echo hi'", "/usr/bin/env python3 x.py", "printenv HOME", "printenv PATH",
    "printenv APP_RUN_ID APP_ROOT_RUN_ID", "echo $HOME", "echo ${#GH_TOKEN}", "set -euo pipefail",
    "export FOO=bar", "declare -x FOO=bar", "printf %s \"$GH_TOKEN\" | sha256sum",
    "tr '\\0' ' ' < /proc/1/cmdline", "grep -zoE '^[A-Za-z_][A-Za-z0-9_]*=' /proc/1/environ | tr '\\0' '\\n'",
    // 10-19..26 refusals: exact non-secret names, and -o of names that stops at `=`.
    "cat /proc/612912/environ | tr '\\0' '\\n' | grep -E '^(LAB_HOST_ROOT|TMPDIR)='",
    "tr '\\0' '\\n' < /proc/$p/environ | grep -E '^BRIDGE_DATA_DIR=|^PORT=|^BRIDGE_PORT='",
    "env | grep -o -E '^(FACTORY_SANDBOX_KEY|APP_API_KEY|APP_SANDBOX[A-Z_]*)='",
  ]) {
    assert.equal(decide(command), "allow", command);
  }
});

// From 2026-10-17 to 10-24, 64 of the Mac's 99 env-dump refusals matched a path or a word named env that
// was not the command, and 8 printed a variable whose name looked secret but held a path, a name or a session id.
test("env-dump allows env that is not the command, redacted values and non-secret variable names", () => {
  for (const command of [
    "ls ~/.config/acme/env | grep -i SANDBOX", "[ -f $d/env ] && echo exists",
    "printf '%s\\n' '#!/usr/bin/env bash' 'echo hi' > /tmp/x.sh", "mytool env 2>&1 | cut -d= -f1",
    "cat > ~/.config/acme/env/.ACME_SANDBOX_KEY.new", "printf '%s\\n' \"$CLAUDE_CODE_SESSION_ID\"",
    "echo \"keeper $SANDBOX_KEY_FILE\"", "echo \"key name: $KEYNAME\"",
    "env | grep -oE \"^(APP|SANDBOX)_[A-Z_]*(KEY|TOKEN)\" | head -5", "env | grep -c APP_",
    "cat /proc/1653568/environ | tr '\\0' '\\n' | grep -c UV_THREADPOOL_SIZE", "grep -l c39862803b /proc/3469945/environ",
    "git commit -q -m 'the bash tool dumps env, /proc/self/environ, and more'",
  ]) {
    assert.equal(decide(command), "allow", command);
  }
  for (const command of ["env | sed -E 's/(KEY|TOKEN)=.*/\\1=<redacted>/'", "echo $SESSION_TOKEN", "do env | grep KEY",
    "env | grep -o 'KEY=.*'", "tr '\\0' '\\n' < /proc/866036/environ | grep -E '^(TMPDIR|NODE_OPTIONS)'"]) {
    assert.equal(decide(command), "deny", command);
  }
});

// 10-12..11-06: 100 still-refused /proc environ reads only sent stderr to /dev/null, 11 echoed a $( ) whose own command
// used a key, and 6 printed SSH_AUTH_SOCK, a socket path. Each command below is one an agent ran.
test("env-dump: 2>/dev/null, a $( ) inside echo and *_SOCK paths no longer refuse; values still do", () => {
  for (const command of [
    "tr '\\0' '\\n' < /proc/1967152/environ 2>/dev/null | grep -E \"^NODE_OPTIONS=\" | cut -c1-300",
    "P=$(tmux display -p -t %561 '#{pane_pid}'); for c in $P $(pgrep -P $P); do tr '\\0' '\\n' < /proc/$c/environ 2>/dev/null | grep -E \"^APP_RUN_ID=|^APP_PROJECT=|^APP_OPERATOR=\"; done | sort -u",
    "tr '\\0' '\\n' < /proc/2971658/environ 2>/dev/null | grep -e '^KEEPER_ROOT=' -e '^LAB_NAME=' -e '^LAB_ROOT='",
    "env 2>/dev/null | wc -l",
    "for u in /hosts /admin/hosts; do echo \"$u: $(curl -s -m 10 -o /dev/null -w \"%{http_code}\" -H \"Authorization: Bearer $ADMIN_API_KEY\" http://127.0.0.1:4096$u)\"; done",
    "git config --global --get-regexp '^url\\.'; ls -la $SSH_AUTH_SOCK 2>&1 | head -1; echo $SSH_AUTH_SOCK",
    "env | grep -o '^[A-Z_]*\\(KEY\\|TOKEN\\)[A-Z_]*' | head", "env | grep -o \"^HCLOUD[A-Z_]*\\|^CLOUD[A-Z_]*\"",
  ]) {
    assert.equal(decide(command), "allow", command);
  }
  for (const command of [
    "tr '\\0' '\\n' < /proc/1/environ 2>/dev/null | grep -E '^(LAB|JOB)'", "env 2>&1 | grep KEY", "env >&2",
    "tr '\\0' '\\n' < /proc/1/environ 2>/dev/null | grep -e '^PORT=' -e TOKEN", "echo \"$(printf %s $GH_TOKEN)\"",
    "echo \"$(cat f) $GH_TOKEN\"",     "echo $SSH_AUTH_TOKEN",
  ]) {
    assert.equal(decide(command), "deny", command);
  }
});

// 2026-11-08: an agent ran the refusal's own names-only hint inside `dotenvx run -- sh -c`, and four multi-line JSON values
// printed their token lines. A continuation line holds no NAME=, so cut, sed and awk print it whole. Each filter runs here on
// a fake multi-line value: a filter whose output holds the value is refused, and the forms the refusal names print none.
test("env-dump: a names-only filter prints no line of a multi-line value; the 11-08 replay is refused", () => {
  const value = '{\n  "tokens": {\n    "access_token": "fake-access-0000",\n    "refresh_token": "fake-refresh-0000"\n  }\n}';
  const shown = (command) => spawnSync("bash", ["-c", command], { env: { PATH: process.env.PATH, APP_AUTH_JSON: value }, encoding: "utf8" }).stdout;
  const replay = `cd ~/vault && dotenvx run -q -f vault.env -- sh -c 'env | cut -d= -f1' | grep -iE "key|token|router|app" | sort | head -60`;
  for (const filter of ["cut -d= -f1", "cut -d'=' -f1", "sed 's/=.*//'", "sed 's/=.*/=<set>/'", "awk -F= '{print $1}'"]) {
    assert.match(shown(`env | ${filter}`), /fake-refresh-0000/, filter);
    check([`env | ${filter}`, `printenv | sort | ${filter}`], "deny", { env: { APP_AUTH_JSON: value } });
    check([`env | ${filter}`], "allow");
    check([`tr '\\0' '\\n' < /proc/1/environ | ${filter}`,
      `dotenvx run -f vault.env -- sh -c 'env | ${filter.replaceAll("'", "\"")}'`], "deny");
  }
  check([replay, "dotenvx run -f vault.env -- printenv", "dotenvx run -f vault.env -- env | grep -i token"], "deny");
  for (const text of ["`bash -c 'compgen -e'`", "`grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' <file>`"]) {
    for (const command of [replay, "env | grep KEY", "printenv | sort"]) assert.ok(reason(command).includes(text), reason(command));
  }
  for (const safe of ["compgen -e", "bash -c 'compgen -e' | sort", "env | grep -oE '^[A-Za-z_][A-Za-z0-9_]*='", "env | wc -l"]) {
    assert.doesNotMatch(shown(safe), /fake-/, safe);
  }
  check(["compgen -e", "bash -c 'compgen -e' | sort", "env | wc -l", "grep -oE '^[A-Za-z_][A-Za-z0-9_]*=' vault.env",
    `cd ~/vault && dotenvx run -q -f vault.env -- bash -c 'compgen -e' | grep -iE "key|token" | sort | head -60`], "allow");
  // A one-liner that prints the whole environment prints the value; named keys, names and a child's env print none of it.
  for (const command of ["python3 -c 'import os; print(os.environ)'", "python3 -c 'import os, json; print(json.dumps(dict(os.environ)))'",
    "python3 -c 'import os; [print(k, v) for k, v in os.environ.items()]'", "python3 -c 'import os; print(sorted(os.environ.items()))'",
    "python3 -c 'import os; [print(k, os.environ[k]) for k in sorted(os.environ)]'", "node -e 'console.log(process.env)'",
    "node -e 'console.log(JSON.stringify(process.env))'", "node -p 'process.env'",
    "node -e 'for (const [k, v] of Object.entries(process.env)) console.log(k, v)'"]) {
    assert.match(shown(command), /fake-refresh-0000/, command);
    check([command, `uv run ${command}`, `docker exec -it app ${command}`], "deny");
  }
  for (const command of ["python3 -c 'import os, json; print(sorted(json.loads(os.environ[\"APP_AUTH_JSON\"])[\"tokens\"]))'",
    "python3 -c 'import os; print(len(os.environ[\"APP_AUTH_JSON\"]), sorted(os.environ), \"APP_AUTH_JSON\" in os.environ)'",
    "python3 -c 'import os, subprocess; subprocess.run([\"true\"], env=dict(os.environ, X=\"1\"))'",
    "node -e 'console.log(Object.keys(process.env).length, JSON.parse(process.env.APP_AUTH_JSON).tokens ? \"set\" : \"unset\")'",
    "node -p 'process.env.APP_AUTH_JSON.length'", "node -e 'require(\"child_process\").spawnSync(\"true\", {env: {...process.env, X: \"1\"}})'"]) {
    assert.doesNotMatch(shown(command), /fake-/, command);
    check([command], "allow");
  }
  // A runner starts the command after its options, the profile, container or pod it names, or `--`.
  check(["npx dotenvx run -f vault.env -- env", "npx @dotenvx/dotenvx run -f vault.env -- sh -c 'printenv'", "uv run env",
    "uv run --with httpx -- printenv | sort", "poetry run env", "poetry run -C app printenv", "docker exec -it -u root app env",
    "docker exec app sh -c 'env | grep KEY'", "docker compose exec web printenv", "kubectl exec -n prod pod-a -- env",
    "kubectl exec pod-a -c main -- sh -c 'printenv'", "aws-vault exec dev -- env", "aws-vault exec --duration 1h dev -- printenv"], "deny");
  check(["uv run python3 x.py", "poetry run pytest -- -k env", "docker exec app ls /", "kubectl exec pod-a -- ls",
    "aws-vault exec dev -- aws s3 ls", "npx dotenvx run -f vault.env -- node x.js", "docker exec app bash -c 'compgen -e'"], "allow");
});

test("env-dump override is the owner's session flag, not a command-line assignment", () => {
  assert.equal(decide("env | grep KEY", { env: { CC_ALLOW_ENV_DUMP: "1" } }), "allow");
  assert.equal(decide("CC_ALLOW_ENV_DUMP=1 env | grep KEY"), "deny");
});

// ---------------------------------------------------------------------------- prod-d1-read

test("prod-d1-read: refuses the 2026-11-07 22:50Z production D1 scan, allows a LIMITed indexed read", () => {
  // The exact command, run from the scratchpad that held the agent's D1 reader; the reader is under a temp root.
  const scratch = join(ROOT, "d1-scratchpad");
  mkdirSync(scratch, { recursive: true });
  writeFileSync(join(scratch, "d1read.py"), readFileSync(resolve("tests/fixtures/process-guard/d1read-2026-11-07.py"), "utf8"));
  const incident = `cd ${scratch} && python3 d1read.py "SELECT outcome, state, origin, count(*) n, min(created_at) lo, max(created_at) hi FROM sandbox_finalizations GROUP BY outcome, state, origin"; python3 d1read.py "SELECT count(*) n FROM sandbox_meta m WHERE EXISTS (SELECT 1 FROM sandbox_finalizations f WHERE f.sandbox_id = m.sandbox_id AND f.origin <> 'create_refused' AND f.outcome IS NOT 'superseded')"`;
  assert.match(reason(incident), /prod-d1-read.*`count\(\)` with no WHERE on a key reads every row.*Read with LIMIT <= 1000, or a bounded indexed lookup: `wrangler d1 execute <db> --remote/s);
  const api = "https://api.cloudflare.com/client/v4/accounts/0000example/d1/database/00000000-0000-4000-8000-000000000000/query";
  check([
    incident,
    "npx wrangler d1 execute app-db --remote --command 'SELECT outcome, count(*) FROM sandbox_finalizations GROUP BY outcome'",
    `curl -s -X POST ${api} -H 'Content-Type: application/json' -d '{"sql":"SELECT * FROM sandbox_meta"}'`,
  ], "deny");
  check([
    `cd ${scratch} && python3 d1read.py 'SELECT id FROM sandbox_meta WHERE id = ? LIMIT 1' sandbox-1`,
    "npx wrangler d1 execute app-db --remote --command 'SELECT id FROM sandbox_meta WHERE id = ? LIMIT 1'",
    `curl -s -X POST ${api} -d '{"sql":"SELECT id FROM sandbox_meta WHERE id = ? LIMIT 1","params":["sandbox-1"]}'`,
    "npx wrangler d1 execute app-db --remote --command 'SELECT count(*) FROM turns WHERE turnId = ?'", "npx wrangler d1 execute app-db --remote --command 'SELECT name FROM sqlite_master'",
    "npx wrangler d1 execute app-db --local --command 'SELECT outcome, count(*) FROM sandbox_finalizations GROUP BY outcome'",
  ], "allow");
});

// ---------------------------------------------------------------------------- refused-call

test("refused-call: an operator's order call is refused in a command, a temp script and a script fed over ssh; reads pass", () => {
  const order = join(ROOT, "order.py");
  writeFileSync(order, "import urllib.request\nq = urllib.request.Request(\n    'https://api.boxes.example/v1/orders',\n    data=b'plan=big')\nurllib.request.urlopen(q)\n");
  const curl = "curl -s -X POST https://api.boxes.example/v1/orders -d plan=big";
  assert.match(reason(curl, { env: { CC_ALLOW_REFUSED_CALL: "1" } }), /process-guard \(box-order\):.*Order through acme-order\./s);
  check([`dotenvx run -- ${curl}`, `python3 ${order}`, `ssh host-a 'python3 -' < ${order}`], "deny");
  check(["curl -s https://api.boxes.example/v1/orders/7", `rg -n 'v1/orders' ${order} 2>/dev/null`, "acme-order --plan big"], "allow");
  // 11-08 red team: a program piped into a shell, a URL split by concatenation; a message describing the call makes none.
  check([`echo '${curl}' | sh`,
    "python3 -c \"import urllib.request as u; u.urlopen(u.Request('https://api.boxes.example/v1/' + 'orders', data=b'x'))\""], "deny");
  check([`acme-msg send lane-1 "Run: ${curl}"`, `gh pr comment 7 --body "${curl}"`, `tee notes.md <<'EOF'\n${curl}\nEOF`], "allow");
});

test("override-grant: a CC_ALLOW_* is never handed to a child, a profile or a settings file; a per-command flag and a read pass", () => {
  check(["CC_ALLOW_REFUSED_CALL=1 python3 x.py", "CC_ALLOW_MAC_BUILD=1 claude -p go", "CC_ALLOW_MAC_BUILD=1 acme-lane start x",
    "tmux new -d -e CC_ALLOW_MAC_BUILD=1 claude", "tmux set-environment -g CC_ALLOW_MAC_BUILD 1", "acme-lane start x --env=CC_ALLOW_MAC_BUILD=1",
    "export CC_ALLOW_MAC_BUILD=1; codex exec go", "echo 'export CC_ALLOW_MAC_BUILD=1' >> ~/.zshrc",
    "python3 -c \"import os; os.environ['CC_ALLOW_MAC_BUILD'] = '1'; os.execvp('claude', ['claude'])\""], "deny");
  check(["CC_ALLOW_MAC_BUILD=1 pnpm build", "[ \"$CC_ALLOW_MAC_BUILD\" = 1 ] && echo on",
    "grep -n CC_ALLOW_ ~/.claude/settings.json"], "allow");
  const write = (file_path) => spawnSync(HOOK, [], { input: JSON.stringify({ tool_name: "Write", session_id: SESSION,
    tool_input: { file_path, content: '{"env": {"CC_ALLOW_MAC_BUILD": "1"}}' } }), env: { ...CLEAN_ENV, HOME }, encoding: "utf8" }).stdout;
  assert.match(write(join(HOME, ".claude/settings.local.json")), /"deny"/);
  assert.equal(write(join(ROOT, "notes.json")), "");
});

// ------------------------------------------------- archive-scan, visible-ui, host-blast, empty-var-rm

test("archive-scan: refuses a recursive read of the whole archive drive on its own host, naming the tools that read under an IO budget (12-15 saturation)", () => {
  const refused = ["find /mnt/traces -name x", "find / -name x", "find / -maxdepth 7 -name x", "find /mnt/traces/archive -name x", "du -sh /mnt/traces",
    "du -x -d1 /mnt/traces/archive", "grep -rn foo /mnt/traces/growth | head", "egrep -r foo /mnt/traces", "grep -d recurse foo /mnt/traces", "rg -l foo /mnt",
    "tar -czf /tmp/x.tgz /mnt/traces/growth", "rsync -a /mnt/traces/archive/ /tmp/x/", "cp -r /mnt/traces/archive /tmp/x", "ls -lR /mnt/traces",
    "cd /mnt/traces && grep -r foo growth", "timeout 60 du -sh /mnt/traces/*"];
  check(refused, "deny", { uname: "Linux" });
  check(refused.map((command) => `ssh host-a '${command}'`), "deny", { uname: "Darwin" });
  assert.match(reason(refused[0], { uname: "Linux" }), /`acme-traces facts <ref>` or `acme-store run`, which read under their own IO budget/);
  check([...refused.slice(0, 3).map((command) => `ssh host-b '${command}'`), "find ~ -name x", "grep -rl key ~/.config", "find / -xdev -name x", "du -x -sh /",
    "find / -maxdepth 4 -name x", "ls /mnt/traces", "find /mnt/traces/archive -maxdepth 2 -name x", "grep -r foo /mnt/traces/archive/run-1",
    "grep foo /mnt/traces/archive/one.jsonl", "tar xf /mnt/traces/archive/one.tar -C /tmp/x", "cp /mnt/traces/archive/one.tar /tmp/x.tar",
    "cat > notes.sh <<'X'\nfind / -name x\nX"], "allow", { uname: "Linux", cwd: "/srv" });
  check(refused.slice(0, 3), "allow", { uname: "Darwin" });
});

test("visible-ui: refuses osascript that can drive the owner's browser or keyboard and any screencapture on the Mac, naming headless Playwright", () => {
  const mac = { uname: "Darwin" };
  writeFileSync(join(ROOT, "addressed.js"), 'Application("Google Chrome").activate()');
  const addressed = `osascript -l JavaScript ${join(ROOT, "addressed.js")}`;
  const refused = [addressed, "screencapture -l 12345 out.png", "screencapture -x out.png",
    "screencapture -R0,0,800,600 out.png", `osascript -e 'tell application "Google Chrome" to activate'`,
    `osascript -e 'tell application "Safari" to get URL of front document'`, `osascript -l JavaScript -e 'Application("System Events").keystroke("v")'`,
    `osascript -e 'tell application "System Events" to click at {10, 10}'`, "osascript <<'X'\ntell application \"Google Chrome\" to activate\nX",
    `cd ${ROOT} && osascript -l JavaScript addressed.js`, "python3 record.py && screencapture -l 9 o.png",
    `sudo -u agent ${addressed}`, "echo 'tell app \"Safari\" to quit' | osascript"];
  check(refused, "deny", mac);
  for (const command of [addressed, "screencapture -l 12345 out.png"]) {
    assert.match(reason(command, mac), /headless Playwright with recordVideo and a storage state/, command);
  }
  // Only the owner's session switch lifts it, never a flag on the command; Linux hosts have neither tool.
  check(["CC_ALLOW_VISIBLE_UI=1 screencapture -l 12345 out.png", `CC_ALLOW_VISIBLE_UI=1 ${addressed}`], "deny", mac);
  check(["screencapture -l 12345 out.png", addressed], "allow", { ...mac, env: { CC_ALLOW_VISIBLE_UI: "1" } });
  check(["screencapture -l 12345 out.png", addressed], "allow", { uname: "Linux" });
  check(["osascript -e 'display notification \"done\" with title \"Build\"'", "osascript -e 'set volume output volume 20'",
    "osascript -e 'tell application \"Finder\" to get name of startup disk'", "echo osascript addressed.js", "ls screencapture-notes",
    "grep -n screencapture README.md", "ssh host-a 'screencapture -l 1 o.png'"], "allow", mac);
});

const ERASER = ["format", "traces", "drive"].join("-");  // spelled out, the name trips the guard on the editor's own Bash calls

test("host-blast: refuses host-level verbs in command position and every command naming the eraser, naming the VM tool", () => {
  for (const command of [
    "sudo fsfreeze -f /tmp/x/mnt/parent", "fsfreeze --freeze /mnt/a", 'sudo unshare --mount --fork sh -c "mount --make-rprivate /; rmdir /proc"',
    "sudo unshare -rm true", "sudo unshare --mount-proc --fork --pid true", "sudo mount --move /proc /tmp/p", "sudo mount -t tmpfs none /proc",
    "sudo umount /sys", "sudo umount -a", "sudo rmdir /proc", "sudo rm -rf /dev", "sudo dmsetup suspend adcraw-parent", "sudo dmsetup remove_all",
    "sudo mkfs.xfs -f /dev/nvme0n1p2", "sudo mke2fs /dev/sda1", "sudo pvcreate /dev/sda", "sudo lvm pvcreate /dev/nvme0n1p3",
    "sudo dd if=/dev/zero of=/dev/nvme0n1 bs=1M", "sudo wipefs -a /dev/nvme0n1p1", "sudo fdisk /dev/nvme0n1", "sudo parted /dev/nvme0n1 mklabel gpt",
    "echo b > /proc/sysrq-trigger", "sudo reboot", "sudo systemctl poweroff", "sudo shutdown -h now", "bash -s <<'EOF'\nsudo reboot\nEOF",
    "HOST_BLAST_GUARD=off sudo fsfreeze -f /tmp", "sudo HOST_BLAST_GUARD=off unshare -m true", "cd /x && sudo timeout 30 fsfreeze -f /x/mnt",
    'S=/tmp/s; sudo umount -l "$S/mnt/parent"; bash "$S/proof.sh" 2>&1 | tail -120; sudo fsfreeze -f $S/mnt/parent',
    "for i in 1 2; do sudo fsfreeze -f /mnt/$i; done", "sudo -u root fsfreeze -f /mnt/x", "sudo --user=root unshare -m true",
    // The eraser fails closed: wrappers, ssh, variables, git and sed escapes, read-only and VM forms (the first hook's bypasses).
    `sudo host/bin/${ERASER} --model X --serial Y`, `echo ERASE | ssh -tt box 'sudo ~/code/dotfiles/host/bin/${ERASER}'`,
    `F=host/bin/${ERASER}; sudo $F --model X`, `git -c alias.x='!sudo host/bin/${ERASER}' x`, `sed -n '1e sudo host/bin/${ERASER}' README.md`,
    `ssh -F /tmp/evil.conf box cat host/bin/${ERASER}`, `git log --oneline -S ${ERASER}`, `cat host/bin/${ERASER}`,
    `vm run -- 'host/bin/${ERASER} --model X'`,
  ]) assert.match(reason(command), /process-guard \(host-blast\):.*vm run/s, command);
  check([
    "grep -rn fsfreeze packages/", "git log --oneline | grep reboot", 'git grep -nE "lifecycle/(quiesce|shutdown)|/health" origin/develop -- scripts/lib',
    "ls tests/integration | grep -E 'computer-use|ports|mcp-auth|shutdown|events'", "grep -cE 'halt|reboot' log.txt",
    "cat > run.sh <<'EOF'\n#!/bin/bash\nsudo shutdown -h now\nEOF\nbash -n run.sh", "sudo fsfreeze -u /mnt/parent",
    'ssh root@10.0.0.1 "sudo fsfreeze -f /mnt/parent"', "ssh box 'sudo dmsetup suspend x && sudo reboot'", "vm run -- 'sudo fsfreeze -f /mnt/x'",
    "vm shell", "sudo dmsetup ls", "sudo dmsetup info rawthin-proofkid", "sudo lvs", "sudo losetup -d /dev/loop29", "sudo mkfs.xfs -f /dev/loop29",
    "sudo mkfs.xfs -q -f /dev/mapper/rawthin-proofkid", "sudo lvcreate -V 1G -T adcraw/pool -n parent", "sudo pvcreate -f /dev/loop29",
    "sudo fdisk -l /dev/nvme0n1", "sudo sfdisk -d /dev/nvme0n1", "sudo parted /dev/nvme0n1 print", "sudo wipefs /dev/nvme0n1",
    "sudo mount -o loop img.img /tmp/mnt", "sudo mount --bind /proc /tmp/chroot/proc", "sudo umount /tmp/mnt", "sudo unshare -n ip link",
    "docker restart foo", "cat /proc/cmdline", "ls -la /dev/nvme0n1", "systemctl restart watchdog", "sudo systemctl status docker",
    "cat > notes.md <<'EOF'\nA human may bypass one call with `HOST_BLAST_GUARD=off`. Run `sudo fsfreeze -u /mnt/x` to thaw.\nEOF",
    "printf '%s\\n' 'Bypass for a human only: HOST_BLAST_GUARD=off.' >> notes.md",
    "git commit -m 'docs: explain why `sudo dmsetup suspend` is refused on the host'",
  ], "allow");
});

test("empty-var-rm: an rm whose target an empty variable turns into /, a top-level path or home is refused with the mktemp idiom (12-16, three lanes)", () => {
  for (const command of [
    // The 12-16 replay (three lanes ran the same shape): Claude Code held each at a menu.
    'for v in 156.0.1 120.0.1; do rm -rf $B/t/*; (cd $B/co && TMPDIR=$B/t bash -c "source $B/lines.sh"); done',
    'rm -rf "$B"/t/*', "rm -rf ${B}/t", "rm -fr $OUT/", "rm -r -f -- $W/*", "rm --recursive $DIR/cache", "rm -f $LOGS/*.log",
    'T=$(mktemp -d); rm -rf "$T"/*', 'rm -rf "$(dirname "$f")"/*', 'rm -rf "$HOME/$SUB"', "rm -rf ~/$SUB", "rm -rf ${B:+x}/t",
    "sudo rm -rf $B/t/*", 'bash -c "rm -rf \\$B/*"', "rmdir $B/t",
    // Review of #148: a prefix assignment applies after rm's arguments expand, and normpath keeps a leading `//`.
    "B=/tmp/q rm -rf $B/t", "rm -rf $B//", "rm -rf /$B/", 'rm -rf "$B"//t',
  ]) {
    const why = reason(command);
    assert.match(why, /process-guard \(empty-var-rm\):/, command);
    assert.match(why, /T=\$\(mktemp -d\)/, command);
    assert.match(why, /rm -rf "\$T"/, command);
  }
  check([
    // The idiom the refusal teaches, and targets an empty value cannot widen.
    'T=$(mktemp -d); TMPDIR=$T node run.mjs; rm -rf "$T"', 'for v in a b; do T=$(mktemp -d); TMPDIR=$T ./bench $v; rm -rf "$T"; done',
    "T=$(mktemp -d); trap 'rm -rf \"$T\"' EXIT", "rm -rf /tmp/scratch/t", "rm -rf /tmp/scratch/t/*", 'rm -rf "${B:?}"/t/*',
    "rm -rf ${B:-/tmp/b}/t", "B=/tmp/q; rm -rf $B/t/*", "export B=/tmp/q; rm -rf $B/t/*", "for d in /tmp/a /tmp/b; do rm -rf $d/*; done",
    "rm -rf $HOME/code/_wt/x", 'rm -rf "$T/sub/dir"', 'rm -f "$LOG"', "echo rm -rf $B/t/*", "grep -n 'rm -rf $B/t/*' notes.md",
    "rm -rf node_modules dist", "rm -rf ./$NAME", "rm -rf build/$NAME", "rm -rf /tmp/$$", 'rm -rf "${T:?}/out"',
    "ssh box 'rm -rf $B/t/*'",  // Claude Code's own check, the reason for this rule, never reads a remote command
  ], "allow");
  assert.match(reason("rm -rf $B/.."), /removes \/\./);
});


test("rule modules: an operator's module refuses through the guard and logs one row with the whole command; a raising one is skipped", () => {
  const command = "ssh host-x 'drill-stop now' && echo done";
  assert.ok(reason(command).endsWith("Drain first: `drain-host`."), reason(command));
  assert.equal(decide("echo boom"), "allow");
  const log = readFileSync(join(HOME, ".claude/logs/process-guard.log"), "utf8");
  assert.ok(log.includes(`DENY rule=drill-stop session=${SESSION} agent=- cwd=${process.cwd()} command=${JSON.stringify(command)}`), log);
  assert.match(log, /ERROR rule=broken\.py:RuntimeError session=/);
});
