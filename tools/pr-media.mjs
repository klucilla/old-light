/**
 * Puts pictures and videos on the `captures` branch and prints the Markdown for a pull request.
 * That branch holds media only, so `main` stays light.
 *
 *   node tools/pr-media.mjs planets captures/planets-computer.png captures/planets-clip.gif
 */
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, join } from 'node:path';

const [name, ...files] = process.argv.slice(2);
if (!name || !files.length) {
  console.error('Usage: node tools/pr-media.mjs <module> <file> [more files]');
  process.exit(2);
}
const temp = mkdtempSync(join(tmpdir(), 'old-light-'));
const env = { ...process.env, GIT_INDEX_FILE: join(temp, 'index') };
const git = (...args) => execFileSync('git', args, { env, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
const tryGit = (...args) => {
  try {
    return git(...args);
  } catch {
    return '';
  }
};
const folder = `${name}/${new Date().toISOString().replace(/[-:]/g, '').slice(0, 13)}`;

try {
  // Another session may push at the same moment, so start over from the newest version when that happens.
  for (let attempt = 1; ; attempt++) {
    tryGit('fetch', '-q', 'origin', '+refs/heads/captures:refs/remotes/origin/captures');
    const parent = tryGit('rev-parse', '-q', '--verify', 'refs/remotes/origin/captures');
    git('read-tree', ...(parent ? [parent] : ['--empty']));
    for (const file of files)
      git('update-index', '--add', '--cacheinfo', `100644,${git('hash-object', '-w', '--no-filters', file)},${folder}/${basename(file)}`);
    const commit = git('commit-tree', git('write-tree'), ...(parent ? ['-p', parent] : []), '-m', `Captures for ${name}`);
    try {
      git('push', '-q', 'origin', `${commit}:refs/heads/captures`);
      break;
    } catch (error) {
      if (attempt === 5) throw error;
    }
  }
} finally {
  rmSync(temp, { recursive: true, force: true });
}
for (const file of files) {
  const url = `https://raw.githubusercontent.com/klucilla/old-light/captures/${folder}/${basename(file)}`;
  console.log(/\.(png|jpe?g|gif|webp)$/i.test(file) ? `![${basename(file)}](${url})` : `[${basename(file)}](${url})`);
}
