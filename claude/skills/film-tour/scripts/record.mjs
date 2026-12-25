// Records the real product: sharp frames from the browser itself, a visible pointer, typing at a person's pace,
// and marks that say which seconds to keep. Nothing on the page is changed except the added pointer.
//
//   import { open } from "./record.mjs"; const r = await open("bill", { phone: true, cookie });   // cookie: a signed-in session, "a=b; c=d"
//   await r.page.goto(r.origin + "/bills/7"); await r.page.getByText("Total").waitFor();         // load everything first
//   await r.roll(); r.mark("bill"); await r.wait(1500); await r.press(r.page.getByRole("button", { name: "Approve" }));
//   r.mark("approved"); await r.wait(3000); await r.cut();                                       // frames land in takes/bill
//
// Run it in the folder that holds tour.json. playwright-core 1.59 or later (page.screencast).
import { chromium } from "playwright-core"; import { appendFileSync, mkdirSync, readFileSync, writeFileSync, rmSync } from "node:fs";
const tour = JSON.parse(readFileSync("tour.json", "utf8")), origin = tour.origin, ink = tour.brand.paper;
const wait = ms => new Promise(done => setTimeout(done, ms)), ease = k => k < .5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2;
export async function open(name, { phone = false, cookie, scale = 2, size } = {}) {
  const dir = `takes/${name}`; rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
  const viewport = size ?? (phone ? { width: tour.phone[0], height: tour.phone[1] } : { width: 1280, height: 800 });
  const browser = await chromium.launch({ args: ["--hide-scrollbars", `--force-device-scale-factor=${scale}`, "--force-color-profile=srgb"] });
  const context = await browser.newContext({ viewport, deviceScaleFactor: scale, isMobile: phone, hasTouch: phone, locale: tour.locale ?? "en-US", timezoneId: tour.timezone ?? "America/Los_Angeles" });
  if (cookie) await context.addCookies(cookie.split(/;\s*/).filter(Boolean).map(x => { const i = x.indexOf("="); return { name: x.slice(0, i), value: x.slice(i + 1), domain: new URL(origin).hostname, path: "/", secure: true, httpOnly: true }; }));
  await context.addInitScript(([phone, ink]) => {
    const put = () => { if (!document.body || document.getElementById("rec-pointer")) return; const e = document.createElement("div"); e.id = "rec-pointer"; e.setAttribute("aria-hidden", "true");
      e.style.cssText = "position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;transform:translate(-200px,-200px);transition:opacity .2s";
      // Styles are set one by one: some pages refuse inline styles written as HTML.
      if (phone) { const dot = document.createElement("div"); Object.assign(dot.style, { width: "34px", height: "34px", margin: "-17px", borderRadius: "50%", background: ink + "4d", border: "2px solid rgba(255,255,255,.9)", boxShadow: "0 2px 10px rgba(0,0,0,.25)" }); e.append(dot); }
      else { e.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4 2l15.5 11.2-6.9 1.1L9 21z" fill="' + ink + '" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>'; Object.assign(e.firstElementChild.style, { margin: "-3px", filter: "drop-shadow(0 2px 3px rgba(0,0,0,.35))" }); }
      document.body.append(e); const at = window.__at; if (at) e.style.transform = `translate(${at[0]}px,${at[1]}px)`; };
    window.__move = (x, y, down) => { window.__at = [x, y]; put(); const e = document.getElementById("rec-pointer"); if (e) { e.style.transform = `translate(${x}px,${y}px)`; e.firstElementChild.style.scale = down ? ".8" : "1"; } };
    new MutationObserver(put).observe(document, { childList: true, subtree: true });
  }, [phone, ink]);
  const page = await context.newPage(), frames = [], marks = []; let n = 0, live = false, start = 0, at = [viewport.width * .6, viewport.height * .75];
  const now = () => (Date.now() - start) / 1000;
  const onFrame = ({ data, timestamp }) => { if (!live) return; const file = `${String(++n).padStart(5, "0")}.jpg`, t = Math.max(0, timestamp - start); writeFileSync(`${dir}/${file}`, data); frames.push(t); appendFileSync(`${dir}/frames.jsonl`, JSON.stringify({ f: file, t }) + "\n"); };
  const self = {
    page, context, dir, marks, origin,
    async roll() { await page.evaluate(([x, y]) => window.__move(x, y), at); start = Date.now(); live = true; await page.screencast.start({ size: { width: viewport.width * scale, height: viewport.height * scale }, quality: 95, fps: 30, onFrame }); },
    mark(what) { marks.push({ what, t: now() }); console.log(now().toFixed(1), what); },
    async move(x, y, ms = 550) { const [a, b] = at, steps = Math.round(ms / 16); for (let i = 1; i <= steps; i++) { const k = ease(i / steps); await page.evaluate(([x, y]) => window.__move(x, y), [a + (x - a) * k, b + (y - b) * k]).catch(() => {}); await wait(12); } at = [x, y]; if (!phone) await page.mouse.move(x, y); },
    async press(target, { hold = 160, dx = .5, dy = .5 } = {}) { const box = await target.boundingBox(); if (!box) throw new Error("not on screen: " + target); const x = box.x + box.width * dx, y = box.y + box.height * dy; await self.move(x, y); await page.evaluate(([x, y]) => window.__move(x, y, true), [x, y]); await wait(hold); if (phone) await page.touchscreen.tap(x, y); else await page.mouse.click(x, y); await page.evaluate(([x, y]) => window.__move(x, y), [x, y]).catch(() => {}); },
    async type(text, pace = 42) { for (const [i, c] of [...text].entries()) { await page.keyboard.type(c); await wait(pace * (c === " " ? 1.6 : .7 + (i * 7919 % 10) / 14)); } },
    async scroll(by, ms = 900, inside) { const steps = Math.round(ms / 16); let done = 0; for (let i = 1; i <= steps; i++) { const go = by * ease(i / steps); await page.evaluate(([d, s]) => (s ? document.querySelector(s) : document.scrollingElement).scrollBy({ top: d, behavior: "instant" }), [go - done, inside]); done = go; await wait(12); } },
    wait, now,
    async cut() { live = false; const end = now(); await page.screencast.stop(); await browser.close(); writeFileSync(`${dir}/take.json`, JSON.stringify({ name, viewport, scale, end, marks }, null, 1)); console.log(name, frames.length, "frames", end.toFixed(1) + "s", (frames.length / end).toFixed(1), "a second"); },
  };
  return self;
}
