/**
 * Takes the pictures a pull request needs: computer, phone and the saved video of each example.
 *
 *   npm run capture -- planets                    one page: every example, "How do we know?" and the last screen
 *   npm run capture -- planets --example kepler   one example only
 *   npm run capture -- home worlds --no-clip      pictures only
 *   npm run capture -- --live                     everything, from the published site
 *
 * Start `npm run preview -- --port <yours>` first and pass `--port <yours>` here too.
 * Files go to `captures/`, which git ignores. Open them and look before you ask for a merge.
 */
import { execFile } from 'node:child_process';
import { mkdir, readFile, stat } from 'node:fs/promises';
import { resolve } from 'node:path';
import { parseArgs, promisify } from 'node:util';
import { chromium } from '@playwright/test';

const run = promisify(execFile);
const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    port: { type: 'string', default: '5170' },
    live: { type: 'boolean', default: false },
    lang: { type: 'string', default: 'en' },
    'no-clip': { type: 'boolean', default: false },
    example: { type: 'string' },
    wait: { type: 'string', default: '4.2' },
  },
});
const ALL = ['home', 'planets', 'witness', 'stars', 'asteroids', 'worlds'];
const ids = positionals.length ? positionals : ALL;
const base = values.live ? 'https://oldlight.refute.science/' : `http://localhost:${values.port}/`;
const out = resolve(import.meta.dirname, '../../captures');
await mkdir(out, { recursive: true });

const SCREENS = {
  computer: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 },
  phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
};
const browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome', args: ['--enable-unsafe-webgpu'] });

const examplesOf = async (id) => JSON.parse(await readFile(resolve(import.meta.dirname, `../src/scenes/${id}/content.json`), 'utf8')).examples;

/** Opens a page at one of its screens. `ready` is what has to be drawn before the picture. */
async function open(path, ready, screen) {
  const context = await browser.newContext({ ...SCREENS[screen], acceptDownloads: true });
  const page = await context.newPage();
  page.on('pageerror', (e) => console.error(`${path} ${screen}: ${e.message}`));
  page.on('console', (m) => m.type() === 'error' && console.error(`${path} ${screen}: ${m.text()}`));
  await page.goto(`${base}${path.replace(/(#|$)/, `?lang=${values.lang}$1`)}`);
  await page.waitForSelector(ready);
  return { context, page };
}
async function picture(name, path, ready, screen, prepare) {
  const { context, page } = await open(path, ready, screen);
  await prepare?.(page);
  await page.waitForTimeout(Number(values.wait) * 1000);
  const file = resolve(out, `${name}-${screen}.png`);
  await page.screenshot({ path: file });
  await context.close();
  return file;
}
async function clip(name, path, ready, example) {
  const { context, page } = await open(path, ready, 'computer');
  const saved = page.waitForEvent('download', { timeout: 90_000 });
  await page.locator(`#${example} [data-action="clip"]`).dispatchEvent('click');
  const download = await saved;
  const file = resolve(out, `${name}-clip${download.suggestedFilename().match(/\.\w+$/)[0]}`);
  await download.saveAs(file);
  await context.close();
  // GitHub shows a GIF inside a pull request, but not a video file
  const gif = file.replace(/\.\w+$/, '.gif');
  await run('ffmpeg', ['-y', '-v', 'error', '-threads', '2', '-i', file, '-vf', 'fps=12,scale=400:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', gif]);
  return [file, gif];
}

const both = (name, path, ready, prepare) => ['computer', 'phone'].map((screen) => () => picture(name, path, ready, screen, prepare));
const jobs = [];
for (const id of ids) {
  if (id === 'home') {
    jobs.push(...both('home', '', '.hero[data-ready="true"]'));
    const cards = async (page) => {
      await page.locator('.cards').evaluate((e) => scrollTo({ top: e.offsetTop, behavior: 'instant' }));
      await page.waitForFunction(() => document.querySelectorAll('.card[data-ready="true"]').length > 2);
    };
    jobs.push(...both('home-cards', '', '.hero[data-ready="true"]', cards));
    continue;
  }
  const all = await examplesOf(id);
  for (const example of values.example ? [values.example] : all) {
    const path = `${id}/#${example}`, ready = `#${example}[data-ready="true"]`, name = `${id}-${example}`;
    jobs.push(...both(name, path, ready));
    if (!values['no-clip']) jobs.push(() => clip(name, path, ready, example));
  }
  if (values.example) continue;
  const first = `#${all[0]}`;
  jobs.push(...both(`${id}-how`, `${id}/`, `${first}[data-ready="true"]`, (page) => page.locator(`${first} .layer.old [data-action="how"]`).dispatchEvent('click')));
  jobs.push(...both(`${id}-end`, `${id}/#end`, '.end .card[data-ready="true"]'));
}
let failed = 0;
await Promise.all(
  Array.from({ length: 4 }, async () => {
    for (let job = jobs.shift(); job; job = jobs.shift()) {
      try {
        for (const file of [await job()].flat()) console.log(`${file}  ${Math.round((await stat(file)).size / 1024)} KB`);
      } catch (error) {
        failed++;
        console.error(error.message);
      }
    }
  }),
);
await browser.close();
process.exitCode = failed ? 1 : 0;
