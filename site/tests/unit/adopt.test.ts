import { readdirSync, readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import names from '../../src/scenes/adopt/constellations.json';
import { open, type Piece, type Queue } from '../../src/scenes/adopt/piece';
import { apart, half, span, whole, type Sky } from '../../src/scenes/adopt/sky';

const root = resolve(import.meta.dirname, '../../..'), data = resolve(root, 'site/public/data/adopt');
const queue = JSON.parse(readFileSync(resolve(data, 'queue.json'), 'utf8')) as Queue;
const all = [...queue.pieces, ...queue.later], ids = all.map((p) => p.id);
const server = JSON.parse(readFileSync(resolve(root, 'modules/asteroids/adopt-server/src/pieces.json'), 'utf8')) as string[];
const LOOKED = ['2018-rm2', '2019-bj5', '2019-ce5', '2019-pj', '2020-rr2', '2020-wa5', '2021-pr2', '2022-ma1', '2024-tb22', '2025-dd1'];
/** The eight that went far, and the constellation of the first photo of each one. */
const FAR = { '2018-ya4': 'Gem', '2019-xc2': 'Ari', '2020-qw2': 'And', '2020-wn3': 'Per', '2021-rj2': 'Aql', '2022-jx7': 'Com', '2022-tz46': 'Gem', '2023-tf140': 'Hya' };
const FRONT = '2021 RJ2, 2019 OA5, 2018 VN3, 2020 DM4, 2021 CN4, 2018 XC2, 2024 MR, 2025 MA90, 2024 PJ2, 2018 XT2, 2020 NA, 2019 JL3, 2026 BX4'.split(', ');

describe('the real queue of Adopt', () => {
  it('has nothing that we have already looked at, except the example', () => {
    expect(queue.looked).toBe(false);
    expect(ids.filter((id) => LOOKED.includes(id))).toEqual([]);
    expect(LOOKED).toContain(queue.example.id);
  });
  it('starts with the thirteen of the owner, in that order', () => {
    expect(queue.pieces.slice(0, queue.first).map((p) => p.name)).toEqual(FRONT.filter((name) => all.some((p) => p.name === name)));
    expect(queue.first).toBeGreaterThan(0);
  });
  it('has each asteroid once, and the server knows exactly the same ones', () => {
    expect(new Set(ids).size).toBe(ids.length);
    expect([...server].sort()).toEqual([...ids].sort());
  });
  it('says nothing about what is in the circle', () => {
    expect(Object.fromEntries([queue.example, ...all].filter((p) => 'far' in p).map((p) => [p.id, p.con]))).toEqual(FAR);
    for (const p of all) expect(Object.keys(p).filter((k) => k !== 'far').sort(), p.id).toEqual(['H', 'con', 'days', 'dec', 'found', 'id', 'name', 'ra', 'weights']);
    expect(Object.keys(queue).sort()).toEqual(['example', 'first', 'later', 'looked', 'pieces', 'scale', 'side']);
  });
  it('has every file, with five photos or more from before the first report, and below 1.5 MB', () => {
    for (const p of [queue.example, ...all]) {
      expect(p.weights.length, p.id).toBeGreaterThanOrEqual(5);
      expect(p.days.length, p.id).toBe(p.weights.length);
      expect(p.weights.every((w) => w > 0), p.id).toBe(true);
      expect(p.days.every((day) => day < p.found), p.id).toBe(true);
      expect(statSync(resolve(data, `${p.id}.bin`)).size, p.id).toBe(queue.side ** 2 * p.weights.length);
      expect(queue.side ** 2 * p.weights.length, p.id).toBeLessThan(1_500_000);
    }
    expect(readdirSync(data).filter((f) => f.endsWith('.bin')).sort()).toEqual([queue.example.id, ...ids].map((id) => `${id}.bin`).sort());
  });
});

describe('the map of Adopt', () => {
  const sky = JSON.parse(readFileSync(resolve(data, 'sky.json'), 'utf8')) as Sky & { licence: string };
  it('knows the name and the lines of every constellation of the queue, and carries the licence of the stars', () => {
    for (const p of [queue.example, ...all]) {
      expect(Object.keys(names), p.id).toContain(p.con);
      expect(Object.keys(sky.lines), p.id).toContain(p.con);
    }
    expect(sky.licence).toContain('Copyright (c) 2015, Olaf Frohn');
    expect(statSync(resolve(data, 'sky.json')).size).toBeLessThan(60_000);
  });
  it('puts north up and east to the left, as seen from the ground', () => {
    const put = half([100, 0]);
    expect(put(100, 0)!.map(Math.abs)).toEqual([0, 0]);
    expect(put(100, 20)![1]).toBeLessThan(0);
    expect(put(110, 0)![0]).toBeLessThan(0);
    expect(put(280, 0)).toBeUndefined();
    expect(whole(10, 0)[0]).toBeLessThan(0);
    expect(whole(0, 90)[1]).toBeCloseTo(-1);
    for (const p of all) expect(Math.hypot(...whole(p.ra, p.dec)), p.id).toBeLessThanOrEqual(1);
    expect(apart([359, 0], [1, 0])).toBeCloseTo(2);
  });
  it('says from when to when, with the year only once if it is the same', () => {
    expect(span(['2021-06-22', '2021-09-01'], 'en')).toBe('from 22 June to 1 September 2021');
    expect(span(['2018-08-05', '2020-08-11'], 'pt')).toBe('de 5 de agosto de 2018 a 11 de agosto de 2020');
  });
});

describe('who comes next', () => {
  const p = (id: string) => ({ id }) as Piece, q = { first: 1, pieces: [p('a'), p('b')], later: [p('c')] } as Queue;
  const next = (full: string[], mine: string[]) => open(q, full, mine).map((x) => x.id);
  it('goes from the front to the rest, and to the last group only when the server says that all are done', () => {
    expect(next([], [])).toEqual(['a']);
    expect(next(['a'], [])).toEqual(['b']);
    expect(next(['a', 'b'], [])).toEqual(['c']);
    expect(next(['a', 'b', 'c'], [])).toEqual([]);
  });
  it('never repeats on a device, and never opens the last group because one person has seen it all', () => {
    expect(next([], ['a'])).toEqual(['b']);
    expect(next([], ['a', 'b'])).toEqual([]);
  });
});
