import assert from "node:assert/strict";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { spawnSync } from "node:child_process";
import test from "node:test";

const pages = mkdtempSync(join(tmpdir(), "pages-"));
const env = { ...process.env, PAGE_AUTHOR_DIR: pages, CLAUDE_PID: "" };

// The page hook's own decision for a Write of `content` to a page.
const decide = (content, file = join(pages, "2026-12-07-page.html")) => {
  const script = "import json,sys; sys.path.insert(0, 'claude/hooks'); import page_author; " +
    "print(json.dumps(page_author.pre_tool_use(json.load(sys.stdin))))";
  const out = spawnSync("python3", ["-c", script], {
    input: JSON.stringify({ tool_name: "Write", tool_input: { file_path: file, content } }), encoding: "utf8", env,
  });
  assert.equal(out.status, 0, out.stderr);
  return JSON.parse(out.stdout);
};

const words = (n) => Array.from({ length: n }, (_, i) => `word${i % 7}`).join(" ");
const numbers = Array.from({ length: 12 }, (_, i) => `${100 + i} ms`).join(", ");
const prose = (paragraphs) => Array.from({ length: paragraphs }, () => `<p>${words(60)} ${numbers}</p>`).join("\n");
const chart = (height) => `<svg viewBox="0 0 760 ${height}" height="${height}"><rect/><rect/><rect/><line/><path/></svg>`;
const page = (body, head = "") => `<!doctype html><html><head><title>T</title>${head}</head><body>${body}</body></html>`;

test("refuses a page that is mostly prose and names its measured split", () => {
  const d = decide(page(`<h1>Speed</h1>${prose(12)}<table><tr><td>a</td></tr><tr><td>b</td></tr></table>`));
  assert.equal(d.permissionDecision, "deny");
  assert.match(d.permissionDecisionReason, /^page-split: This page measures text \d+%/);
  assert.match(d.permissionDecisionReason, /prose, over the 50% limit/);
  assert.match(d.permissionDecisionReason, /charts for \d+ numbers, under the 25% floor/);
});

test("passes a page whose charts hold at least half its height", () => {
  const d = decide(page(`<h1>Speed</h1>${prose(3)}${chart(320)}${chart(320)}`));
  assert.equal(d.permissionDecision, undefined, JSON.stringify(d));
});

test("refuses a page whose visuals are all tables when it carries numbers", () => {
  const rows = Array.from({ length: 30 }, (_, i) => `<tr><td>${i}</td><td>${i * 7} ms</td></tr>`).join("");
  const d = decide(page(`${prose(1)}<table>${rows}</table>`));
  assert.equal(d.permissionDecision, "deny");
  assert.match(d.permissionDecisionReason, /0% charts/);
});

test("measures a brief-kit page from its spec: drawn blocks are charts, text blocks are prose", () => {
  const spec = (blocks) => page(`<script id="brief" type="application/json">${JSON.stringify({
    title: "Speed", thesis: words(20), sections: [{ key: "a", title: "A", lede: words(15), blocks }],
  })}</script><script>render()</script>`);
  const bars = { type: "hbars", rows: Array.from({ length: 10 }, (_, i) => [`host-${i}`, 100 + i]) };
  const lines = { type: "lines", labels: ["a", "b"], series: [{ name: "p95", values: [1, 2] }] };
  assert.equal(decide(spec([bars, lines, { type: "text", html: `<p>${words(40)}</p>` }])).permissionDecision, undefined);
  const told = decide(spec([{ type: "text", html: `<p>${words(400)} ${numbers}</p>` }, { type: "callout", html: words(80) }]));
  assert.equal(told.permissionDecision, "deny");
});

test("measures an author's own picture in a brief as a chart or images, and the words set in it as prose", () => {
  const brief = (html) => page(`<script id="brief" type="application/json">${JSON.stringify({ thesis: "The answer.", sections: [{ title: "Path", blocks: [{ type: "picture", alt: "a", html }] }] })}</script>`);
  const measured = (html) => {
    const out = spawnSync("python3", ["-c", "import json,sys; sys.path.insert(0, 'claude/hooks'); import page_split; print(json.dumps(page_split.split(sys.stdin.read())['share']))"], { input: brief(html), encoding: "utf8" });
    assert.equal(out.status, 0, out.stderr);
    return JSON.parse(out.stdout);
  };
  assert.ok(measured(chart(300)).charts > 0.7);
  assert.ok(measured('<img src="data:image/png;base64,AA" height="300">').images > 0.7);
  assert.ok(measured(`<p>${words(400)}</p>`).text > 0.7);
  const bars = Array.from({ length: 20 }, (_, i) => `<div><span>Path ${i}</span><i style="width:${i}%"></i><b>${i} ms</b></div>`).join("");
  assert.ok(measured(bars).charts > 0.7, "bars drawn in HTML, each with its name and value");
});

test("passes a short note, a gallery of screenshots, and a page that declares itself prose", () => {
  assert.equal(decide(page(`<p>${words(40)}</p>`)).permissionDecision, undefined);
  const gallery = Array.from({ length: 4 }, (_, i) => `<img src="s${i}.png" height="400"><p>${numbers}</p>`).join("");
  assert.equal(decide(page(gallery)).permissionDecision, undefined);
  const letter = page(prose(12), '<meta name="page-prose" content="a letter to send as written">');
  assert.equal(decide(letter).permissionDecision, undefined);
});

test("holds the chart floor only for status and measure pages and pages that name no job", () => {
  const rows = Array.from({ length: 30 }, (_, i) => `<tr><td>${i}</td><td>${i * 7} ms</td></tr>`).join("");
  const body = `${prose(1)}<table>${rows}</table>`;
  const job = (name) => `<meta name="page-job" content="${name}">`;
  for (const name of ["pick", "show", "explain", "verify", "decide", "research"]) {
    assert.equal(decide(page(body, job(name))).permissionDecision, undefined, name);
  }
  for (const name of ["status", "Measure", "not-a-job"]) {
    const d = decide(page(body, job(name)));
    assert.equal(d.permissionDecision, "deny", name);
    assert.match(d.permissionDecisionReason, /under the 25% floor/);
  }
  assert.match(decide(page(body)).permissionDecisionReason, /names no job/);
  const told = decide(page(prose(12), job("explain")));
  assert.equal(told.permissionDecision, "deny", "every job keeps the prose ceiling");
  assert.match(told.permissionDecisionReason, /over the 50% limit/);
});

test("leaves files outside the pages directory alone", () => {
  assert.equal(decide(page(prose(12)), join(tmpdir(), "elsewhere.html")).permissionDecision, undefined);
});

test("the PreToolUse hook entry refuses the prose page through process_guard", () => {
  const out = spawnSync("python3", [resolve("claude/hooks/process_guard.py")], {
    input: JSON.stringify({ tool_name: "Write", tool_input: { file_path: join(pages, "p.html"), content: page(prose(12)) } }),
    encoding: "utf8", env,
  });
  assert.equal(out.status, 0, out.stderr);
  const spec = JSON.parse(out.stdout).hookSpecificOutput;
  assert.equal(spec.permissionDecision, "deny");
  assert.match(spec.permissionDecisionReason, /^page-split:/);
});
