import { readdirSync, readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { open, type Piece, type Queue } from '../../src/scenes/adopt/piece';

const root = resolve(import.meta.dirname, '../../..'), data = resolve(root, 'site/public/data/adopt');
const queue = JSON.parse(readFileSync(resolve(data, 'queue.json'), 'utf8')) as Queue;
const all = [...queue.pieces, ...queue.later], ids = all.map((p) => p.id);
const server = JSON.parse(readFileSync(resolve(root, 'modules/asteroids/adopt-server/src/pieces.json'), 'utf8')) as string[];
const LOOKED = ['2018-rm2', '2019-bj5', '2019-ce5', '2019-pj', '2020-rr2', '2020-wa5', '2021-pr2', '2022-ma1', '2024-tb22', '2025-dd1'];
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
    for (const p of all) expect(Object.keys(p).sort(), p.id).toEqual(['H', 'days', 'found', 'id', 'name', 'weights']);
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
