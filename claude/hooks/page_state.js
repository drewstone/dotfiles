// The stamp's first line: what became of the change this page shows. page_state.py tells it through the listener, when the page
// is opened and each time the reader comes back to it. An answer that takes more than a second is announced; where no listener
// answers, the page stays as it is.
(() => {
  const config = __CONFIG__
  const line = Object.assign(document.createElement('div'), { id: 'pa-state' })
  const show = (said, state, url) => {
    line.dataset.state = state
    line.replaceChildren(url ? Object.assign(document.createElement('a'), { href: url, textContent: said }) : said)
    if (!line.isConnected) document.getElementById('page-author').prepend(line)
  }
  const tell = async () => {
    if (document.hidden) return
    const wait = setTimeout(() => {
      if (config.count && !line.isConnected) show(`Reading the state of ${config.count} change${config.count > 1 ? 's' : ''}…`, 'reading')
    }, 1000)
    try {
      const body = JSON.stringify({ token: config.token, pulls: true })
      const told = await (await fetch(config.url, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body, signal: AbortSignal.timeout(60000) })).json()
      if (told.said) show(told.said, told.state, told.url)
    } catch {}
    clearTimeout(wait)
    if (line.dataset.state === 'reading') line.remove()
  }
  document.addEventListener('visibilitychange', tell)
  tell()
})()
