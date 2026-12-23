// The page stamp through its real boundaries: the hook commands around a real shell command, the installed `open`, and the
// listener over HTTP, in a throwaway home. The system `open` and page-feedback-send are stand-ins: the first keeps the page
// as a browser would have loaded it, the second keeps each message. No live session is reached.
import assert from 'node:assert/strict'
import { spawn, spawnSync } from 'node:child_process'
import { appendFileSync, chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, symlinkSync, unlinkSync, utimesSync, writeFileSync } from 'node:fs'
import { createServer, connect } from 'node:net'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import test from 'node:test'

const HOOKS = resolve('claude/hooks')
const PAGE = '<!doctype html><html><head><title>T</title></head><body><h1>Result</h1></body></html>'
const SID = '11111111-aaaa-4aaa-8aaa-111111111111'
const BOX = /id="pa-send"/

const freePort = () => new Promise((done) => { const s = createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => done(port)) }) })

function executable(path, text) { writeFileSync(path, text); chmodSync(path, 0o755) }

// A home with one Claude session (this process), the hooks and tools of this checkout, and stand-ins for the system commands.
async function home({ listener = true, session = true, env = {} } = {}) {
  const root = mkdtempSync(join(tmpdir(), 'page-author-'))
  for (const d of ['.claude/sessions', '.claude/projects/p', 'bin', 'system', 'reviews', 'work', '.local/state/page-author/tokens']) mkdirSync(join(root, d), { recursive: true })
  symlinkSync(HOOKS, join(root, '.claude/hooks'))
  if (existsSync('claude/tools/open')) symlinkSync(resolve('claude/tools/open'), join(root, 'bin/open'))
  executable(join(root, 'system/open'), '#!/bin/sh\nfor a; do case $a in *.html) cp "$a" "$HOME/seen.html";; esac; done\nprintf "%s\\n" "$*" >> "$HOME/opened"\n')
  // The sender: takes the note, unless a test's $HOME/sender says otherwise.
  executable(join(root, 'system/page-feedback-send'), '#!/bin/sh\ntake() { m=$(cat); printf "== %s\\n%s\\n" "$1" "$m" >> "$HOME/sent"; }\n[ -e "$HOME/sender" ] && . "$HOME/sender"\ntake "$1"\n')
  if (session) writeFileSync(join(root, `.claude/sessions/${process.pid}.json`), JSON.stringify({ sessionId: SID, name: 'page writer', cwd: join(root, 'work') }))
  writeFileSync(join(root, '.claude/guard-config.json'), JSON.stringify({ page_author: { lane_env: 'LANE_FILE', reach: 'message-lane {lane} "..."' } }))
  const port = await freePort()
  const clean = Object.fromEntries(Object.entries(process.env).filter(([k]) => !/^(CLAUDE|CODEX|WARP|PAGE_|CHANGE_LEDGER)/.test(k)))
  const vars = { ...clean, HOME: root, PAGE_FEEDBACK_PORT: String(port), PAGE_FEEDBACK_UNIT_S: '0.1', ...(session ? { CLAUDE_PID: String(process.pid) } : {}), ...env,
    PATH: `${join(root, 'bin')}:${join(root, 'system')}:${process.env.PATH}` }
  const h = { root, port, vars, reviews: join(root, 'reviews') }
  h.read = (name) => (existsSync(join(root, name)) ? readFileSync(join(root, name), 'utf8') : '')
  h.rows = (name) => h.read(`.local/state/page-author/${name}.jsonl`).split('\n').filter(Boolean).map((l) => JSON.parse(l))
  h.hook = (command, payload) => {
    const r = spawnSync(command[0], command.slice(1), { input: JSON.stringify(payload), encoding: 'utf8', env: vars, cwd: join(root, 'work') })
    assert.equal(r.status, 0, r.stderr)
    return r.stdout.trim() ? JSON.parse(r.stdout) : {}
  }
  // One Bash call as a harness makes it: the hook before it, the command, the hook after it.
  h.call = (command, ledger = []) => {
    const payload = { session_id: SID, tool_name: 'Bash', tool_use_id: 't', cwd: join(root, 'work'), tool_input: { command } }
    const before = h.hook(['python3', join(HOOKS, 'process_guard.py')], { hook_event_name: 'PreToolUse', ...payload })
    assert.notEqual(before.hookSpecificOutput?.permissionDecision, 'deny', JSON.stringify(before))
    const r = spawnSync('bash', ['-c', command], { encoding: 'utf8', env: vars, cwd: join(root, 'work') })
    assert.equal(r.status, 0, r.stderr)
    h.hook(['bash', join(HOOKS, 'change-ledger.sh'), ...ledger], { hook_event_name: 'PostToolUse', ...payload, tool_response: { stdout: r.stdout, stderr: r.stderr } })
    return r
  }
  if (listener) {
    h.listener = spawn('python3', [join(HOOKS, 'page_feedback.py')], { env: vars, stdio: 'ignore' })
    test.after(() => h.listener.kill())
    for (let i = 0; i < 200; i++) {
      if (await new Promise((done) => { const s = connect(port, '127.0.0.1', () => { s.destroy(); done(true) }).on('error', () => done(false)) })) break
      await new Promise((done) => setTimeout(done, 50))
    }
  }
  h.until = async (what, holds) => {
    for (let i = 0; i < 400; i++) { const got = await holds(); if (got) return got; await new Promise((done) => setTimeout(done, 25)) }
    assert.fail(`never happened: ${what}\nsent: ${h.read('sent')}\ninbox: ${h.read('.local/state/page-author/inbox.jsonl')}`)
  }
  h.sends = () => h.read('sent').split('\n').filter((l) => l.startsWith('== ')).length
  h.transcript = (...entries) => appendFileSync(join(root, `.claude/projects/p/${SID}.jsonl`), entries.map((e) => `${JSON.stringify(e)}\n`).join(''))
  h.ends = () => unlinkSync(join(root, `.claude/sessions/${process.pid}.json`))
  h.starts = (sid) => spawnSync('python3', [join(HOOKS, 'page_feedback.py'), '--session-start'], { input: JSON.stringify({ cwd: join(root, 'work'), session_id: sid }), encoding: 'utf8', env: vars }).stdout
  h.token = (name) => JSON.parse(h.read(`reviews/${name}`).match(/const config = (\{.*?\})/)[1]).token
  h.post = async (body, headers = {}) => {
    const { request } = await import('node:http')
    const data = typeof body === 'string' ? body : JSON.stringify(body)
    return new Promise((done, fail) => {
      const r = request({ host: '127.0.0.1', port, path: '/feedback', method: 'POST', headers: { Origin: 'null', 'Content-Type': 'text/plain', 'Content-Length': Buffer.byteLength(data), ...headers } }, (answer) => {
        let text = ''; answer.on('data', (d) => { text += d }).on('end', () => done({ code: answer.statusCode, ...JSON.parse(text) }))
      }).on('error', fail)
      r.end(data)
    })
  }
  return h
}

test('a page written and opened in one call shows its author and box in that first tab', async () => {
  const h = await home()
  h.call(`printf '%s' '${PAGE}' > ~/reviews/a.html && open ~/reviews/a.html`)
  assert.match(h.read('seen.html'), BOX, 'the browser loaded the page without its box')
  assert.match(h.read('seen.html'), /Written by <b>page writer<\/b>/)
  assert.equal(h.read('opened').trim(), join(h.reviews, 'a.html'), 'open passes its arguments through')
})

test('a separator attached to the page name does not hide the page from the stamp', async () => {
  const h = await home()
  for (const [name, command] of [['b', 'open ~/reviews/b.html; sleep 0'], ['c', 'open ~/reviews/c.html&&true'], ['d', '(open -g ~/reviews/d.html)']]) {
    writeFileSync(join(h.reviews, `${name}.html`), PAGE)
    writeFileSync(join(h.root, 'seen.html'), '')
    h.call(command)
    assert.match(h.read('seen.html'), BOX, command)
  }
})

test('a page a script writes and nothing opens is stamped when its call ends; a page a call only reads is left alone', async () => {
  const h = await home()
  h.call(`OUT=~/reviews; printf '%s' '${PAGE}' > "$OUT/e.html"`)
  assert.match(h.read('reviews/e.html'), BOX)
  writeFileSync(join(h.root, 'work/build.sh'), `printf '%s' '${PAGE}' > ~/reviews/f.html; echo wrote ~/reviews/f.html\n`)
  h.call('sh build.sh')
  assert.match(h.read('reviews/f.html'), BOX, 'a script that prints the page it wrote')
  writeFileSync(join(h.reviews, 'old.html'), PAGE)
  utimesSync(join(h.reviews, 'old.html'), 1e9, 1e9)
  h.call('cat ~/reviews/old.html')
  assert.equal(h.read('reviews/old.html'), PAGE)
  writeFileSync(join(h.root, 'work/index.html'), PAGE)
  h.call('touch index.html && open index.html')
  assert.equal(h.read('work/index.html'), PAGE, 'a page outside the review folder is not ours to stamp')
})

test('a page built from the folder it is named after is stamped, though no call names its file', async () => {
  const h = await home()
  mkdirSync(join(h.reviews, 'soft-toy'))
  for (const [name, folder] of [['soft-toy', 'soft-toy'], ['soft-toy-notes', 'soft-toy']]) {
    writeFileSync(join(h.reviews, folder, 'build.sh'), `printf '%s' '${PAGE}' > ../${name}.html\n`)
    h.call(`cd ~/reviews/${folder} && sh build.sh`)
  }
  assert.match(h.read('reviews/soft-toy.html'), BOX)
  assert.equal(h.read('reviews/soft-toy-notes.html'), PAGE, 'a longer name is another page, perhaps another agent\'s')
  writeFileSync(join(h.reviews, 'toy.html'), PAGE)
  h.call('echo a toy; ls ~/reviews/soft-toy')
  assert.equal(h.read('reviews/toy.html'), PAGE, 'a word that happens to be a page\'s name is not its folder')
})

test('one stamp: a second pass changes nothing, and another agent\'s stamp stays', async () => {
  const h = await home()
  h.call(`printf '%s' '${PAGE}' > ~/reviews/g.html && open ~/reviews/g.html`)
  const first = h.read('reviews/g.html')
  h.call('open ~/reviews/g.html')
  assert.equal(h.read('reviews/g.html'), first)
  const theirs = first.replaceAll(SID, 'another-session').replace(BOX, '')
  writeFileSync(join(h.reviews, 'g.html'), theirs)
  h.call('open ~/reviews/g.html')
  assert.equal(h.read('reviews/g.html'), theirs)
})

test('an author no listener reaches is named with how to reach it, and gets no box', async () => {
  const lane = await home({ session: false, env: { LANE_FILE: '/state/north--charts.md', CODEX_THREAD_ID: 'c0dec0de-1' } })
  lane.call(`printf '%s' '${PAGE}' > ~/reviews/h.html`)
  assert.match(lane.read('reviews/h.html'), /Written by <b>north:charts<\/b>.*message-lane north:charts &quot;\.\.\.&quot;/)
  assert.doesNotMatch(lane.read('reviews/h.html'), BOX)
  const codex = await home({ session: false })
  codex.call(`printf '%s' '${PAGE}' > ~/reviews/i.html`, ['codex'])  // the hook payload names the thread
  assert.match(codex.read('reviews/i.html'), /Written by <b>Codex 11111111<\/b>.*codex resume 11111111-aaaa/)
  assert.doesNotMatch(codex.read('reviews/i.html'), BOX)
  const elsewhere = await home({ listener: false })
  elsewhere.call(`printf '%s' '${PAGE}' > ~/reviews/j.html`)
  assert.match(elsewhere.read('reviews/j.html'), /Written by <b>page writer<\/b>/)
  assert.doesNotMatch(elsewhere.read('reviews/j.html'), BOX, 'a machine without the listener shows no box')
  const nobody = await home({ session: false })
  nobody.call(`printf '%s' '${PAGE}' > ~/reviews/k.html`)
  assert.equal(nobody.read('reviews/k.html'), PAGE)
})

const stamped = async () => {
  const h = await home()
  h.call(`printf '%s' '${PAGE}' > ~/reviews/p.html`)
  return { h, token: h.token('p.html') }
}
const ASK = { decision: 'Renew the vendor, or run a "bake-off"', rec: 'Recommendation: run the bake-off.' }

test('an answer quotes its decision and recommendation, reaches the author once, and survives a reload', async () => {
  const { h, token } = await stamped()
  const first = await h.post({ token, ...ASK, answer: 'yes' })
  assert.equal(first.ok, true, first.message)
  await h.until('the answer is sent', () => h.sends() === 1)
  const sent = h.read('sent')
  assert.match(sent, new RegExp(`^== ${SID}\\n\\[page feedback [0-9a-f]{12}\\] .*p\\.html\\nThe owner answered this decision`))
  assert.ok(sent.includes(`Decision: "${ASK.decision}"\nRecommendation: "run the bake-off."\nAnswer: YES. Do what the recommendation says.`), sent)
  await h.post({ token, ...ASK, answer: 'yes' })
  await h.post({ token, ...ASK, answer: 'no', text: 'a second tab that had not seen the answer' })
  assert.equal(h.read('sent'), sent, 'one answer, one message')
  const kept = await h.post({ token, state: true })
  assert.deepEqual(kept.answers.map((a) => [a.decision, a.answer]), [[ASK.decision, 'yes']])
  await h.post({ token, ...ASK, answer: 'no', text: 'wait for the renewal quote', change: true })
  await h.until('the new answer is sent', () => h.sends() === 2)
  assert.match(h.read('sent').slice(sent.length), /Answer: NO, change it\.\nWords with it: "wait for the renewal quote"\nThis replaces the earlier answer: YES/)
  assert.equal((await h.post({ token, state: true })).answers[0].answer, 'no')
})

test('an answer whose author has ended says so, on a reload too, until the next session there takes it', async () => {
  const { h, token } = await stamped()
  h.ends()
  const told = await h.post({ token, ...ASK, answer: 'stop' })
  assert.deepEqual([told.ok, /^Saved\. page writer is not running, so the next session/.test(told.message)], [false, true], told.message)
  assert.match((await h.post({ token, state: true })).answers[0].message, /is not running/)
  await h.post({ token, ...ASK, answer: 'stop' })
  assert.equal(h.starts('later').split('Answer: STOP. Halt this work now').length, 2)
  const after = (await h.post({ token, state: true })).answers[0]
  assert.deepEqual([after.ok, /^Read by a later session/.test(after.message)], [true, true], after.message)
  assert.equal(h.starts('later still'), '', 'one session gets it')
  assert.equal(h.read('sent'), '')
})

const note = async (h, token) => (await h.post({ token, state: true })).notes[0]
const queued = (id) => ({ type: 'queue-operation', operation: 'enqueue', content: `[page feedback ${id}] p` })
const taken = (id) => ({ type: 'attachment', attachment: { type: 'queued_command', prompt: `[page feedback ${id}] p` } })

test('a note is saved at once, and sent again by itself while the sender hangs or cannot tell', async () => {
  const { h, token } = await stamped()
  writeFileSync(join(h.root, 'sender'), 'exec sleep 30\n')
  const begun = Date.now(), saved = await h.post({ token, text: 'too long' })
  assert.ok(Date.now() - begun < 3000 && saved.id && saved.at, 'the page waits for no sender')
  await h.until('a hung send is tried again', async () => /has not taken it in \d tries/.test((await note(h, token)).message))
  writeFileSync(join(h.root, 'sender'), 'cat > /dev/null; echo "could not read which sessions run" >&2; exit 75\n')
  assert.deepEqual([(await note(h, token)).ok, (await note(h, token)).sentAt], [true, null], 'it never says that the author is gone')
  unlinkSync(join(h.root, 'sender'))
  await h.until('it is delivered', async () => (await note(h, token)).sentAt)
  h.transcript(taken(saved.id))
  await h.until('it is read', async () => (await note(h, token)).readAt)
  assert.equal(h.sends(), 1)
})

test('a send cut off after a busy session took the note is not repeated, and the note reads as read only once it was', async () => {
  const { h, token } = await stamped()
  writeFileSync(join(h.root, 'sender'), 'take "$1"; exec sleep 30\n')
  const { id } = await h.post({ token, text: 'too long' })
  await h.until('the socket has it', () => h.sends() === 1)
  h.transcript(queued(id), { type: 'user', message: { content: [{ type: 'tool_result', content: `[page feedback ${id}]` }] } })
  await h.until('it shows as delivered', async () => (await note(h, token)).sentAt)
  await new Promise((done) => setTimeout(done, 800))
  assert.deepEqual([(await note(h, token)).readAt, /reads it when its step ends/.test((await note(h, token)).message)], [null, true])
  h.transcript(taken(id))
  await h.until('it is read', async () => (await note(h, token)).readAt)
  assert.equal(h.sends(), 1)
})

test('while a busy author has the note queued, the listener looks for the read at its shortest pause', async () => {
  const h = await home({ listener: false })
  const sent = { id: 'abc', sid: SID, name: 'page writer', cwd: '/', page: 'p', text: 't', auto: true, at: Date.now() / 1000, offset: 0, message: 'm', sentAt: 1, pid: process.pid }
  writeFileSync(join(h.root, '.local/state/page-author/inbox.jsonl'), `${JSON.stringify(sent)}\n`)
  h.transcript(queued('abc'))
  const log = join(h.root, `.claude/projects/p/${SID}.jsonl`)
  const code = `import json, sys; sys.path.insert(0, ${JSON.stringify(HOOKS)}); import page_feedback as f; pauses = []
def sleep(s):
    pauses.append(s)
    if len(pauses) == 6: open(${JSON.stringify(log)}, "a").write(${JSON.stringify(JSON.stringify(taken('abc')))} + "\\n")
f.time.sleep = sleep; f.carry("abc"); print(json.dumps(pauses))`
  const r = spawnSync('python3', ['-B', '-c', code], { encoding: 'utf8', env: h.vars })
  assert.deepEqual(JSON.parse(r.stdout || '[]'), Array(6).fill(0.1), r.stderr)
  assert.ok(h.rows('inbox')[0].readAt)
})

test('a session that ends before reading its note leaves it to the next one there, once', async () => {
  const { h, token } = await stamped()
  const { id } = await h.post({ token, text: 'too long' })
  await h.until('it is delivered', async () => (await note(h, token)).sentAt)
  h.transcript(queued(id))
  h.ends()
  await h.until('the page says so', async () => /is not running, so the next session/.test((await note(h, token)).message))
  assert.equal(h.starts('later').split('too long').length, 2)
  assert.equal(h.starts('later still'), '')
  assert.match((await note(h, token)).message, /^Read by a later session/)
  assert.equal(h.sends(), 1)
})

test('an author no send reaches gets its note on its next tool call, once, and a subagent never takes it', async () => {
  const { h, token } = await stamped()
  writeFileSync(join(h.root, 'sender'), 'cat > /dev/null; exit 75\n')
  await h.post({ token, text: 'too long' })
  const call = (more) => h.hook(['python3', join(HOOKS, 'process_guard.py')], { hook_event_name: 'PreToolUse', session_id: SID, tool_name: 'Bash', tool_use_id: 't', cwd: join(h.root, 'work'), tool_input: { command: 'true' }, ...more })
  assert.deepEqual(call({ agent_id: 'a1' }), {})
  const context = await h.until('no send is under way', () => call().hookSpecificOutput?.additionalContext)
  assert.match(context, /^\[page feedback [0-9a-f]{12}\] .*p\.html\ntoo long\n.*page-reply/)
  unlinkSync(join(h.root, 'sender'))
  assert.deepEqual(call(), {})
  assert.deepEqual(readdirSync(join(h.root, '.local/state/page-author/waiting')), [])
  await new Promise((done) => setTimeout(done, 1500))
  assert.equal(h.sends(), 0)
})

test('a reload shows each note with its times and the author\'s reply', async () => {
  const { h, token } = await stamped()
  const { id } = await h.post({ token, text: 'too long' })
  const said = spawnSync('sh', [resolve('claude/tools/page-reply'), id, 'Cut it', 'by half.'], { encoding: 'utf8', env: h.vars })
  assert.equal(said.status, 0, said.stderr)
  assert.notEqual(spawnSync('sh', [resolve('claude/tools/page-reply'), 'none', 'x'], { encoding: 'utf8', env: h.vars }).status, 0)
  const kept = await note(h, token)
  assert.deepEqual([kept.text, kept.replies.map((r) => r.text), kept.at <= kept.readAt, kept.readAt <= kept.replies[0].at], ['too long', ['Cut it by half.'], true, true])
  h.call(`printf '%s' '${PAGE}' > ~/reviews/p.html`)
  assert.equal((await note(h, h.token('p.html'))).id, id, 'the page written again still shows it')
})

test('an automated browser\'s click is not the owner\'s answer', async () => {
  const { h, token } = await stamped()
  await h.post({ token, ...ASK, answer: 'yes', auto: true })
  await h.post({ token, rating: 2, auto: true })
  await h.post({ token, text: 'typed by a test', auto: true })
  await h.until('both are sent', () => h.sends() === 2)
  assert.equal(h.read('sent').split("It is NOT the owner's answer").length, 3, 'its answer and its words are both marked')
  const seen = await h.post({ token, state: true })
  assert.deepEqual([seen.answers, seen.notes, seen.rating], [[], [], null], 'the owner still sees an open question')
})

test('a rating is one line with the page and session, and sends no message', async () => {
  const { h, token } = await stamped()
  for (const rating of [7, 7, 9]) assert.equal((await h.post({ token, rating })).ok, true)
  for (const rating of [0, 11, 7.5, '7', true]) assert.equal((await h.post({ token, rating })).ok, false, String(rating))
  assert.deepEqual(h.rows('ratings').map(({ at, page, ...r }) => ({ ...r, dated: /^\d{4}-\d\d-\d\dT[\d:]{8}Z$/.test(at), page: page.endsWith('/reviews/p.html') })),
    [7, 9].map((rating) => ({ session: SID, name: 'page writer', rating, auto: false, dated: true, page: true })))
  assert.equal((await h.post({ token, state: true })).rating, 9)
  assert.equal(h.read('sent'), '')
})

test('the listener takes nothing without a file page\'s origin, its own address, a minted token and at most 8 KB', async () => {
  const { h, token } = await stamped()
  const refused = [
    [{ token, ...ASK, answer: 'yes' }, { Origin: 'https://example.test' }], [{ token, rating: 5 }, { Host: 'example.test' }],
    [{ token: 'A'.repeat(24), ...ASK, answer: 'yes' }], [{ token: '../tokens/x', state: true }], [{ state: true }], ['[]'],
    [{ token, text: 'x'.repeat(8193) }],
  ]
  for (const [body, headers] of refused) assert.equal((await h.post(body, headers)).code, 403, JSON.stringify(body).slice(0, 80))
  assert.equal((await h.post({ token, ...ASK, answer: 'maybe' })).ok, false)
  assert.equal(h.read('sent'), '')
  assert.deepEqual([h.rows('answers'), h.rows('ratings')], [[], []])
  for (const name of readdirSync(join(h.root, '.local/state/page-author/tokens'))) assert.match(name, /^[\w-]{24}\.json$/)
})
