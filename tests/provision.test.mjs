import assert from "node:assert/strict";
import { test } from "node:test";
import { spawnSync } from "node:child_process";
import { accessSync, chmodSync, constants, lstatSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir, userInfo } from "node:os";
import { join, resolve } from "node:path";

// Offline checks for host/provision.sh and the files it installs.

const root = resolve(".");
function sh(cmd, args, opts = {}) {
  return spawnSync(cmd, args, { encoding: "utf8", ...opts });
}

function have(bin) {
  return sh("sh", ["-c", `command -v ${bin}`]).status === 0;
}

test("Codex fallback preserves a private config file", () => {
  const home = mkdtempSync(join(tmpdir(), "codex-fallback-"));
  try {
    const dir = join(home, ".codex");
    const cfg = join(dir, "config.toml");
    mkdirSync(dir);
    writeFileSync(cfg, 'model = "example"\n');
    chmodSync(cfg, 0o600);
    const result = sh("bash", ["-c", "umask 022; . host/provision/agents.sh; add_codex_fallback; codex_fallback_ok"], {
      env: { ...process.env, HOME: home },
    });
    assert.equal(result.status, 0, result.stderr);
    assert.equal(lstatSync(cfg).mode & 0o777, 0o600);
    assert.equal(readFileSync(cfg, "utf8"), 'project_doc_fallback_filenames = ["CLAUDE.md"]\nmodel = "example"\n');
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});

// A gate jail's /tmp is a tmpfs that refuses POSIX ACLs (setfacl: Invalid argument, dotfiles deploy check
// f603cec2a..7cdae67f6, 12-07). The fake home goes on the first folder whose filesystem takes one: the temp folder,
// the home, else the checkout. With none, the case has nothing to test and says so.
const aclCapableHome = (prefix) => {
  for (const dir of [tmpdir(), userInfo().homedir, process.cwd()]) {
    let home;
    try {
      accessSync(dir, constants.W_OK);
      home = mkdtempSync(join(dir, prefix));
      if (sh("setfacl", ["-m", "u:65534:r--", home]).status === 0) return home;
    } catch {}
    if (home) rmSync(home, { recursive: true, force: true });
  }
  return null;
};

test("Codex fallback removes an inherited named ACL", { skip: !have("setfacl") || !have("getfacl") }, (t) => {
  const home = aclCapableHome(".codex-fallback-acl-");
  if (!home) return t.skip("no writable folder here takes a POSIX ACL");
  try {
    const dir = join(home, ".codex");
    const cfg = join(dir, "config.toml");
    mkdirSync(dir);
    writeFileSync(cfg, 'model = "example"\n');
    chmodSync(cfg, 0o640);
    const set = sh("setfacl", ["-m", "d:u:65534:r--", dir]);
    assert.equal(set.status, 0, set.stderr);
    const result = sh("bash", ["-c", "umask 022; . host/provision/agents.sh; add_codex_fallback"], {
      env: { ...process.env, HOME: home },
    });
    assert.equal(result.status, 0, result.stderr);
    assert.equal(lstatSync(cfg).mode & 0o777, 0o600);
    const acl = sh("getfacl", ["-cpn", cfg]);
    assert.equal(acl.status, 0, acl.stderr);
    assert.doesNotMatch(acl.stdout, /^user:65534:/m);
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});

test("format-traces-drive needs a model and a serial, then root", () => {
  let r = sh("bash", ["host/bin/format-traces-drive"]);
  assert.equal(r.status, 2);
  r = sh("bash", ["host/bin/format-traces-drive", "--model", "M"]);
  assert.equal(r.status, 2);
  if (process.getuid() !== 0) {
    r = sh("bash", ["host/bin/format-traces-drive", "--model", "M", "--serial", "S"]);
    assert.equal(r.status, 1);
    assert.match(r.stderr, /run with sudo/);
  }
});

// sudo logs every command line to the journal and auth.log, so the passphrase
// may reach nmcli only on stdin.
test("the Wi-Fi passphrase never appears in a command line", () => {
  const dir = mkdtempSync(join(tmpdir(), "wifi-psk-"));
  const psk = " c:orrect \\\\horse 'battery' ";
  writeFileSync(join(dir, "psk"), psk + "\n");
  const script = `
    . host/provision/lib.sh
    . host/provision/wifi.sh
    PROVISION_MODE=apply
    as_root() { printf '%s\\n' "ARGV: $*" >>"${dir}/argv"; [ "$1 $2 $3" = "nmcli connection edit" ] && cat >>"${dir}/stdin"; return 0; }
    nmcli() { case "$*" in *"UUID,TYPE connection show"*) echo "u-1:802-11-wireless" ;; *"802-11-wireless.ssid"*) echo home ;; esac; }
    WIFI_SSID=home-new WIFI_PSK_FILE="${dir}/psk"
    wifi_add_profile
    WIFI_SSID=home
    nm_store_psk u-1
    REPLACE_PSK=1; wifi_replace_psk
  `;
  const r = sh("bash", ["-c", script]);
  assert.equal(r.status, 0, r.stderr);
  const argv = readFileSync(join(dir, "argv"), "utf8");
  assert.match(argv, /nmcli connection add type wifi/);
  assert.match(argv, /nmcli connection edit uuid u-1/);
  assert.ok(!argv.includes("orrect"), `passphrase in argv:\n${argv}`);
  const stdin = readFileSync(join(dir, "stdin"), "utf8");
  assert.ok(stdin.includes(`set 802-11-wireless-security.psk\n${psk}\nsave persistent\n`), stdin);
});

test("ssh counts as keys only when sshd's effective settings say so, not when the drop-in exists", () => {
  const dir = mkdtempSync(join(tmpdir(), "sshd-"));
  const stub = join(dir, "sshd");
  writeFileSync(stub, '#!/bin/sh\n[ "$1" = -G ] || exit 2\ncat "$(dirname "$0")/effective"\n');
  chmodSync(stub, 0o755);
  const script = `
    . host/provision/lib.sh
    . host/provision/tools.sh
    SSHD_BIN="${stub}" HOST_DIR=host SSHD_CONFIG="${dir}/sshd_config" SSHD_CONFIG_D="${dir}/sshd_config.d"
    mkdir -p "$SSHD_CONFIG_D"
    printf 'Include %s/*.conf\\nUsePAM yes\\n' "$SSHD_CONFIG_D" >"$SSHD_CONFIG"
    as_root() { [ "$1" = "${stub}" ] && echo "AS ROOT" >>"${dir}/calls"; "$@"; }
    root_file_is() { true; }
    printf 'usepam yes\\npasswordauthentication yes\\nkbdinteractiveauthentication no\\n' >"${dir}/effective"
    sshd_keys_only && echo "PASSWORDS COUNTED AS KEYS ONLY"
    printf 'passwordauthentication no\\nkbdinteractiveauthentication no\\npubkeyauthentication no\\n' >"${dir}/effective"
    sshd_keys_only && echo "KEY LOGIN OFF COUNTED AS KEYS ONLY"
    printf 'passwordauthentication no\\nkbdinteractiveauthentication no\\npubkeyauthentication yes\\n' >"${dir}/effective"
    sshd_keys_only && echo "keys only"
    printf 'Match User me\\n  PasswordAuthentication=yes\\n' >"$SSHD_CONFIG_D/20-match.conf"
    sshd_keys_only || echo "a Match block allows passwords"
    printf 'Match User me\\n  KbdInteractiveAuthentication "Yes"\\n' >"$SSHD_CONFIG_D/20-match.conf"
    sshd_keys_only || echo "a quoted value counts too"
    printf 'Match User me\\n  PasswordAuthentication "no"\\n' >"$SSHD_CONFIG_D/20-match.conf"
    sshd_keys_only && echo "a Match block that says no is fine"
    printf 'Match Address 10.0.0.0/8\\n  PubkeyAuthentication no\\n' >"$SSHD_CONFIG_D/20-match.conf"
    sshd_keys_only || echo "a Match block that turns key login off counts"
    rm "$SSHD_CONFIG_D/20-match.conf"
    printf 'Include /etc/ssh/local/*.cfg\\n' >"$SSHD_CONFIG_D/30-include.conf"
    sshd_keys_only || echo "an Include the run does not read"
    rm "$SSHD_CONFIG_D/30-include.conf"
    sshd_keys_only && echo "the drop-in Include is fine"
    printf 'Match User me\\nInclude %s/*.conf\\n' "$SSHD_CONFIG_D" >"$SSHD_CONFIG"
    printf 'PasswordAuthentication yes\\n' >"$SSHD_CONFIG_D/40-match-include.conf"
    sshd_keys_only || echo "an allowed Include inside Match is unverified"
    rm "$SSHD_CONFIG_D/40-match-include.conf"
    root_file_is() { false; }
    sshd_keys_only || echo "no drop-in"
  `;
  const r = sh("bash", ["-c", script]);
  assert.equal(r.status, 0, r.stderr);
  assert.equal(r.stdout, "keys only\na Match block allows passwords\na quoted value counts too\na Match block that says no is fine\na Match block that turns key login off counts\nan Include the run does not read\nthe drop-in Include is fine\nan allowed Include inside Match is unverified\nno drop-in\n");
  // A drop-in can be root-only, so sshd -G runs as root.
  assert.equal(readFileSync(join(dir, "calls"), "utf8"), "AS ROOT\n".repeat(10));
});
// Trust fixtures need a durable parent even when the checkout and HOME are temporary.
// A fake home for the trust tests. claude-trust.py drops any folder under /tmp or /var/tmp,
// so the fake home cannot live there, and a gate jail mounts the real home read-only.
// The first writable folder outside those roots holds it: the home, else the checkout.
const TEMPORARY_ROOTS = ["/tmp", "/private/tmp", "/var/tmp", "/private/var/tmp"];
const trustFixtureHome = (prefix) => {
  for (const dir of [userInfo().homedir, process.cwd()]) {
    try {
      accessSync(dir, constants.W_OK);
      const real = realpathSync(dir);
      if (TEMPORARY_ROOTS.some((root) => real === root || real.startsWith(`${root}/`))) continue;
      return mkdtempSync(join(dir, prefix));
    } catch {}
  }
  throw new Error("no writable folder outside /tmp for a trust test's fake home");
};

test("Claude install and provisioning remove temporary trust without losing other settings", () => {
  const home = trustFixtureHome(".claude-trust-test-");
  const claudeDir = join(home, ".claude");
  mkdirSync(claudeDir);
  mkdirSync(join(home, "code"));
  const local = join(claudeDir, "settings.local.json");
  const global = join(home, ".claude.json");
  try {
    writeFileSync(local, JSON.stringify({ trustedDirectories: [home, "/tmp", "/private/tmp", join(home, "code")], theme: "dark" }));
    writeFileSync(global, JSON.stringify({ projects: { "/tmp": { hasTrustDialogAccepted: true, history: 1 }, [join(home, "code")]: { hasTrustDialogAccepted: true } }, other: 42 }));
    const install = sh("bash", ["claude/install.sh"], { env: { ...process.env, HOME: home, PATH: "/usr/bin:/bin" } });
    assert.equal(install.status, 0, install.stderr);
    assert.deepEqual(JSON.parse(readFileSync(local, "utf8")), { trustedDirectories: [home, join(home, "code")], theme: "dark" });
    writeFileSync(local, JSON.stringify({ trustedDirectories: [home, "/tmp"], theme: "dark" }));
    const script = `
      . host/provision/agents.sh
      DOTFILES="$PWD"
      claude_running() { return 1; }
      claude_local_trust_ok && echo "unsafe local trust passed"
      sanitize_claude_local_trust
      claude_local_trust_ok && echo "safe local trust passed"
      claude_trust_ok && echo "unsafe trust passed"
      add_claude_trust
      claude_trust_ok && echo "safe trust passed"
      CLAUDE_TRUST_DIRS=/tmp
      add_claude_trust && echo "unsafe request passed"
      true
    `;
    const provision = sh("bash", ["-c", script], { env: { ...process.env, HOME: home } });
    assert.equal(provision.status, 0, provision.stderr);
    assert.doesNotMatch(provision.stdout, /unsafe local trust passed|unsafe trust passed|unsafe request passed/);
    assert.match(provision.stdout, /safe local trust passed/);
    assert.match(provision.stdout, /safe trust passed/);
    assert.deepEqual(JSON.parse(readFileSync(local, "utf8")), { trustedDirectories: [home], theme: "dark" });
    const config = JSON.parse(readFileSync(global, "utf8"));
    assert.equal(config.projects["/tmp"].hasTrustDialogAccepted, undefined);
    assert.equal(config.projects["/tmp"].history, 1);
    assert.equal(config.other, 42);
    writeFileSync(global, JSON.stringify({ other: 42 }));
    const fresh = sh("bash", ["-c", '. host/provision/agents.sh; DOTFILES="$PWD"; claude_running() { return 1; }; add_claude_trust; claude_trust_ok'], { env: { ...process.env, HOME: home } });
    assert.equal(fresh.status, 0, fresh.stderr);
    assert.equal(JSON.parse(readFileSync(global, "utf8")).projects[join(home, "code")].hasTrustDialogAccepted, true);
  } finally {
    rmSync(home, { recursive: true, force: true });
  }
});

test("a commented-out authorized key does not hide the ssh-copy-id step", () => {
  const home = mkdtempSync(join(tmpdir(), "authkeys-"));
  // Hermetic perms: a group-writable umask (agent shells run 002) would otherwise
  // make the home directory and ~/.ssh group-writable and fail StrictModes
  // before the assertions run.
  chmodSync(home, 0o700);
  mkdirSync(join(home, ".ssh"));
  chmodSync(join(home, ".ssh"), 0o700);
  const keys = join(home, ".ssh/authorized_keys");
  const script = `
    . host/provision/lib.sh
    . host/provision/tools.sh
    USER="$(id -un)"
    HOME="${home}"
    ssh_key_authorized && echo active
    true
  `;
  writeFileSync(keys, "# ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIexample old-laptop\n");
  chmodSync(keys, 0o600);
  assert.equal(sh("bash", ["-c", script]).stdout, "");
  writeFileSync(keys, 'from="10.0.0.0/8" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIexample mac\n');
  assert.equal(sh("bash", ["-c", script]).stdout, "active\n");
  // StrictModes: sshd ignores the file when it or ~/.ssh is writable by others.
  chmodSync(keys, 0o666);
  assert.equal(sh("bash", ["-c", script]).stdout, "", "a world-writable authorized_keys");
  chmodSync(keys, 0o600);
  chmodSync(join(home, ".ssh"), 0o775);
  assert.equal(sh("bash", ["-c", script]).stdout, "", "a group-writable ~/.ssh");
  chmodSync(join(home, ".ssh"), 0o700);
  assert.equal(sh("bash", ["-c", script]).stdout, "active\n");
});
