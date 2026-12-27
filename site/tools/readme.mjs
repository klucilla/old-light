/**
 * Makes the pictures that represent the project elsewhere:
 *   site/public/og.jpg        the card people see when they share a link
 *   docs/media/hero.webp      the big moving picture at the top of the README
 *   docs/media/<scene>.webp   the grid, made from the videos `npm run capture` saved
 *
 * Start `npm run preview` first, then `node tools/readme.mjs [--port N]`.
 */
import { execFile } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { parseArgs, promisify } from 'node:util';
import { chromium } from '@playwright/test';

const run = promisify(execFile);
const { values } = parseArgs({ options: { port: { type: 'string', default: '5170' } } });
const root = resolve(import.meta.dirname, '../..');
const media = join(root, 'docs/media');
const captures = join(root, 'captures');
mkdirSync(media, { recursive: true });
mkdirSync(captures, { recursive: true });
const frames = mkdtempSync(join(captures, 'frames-'));
const webp = (input, out, filter, quality) =>
  run('ffmpeg', ['-y', '-v', 'error', '-threads', '2', ...input, '-vf', filter, '-c:v', 'libwebp_anim', '-quality', String(quality), '-compression_level', '5', '-loop', '0', '-an', out]);

async function hero() {
  const FPS = 12;
  const SECONDS = 8;
  const size = { width: 1200, height: 630 };
  const browser = await chromium.launch({ channel: 'chrome' });
  const page = await browser.newPage({ viewport: size });
  // The page runs on a clock we move by hand, so every frame is exact however slow the screenshot is
  await page.clock.install();
  await page.goto(`http://localhost:${values.port}/?lang=en`);
  await page.waitForSelector('.hero[data-ready="true"]');
  await page.addStyleTag({ content: '.lang{visibility:hidden}' });
  await page.clock.runFor(4500);
  const where = (k) => size.width * (0.5 + 0.34 * Math.sin((k / (FPS * SECONDS)) * Math.PI * 2));
  await page.mouse.move(where(0), 300);
  await page.mouse.down();
  for (let k = 0; k < FPS * SECONDS; k++) {
    await page.mouse.move(where(k), 300);
    await page.clock.runFor(1000 / FPS);
    await page.screenshot({ path: join(frames, `${String(k).padStart(3, '0')}.jpg`), type: 'jpeg', quality: 95 });
  }
  await browser.close();
  await Promise.all([
    run('ffmpeg', ['-y', '-v', 'error', '-i', join(frames, '000.jpg'), '-q:v', '3', join(root, 'site/public/og.jpg')]),
    webp(['-framerate', String(FPS), '-i', join(frames, '%03d.jpg')], join(media, 'hero.webp'), 'scale=960:-1:flags=lanczos', 62),
  ]);
}

const scenes = ['planets', 'witness', 'stars', 'asteroids', 'worlds'].map(async (id) => {
  const [first] = JSON.parse(readFileSync(join(root, `site/src/scenes/${id}/content.json`), 'utf8')).examples;
  const clip = [`${id}-${first}-clip.mp4`, `${id}-${first}-clip.webm`].map((f) => join(captures, f)).find(existsSync);
  if (!clip) return console.error(`No video of ${id}. Run: npm run capture -- ${id}`);
  await webp(['-i', clip], join(media, `${id}.webp`), 'fps=10,scale=360:-1:flags=lanczos', 55);
});
try {
  await Promise.all([hero(), ...scenes]);
} finally {
  rmSync(frames, { recursive: true, force: true });
}
for (const f of ['hero', 'planets', 'witness', 'stars', 'asteroids', 'worlds']) {
  const file = join(media, `${f}.webp`);
  if (existsSync(file)) console.log(`${f}.webp  ${Math.round(statSync(file).size / 1024)} KB`);
}
console.log(`og.jpg  ${Math.round(statSync(join(root, 'site/public/og.jpg')).size / 1024)} KB`);
