// Draws the film's caption cards from tour.json, wide and tall, with a hole where the phone shows. Writes cards/<kind>-<n>.png.
import { chromium } from "playwright-core"; import { mkdirSync, readFileSync } from "node:fs";
const { film, brand, shapes } = JSON.parse(readFileSync("tour.json", "utf8")), face = brand.font ? readFileSync(brand.font).toString("base64") : ""; mkdirSync("cards", { recursive: true });
const escape = text => text.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
const browser = await chromium.launch();
for (const [kind, { frame: [W, H], phone: [x, y, w, h], round: r, words: [left, top, width, height, size] }] of Object.entries(shapes)) {
  // A phone that runs off the bottom keeps square corners there.
  const page = await browser.newPage({ viewport: { width: W, height: H } }), foot = y + h >= H ? `V${H}h${-w}V${y + r}` : `v${h - 2 * r}a${r} ${r} 0 0 1 ${-r} ${r}h${2 * r - w}a${r} ${r} 0 0 1 ${-r} ${-r}V${y + r}`;
  const hole = `M0 0H${W}V${H}H0Z M${x + r} ${y}h${w - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}${foot}a${r} ${r} 0 0 1 ${r} ${-r}Z`;
  for (const [i, { say }] of film.entries()) {
    await page.setContent(`<style>${face && `@font-face{font-family:F;src:url(data:font/woff2;base64,${face});font-weight:100 900}`}body{margin:0;background:none}svg{position:absolute;inset:0}p{position:absolute;left:${left}px;top:${top}px;width:${width}px;height:${height}px;margin:0;display:flex;align-items:center;font:650 ${size}px/1.1 F,system-ui,sans-serif;letter-spacing:-.025em;color:${brand.ink};text-wrap:balance}</style><svg width="${W}" height="${H}"><path fill-rule="evenodd" fill="${brand.paper}" d="${hole}"/></svg><p><span>${escape(say)}</span></p>`);
    await page.evaluate(() => document.fonts.ready); await page.screenshot({ path: `cards/${kind}-${i}.png`, omitBackground: true });
  }
}
await browser.close();
