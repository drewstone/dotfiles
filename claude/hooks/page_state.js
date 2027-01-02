// The stamp's first line: what became of the change this page shows. page_state.py tells it through the listener, when the page
// is opened and each time the reader comes back to it; where no listener answers, the page stays as it is.
(() => {
  const config = __CONFIG__
  const line = Object.assign(document.createElement('div'), { id: 'pa-state' })
  const tell = async () => {
    if (document.hidden) return
    try {
      const body = JSON.stringify({ token: config.token, pulls: true })
      const told = await (await fetch(config.url, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body })).json()
      if (!told.said) return
      line.dataset.state = told.state
      line.replaceChildren(told.url ? Object.assign(document.createElement('a'), { href: told.url, textContent: told.said }) : told.said)
      if (!line.isConnected) document.getElementById('page-author').prepend(line)
    } catch {}
  }
  document.addEventListener('visibilitychange', tell)
  tell()
})()
