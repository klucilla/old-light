import { resolve } from 'node:path';
import { defineConfig } from 'vitest/config';
import { MODULES, pages } from './pages.ts';

const root = import.meta.dirname;

export default defineConfig({
  base: '/old-light/',
  plugins: [pages()],
  server: { port: 5170 },
  preview: { port: 5170 },
  build: {
    target: 'es2023',
    chunkSizeWarningLimit: 900, // Three.js, loaded only by the scenes that use it
    rolldownOptions: { input: [resolve(root, 'index.html'), ...MODULES.map((id) => resolve(root, id, 'index.html'))] },
  },
  test: { include: ['tests/unit/**/*.test.ts'] },
});
