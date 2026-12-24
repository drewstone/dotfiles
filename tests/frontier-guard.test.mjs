import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import test from "node:test";

const HOOK = resolve("claude/hooks/frontier_guard.py");
const reply = (model) => ({ type: "assistant", message: { model } });
const notice = { type: "system", subtype: "model_refusal_fallback", originalModel: "claude-opus-5-5", fallbackModel: "claude-opus-4-8", apiRefusalCategory: "bio" };

function run(rows, event) {
  const home = mkdtempSync(join(tmpdir(), "frontier-"));
  const transcript_path = join(home, "t.jsonl");
  writeFileSync(transcript_path, rows.map((r) => `${JSON.stringify(r)}\n`).join(""));
  const r = spawnSync("python3", [HOOK], { input: JSON.stringify({ hook_event_name: "PreToolUse", session_id: "s", transcript_path, ...event }), encoding: "utf8", env: { ...process.env, HOME: home } });
  assert.equal(r.status, 0, r.stderr);
  let log = "";
  try { log = readFileSync(join(home, ".local/state/agent-work/model-stops.jsonl"), "utf8"); } catch {}
  return { out: r.stdout ? JSON.parse(r.stdout) : null, log };
}

// The failure this holds: a session moved to an older model keeps writing code for hours and nobody sees it.
test("a session moved below the frontier is stopped, and one that was not is left alone", () => {
  const had = [reply("claude-opus-5-6")];
  for (const [name, rows, event, stops] of [
    ["flagged down to an older Opus", [...had, notice], { model: "claude-opus-4-8" }, true],
    ["moved with no notice", had, { model: "claude-opus-5" }, true],
    ["moved to a small model", had, { model: "claude-sonnet-5-6" }, true],
    ["started on 5.5, then flagged", [reply("claude-opus-5-5"), notice], { model: "claude-opus-4-8" }, true],
    ["model missing from the event", [...had, reply("claude-opus-5")], {}, true],
    ["a helper that fell to an older Opus", had, { model: "claude-opus-4-8", agent_id: "a1" }, true],
    ["on the frontier", [notice, ...had], { model: "claude-opus-5-6[1m]" }, false],
    ["put back on the frontier after a lower reply", [...had, reply("claude-haiku-5-5")], { model: "claude-opus-5-6" }, false],
    ["on a later model", had, { model: "claude-opus-6" }, false],
    ["a helper given a small model", had, { model: "claude-haiku-5-5", agent_id: "a1" }, false],
    ["started on a small model", [reply("claude-haiku-5-5")], { model: "claude-haiku-5-5" }, false],
  ]) {
    const { out, log } = run(rows, event);
    assert.equal(Boolean(out), stops, name);
    assert.equal(log.split("\n").length - 1, stops ? 1 : 0, name);
    if (stops) { assert.equal(out.continue, false, name); assert.equal(out.hookSpecificOutput.permissionDecision, "deny", name); }
    if (!event.agent_id) assert.equal(run(rows, { ...event, hook_event_name: "Stop" }).out?.continue, stops ? false : undefined, `${name}, answering without a tool`);
  }
});
