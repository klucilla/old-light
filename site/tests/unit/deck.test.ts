import { beforeEach, describe, expect, it, vi } from 'vitest';
import { markSeen, seenIn } from '../../src/shared/seen';
import { dayInBrasilia, deal, type Deck } from '../../src/today/deck';

const names = ['day/2027-01-04', 'archive/a', 'archive/b', 'example/c', 'archive/d', 'archive/e'];
const deck = (more: Partial<Deck> = {}): Deck => ({
  opens: { '2027-01-04': 'archive/e', '2027-01-05': 'archive/a', '2027-01-06': 'archive/b', '2027-01-07': 'archive/d' },
  hold: 1,
  order: names,
  stories: Object.fromEntries(names.map((name) => [name, { key: `k-${name}` }])),
  ...more,
});
const seen = (...all: string[]) => new Set(all.map((name) => `k-${name}`));

describe('what the page of a project shows', () => {
  it('opens with the story of the day, and keeps tomorrow for tomorrow', () => {
    expect(deal(deck(), seen(), '2027-01-05')).toEqual({ opener: 'archive/a', names: ['archive/a', 'day/2027-01-04', 'example/c', 'archive/d', 'archive/e'], more: true });
  });
  it('leaves out what this device has seen, but not the story of the day', () => {
    expect(deal(deck(), seen('archive/a', 'archive/e', 'example/c'), '2027-01-05').names).toEqual(['archive/a', 'day/2027-01-04', 'archive/d']);
  });
  it('has only the story of the day for who has seen it all', () => {
    expect(deal(deck(), seen(...names), '2027-01-05').names).toEqual(['archive/a']);
    expect(deal(deck(), seen(...names), '2027-01-20')).toEqual({ opener: null, names: [], more: false });
  });
  it('puts the story of the address first, even when seen or kept for tomorrow', () => {
    expect(deal(deck(), seen('example/c'), '2027-01-05', 'c').names.slice(0, 2)).toEqual(['example/c', 'archive/a']);
    expect(deal(deck(), seen(), '2027-01-05', 'b').names[0]).toBe('archive/b');
    expect(deal(deck(), seen(), '2027-01-05', 'a').names.filter((name) => name === 'archive/a')).toHaveLength(1);
    expect(deal(deck(), seen(), '2027-01-05', 'nothing-like-it').names[0]).toBe('archive/a');
  });
  it('goes on when the story of the day has left the shelf', () => {
    expect(deal(deck({ opens: { '2027-01-05': 'archive/gone' } }), seen(), '2027-01-05')).toEqual({ opener: null, names, more: false });
  });
  it('never repeats for a person who comes every day and sees everything, for as many days as it keeps back', () => {
    const shown = new Set<string>(), all = deck({ hold: 3 });
    for (const day of ['2027-01-04', '2027-01-05', '2027-01-06', '2027-01-07'])
      for (const name of deal(all, shown, day).names) {
        expect(shown.has(`k-${name}`), `${day} ${name}`).toBe(false);
        shown.add(`k-${name}`);
      }
  });
  it('changes the day at midnight in Brasília', () => {
    expect(dayInBrasilia(new Date('2027-01-05T02:59:59Z'))).toBe('2027-01-04');
    expect(dayInBrasilia(new Date('2027-01-05T03:00:00Z'))).toBe('2027-01-05');
  });
});

describe('what the device remembers', () => {
  const shelf = new Map<string, string>();
  beforeEach(() => {
    shelf.clear();
    vi.stubGlobal('localStorage', { getItem: (k: string) => shelf.get(k) ?? null, setItem: (k: string, v: string) => void shelf.set(k, v) });
  });
  it('keeps each project apart, and each story once', () => {
    markSeen('stars', 'one');
    markSeen('stars', 'one');
    markSeen('worlds', 'two');
    expect(JSON.parse(shelf.get('old-light-seen')!)).toEqual({ stars: ['one'], worlds: ['two'] });
    expect([...seenIn('stars')]).toEqual(['one']);
  });
  it.each(['not json', '[]', '3', 'null', '{"stars":"one"}'])('starts again from what it cannot read: %s', (text) => {
    shelf.set('old-light-seen', text);
    expect(seenIn('stars').size).toBe(0);
    markSeen('stars', 'one');
    expect([...seenIn('stars')]).toEqual(['one']);
  });
  it('goes on without storage', () => {
    vi.stubGlobal('localStorage', { getItem: () => { throw new Error('no'); }, setItem: () => { throw new Error('no'); } });
    expect(() => markSeen('stars', 'one')).not.toThrow();
    expect(seenIn('stars').size).toBe(0);
  });
});
