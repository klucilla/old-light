/** The hook in .claude/hooks/ keeps real reports from leaving by themselves. Its README lists what stops and what passes. */
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
// @ts-expect-error: plain JavaScript, because Claude Code runs it with node as it is
import { check as judge, isProse, reason } from '../../../.claude/hooks/no-submissions.mjs';

const ROOT = resolve(import.meta.dirname, '../../..');
const HOOK = join(ROOT, '.claude/hooks/no-submissions.mjs');
const README = readFileSync(join(ROOT, '.claude/hooks/README.md'), 'utf8').replaceAll('\r\n', '\n');
const list = (name: string, between: string) => README.split(`\n\`\`\`${name}\n`)[1]!.split('\n```')[0]!.split(between);
const STOPPED = list('stopped', '\n'), PASSES = list('passes', '\n');

const check = (tool_name: string, tool_input: object, cwd?: string): string | null => judge({ tool_name, tool_input, cwd });
const run = (command: string, cwd?: string) => check('Bash', { command }, cwd);
const write = (file_path: string, content: string) => check('Write', { file_path, content });

describe('stopped', () => {
  it.each(STOPPED)('%s', (command) => {
    expect(run(command)).toMatch(/Minor Planet Center|Transient Name Server/);
    expect(check('PowerShell', { command })).toBeTruthy();
    expect(check('mcp__terminal__run_in_terminal', { command })).toBeTruthy();
    expect(write('send.sh', command)).toBeTruthy();
  });
  it.each(list('stopped-code', '\n\n'))('%s', (code) => expect(write('send.py', code)).toBeTruthy());
  it('a browser that opens the address', () => {
    expect(check('mcp__claude-in-chrome__navigate', { url: STOPPED[0]!.replace('echo ', '') })).toBeTruthy();
  });
});

describe('passes', () => {
  it.each(PASSES)('%s', (command) => expect(run(command)).toBeNull());
  it.each(list('passes-code', '\n\n'))('%s', (code) => expect(write('try.py', code)).toBeNull());
  it('notes may name the addresses', () => expect(write('docs/notes.md', STOPPED.join('\n'))).toBeNull());
});

it('looks inside the file that a command runs, and at the file that an edit leaves', () => {
  const cache = join(ROOT, 'site/node_modules/.cache');
  mkdirSync(cache, { recursive: true });
  const dir = mkdtempSync(join(cache, 'no-submissions-'));
  try {
    const file = join(dir, 'send.py');
    writeFileSync(file, PASSES[0]!);
    expect(run(`python "${file}"`)).toBeNull();
    expect(check('Edit', { file_path: file, old_string: '_test', new_string: '' })).toBeTruthy();
    writeFileSync(file, STOPPED[1]!);
    expect(run(`python "${file}"`)).toMatch(/inside/);
    expect(run('python send.py', dir)).toMatch(/inside/);
  } finally {
    rmSync(dir, { recursive: true });
  }
});

it('stops the tool with code 2 and says that nothing was sent', () => {
  const go = (input: string) => spawnSync(process.execPath, [HOOK], { input, encoding: 'utf8' });
  const stopped = go(JSON.stringify({ tool_name: 'Bash', tool_input: { command: STOPPED[0] } }));
  expect(stopped.status).toBe(2);
  expect(stopped.stderr).toContain('Nothing was sent');
  expect(go('not json').status).toBe(2);
  expect(go(JSON.stringify({ tool_name: 'Bash', tool_input: { command: 'git status' } })).status).toBe(0);
});

// Data files are like this. The hook has 20 seconds, and after that it stops honest work.
it.each(['a', '1.2-', 'a.', 'x-tns.', 'api/', 'wis-tns.', 'a.b/'])('answers at once about a long text without spaces, made of %s', (piece) => {
  const long = piece.repeat(200_000 / piece.length);
  const start = performance.now();
  expect(run(`echo ${long}`)).toBeNull();
  expect(run(`${long} ${STOPPED.at(-1)!}`)).toBeTruthy();
  expect(performance.now() - start).toBeLessThan(2000);
});

it('no code in this repository carries such an address', () => {
  const files = execFileSync('git', ['ls-files', '-z'], { cwd: ROOT, encoding: 'utf8' }).split('\0');
  const code = files.filter((f) => f && !isProse(f) && !/\.(gz|bin|mp4|webm|gif|avif|npy|npz|woff2?|lock)$/.test(f));
  expect(code.length).toBeGreaterThan(50);
  expect(code.filter((f) => reason(readFileSync(join(ROOT, f), 'utf8')))).toEqual([]);
});
