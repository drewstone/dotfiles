// The stamp's first line: what became of the change this page shows. page_state.py tells it through the listener; where no
// listener answers, the page stays as it is.
(async () => {
  const config = __CONFIG__
  try {
    const body = JSON.stringify({ token: config.token, pulls: true })
    const told = await (await fetch(config.url, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body })).json()
    if (!told.said) return
    const line = document.createElement('div')
    line.id = 'pa-state'
    line.dataset.state = told.state
    line.append(told.url ? Object.assign(document.createElement('a'), { href: told.url, textContent: told.said }) : told.said)
    document.getElementById('page-author').prepend(line)
  } catch {}
})()
