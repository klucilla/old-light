/**
 * Takes the pictures a pull request needs: computer, phone and the saved video of each scene.
 *
 *   npm run capture -- planets                 one module, from the local preview server
 *   npm run capture -- home worlds --no-clip   pictures only
 *   npm run capture -- --live                  everything, from the published site
 *
 * Start `npm run preview -- --port <yours>` first and pass `--port <yours>` here too.
 * Files go to `captures/`, which git ignores. Open them and look before you ask for a merge.
 */
import { execFile } from 'node:child_process';
import { mkdir, stat } from 'node:fs/promises';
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
    wait: { type: 'string', default: '4.2' },
  },
});
const ALL = ['home', 'planets', 'witness', 'stars', 'asteroids', 'worlds'];
const ids = positionals.length ? positionals : ALL;
const base = values.live ? 'https://klucilla.github.io/old-light/' : `http://localhost:${values.port}/old-light/`;
const out = resolve(import.meta.dirname, '../../captures');
await mkdir(out, { recursive: true });

const SCREENS = {
  computer: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 },
  phone: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
};
const browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome', args: ['--enable-unsafe-webgpu'] });

async function open(id, screen) {
  const context = await browser.newContext({ ...SCREENS[screen], acceptDownloads: true });
  const page = await context.newPage();
  page.on('pageerror', (e) => console.error(`${id} ${screen}: ${e.message}`));
  page.on('console', (m) => m.type() === 'error' && console.error(`${id} ${screen}: ${m.text()}`));
  await page.goto(`${base}${id === 'home' ? '' : `${id}/`}?lang=${values.lang}`);
  await page.waitForSelector(id === 'home' ? '.hero[data-ready="true"]' : '.solo[data-ready="true"]');
  return { context, page };
}
async function picture(id, screen) {
  const { context, page } = await open(id, screen);
  await page.waitForTimeout(Number(values.wait) * 1000);
  const file = resolve(out, `${id}-${screen}.png`);
  await page.screenshot({ path: file });
  await context.close();
  return file;
}
async function clip(id) {
  const { context, page } = await open(id, 'computer');
  const saved = page.waitForEvent('download', { timeout: 90_000 });
  await page.locator('.layer.old [data-action="clip"]').dispatchEvent('click');
  const download = await saved;
  const file = resolve(out, `${id}-clip${download.suggestedFilename().match(/\.\w+$/)[0]}`);
  await download.saveAs(file);
  await context.close();
  // GitHub shows a GIF inside a pull request, but not a video file
  const gif = file.replace(/\.\w+$/, '.gif');
  await run('ffmpeg', ['-y', '-v', 'error', '-threads', '2', '-i', file, '-vf', 'fps=12,scale=400:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', gif]);
  return [file, gif];
}

const jobs = ids.flatMap((id) => [
  () => picture(id, 'computer'),
  () => picture(id, 'phone'),
  ...(id === 'home' || values['no-clip'] ? [] : [() => clip(id)]),
]);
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
