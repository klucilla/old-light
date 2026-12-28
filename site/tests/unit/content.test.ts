import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { parse } from 'yaml';
import { MODULES, readClaims, readContent, readExample, score, type Claim } from '../../pages.ts';
import { MODULES as CLIENT_MODULES } from '../../src/shared/modules';

const site = resolve(import.meta.dirname, '../..');
const repo = resolve(site, '..');
const MB = 1024 * 1024;
/** What one example may weigh. The first examples keep their files in the module's own folder. */
const LIMIT = 1.5 * MB;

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
  const page = readContent(id);
  const folder = resolve(site, 'src/scenes', id, 'examples');
  const data = resolve(site, 'public/data', id);

  it('has a question in both languages, and lists every example once', () => {
    for (const [path, t] of texts(page)) for (const lang of ['en', 'pt'] as const) expect(t[lang], `${path}.${lang}`).toBeTruthy();
    expect(page.examples.length).toBeGreaterThan(0);
    expect([...page.examples].sort()).toEqual(readdirSync(folder).map((f) => f.replace(/\.json$/, '')).sort());
  });
  it('shows a scoreboard that can be checked', () => {
    const { searched, candidates, confirmed } = score(id);
    expect(Number.isInteger(searched) && searched >= 0).toBe(true);
    expect(confirmed).toBeLessThanOrEqual(candidates);
    expect(existsSync(resolve(repo, page.hunt.record)), page.hunt.record).toBe(true);
  });
  it('keeps the files of the first example light', () => {
    const own = existsSync(data) ? readdirSync(data).filter((f) => !page.examples.includes(f)) : [];
    const bytes = own.reduce((sum, f) => sum + (statSync(resolve(data, f)).isDirectory() ? weight(resolve(data, f)) : statSync(resolve(data, f)).size), 0);
    expect(bytes).toBeLessThanOrEqual(LIMIT);
  });

  describe.each(page.examples)('%s', (name) => {
    const x = readExample(id, name);

    it('says everything in both languages, without em dashes', () => {
      const all = texts(x);
      expect(all.length).toBeGreaterThan(5);
      for (const [path, t] of all) {
        expect(t.en, `${path}.en`).toBeTruthy();
        expect(t.pt, `${path}.pt`).toBeTruthy();
        expect(`${t.en}${t.pt}`, path).not.toContain('—');
      }
    });
    it('has a name that works as an address, and one short sentence', () => {
      expect(name).toMatch(/^[a-z0-9]+(-[a-z0-9]+)*$/);
      expect([...MODULES, 'end', 'home']).not.toContain(name);
      expect(x.phrase.en.length).toBeLessThanOrEqual(90);
      expect(x.phrase.pt.length).toBeLessThanOrEqual(90);
    });
    it('carries a seal, and a claim behind it when it is ours', () => {
      expect(['known', 'candidate', 'possible-error']).toContain(x.seal);
      if (x.seal === 'known') return expect(x.claim).toBeUndefined();
      const claim = readClaims().find((c) => c.id === x.claim);
      expect(claim, `claims/${x.claim}.yaml`).toBeTruthy();
      expect(claim!.status).toBe(x.seal);
    });
    it('warns on the picture when it is not real data', () => {
      expect(['drawing', 'simulation', 'real']).toContain(x.kind);
      if (x.kind !== 'real') expect(x.note).toBeTruthy();
    });
    it('never claims a confirmed discovery', () => {
      expect(JSON.stringify(x)).not.toMatch(/confirmed discovery|descoberta confirmada/i);
    });
    it('says how it could be wrong and where the data comes from', () => {
      expect(x.story.length).toBeGreaterThan(0);
      expect(x.limits.length).toBeGreaterThan(0);
      expect(x.sources.length).toBeGreaterThan(0);
      for (const s of x.sources) expect(s.url).toMatch(/^https:\/\//);
    });
    it('has a short video and a valid plate colour', () => {
      expect(x.clipSeconds).toBeGreaterThanOrEqual(4);
      expect(x.clipSeconds).toBeLessThanOrEqual(20);
      expect(x.glass).toMatch(/^#[0-9a-f]{6}$/);
    });
    it('keeps its own files under 1.5 MB', () => {
      expect(weight(resolve(data, name))).toBeLessThanOrEqual(LIMIT);
    });
  });
});

it('keeps the whole site under 500 MB', () => {
  expect(weight(resolve(site, 'public'))).toBeLessThan(500 * MB);
});

describe('the score', () => {
  it('counts what a source corrected apart from the candidates', () => {
    const fixed = (rows: number, of: number) => [{ who: 'A catalog', url: 'https://example.org', date: '2026-12-28', rows, of, which: 'some' }];
    const ours = (status: Claim['status'], corrected_by?: Claim['corrected_by']): Claim => ({ id: 'x', module: 'planets', status, corrected_by });
    const n = score('planets', [ours('possible-error'), ours('possible-error', fixed(17, 18)), ours('corrected', fixed(2, 2)), ours('withdrawn', fixed(5, 5))]);
    expect(n).toMatchObject({ candidates: 2, confirmed: 0, corrected: 19 });
  });
});

describe('claims', () => {
  const folder = resolve(site, '../claims');
  const files = readdirSync(folder).filter((f) => f.endsWith('.yaml'));
  it.each(files)('%s says what, with which data, and how it could be wrong', (file) => {
    const claim = parse(readFileSync(resolve(folder, file), 'utf8'));
    expect(MODULES).toContain(claim.module);
    expect(['candidate', 'possible-error', 'corrected', 'withdrawn']).toContain(claim.status);
    expect(claim.claim).toBeTruthy();
    expect(claim.reproduce).toBeTruthy();
    expect(claim.data.length).toBeGreaterThan(0);
    for (const d of claim.data) for (const key of ['source', 'url', 'retrieved', 'detail']) expect(d[key], key).toBeTruthy();
    expect(claim.could_be_wrong.length).toBeGreaterThan(0);
    for (const c of claim.confirmed_by ?? []) expect(c.who && c.url).toBeTruthy();
    const fixed = claim.corrected_by ?? [];
    for (const c of fixed) {
      expect(c.who && c.url && c.date && c.which).toBeTruthy();
      expect(Number.isInteger(c.rows) && c.rows > 0 && c.rows <= c.of, `${c.rows} of ${c.of}`).toBe(true);
    }
    expect(claim.status === 'corrected', 'corrected means every row').toBe(fixed.length > 0 && fixed.every((c: { rows: number; of: number }) => c.rows === c.of));
    if (file !== '_template.yaml') expect(file).toBe(`${claim.id}.yaml`);
  });
});
