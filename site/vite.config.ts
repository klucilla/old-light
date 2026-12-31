import { resolve } from 'node:path';
import type { Plugin } from 'vite';
import { defineConfig } from 'vitest/config';
import { MODULES, pages } from './pages.ts';

const root = import.meta.dirname;

/** The three fonts of the words under a picture. Asked for at once, because the words decide how tall the picture is. */
const FONTS = [/old-standard-tt-latin-700/, /schibsted-grotesk-latin-wght/, /la-belle-aurore-latin/];
const fontsFirst = (): Plugin => ({
  name: 'fonts-first',
  apply: 'build',
  transformIndexHtml: {
    order: 'post',
    handler: (_html, { bundle }) => FONTS.map((font) => {
      const file = Object.keys(bundle ?? {}).find((name) => font.test(name) && name.endsWith('.woff2'));
      if (!file) throw new Error(`No font matches ${font}`);
      return { tag: 'link', attrs: { rel: 'preload', as: 'font', type: 'font/woff2', href: `/${file}`, crossorigin: true }, injectTo: 'head-prepend' as const };
    }),
  },
});

/** The small server of "Adopt an asteroid". It is a public address, not a key. Only the built site asks it, and the page works without it. */
if (process.argv.includes('build')) process.env.VITE_ADOPT_API ??= 'https://old-light-adopt.old-light.workers.dev';

export default defineConfig({
  base: '/',
  appType: 'mpa', // an address that does not exist is an error here too, as on the site
  plugins: [pages(), fontsFirst()],
  server: { port: 5170 },
  preview: { port: 5170 },
  build: {
    target: 'es2023',
    chunkSizeWarningLimit: 900, // Three.js, loaded only by the scenes that use it
    rolldownOptions: { input: ['', 'today', ...MODULES, 'findings', 'adopt', 'sky'].map((page) => resolve(root, page, 'index.html')).concat(resolve(root, '404.html')) },
  },
  test: { include: ['tests/unit/**/*.test.ts'] },
});
