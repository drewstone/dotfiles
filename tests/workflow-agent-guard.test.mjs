// SendMessage to an agent a running Workflow owns starts a second copy writing the same tree; one that has ended can be resumed.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import test from "node:test";

test("workflow-agent-guard: refuses a message to a running workflow agent, from the lead and from an agent; an ended one passes", () => {
  const project = mkdtempSync(join(tmpdir(), "workflow-agent-"));
  const run = join(project, "s1/subagents/workflows/w1");
  mkdirSync(run, { recursive: true });
  const target = join(run, "agent-a1b2.jsonl");
  const ask = (to, transcript_path = join(project, "s1.jsonl")) => spawnSync(resolve("claude/hooks/workflow-agent-guard.py"), {
    input: JSON.stringify({ tool_name: "SendMessage", tool_input: { to }, transcript_path }), encoding: "utf8" }).stdout;
  const working = JSON.stringify({ type: "assistant", message: { stop_reason: "tool_use" } });
  writeFileSync(target, `${working}\n`);
  assert.match(ask("a1b2"), /"deny"/);
  assert.match(ask("a1b2", join(run, "agent-a9.jsonl")), /"deny"/);
  assert.equal(ask("a77"), "");
  assert.equal(ask("lead"), "");
  for (const ended of [{ type: "assistant", message: { stop_reason: "end_turn" } }, { type: "user", toolEndsTurn: true },
    { type: "assistant", isApiErrorMessage: true, message: { stop_reason: "stop_sequence" } },
    { type: "user", message: { content: [{ type: "text", text: "[Request interrupted by user]" }] } }]) {
    writeFileSync(target, `${working}\n${JSON.stringify(ended)}\n`);
    assert.equal(ask("a1b2"), "", JSON.stringify(ended));
  }
});
