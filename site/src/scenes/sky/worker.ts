/** The heavy sums, away from the screen. It downloads the stars and never sends anything: the photo came from the page and stays in this device. */
import { measure } from './measure';
import { marksOf, nightOf, strangers, type Figures, type Names, type Night, type Things } from './names';
import { points } from './points';
import { refine, solve, unpack, type Place } from './solve';

export type Ask = { do: 'look'; w: number; h: number; gray: Uint8Array; base: string; limit: number } | { do: 'night'; when: number };
export type Seen = { why: string; wide?: number; mirrored?: boolean; seen?: number; inside?: number; limit?: number | null; ms: number; search: number } & Partial<ReturnType<typeof marksOf>>;
export type Reply = { did: 'step'; step: 'stars' | 'search' } | ({ did: 'look' } & Seen) | ({ did: 'night' } & Night) | { did: 'lost' };

const get = async (url: string) => { const r = await fetch(url); if (!r.ok) throw new Error(url); return r; };
const tell = (r: Reply) => postMessage(r);
let last: { w: number; h: number; found: ReturnType<typeof points>; place: Place; stars: ReturnType<typeof unpack>; things: Things; m: ReturnType<typeof measure> } | undefined;

async function look(ask: Ask & { do: 'look' }): Promise<void> {
  last = undefined;
  const t0 = performance.now(), { w, h, base } = ask;
  const lists = Promise.all([get(`${base}data/sky/stars.bin`).then(async (r) => unpack(new Uint8Array(await r.arrayBuffer()))), ...['sky/names', 'sky/things', 'adopt/sky'].map((f) => get(`${base}data/${f}.json`).then((r) => r.json()))]);
  lists.catch(() => {}); // told below, when it is waited for
  tell({ did: 'step', step: 'stars' });
  const found = points({ w, h, at: Float32Array.from(ask.gray) });
  let all;
  try { all = await lists; } catch { return tell({ did: 'lost' }); }
  const [stars, names, things, figures] = all as unknown as [ReturnType<typeof unpack>, Names, Things, { lines: Figures }];
  tell({ did: 'step', step: 'search' });
  const t1 = performance.now(), a = solve(w, h, found, stars, { limit: ask.limit }), t2 = performance.now(), time = { ms: Math.round(t2 - t0), search: Math.round(t2 - t1) };
  if (!a.place) return tell({ did: 'look', why: a.why, ...time });
  const place = refine(a.place, w, h, found, stars), m = measure(place, w, h, found, stars), marks = marksOf(place, w, h, found, stars, names, things, figures.lines, m);
  last = { w, h, found, place, stars, things, m };
  tell({ did: 'look', why: '', wide: place.wide, mirrored: place.mirrored, seen: m.seen, inside: m.inside, limit: m.limit, ...time, ...marks, marks: [...marks.marks, ...strangers(place, w, h, found, stars, things)] });
}

addEventListener('message', (e: MessageEvent<Ask>) => {
  if (e.data.do === 'look') return void look(e.data);
  if (!last) return;
  const { w, h, found, place, stars, things, m } = last, night = nightOf(place, w, h, found, stars, things, m, e.data.when);
  tell({ did: 'night', ...night, marks: [...night.marks, ...strangers(place, w, h, found, stars, things, night.marks)] });
});
