import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it, vi } from 'vitest';
import { inside, nightHtml, openAt } from '../../src/today/night.ts';
import { dayName, daysHtml, inOrder, storyHtml, type Day, type Story } from '../../src/today/story.ts';

vi.stubGlobal('matchMedia', () => ({ matches: false }));
vi.stubGlobal('location', new URL('http://localhost/'));
const { isToday } = await import('../../src/today/today.ts');
const { collectedWords, newsOf } = await import('../../src/shared/fresh.ts');

const read = <T>(name: string) => JSON.parse(readFileSync(resolve(import.meta.dirname, '../daily', `${name}.json`), 'utf8')) as T;
const first = read<Day>('2026-12-29'), second = read<Day>('2026-12-28');
const one = (project: Story['project']) => [...first.stories, ...second.stories].find((s) => s.project === project)!;
const html = (s: Story, day = '2026-12-29') => storyHtml(s, { base: '/daily/', day });

describe('a daily story', () => {
  it('never says that a person looked, and never calls the archive new', () => {
    expect(html(one('worlds'))).toContain('No person looked at it first.');
    const old = html(one('asteroids'));
    expect(old).toContain('do acervo');
    expect(old).toContain('Nothing new came for this project on this day.');
    expect(old).not.toContain('No person looked at it first.');
  });
  it('says the day of a story that is not from today', () => {
    expect(html(one('witness'))).toContain('story of December 28');
    expect(html(one('witness'), '2026-12-28')).not.toContain('story of');
  });
  it('writes the words of the sources as text, not as HTML', () => {
    const s = structuredClone(one('worlds'));
    s.photos[0].alt.en = '"><img src=x onerror=alert(1)>';
    s.question.pt = '<script>?';
    expect(html(s)).not.toMatch(/<img src=x|<script>/);
  });
  it('puts news first and the archive last', () => {
    expect(inOrder([one('asteroids'), one('planets'), one('worlds')]).map((s) => s.project)).toEqual(['worlds', 'planets', 'asteroids']);
  });
  it('has no empty list of other days', () => {
    expect(daysHtml([], '/daily/', { en: 'Other days', pt: 'Outros dias' })).toBe('');
    expect(daysHtml([{ day: '2026-12-27' }], '/daily/', { en: 'Other days', pt: 'Outros dias' })).toContain('/today/#2026-12-27');
  });
  it('names the days in both languages', () => {
    expect(dayName('2026-12-28')).toEqual({ en: 'December 28', pt: '28 de dezembro' });
  });
});

describe('the clock of the robot', () => {
  it('warns after 36 hours of silence, and not before', () => {
    const last = '2026-12-28T09:00:00Z';
    expect(collectedWords(last, new Date('2026-12-29T20:59:00Z')).late).toBe(false);
    const { late, text } = collectedWords(last, new Date('2026-12-29T21:01:00Z'));
    expect(late).toBe(true);
    expect(text.pt).toMatch(/^O robô não traz nada desde 28 de dezembro/);
  });
  it('says how long ago it looked, with the hour', () => {
    const said = (now: string) => collectedWords('2026-12-29T14:31:00Z', new Date(now)).text;
    expect(said('2026-12-29T14:31:20Z')).toEqual({ en: 'Updated just now.', pt: 'Atualizado agora mesmo.' });
    expect(said('2026-12-29T14:32:00Z').pt).toMatch(/^Atualizado há 1 minuto, às \d\d:\d\d\.$/);
    expect(said('2026-12-29T15:30:00Z').en).toMatch(/^Updated 59 minutes ago, at /);
    expect(said('2026-12-29T15:31:00Z').en).toMatch(/^Updated 1 hour ago, at /);
    expect(said('2026-12-29T16:59:00Z').pt).toMatch(/^Atualizado há 2 horas, às /);
    expect(said('2026-12-29T14:00:00Z').pt).toBe('Atualizado agora mesmo.'); // the clock of the visitor may be behind
  });
  it('knows what is news for each page', () => {
    const index = { last: null, days: ['2026-12-29'], news: { stars: '2026-12-29', worlds: '2026-12-28' } };
    expect(newsOf(index, 'worlds')).toBe('2026-12-28');
    expect(newsOf(index, 'witness')).toBe('');
    expect(newsOf(index)).not.toBe(newsOf({ ...index, news: { ...index.news, worlds: '2026-12-29' } }));
  });
  it('says "today" only on that day', () => {
    expect(isToday('2026-12-29', new Date('2026-12-29T12:00:00Z'))).toBe(true);
    expect(isToday('2026-12-29', new Date('2026-12-31T12:00:00Z'))).toBe(false);
  });
});

describe('the night that opened', () => {
  const n = read<Day>('2026-12-28').night!;
  it('opens the windows in the order of the telescope', () => {
    expect([0, 0.2, 0.7, 1, 1.4].map((part) => openAt(n.shots, part))).toEqual([1, 2, 3, 4, 4]);
  });
  it('knows which window holds a place', () => {
    expect(inside(n.later[0]!.at, n.windows[2]!)).toBe(true);
    expect(inside(n.later[0]!.at, n.windows[0]!)).toBe(false);
  });
  it('says that we have not looked, and that the background is another photo', () => {
    const page = nightHtml(n);
    expect(page).toContain('nós ainda não olhamos');
    expect(page).toContain('de 1997 a 2001');
    expect(page).toContain('1 day<');
    expect(nightHtml({ ...n, later: [] })).toContain('No star that exploded later');
  });
});
