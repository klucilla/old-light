/** Two weeks of a visitor on the real pages, with the clock of the page moved by hand: does a story that was seen come back?
 *
 *    node tools/fortnight.mjs <few|all> <folder for the pictures> <first day> [port]
 *
 * `few` sees three stories a day, `all` sees every one. It needs a build with the real stories, and `npm run preview`. The first day
 * is the day of that build, because the calendar in it has two weeks. It stops with 1 when something came back.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from '@playwright/test';
const [who, out, first, port = '5170'] = process.argv.slice(2);
const PROJECTS = ['planets', 'witness', 'stars', 'asteroids', 'worlds'], DAYS = 14;
mkdirSync(out, { recursive: true });
const day = (i) => new Date(Date.parse(`${first}T15:00:00Z`) + i * 864e5);
const browser = await chromium.launch({ channel: 'chrome' });
const told = {}, wrong = [];
for (const p of PROJECTS) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: 'pt-BR' });
  const page = await context.newPage();
  page.on('pageerror', (e) => wrong.push(`${p}: ${e.message}`));
  const at = () => page.evaluate(() => { const { top } = document.querySelector('.parade').getBoundingClientRect(); return [...document.querySelectorAll('.parade>*')].find((s) => Math.abs(s.getBoundingClientRect().top - top) < 2)?.id ?? ''; });
  const before = new Set(); told[p] = [];
  for (let i = 0; i < DAYS; i++) {
    await page.clock.setFixedTime(day(i));
    await page.goto(`http://localhost:${port}/${p}/`);
    await page.waitForSelector('.ex[data-ready="true"]');
    const ids = await page.locator('.parade>*').evaluateAll((all) => all.map((x) => x.id));
    const opening = await at(), today = [];
    const question = await page.evaluate((id) => document.getElementById(id)?.querySelector('h1,h2,.phrase')?.innerText ?? '', opening);
    const ofDay = await page.evaluate((id) => document.getElementById(id)?.querySelector('.of-day')?.innerText ?? '', opening);
    await page.waitForTimeout(250);
    await page.screenshot({ path: `${out}/${p}-${String(i).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 80 });
    const many = who === 'all' ? ids.length : 3;
    let id = opening;
    for (let k = 0; k < many && id && id !== 'end'; k++) {
      today.push(id);
      await page.waitForTimeout(1500); // a story counts as seen after 1.2 seconds on the screen, so nobody may run
      const n = ids.indexOf(id);
      await page.keyboard.press('ArrowDown');
      for (let t = 0; t < 60 && (await at()) !== ids[n + 1]; t++) await page.waitForTimeout(50);
      id = await at();
      if (id !== ids[n + 1]) { wrong.push(`${p} day ${i}: stuck after ${ids[n]}`); break; }
    }
    const end = id === 'end' ? await page.evaluate(() => document.querySelector('.score h2')?.innerText ?? '') : '';
    for (const x of today) { if (before.has(x)) wrong.push(`${p} day ${i}: ${x} came back`); before.add(x); }
    if (ids[0] !== opening) wrong.push(`${p} day ${i}: opened at ${opening}, not at the first`);
    told[p].push({ day: day(i).toISOString().slice(0, 10), opening, question, ofDay, inDeck: ids.length - 1, saw: today.length, end });
  }
  console.log(p, 'saw', before.size, 'in deck each day', told[p].map((x) => x.inDeck).join(' '), '|', told[p].at(-1).end);
  await context.close();
}
writeFileSync(`${out}/told.json`, JSON.stringify(told, null, 1));
console.log(wrong.length ? wrong.join('\n') : 'nothing came back, no error in the page');
await browser.close();
process.exitCode = wrong.length ? 1 : 0;
