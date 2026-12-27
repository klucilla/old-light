import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { parse } from 'yaml';
import { MODULES, readContent } from '../../pages.ts';
import { MODULES as CLIENT_MODULES } from '../../src/shared/modules';

const site = resolve(import.meta.dirname, '../..');
const LIMIT = 20 * 1024 * 1024;

/** Every { en, pt } pair inside a value, however deep. */
function texts(value: unknown, path = ''): [string, { en?: string; pt?: string }][] {
  if (!value || typeof value !== 'object') return [];
  if ('en' in value || 'pt' in value) return [[path, value as { en?: string; pt?: string }]];
  return Object.entries(value).flatMap(([k, v]) => texts(v, `${path}.${k}`));
}
function weight(folder: string): number {
  if (!existsSync(folder)) return 0;
  return readdirSync(folder, { withFileTypes: true }).reduce((sum, f) => {
    const path = resolve(folder, f.name);
    return sum + (f.isDirectory() ? weight(path) : statSync(path).size);
  }, 0);
}

it('lists the same modules in the page templates and in the browser code', () => {
  expect([...CLIENT_MODULES]).toEqual([...MODULES]);
});

describe.each(MODULES)('%s', (id) => {
  const c = readContent(id);

  it('says everything in both languages, without em dashes', () => {
    const all = texts(c);
    expect(all.length).toBeGreaterThan(5);
    for (const [path, t] of all) {
      expect(t.en, `${path}.en`).toBeTruthy();
      expect(t.pt, `${path}.pt`).toBeTruthy();
      expect(`${t.en}${t.pt}`, path).not.toContain('—');
    }
  });
  it('warns on the stage when it is not real data', () => {
    expect(['drawing', 'simulation', 'real']).toContain(c.kind);
    if (c.kind !== 'real') expect(c.note).toBeTruthy();
  });
  it('never claims a confirmed discovery', () => {
    expect(JSON.stringify(c)).not.toMatch(/confirmed discovery|descoberta confirmada/i);
  });
  it('says how it could be wrong and where the data comes from', () => {
    expect(c.limits.length).toBeGreaterThan(0);
    expect(c.sources.length).toBeGreaterThan(0);
    for (const s of c.sources) expect(s.url).toMatch(/^https:\/\//);
  });
  it('has a short video and a valid plate colour', () => {
    expect(c.clipSeconds).toBeGreaterThanOrEqual(4);
    expect(c.clipSeconds).toBeLessThanOrEqual(20);
    expect(c.glass).toMatch(/^#[0-9a-f]{6}$/);
  });
  it('keeps its data under 20 MB', () => {
    expect(weight(resolve(site, 'public/data', id))).toBeLessThanOrEqual(LIMIT);
  });
});

describe('claims', () => {
  const folder = resolve(site, '../claims');
  const files = readdirSync(folder).filter((f) => f.endsWith('.yaml'));
  it.each(files)('%s says what, with which data, and how it could be wrong', (file) => {
    const claim = parse(readFileSync(resolve(folder, file), 'utf8'));
    expect(MODULES).toContain(claim.module);
    expect(['candidate', 'possible-error', 'withdrawn']).toContain(claim.status);
    expect(claim.claim).toBeTruthy();
    expect(claim.reproduce).toBeTruthy();
    expect(claim.data.length).toBeGreaterThan(0);
    for (const d of claim.data) for (const key of ['source', 'url', 'retrieved', 'detail']) expect(d[key], key).toBeTruthy();
    expect(claim.could_be_wrong.length).toBeGreaterThan(0);
    if (file !== '_template.yaml') expect(file).toBe(`${claim.id}.yaml`);
  });
});
