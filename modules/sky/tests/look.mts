/**
 * Runs the program of the page on what comes through stdin, and answers one line of JSON for each. Used by the tests in Python, which only open the photos.
 * Each entry: the length of a JSON as 4 bytes, the JSON { w, h, id, marks?, mirror?, scramble?, seed?, points? }, and w x h bytes of gray when there are no points.
 */
import { readFileSync } from 'node:fs';
import { points, type Point } from '../../../site/src/scenes/sky/points.ts';
import { ball, project, refine, solve, unpack, type Stars } from '../../../site/src/scenes/sky/solve.ts';
import { measure } from '../../../site/src/scenes/sky/measure.ts';

const list = readFileSync(new URL('../../../site/public/data/sky/stars.bin', import.meta.url)), stars = unpack(list), input = readFileSync(0);

/** Another right ascension for each star, by chance. Its height in the sky and its brightness stay. */
function scrambled(seed: number): Stars {
  let s = seed;
  const chance = () => (s = (s * 48271) % 2147483647) / 2147483647, at = stars.at, ra: number[] = [], dec: number[] = [];
  for (let i = 0; i < 20; i++) chance();
  for (let i = 0; i < stars.n; i++) { ra.push(chance() * 360); dec.push((Math.asin(at[3 * i + 2]!) * 180) / Math.PI); }
  return ball(ra, dec, stars.mag);
}

for (let o = 0; o < input.length; ) {
  const n = input.readUInt32LE(o), job = JSON.parse(input.toString('utf8', o + 4, o + 4 + n)) as { id: string; w: number; h: number; marks?: { what: string; ra: number; dec: number }[]; mirror?: boolean; scramble?: number[]; points?: [number, number][]; limit?: number };
  o += 4 + n;
  const { w, h } = job;
  let found: Point[];
  if (job.points) found = job.points.map(([x, y], i) => ({ x, y, flux: 1e4 - i }));
  else {
    const at = Float32Array.from(input.subarray(o, o + w * h));
    o += w * h;
    if (job.mirror) for (let y = 0; y < h; y++) at.subarray(y * w, (y + 1) * w).reverse();
    found = points({ w, h, at });
  }
  for (const seed of job.scramble ?? [0]) {
    const t = performance.now(), sky = seed ? scrambled(seed) : stars, a = solve(w, h, found, sky, { limit: job.limit ?? 1e9 }), ms = Math.round(performance.now() - t);
    const out: Record<string, unknown> = { id: job.id, seed, points: found.length, ms, why: a.why, tried: a.tried, place: null };
    if (a.place) {
      const p = refine(a.place, w, h, found, sky), m = measure(p, w, h, found, sky);
      out.place = { ra: p.ra, dec: p.dec, turn: p.turn, mirrored: p.mirrored, wide: p.wide, matches: a.place.matches.length, judged: p.judged, chance: p.chance, median: p.median, after: p.matches.map((x) => x.off).sort((x, y) => x - y)[p.matches.length >> 1] };
      out.measure = m;
      out.marks = (job.marks ?? []).map((k) => { const s = ball([k.ra], [k.dec], [0]).at, q = project(p.lens, s[0]!, s[1]!, s[2]!); return { what: k.what, at: q && [(q[0] + w / 2) / w, (q[1] + h / 2) / h] }; });
    }
    console.log(JSON.stringify(out));
  }
}
