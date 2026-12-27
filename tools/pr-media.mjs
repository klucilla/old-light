/**
 * Puts pictures and videos on the `captures` branch and prints the Markdown for a pull request.
 * That branch holds media only, so `main` stays light. It never forgets a file, so nothing heavy may enter it:
 * every picture and every video becomes a WebP of at most 500 KB. A video becomes a moving picture,
 * because GitHub shows those inside a pull request and a video file is only a link.
 *
 *   node tools/pr-media.mjs planets captures/planets-toi-451-d-phone.png captures/planets-toi-451-d-clip.mp4
 */
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, rmSync, statSync } from 'node:fs';
import { basename, extname, join, resolve } from 'node:path';

const LIMIT = 500 * 1024;
const [name, ...files] = process.argv.slice(2);
if (!name || !files.length) {
  console.error('Usage: node tools/pr-media.mjs <module> <picture or video> [more files]');
  process.exit(2);
}
const captures = resolve(import.meta.dirname, '../captures');
mkdirSync(captures, { recursive: true });
const temp = mkdtempSync(join(captures, 'pr-media-'));
const env = { ...process.env, GIT_INDEX_FILE: join(temp, 'index') };
const git = (...args) => execFileSync('git', args, { env, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
const tryGit = (...args) => {
  try {
    return git(...args);
  } catch {
    return '';
  }
};

/** Makes the light copy. Tries a little less quality each time until it fits. */
function light(file) {
  const kind = extname(file).toLowerCase(), out = join(temp, `${basename(file, extname(file))}.webp`);
  const moving = ['.mp4', '.webm', '.gif'].includes(kind);
  if (!moving && !['.png', '.jpg', '.jpeg', '.webp'].includes(kind)) throw new Error(`Not a picture or a video: ${file}`);
  if (kind === '.webp') {
    // It may be a moving picture, which ffmpeg cannot read
    if (statSync(file).size > LIMIT) throw new Error(`Over 500 KB: ${file}`);
    copyFileSync(file, out);
    return out;
  }
  const steps = moving ? [[10, 360, 55], [8, 360, 45], [6, 320, 40], [5, 270, 35], [4, 240, 30]] : [[0, 1440, 82], [0, 1440, 65], [0, 1100, 60], [0, 800, 50]];
  for (const [fps, width, quality] of steps) {
    const filter = `${fps ? `fps=${fps},` : ''}scale='min(${width},iw)':-2:flags=lanczos`;
    const codec = moving ? ['-c:v', 'libwebp_anim', '-loop', '0', '-an'] : ['-c:v', 'libwebp', '-frames:v', '1'];
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-threads', '2', '-i', file, '-vf', filter, ...codec, '-quality', String(quality), '-compression_level', '5', out]);
    if (statSync(out).size <= LIMIT) return out;
  }
  throw new Error(`Could not bring this under 500 KB: ${file}`);
}

const folder = `${name}/${new Date().toISOString().replace(/[-:]/g, '').slice(0, 13)}`;
let ready;
try {
  ready = files.map(light);
  // Another session may push at the same moment, so start over from the newest version when that happens.
  for (let attempt = 1; ; attempt++) {
    tryGit('fetch', '-q', 'origin', '+refs/heads/captures:refs/remotes/origin/captures');
    const parent = tryGit('rev-parse', '-q', '--verify', 'refs/remotes/origin/captures');
    git('read-tree', ...(parent ? [parent] : ['--empty']));
    for (const file of ready)
      git('update-index', '--add', '--cacheinfo', `100644,${git('hash-object', '-w', '--no-filters', file)},${folder}/${basename(file)}`);
    const commit = git('commit-tree', git('write-tree'), ...(parent ? ['-p', parent] : []), '-m', `Captures for ${name}`);
    try {
      git('push', '-q', 'origin', `${commit}:refs/heads/captures`);
      break;
    } catch (error) {
      if (attempt === 5) throw error;
    }
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
} finally {
  rmSync(temp, { recursive: true, force: true });
}
if (!process.exitCode)
  for (const file of ready)
    console.log(`![${basename(file, '.webp')}](https://raw.githubusercontent.com/klucilla/old-light/captures/${folder}/${basename(file)})`);
