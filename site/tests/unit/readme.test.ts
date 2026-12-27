import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { parse } from 'yaml';
import { MODULES, readClaims } from '../../pages.ts';

const repo = resolve(import.meta.dirname, '../../..');
const READMES = ['README.md', 'README.pt-BR.md'];
const TEXTS = [...READMES, '.github/CONTRIBUTING.md', '.github/CODE_OF_CONDUCT.md', '.github/SECURITY.md'];
const read = (file: string) => readFileSync(resolve(repo, file), 'utf8');

describe.each(TEXTS)('%s', (file) => {
  const text = read(file);

  it('links only to files that exist', () => {
    const targets = [...text.matchAll(/\]\(([^)\s]+)\)|(?:href|src)="([^"]+)"/g)].map((m) => (m[1] ?? m[2])!);
    const local = targets.filter((t) => !/^(https?:|#|mailto:)/.test(t)).map((t) => t.replace(/#.*$/, ''));
    for (const target of local) expect(existsSync(resolve(repo, dirname(file), target)), target).toBe(true);
  });
  it('has no em dash', () => {
    expect(text).not.toContain('—');
  });
});

describe.each(READMES)('%s', (file) => {
  const text = read(file);

  it('shows every finding that still stands', () => {
    for (const { id, status } of readClaims()) expect(text.includes(`(claims/${id}.yaml)`), id).toBe(status !== 'withdrawn');
  });
  it('opens the page of every module', () => {
    for (const id of MODULES) expect(text).toContain(`https://oldlight.refute.science/${id}/`);
  });
  it('gives every picture a description', () => {
    for (const [tag] of text.matchAll(/<img[^>]*>/g)) expect(tag, tag).toMatch(/alt="[^"]{8,}"/);
  });
});

it('says the same in both languages, section by section', () => {
  const [en, pt] = READMES.map((file) => read(file).split('\n'));
  const count = (lines: string[], start: string) => lines.filter((line) => line.startsWith(start)).length;
  for (const start of ['## ', '| ', '1. ', '- ', '```', '  <a ']) expect(count(pt!, start), start).toBe(count(en!, start));
});

it('sends people to issue forms that exist', () => {
  const forms = readdirSync(resolve(repo, '.github/ISSUE_TEMPLATE'));
  for (const file of TEXTS)
    for (const [, form] of read(file).matchAll(/issues\/new\?template=([\w.-]+)/g)) expect(forms, file).toContain(form);
  for (const form of forms) expect(() => parse(read(`.github/ISSUE_TEMPLATE/${form}`)), form).not.toThrow();
});
