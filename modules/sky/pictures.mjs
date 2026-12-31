/**
 * The example with its names, as pictures: the invitation of the home page and the picture that goes with a link to /sky/, in the two languages.
 * The names are drawn by the same program as on the page, and the glass of the link by the one of all the other links, tools/daily/share.py.
 *
 *   node modules/sky/pictures.mjs [folder]        from the root, after `npm ci` in site/. Without a folder: site/public/data/sky/
 *
 * Look at the four before they go on air. It needs Chrome, and Python with Pillow through uv.
 */
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const SITE = resolve(import.meta.dirname, '../../site'), DATA = resolve(SITE, 'public/data/sky'), OUT = resolve(process.argv[2] ?? DATA);
const need = createRequire(resolve(SITE, 'package.json')), vite = await import(pathToFileURL(resolve(dirname(need.resolve('vite/package.json')), 'dist/node/index.js')).href);
const { chromium } = need('@playwright/test');

/** `cut`: left, top, width and height, in parts of the photo. `size`: the height of the letters. */
const SHOTS = {
  invite: { w: 900, h: 600, cut: [0.2, 0.03, 0.76, 0.743], size: 33 },
  link: { w: 726, h: 630, cut: [0.3, 0.04, 0.7, 0.891], size: 22 },
};

const { output } = [await vite.build({ configFile: false, root: SITE, logLevel: 'error', publicDir: false, build: { write: false, target: 'es2022', lib: { entry: resolve(SITE, 'src/scenes/sky/draw.ts'), formats: ['iife'], name: 'Draw' } } })].flat()[0];
const face = readFileSync(resolve(SITE, 'node_modules/@fontsource-variable/schibsted-grotesk/files/schibsted-grotesk-latin-wght-normal.woff2')).toString('base64');
const photo = readFileSync(resolve(DATA, 'example.webp')).toString('base64'), { lines, marks } = JSON.parse(readFileSync(resolve(DATA, 'example.json'), 'utf8'));
const work = mkdtempSync(resolve(import.meta.dirname, 'cache/pictures-')), browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome' });
try {
  const page = await browser.newPage();
  await page.setContent(`<style>@font-face{font-family:"Schibsted Grotesk Variable";font-weight:400 900;src:url(data:font/woff2;base64,${face})}</style>`);
  await page.addScriptTag({ content: output.find((o) => o.type === 'chunk').code });
  for (const lang of ['en', 'pt'])
    for (const [name, shot] of Object.entries(SHOTS)) {
      const [data, type] = await page.evaluate(async ({ photo, lines, marks, lang, w, h, cut: [x, y, dx, dy], size, type }) => {
        await Promise.all([600, 700].map((weight) => document.fonts.load(`${weight} 20px "Schibsted Grotesk Variable"`)));
        const im = new Image();
        im.src = `data:image/webp;base64,${photo}`;
        await im.decode();
        const c = Object.assign(document.createElement('canvas'), { width: w, height: h }), g = c.getContext('2d');
        g.imageSmoothingQuality = 'high';
        g.drawImage(im, x * im.width, y * im.height, dx * im.width, dy * im.height, 0, 0, w, h);
        // A small picture has room for the best known ones only
        const inside = marks.filter((m) => m.kind === 'figure' || m.rank < 46).map((m) => ({ ...m, x: (m.x - x) / dx, y: (m.y - y) / dy, r: m.r / dx })).filter((m) => m.x > 0.01 && m.x < 0.99 && m.y > 0.01 && m.y < 0.99);
        Draw.drawNames(g, w, h, lines.map(([a, b, c, d]) => [(a - x) / dx, (b - y) / dy, (c - x) / dx, (d - y) / dy]), inside, lang, size);
        return [c.toDataURL(type, 0.8).split(',')[1], type];
      }, { photo, lines, marks, lang, ...shot, type: name === 'invite' ? 'image/webp' : 'image/png' });
      writeFileSync(type === 'image/webp' ? resolve(OUT, `invite.${lang}.webp`) : resolve(work, `${lang}.png`), Buffer.from(data, 'base64'));
    }
  execFileSync('uv', ['run', '--project', import.meta.dirname, 'python', '-X', 'utf8', '-c', `
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import share
work, out = Path(sys.argv[2]), Path(sys.argv[3])
for lang, question, credit in (("en", "What sky is this? See the names of the stars in your photo", "7 photos of a phone, added up. The names were put by the page."), ("pt", "Que céu é este? Veja o nome das estrelas da sua foto", "7 fotos de um celular, somadas. Os nomes foram postos pela página.")):
    share.draw([work / f"{lang}.png"], question, credit, out / f"link.{lang}.jpg")
`, resolve(import.meta.dirname, '../../tools/daily'), work, OUT], { stdio: 'inherit' });
} finally {
  await browser.close();
  rmSync(work, { recursive: true });
}
