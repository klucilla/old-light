/** Builds the site with the made-up days of `tests/daily`, always the same, and with everything that the tests press. */
import { execSync } from 'node:child_process';
import { cpSync, rmSync } from 'node:fs';
import { resolve } from 'node:path';

const site = resolve(import.meta.dirname, '..');
rmSync(resolve(site, 'public/daily'), { recursive: true, force: true });
cpSync(resolve(site, 'tests/daily'), resolve(site, 'public/daily'), { recursive: true });
execSync('npx vite build', { cwd: site, stdio: 'inherit', env: { ...process.env, VITE_SAY: 'on' } });
