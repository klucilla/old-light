/**
 * One still picture of each fixed example and of "Adopt an asteroid", in the two languages. The robot puts the question beside it, and that is
 * the picture that goes with a link (tools/daily/share.py). It also takes the picture of the site itself, `public/og.pt.jpg`. Run it after you add or change an example, and look at what it made:
 *
 *   npm run stills -- [stars [mira]] [--port 5170]
 *
 * Files go to `site/stills/`. Start `npm run preview` first.
 */
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { chromium } from '@playwright/test';

const { values, positionals: [only, example] } = parseArgs({ allowPositionals: true, options: { port: { type: 'string', default: '5170' } } });
const SIZE = { width: 726, height: 630 }; // what the question leaves free
const out = resolve(import.meta.dirname, '../stills');
const base = `http://localhost:${values.port}/`;
const examples = async (id) => JSON.parse(await readFile(resolve(import.meta.dirname, `../src/scenes/${id}/content.json`), 'utf8')).examples;

/** The name of the file, where to look, the element and the language. */
const jobs = [];
for (const id of ['planets', 'witness', 'stars', 'asteroids', 'worlds'])
  if (!only || only === id) for (const name of await examples(id)) if (!example || example === name) for (const lang of ['en', 'pt']) jobs.push([`${id}/${name}.${lang}`, `${id}/#${name}`, `#${name}`, lang]);
if (!only || only === 'adopt') for (const lang of ['en', 'pt']) jobs.push([`adopt.${lang}`, '#adopt', '#adopt', lang]);

if (!only || only === 'og') for (const lang of ['en', 'pt']) jobs.push([`og.${lang}`, '', '.hero', lang]);

const browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome', args: ['--enable-unsafe-webgpu'] });
const one = async ([name, path, section, lang]) => {
  const og = section === '.hero';
  const context = await browser.newContext({ viewport: og ? { width: 1200, height: 630 } : { width: SIZE.width, height: 1000 }, reducedMotion: 'reduce' });
  const page = await context.newPage();
  page.on('pageerror', (e) => console.error(`${name}: ${e.message}`));
  await page.addInitScript((lang) => localStorage.setItem('old-light-lang', lang), lang);
  await page.route('**/daily/deck/*.json', (r) => r.abort()); // only the examples
  await page.goto(base + path);
  // The scene takes the size of the picture, and the words and buttons over it go away
  await page.addStyleTag({ content: og ? ':root{--top:0px}.top,.grip,.do,.share{display:none!important}.hero{--h:630px}.say{bottom:56px}' : `${section} .stage{height:${SIZE.height}px!important;aspect-ratio:auto!important;width:${SIZE.width}px!important;margin:0!important}
.card{margin:0!important}.grip,.note,.dial,.top,.bar,.share{display:none!important}` });
  await page.locator(section).evaluate((e) => e.scrollIntoView({ behavior: 'instant' }));
  await page.waitForSelector(`${section}[data-ready="true"]`, { timeout: 20_000 });
  await page.waitForTimeout(2500);
  if (og) {
    await page.screenshot({ path: resolve(out, `../public/${name}.jpg`), type: 'jpeg', quality: 88 });
    return context.close();
  }
  const png = (await page.locator(`${section} .stage`).screenshot()).toString('base64');
  // WebP without a new tool: the browser itself writes it
  const webp = await page.evaluate(async (png) => {
    const img = new Image();
    img.src = `data:image/png;base64,${png}`;
    await img.decode();
    const c = Object.assign(document.createElement('canvas'), { width: img.width, height: img.height });
    c.getContext('2d').drawImage(img, 0, 0);
    return c.toDataURL('image/webp', 0.9).split(',')[1];
  }, png);
  const file = resolve(out, `${name}.webp`);
  await mkdir(resolve(file, '..'), { recursive: true });
  await writeFile(file, Buffer.from(webp, 'base64'));
  console.log(`${name}: ${Math.round((webp.length * 3) / 4000)} kB`);
  await context.close();
};
const line = async () => {
  for (let job; (job = jobs.shift()); ) await one(job).catch((e) => console.error(`${job[0]}: ${e.message.split('\n')[0]}`));
};
await Promise.all([line(), line(), line(), line()]);
await browser.close();
