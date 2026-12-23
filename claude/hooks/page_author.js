// The stamp's controls: the feedback box, the 1 to 10 rating, and an answer on every element that carries data-decision
// (its title), data-rec (its recommendation) and data-state: "doing" for reversible work under way, else "needs-yes".
// page_feedback.py keeps each answer, so a reload shows it and a second click sends nothing. Nothing here runs on a timer.
(() => {
  const config = __CONFIG__
  const byId = (id) => document.getElementById(id)
  const make = (tag, cls, text, parent) => { const n = document.createElement(tag); n.className = cls; n.textContent = text; parent.append(n); return n }
  const post = async (body) => {
    const data = JSON.stringify({ token: config.token, auto: navigator.webdriver === true, ...body })
    if (new TextEncoder().encode(data).length > 8192) return { ok: false, message: 'Not sent: over the 8 KB limit. Shorten it.' }
    try {
      return await (await fetch(config.url, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: data })).json()
    } catch (error) {
      return { ok: false, message: `Not delivered: no feedback listener on ${new URL(config.url).host} (${error.message}).` }
    }
  }

  const send = byId('pa-send'), text = byId('pa-text'), status = byId('pa-status')
  send.onclick = async () => {
    send.disabled = true
    status.textContent = 'Sending'
    const reply = await post({ text: text.value })
    status.textContent = reply.message
    if (reply.ok) text.value = ''
    send.disabled = false
  }

  const scores = [...document.querySelectorAll('#pa-rate button')]
  const rated = (reply) => {
    byId('pa-rated').textContent = reply.message
    if (reply.rating) scores.forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.score) === reply.rating)))
  }
  scores.forEach((b) => { b.onclick = async () => rated(await post({ rating: Number(b.dataset.score) })) })

  const answers = new Map(), drafts = new Map()  // by decision and recommendation: the listener's row, and words not sent yet
  const keyOf = (decision, rec) => JSON.stringify([decision, rec])
  const SAID = { yes: 'You said yes', no: 'You said no, change it', stop: 'You said stop' }
  const show = (node, change) => {
    const decision = node.dataset.decision.trim(), rec = (node.dataset.rec || '').trim(), key = keyOf(decision, rec)
    node.querySelector('.pa-decide')?.remove()
    const box = make('div', 'pa-decide', '', node), given = answers.get(key)
    if (given && !change) {
      const row = make('div', 'pa-row', '', box)
      make('b', given.ok ? '' : 'pa-miss', SAID[given.answer] + (given.text ? `: ${given.text}` : ''), row)
      make('span', '', given.message, row).setAttribute('role', 'status')
      make('button', 'pa-link', 'Change my answer', row).onclick = () => show(node, true)
      return
    }
    const doing = node.dataset.state === 'doing'
    make('p', 'pa-note', doing ? 'I am doing this now. Press Stop to halt it.' : 'This waits for your yes.', box)
    const row = make('div', 'pa-row', '', box)
    const first = make('button', doing ? 'pa-stop' : 'pa-yes', doing ? 'Stop' : 'Yes', row)
    const words = make('textarea', '', '', row)
    Object.assign(words, { rows: 1, maxLength: 3000, placeholder: 'What to change' })
    words.setAttribute('aria-label', `What to change: ${decision}`)
    words.value = drafts.get(key) || ''
    words.oninput = () => drafts.set(key, words.value)
    const second = make('button', '', 'No / change it', row), told = make('span', '', '', row)
    told.setAttribute('role', 'status')
    const answer = async (choice) => {
      first.disabled = second.disabled = true
      told.textContent = 'Sending'
      const reply = await post({ decision, rec, answer: choice, text: words.value, change: Boolean(change) })
      if (reply.answer) { answers.set(key, reply); drafts.delete(key); decisions(); return }
      told.textContent = reply.message  // nothing was kept, so it can be sent again
      first.disabled = second.disabled = false
    }
    first.onclick = () => answer(doing ? 'stop' : 'yes')
    second.onclick = () => answer('no')
  }
  const decisions = () => document.querySelectorAll('[data-decision]').forEach((node) => show(node))

  document.addEventListener('page-drawn', decisions)  // the brief kit draws its panels again when the width changes
  const start = async () => {
    decisions()
    const kept = await post({ state: true })
    for (const row of kept.answers || []) answers.set(keyOf(row.decision, row.rec), row)
    if (kept.rating) rated({ rating: kept.rating, message: `You rated it ${kept.rating}/10.` })
    if (answers.size) decisions()
  }
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', start) : start()
})()
