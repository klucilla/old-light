/**
 * "What sky is this?" in one file, to try it on a phone without a server and without a door open at home.
 *
 *   cd site && npm run build && node ../modules/sky/onefile.mjs C:/some/folder/que-ceu-e-este.html
 *
 * The program, the lists of stars, the example and the letters go inside. The file asks for nothing: its first lines
 * forbid the browser to talk to any address, and that holds for the worker too. Unlike the site, it says at the end of
 * "How do we know?" how long the last photo took, because that is what the test is for. Write it outside the repository.
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const SITE = resolve(import.meta.dirname, '../../site'), OUT = process.argv[2], PAGE = resolve(SITE, 'dist/sky/index.html');
if (!OUT || !existsSync(PAGE)) throw new Error('First `npm run build` in site/, then: node modules/sky/onefile.mjs <file.html>');
const vite = await import(pathToFileURL(resolve(dirname(createRequire(resolve(SITE, 'package.json')).resolve('vite/package.json')), 'dist/node/index.js')).href);
const inHtml = (js) => js.replace(/<\/(script)/gi, '<\\/$1').replace(/<!--/g, '<\\!--');

/** The lists, as text. `fetch` finds them here and nowhere else, in the page and in the worker. */
const files = Object.fromEntries(['sky/example.webp', 'sky/example.json', 'sky/stars.bin', 'sky/names.json', 'sky/things.json', 'adopt/sky.json'].map((f) => [f, readFileSync(resolve(SITE, 'public/data', f)).toString('base64')]));
const inside = `var FILES=self.FILES||{};self.fetch=function(u){var k=String(u).split('data/').pop(),b=FILES[k];
if(!b)return Promise.reject(new TypeError('not in this file: '+k));
return Promise.resolve(new Response(Uint8Array.from(atob(b),function(c){return c.charCodeAt(0)})))};`;

/** One program in one piece, without imports. */
async function pack(entry, plugins = []) {
  const { output } = [await vite.build({ configFile: false, root: SITE, base: './', logLevel: 'error', plugins, define: { 'import.meta.env.VITE_SKY_TIME': '"1"' }, publicDir: false, build: { write: false, target: 'es2022', assetsInlineLimit: 1e9, cssCodeSplit: false, modulePreload: false, rolldownOptions: { input: resolve(SITE, entry), output: { format: 'iife', codeSplitting: false } } } })].flat()[0];
  const js = output.filter((o) => o.type === 'chunk');
  if (js.length !== 1) throw new Error(`${entry} came out in ${js.length} pieces`);
  return js[0].code;
}
const worker = await pack('src/scenes/sky/worker.ts');
const NEW = "new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' })";
const page = await pack('src/scenes/sky/page.ts', [{ name: 'worker-inside', enforce: 'pre', transform: (code, id) => {
  if (!id.replace(/\\/g, '/').endsWith('scenes/sky/page.ts')) return null;
  if (!code.includes(NEW)) throw new Error('page.ts starts its worker in another way now');
  return code.replace(NEW, 'self.inside()');
} }]);

let html = readFileSync(PAGE, 'utf8');
/** The style of the built page, in its order, with the letters inside. */
const dist = (address) => readFileSync(resolve(dirname(PAGE), '..', `.${address}`));
const css = [...html.matchAll(/<link rel="stylesheet"[^>]*href="([^"]+)"/g)].map((m) => dist(m[1]).toString('utf8')).join('\n')
  .replace(/url\(["']?(\/assets\/[^"')]+\.woff2)["']?\)/g, (_, f) => `url(data:font/woff2;base64,${dist(f).toString('base64')})`);
if (!css.includes('font/woff2') || /url\(["']?[^"'d#]/.test(css)) throw new Error('The style asks for a file that is not inside');
html = html.replace(/<link rel="(preload|modulepreload|stylesheet|canonical|icon)"[^>]*>\s*/g, '').replace(/<script type="module"[^>]*><\/script>\s*/, '').replace(/<meta (property|name)="(og|twitter):[^>]*>\s*/g, '')
  .replace(/<meta http-equiv="Content-Security-Policy"[^>]*>/, () => `<meta name="robots" content="noindex">\n<style>${css.replace(/<\//g, "<\\/")}</style>`)
  // First of all, before any program: nothing may be asked of any address
  .replace(/<head>\s*/, `<head>\n<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' blob:; worker-src blob:; style-src 'unsafe-inline'; img-src blob: data:; font-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'">\n`)
  .replace(/href="\/(?!\/)/g, 'href="https://oldlight.refute.science/').replace(/ data-image="[^"]*"/g, '');
const run = `self.FILES=${JSON.stringify(files)};${inside}
self.inside=function(){return new Worker(URL.createObjectURL(new Blob(['var FILES='+JSON.stringify(FILES)+';',${JSON.stringify(inside + worker)}],{type:'text/javascript'})))};
${page}`;
html = html.replace('</body>', () => `<script>${inHtml(run)}</script>\n</body>`);
const left = html.replace(/<script>[\s\S]*?<\/script>/g, '').match(/\b(?:src|href)="(?!https:\/\/|data:)[^"]*"/g);
if (left) throw new Error(`Still asks for: ${left.join(' ')}`);
writeFileSync(OUT, html);
console.log(OUT, `${(Buffer.byteLength(html) / 1e6).toFixed(1)} MB`);
