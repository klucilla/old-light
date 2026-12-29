import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { bestHtml, bestOf, count, lastSearch, readClaims, readFindings, readOutbox, robotHtml, standing, type Claim, type Finding, type Message } from '../../findings';
import { aboutHtml } from '../../pages';

const site = resolve(import.meta.dirname, '../..'), repo = resolve(site, '..');
const claims = readClaims(), cards = readFindings(claims), outbox = readOutbox();

const claim = (id: string, more: Partial<Claim> = {}): Claim => ({ id, module: 'planets', status: 'possible-error', date: '2026-12-20', claim: 'x', ...more });
const letter = (state: Message['state'], ...about: string[]): Message => ({ file: `${state}.md`, to: 'A catalog', state, claims: about, ...(state === 'sent' ? { sent: '2026-12-27' } : {}) });
const pt = (claims: Claim[], box: Message[] = []) => standing('planets', claims, box).stands.map((x) => x.pt).join(' ');

describe('the four steps', () => {
  it('light up only from what the files say', () => {
    expect(standing('planets', [claim('a')], []).steps).toEqual({ found: 1, checked: 0, told: 0, confirmed: 0 });
    for (const state of ['checking', 'ready'] as const) expect(standing('planets', [claim('a')], [letter(state, 'a')]).steps.told).toBe(0);
    expect(standing('planets', [claim('a')], [letter('sent', 'b')]).steps.told).toBe(0);
    expect(standing('planets', [claim('a'), claim('b', { checks: [{}] })], [letter('sent', 'a')]).steps).toEqual({ found: 2, checked: 1, told: 1, confirmed: 0 });
    expect(standing('planets', [claim('a', { confirmed_by: [{ who: 'X', url: 'https://example.org' }] })], []).steps.confirmed).toBe(1);
  });
  it('say in words where it stands', () => {
    expect(pt([claim('a')])).toBe('Achamos em 20 de dezembro de 2026. Ainda não conferimos uma segunda vez. Ainda não avisamos a lista que tem o número. Ninguém de fora conferiu ainda.');
    const held = { ...letter('checking', 'a'), waits: { en: 'another night has to confirm it first', pt: 'antes, falta outra noite que confirme' } };
    expect(pt([claim('a')], [held])).toContain('Ainda não avisamos a lista que tem o número: antes, falta outra noite que confirme.');
    expect(pt([claim('b')], [held])).toContain('Ainda não avisamos a lista que tem o número.');
    expect(pt([claim('a'), claim('b')], [letter('sent', 'a')])).toContain('Avisamos o A catalog em 27 de dezembro de 2026, sobre 1 de 2.');
    expect(pt([claim('a', { claim: 'Weak candidate. One smudge.' })])).toContain('Não avisamos ninguém, porque a prova ainda é fraca.');
    const fixed = (rows: number, of: number) => ({ confirmed_by: [{ who: 'A catalog', url: 'https://example.org', rows, of }] });
    expect(pt([claim('a', fixed(2, 3)), claim('b', fixed(5, 5))], [letter('sent', 'a', 'b')])).toContain('O A catalog corrigiu 7 de 8 depois do nosso aviso.');
  });
  it('count what stands, and not what fell', () => {
    expect(count([claim('a'), claim('b', { status: 'withdrawn' }), claim('c', { confirmed_by: [{ who: 'X', url: 'https://example.org' }] })])).toEqual({ all: 2, confirmed: 1, waiting: 1 });
  });
});

describe('the finding on the home page', () => {
  const one = (name: string, more: Partial<Finding> = {}): Finding => ({ ...cards[0]!, name, weak: false, fallen: false, held: false, ...more });
  it('is the first one that has nothing against it', () => {
    expect(bestOf([one('a'), one('b')])?.name).toBe('a');
    expect(bestOf([one('a', { held: true }), one('b', { fallen: true }), one('c', { weak: true }), one('d')])?.name).toBe('d');
    expect(bestOf([one('a', { weak: true })])).toBeUndefined(); // a weak candidate never goes there, not even when it is alone
  });
  it('comes from the files in claims/', () => {
    const swap = (id: string, more: Partial<Claim>) => bestOf(readFindings(claims.map((c) => (c.id === id ? { ...c, ...more } : c))));
    const now = bestOf(readFindings(claims))!, id = now.claims[0]!;
    expect(now.weak || now.held || now.fallen).toBe(false);
    for (const against of [{ not_on_home: { date: '2026-12-30', why: 'x' } }, { status: 'withdrawn' }, { claim: 'Weak candidate. x' }] as Partial<Claim>[]) expect(swap(id, against)?.name).not.toBe(now.name);
  });
  it('says that nobody outside has confirmed it, until somebody does', () => {
    const n = { all: 2, confirmed: 0, waiting: 2 }, steps = { found: 1, checked: 1, told: 0, confirmed: 0 };
    const said = bestHtml(one('a', { steps }), n);
    expect(said).toContain('Ainda falta alguém de fora confirmar.');
    expect(said).toContain('Nobody outside the project has confirmed it yet.');
    expect(said.indexOf('class="yet"')).toBeGreaterThan(said.indexOf('</h2>'));
    expect(bestHtml(one('a', { steps: { ...steps, confirmed: 1 } }), n)).not.toContain('class="yet"');
  });
});

describe('the cards', () => {
  it('hold every file of claims/, each one once', () => {
    expect(cards.flatMap((c) => c.claims).sort()).toEqual(claims.map((c) => c.id).sort());
  });
  it('never ask the same thing twice, and end with the weak candidates', () => {
    expect(new Set(cards.map((c) => c.question.pt)).size).toBe(cards.length);
    const weak = cards.map((c) => c.weak);
    expect(weak).toEqual([...weak].sort());
    expect(cards.filter((c) => c.weak).flatMap((c) => c.claims).sort()).toEqual(['stars-1986g', 'witness-sn-2024jz']);
  });
  it.each(cards.map((c) => [c.name, c] as const))('%s is short, honest and in both languages', (name, c) => {
    expect(name).toMatch(/^[a-z0-9]+(-[a-z0-9]+)*$/);
    const texts = [c.question, c.sentence, c.before.alt, c.after.alt, ...c.see, ...c.wrong, ...[c.before.label, c.after.label].filter((x) => !!x)];
    for (const t of texts) {
      expect(t.en && t.pt).toBeTruthy();
      expect(`${t.en} ${t.pt}`).not.toMatch(/discover|descob|[—–]/i);
    }
    for (const l of ['en', 'pt'] as const) {
      expect(c.question[l].length).toBeLessThanOrEqual(60);
      expect(c.question[l]).toMatch(/\?$/);
      expect(c.sentence[l].length).toBeLessThanOrEqual(110);
    }
    expect(c.see.length).toBeLessThanOrEqual(3);
    expect(c.wrong.length).toBeGreaterThanOrEqual(2);
    expect(c.wrong.length).toBeLessThanOrEqual(4);
    expect(c.source).toMatch(/^https:\/\//);
    expect(c.credit).toBeTruthy();
    for (const shot of [c.before, c.after]) {
      expect(shot.date ?? shot.label).toBeTruthy();
      if (shot.date) expect(shot.date).toMatch(/^\d{4}(-\d\d(-\d\d)?)?$/);
      const file = resolve(site, 'public/data/findings', name, shot.file);
      expect(existsSync(file), file).toBe(true);
      expect(statSync(file).size).toBeLessThanOrEqual(92_160);
    }
  });
  it('leave no picture without a card', () => {
    expect(readdirSync(resolve(site, 'public/data/findings')).sort()).toEqual(cards.map((c) => c.name).sort());
  });
});

describe('the outbox', () => {
  const files = ['planets', 'witness', 'stars', 'asteroids', 'worlds'].flatMap((m) => {
    const folder = resolve(repo, 'modules', m, 'drafts');
    return existsSync(folder) ? readdirSync(folder).filter((f) => f.endsWith('.md')).map((f) => `modules/${m}/drafts/${f}`) : [];
  });
  it.each(files)('%s says where it stands, and its text agrees', (file) => {
    const m = outbox.find((x) => x.file === file)!, text = readFileSync(resolve(repo, file), 'utf8');
    expect(m, 'the first lines are missing: see docs/findings.md').toBeTruthy();
    expect(['checking', 'ready', 'sent', 'answered', 'corrected']).toContain(m.state);
    expect(m.to).toBeTruthy();
    for (const id of m.claims) expect(claims.map((c) => c.id)).toContain(id);
    const gone = /^\*\*Sent on /m.test(text);
    expect(['sent', 'answered', 'corrected'].includes(m.state)).toBe(gone);
    expect(!!m.sent).toBe(gone);
  });
});

it('a finding that fell says when and why', () => {
  for (const c of claims.filter((x) => x.status === 'withdrawn')) expect(c.withdrawn?.date && c.withdrawn.why.en && c.withdrawn.why.pt, c.id).toBeTruthy();
});

it('the words of a link cannot break the page', () => {
  const html = aboutHtml({ title: { en: 'a "b" <c>', pt: '</script><b>' }, description: { en: 'x', pt: '"><i>' }, path: '/x/' });
  expect(html).not.toMatch(/<b>|<i>|<c>/);
  expect(html.match(/<\/script>/g)).toHaveLength(1);
  expect(html).toContain('content="https://oldlight.refute.science/og.pt.jpg"');
});

describe('the line of the robot', () => {
  const file = resolve(import.meta.dirname, '../daily/searches.json');
  const plain = (html: string) => html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
  it('adds up the last whole day, and says the zero', () => {
    const said = plain(robotHtml(lastSearch('2026-12-29', file)));
    expect(said).toContain('olhou 214 lugares e achou 0 pistas.');
    expect(said).toContain('looked at 214 places and found 0 leads.');
    expect(said).toContain('Pares de fotos da Lua: 1');
  });
  it('counts one as one', () => {
    const said = plain(robotHtml({ day: '2026-12-28', by: [{ project: 'worlds', looked: 1, of: { en: 'pairs', pt: 'pares' }, leads: 1 }] }));
    expect(said).toContain('olhou 1 lugar e achou 1 pista.');
    expect(said).not.toContain('asteroide');
  });
  it('says apart the known asteroids that were seen again', () => {
    const seen = (known: number) => plain(robotHtml({ day: '2026-12-28', by: [{ project: 'asteroids', looked: 3, of: { en: 'pieces', pt: 'pedaços' }, leads: 0, known }] }));
    expect(seen(1)).toContain('achou 0 pistas. Também viu um asteroide conhecido em uma foto mais antiga.');
    expect(seen(2)).toContain('found 0 leads. It also saw 2 known asteroids in older photos.');
  });
  it('says nothing before the first search', () => {
    expect(lastSearch('2026-12-29', resolve(import.meta.dirname, 'nothing.json'))).toBeNull();
    expect(robotHtml(null)).toBe('');
  });
});
