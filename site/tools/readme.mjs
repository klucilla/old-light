/**
 * Makes the pictures that represent the project elsewhere:
 *   site/public/og.jpg        the card people see when they share a link
 *   docs/media/hero.webp      the big moving picture at the top of the README
 *   docs/media/<scene>.webp   the grid, made from the videos `npm run capture` saved
 *   docs/media/help.webp      the search on the visitor's graphics card, filmed on the page as it happens
 * and the same in Portuguese, in docs/media/pt/. Only `open.webp`, the button, was drawn by hand.
 *
 * Start `npm run preview` first. The grid needs `npm run capture -- --no-pictures`, and once more with `--lang pt`.
 *
 *   node tools/readme.mjs [--port N]             everything, in both languages
 *   node tools/readme.mjs help --lang pt         one picture, one language
 *
 * The film of the search needs a real graphics card. Without one it stops with an error and leaves the old film alone.
 */
import { execFile } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { parseArgs, promisify } from 'node:util';
import { chromium } from '@playwright/test';

const run = promisify(execFile);
const { values, positionals } = parseArgs({ allowPositionals: true, options: { port: { type: 'string', default: '5170' }, lang: { type: 'string' } } });
const SCENES = ['planets', 'witness', 'stars', 'asteroids', 'worlds'];
const wanted = positionals.length ? positionals : ['hero', ...SCENES, 'help'];
const root = resolve(import.meta.dirname, '../..');
const captures = join(root, 'captures');
const media = (lang) => join(root, 'docs/media', lang === 'en' ? '' : lang);
mkdirSync(captures, { recursive: true });
const webp = (input, out, filter, quality) =>
  run('ffmpeg', ['-y', '-v', 'error', '-threads', '2', ...input, '-vf', filter, '-c:v', 'libwebp_anim', '-quality', String(quality), '-compression_level', '5', '-loop', '0', '-an', out]);
const frame = (folder, k) => join(folder, `${String(k).padStart(3, '0')}.jpg`);

async function hero(lang, frames) {
  const FPS = 12;
  const SECONDS = 8;
  const size = { width: 1200, height: 630 };
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    const page = await browser.newPage({ viewport: size });
    // The page runs on a clock we move by hand, so every frame is exact however slow the screenshot is
    await page.clock.install();
    await page.goto(`http://localhost:${values.port}/?lang=${lang}`);
    await page.waitForSelector('.hero[data-ready="true"]');
    // A film has no buttons to press. Without them the sentence stands alone under the name
    await page.addStyleTag({ content: ':root{--top:0px}.top,.grip,.do{display:none!important}.hero{--h:630px}.say{bottom:56px}' });
    await page.waitForTimeout(400);
    await page.clock.runFor(4500);
    const where = (k) => size.width * (0.5 + 0.34 * Math.sin((k / (FPS * SECONDS)) * Math.PI * 2));
    await page.mouse.move(where(0), 300);
    await page.mouse.down();
    for (let k = 0; k < FPS * SECONDS; k++) {
      await page.mouse.move(where(k), 300);
      await page.clock.runFor(1000 / FPS);
      await page.screenshot({ path: frame(frames, k), type: 'jpeg', quality: 95 });
    }
  } finally {
    await browser.close();
  }
  if (lang === 'en') await run('ffmpeg', ['-y', '-v', 'error', '-i', frame(frames, 0), '-q:v', '3', join(root, 'site/public/og.jpg')]);
  await webp(['-framerate', String(FPS), '-i', join(frames, '%03d.jpg')], join(media(lang), 'hero.webp'), 'scale=960:-1:flags=lanczos', 62);
}

async function scene(id, lang) {
  const [first] = JSON.parse(readFileSync(join(root, `site/src/scenes/${id}/content.json`), 'utf8')).examples;
  const tag = lang === 'en' ? '' : `-${lang}`;
  const clip = ['mp4', 'webm'].map((kind) => join(captures, `${id}-${first}${tag}-clip.${kind}`)).find(existsSync);
  if (!clip) throw new Error(`No video of ${id} in "${lang}". Run: npm run capture -- ${id} --lang ${lang} --no-pictures`);
  await webp(['-i', clip], join(media(lang), `${id}.webp`), 'fps=10,scale=360:-1:flags=lanczos', 55);
}

// The two sides use two typefaces, so the line breaks are ours
const QUESTION = { en: 'Can your graphics\ncard find it?', pt: 'A sua placa de vídeo\nconsegue achar?' };

/** Films the page while the visitor's own card searches, with the words of the other videos around the photo. */
async function help(lang, frames) {
  const FPS = 5, BEFORE = 2, LONGEST = 45;
  const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-unsafe-webgpu'] });
  let k = 0;
  try {
    // The size of the saved videos, before they are doubled: see CLIP in src/shared/clip.ts
    const page = await browser.newPage({ viewport: { width: 540, height: 675 } });
    await page.goto(`http://localhost:${values.port}/asteroids/?lang=${lang}`);
    await page.waitForSelector('.ex[data-ready="true"]');
    await page.addStyleTag({
      content: `:root{--top:0px!important}
        .top,.bar,.dots,.grip,.dial,.ex .txt,.help-stop{display:none!important}
        .ex{grid-template-rows:128px minmax(0,1fr) 84px!important}
        .film{position:absolute;inset:0;pointer-events:none;color:var(--silver);clip-path:inset(0 calc(100% - var(--p)*1%) 0 0)}
        .film.now{color:var(--white);clip-path:inset(0 0 0 calc(var(--p)*1%))}
        .film::before,.film::after{content:"";position:absolute;inset:0 0 auto;height:128px;background:var(--glass)}
        .film::after{inset:auto 0 0;height:84px}
        .film.now::before,.film.now::after{background:var(--night)}
        .film p{position:absolute;z-index:1;left:24px;margin:0;white-space:nowrap}
        .film .q{top:64px;translate:0 -50%;white-space:pre;font:700 35px/40px var(--antique)}
        .film .a{bottom:42px;font:700 21px/1.2 var(--antique)}
        .film .b{bottom:18px;font:400 17px/1.2 var(--antique)}
        .film.now .q{font:800 31px/40px var(--modern)}
        .film.now .a{font:800 19px/1.2 var(--modern)}
        .film.now .b{font:400 16px/1.2 var(--modern)}
        .ray{position:absolute;z-index:2;top:0;bottom:0;left:calc(var(--p)*1%);width:120px;margin-left:-60px;pointer-events:none;mix-blend-mode:screen;clip-path:polygon(0 0,100% 0,100% 128px,0 128px,0 calc(100% - 84px),100% calc(100% - 84px),100% 100%,0 100%);
          background:linear-gradient(90deg,rgba(255,238,200,0),rgba(255,238,200,.07) 28%,rgba(255,238,200,.3) 42%,rgba(255,238,200,.95) 48.8%,#fffdf4 49%,#fffdf4 51%,rgba(255,238,200,.95) 51.2%,rgba(255,238,200,.3) 58%,rgba(255,238,200,.07) 72%,rgba(255,238,200,0))}`,
    });
    await page.locator('.ex').first().evaluate((section, question) => {
      for (const side of ['film', 'film now', 'ray']) {
        const div = document.createElement('div');
        div.className = side;
        for (const [name, text] of side === 'ray' ? [] : [['q', question], ['a', 'Old light. New discoveries.'], ['b', 'oldlight.refute.science']]) {
          const p = document.createElement('p');
          p.className = name;
          p.textContent = text;
          div.append(p);
        }
        section.append(div);
      }
    }, QUESTION[lang]);
    const button = page.locator('.help').first(), idle = await button.textContent();
    // The story has added up every photo by now, and the light rests on the left
    await page.waitForTimeout(4500);
    const start = performance.now();
    const seconds = () => (performance.now() - start) / 1000;
    let phase = 'before', found = Infinity;
    for (;;) {
      if (seconds() > LONGEST) throw new Error('The search did not end in time');
      if (phase === 'before' && seconds() > BEFORE) {
        await button.dispatchEvent('click');
        phase = 'busy';
      } else if (phase === 'busy' && !(await page.locator('.help-stop').count())) {
        if ((await button.textContent()) === idle || (await button.getAttribute('aria-disabled')) === 'true') throw new Error(`No search was made: "${await button.textContent()}"`);
        phase = 'done';
        found = seconds();
      }
      // After the search the arrow visits every dot it found. The film ends when the light sweeps back to begin again
      if (seconds() > found + 2 && (await page.locator('.ex').first().evaluate((e) => Number(e.style.getPropertyValue('--p')))) > 22) break;
      await page.screenshot({ path: frame(frames, k), type: 'jpeg', quality: 95 });
      await page.waitForTimeout(Math.max(0, (++k / FPS - seconds()) * 1000));
    }
    console.log(`The card took ${(found - BEFORE).toFixed(1)} s`);
  } finally {
    await browser.close();
  }
  await webp(['-framerate', String(FPS), '-i', join(frames, '%03d.jpg')], join(media(lang), 'help.webp'), 'scale=360:-1:flags=lanczos,tpad=stop_mode=clone:stop_duration=1', 55);
}

const jobs = [], films = [];
for (const lang of values.lang ? [values.lang] : ['en', 'pt'])
  for (const name of wanted) {
    if (name !== 'hero' && name !== 'help' && !SCENES.includes(name)) throw new Error(`Unknown picture: ${name}`);
    const make = async () => {
      mkdirSync(media(lang), { recursive: true });
      const frames = mkdtempSync(join(captures, 'frames-'));
      try {
        await (name === 'hero' ? hero(lang, frames) : name === 'help' ? help(lang, frames) : scene(name, lang));
      } finally {
        rmSync(frames, { recursive: true, force: true });
      }
      const file = join(media(lang), `${name}.webp`);
      console.log(`${relative(root, file)}  ${Math.round(statSync(file).size / 1024)} KB`);
    };
    // The search runs in real time, so nothing else may be working while it is filmed
    (name === 'help' ? films : jobs).push(make);
  }
let failed = 0;
const attempt = (make) => make().catch((error) => (failed++, console.error(error.message)));
await Promise.all(jobs.map(attempt));
for (const film of films) await attempt(film);
process.exitCode = failed ? 1 : 0;
