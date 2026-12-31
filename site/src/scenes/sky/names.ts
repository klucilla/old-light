/** What a recognized photo shows: the names, where they go, and what is there without a name. No page here, so that the tests can run it. */
import constellations from './constellations.json' with { type: 'json' };
import type { Text } from '../../shared/types.ts';
import type { Measure } from './measure.ts';
import { planets, type Body } from './planets.ts';
import type { Point } from './points.ts';
import { RULE, ball, project, type Place, type Stars } from './solve.ts';

export type Names = [number, string][];
export type Cluster = { id: string; en: string; pt: string; kind: string; ra: number; dec: number; size: number; mag?: number };
export type Event = { name: string; ra: number; dec: number; day: string; mag: number };
export type Things = { read: string; clusters: Cluster[]; novae: Event[]; supernovae: Event[]; supernovae_until: string };
export type Figures = Record<string, number[][]>;

export type Kind = 'figure' | 'star' | 'cluster' | 'planet' | 'moon' | 'event' | 'unknown';
/** Places go from 0 to 1, from the left and from the top. `r` is the ring, as a part of the longest side. The smaller the `rank`, the sooner it gets its name. */
export type Mark = { x: number; y: number; kind: Kind; name: Text; rank: number; r: number };
export type Marks = { lines: number[][]; marks: Mark[]; figures: Text[] };
export type Burst = Event & { what: 'nova' | 'supernova'; /** null: we cannot say */ bright: boolean | null };
export type Night = { marks: Mark[]; planets: { name: Text; seen: boolean }[]; moon: boolean; bursts: Burst[]; lists: { novae: boolean; supernovae: boolean } };

const BODIES: Record<Body, Text> = {
  mercury: { en: 'Mercury', pt: 'Mercúrio' }, venus: { en: 'Venus', pt: 'Vênus' }, mars: { en: 'Mars', pt: 'Marte' }, jupiter: { en: 'Jupiter', pt: 'Júpiter' }, saturn: { en: 'Saturn', pt: 'Saturno' }, moon: { en: 'Moon', pt: 'Lua' },
};
const DEEP = 8; // magnitude where the list of stars ends
const DAY = 86400000, DEG = Math.PI / 180;

export function where(place: Place, w: number, h: number) {
  const long = Math.max(w, h);
  const at = (ra: number, dec: number) => {
    const s = ball([ra], [dec], [0]).at, p = project(place.lens, s[0]!, s[1]!, s[2]!);
    if (!p) return null;
    const x = p[0] + w / 2 - 0.5, y = p[1] + h / 2 - 0.5;
    return { x, y, in: x >= 0 && y >= 0 && x < w && y < h };
  };
  /** The brightest point near a place. */
  const near = (found: Point[], x: number, y: number, far: number) => found.find((p) => Math.hypot(p.x - x, p.y - y) < far);
  /** So many degrees, in pixels, near the middle of the photo. */
  const degrees = (d: number) => place.lens.f * d * DEG;
  return { at, near, degrees, long, tight: RULE.near * long * 1.5 };
}

export function marksOf(place: Place, w: number, h: number, found: Point[], stars: Stars, names: Names, things: Things, figures: Figures, m: Measure): Marks {
  const { at, near, degrees, long, tight } = where(place, w, h), marks: Mark[] = [], lines: number[][] = [], shown: { name: Text; n: number; x: number; y: number }[] = [];
  for (const [id, chains] of Object.entries(figures)) {
    const seen = new Set<string>(), sum = [0, 0];
    for (const c of chains) for (let i = 0; i + 1 < c.length; i += 2) {
      const a = at(c[i]! / 10, c[i + 1]! / 10);
      if (!a?.in) continue;
      const key = `${c[i]},${c[i + 1]}`, here = near(found, a.x, a.y, tight);
      if (here && !seen.has(key)) { seen.add(key); sum[0]! += a.x; sum[1]! += a.y; }
      const b = i + 3 < c.length ? at(c[i + 2]! / 10, c[i + 3]! / 10) : null;
      if (b?.in && (here || near(found, b.x, b.y, tight))) lines.push([a.x / w, a.y / h, b.x / w, b.y / h]);
    }
    if (seen.size >= 3) shown.push({ name: (constellations as Record<string, Text>)[id]!, n: seen.size, x: sum[0]! / seen.size / w, y: sum[1]! / seen.size / h });
  }
  shown.sort((a, b) => b.n - a.n);
  shown.forEach((s, i) => marks.push({ x: s.x, y: s.y, kind: 'figure', name: s.name, rank: 10 + i, r: 0 }));
  for (const [i, name] of names) {
    const p = project(place.lens, stars.at[3 * i]!, stars.at[3 * i + 1]!, stars.at[3 * i + 2]!), x = p && p[0] + w / 2 - 0.5, y = p && p[1] + h / 2 - 0.5;
    if (x === null || y === null || x < 0 || y < 0 || x >= w || y >= h || !near(found, x, y, tight)) continue; // behind a tree or a cloud, it has no name here
    marks.push({ x: x / w, y: y / h, kind: 'star', name: { en: name, pt: name }, rank: stars.mag[i]! < 1.7 ? 5 + stars.mag[i]! : 20 + 10 * stars.mag[i]!, r: 0.007 });
  }
  for (const c of things.clusters) {
    const p = at(c.ra, c.dec);
    if (!p?.in || (c.mag ?? 4) > (m.limit ?? 7)) continue;
    const r = Math.max(0.009 * long, degrees(c.size / 120));
    if (!found.some((q) => Math.hypot(q.x - p.x, q.y - p.y) < 3 * r)) continue; // no star around: something stands in front
    marks.push({ x: p.x / w, y: p.y / h, kind: 'cluster', name: { en: c.en, pt: c.pt }, rank: (c.en === c.id ? 48 : 24) + 5 * (c.mag ?? 3), r: Math.min(0.08, r / long) });
  }
  // Inside a cluster with a name of its own, like the Pleiades, one name is enough
  const groups = marks.filter((k) => k.kind === 'cluster' && k.rank < 48), alone = marks.filter((k) => k.kind !== 'star' || !groups.some((c) => Math.hypot((c.x - k.x) * w, (c.y - k.y) * h) < c.r * long));
  return { lines: lines.map((l) => l.map((v) => Math.round(v * 1e4) / 1e4)), marks: alone.sort((a, b) => a.rank - b.rank).map((k) => ({ ...k, x: Math.round(k.x * 1e4) / 1e4, y: Math.round(k.y * 1e4) / 1e4, r: Math.round(k.r * 1e4) / 1e4, rank: Math.round(k.rank) })), figures: shown.slice(0, 3).map((s) => s.name) };
}

/** Bright points, among stars, that are on no list of ours. Lamps and leaves are kept out as far as we can: the point stands clear, with known stars around it. */
export function strangers(place: Place, w: number, h: number, found: Point[], stars: Stars, things: Things, taken: Mark[] = []): Mark[] {
  const { at, long, tight, degrees } = where(place, w, h), known = place.matches.map((m) => found[m.point]!).filter(Boolean);
  const light = place.matches.filter((m) => stars.mag[m.star]! < 3.2).map((m) => found[m.point]!.flux).sort((a, b) => a - b);
  if (light.length < 4) return [];
  const inside: { x: number; y: number }[] = [];
  for (let i = 0; i < stars.n; i++) {
    const p = project(place.lens, stars.at[3 * i]!, stars.at[3 * i + 1]!, stars.at[3 * i + 2]!);
    if (p) inside.push({ x: p[0] + w / 2 - 0.5, y: p[1] + h / 2 - 0.5 });
  }
  const blobs = things.clusters.flatMap((c) => { const p = at(c.ra, c.dec); return p ? [{ ...p, r: Math.max(tight * 2, degrees(c.size / 60)) }] : []; });
  return found.filter((p) => p.clear && p.flux > light[light.length >> 1]!
    && !inside.some((s) => Math.hypot(s.x - p.x, s.y - p.y) < 2 * tight)
    && !blobs.some((b) => Math.hypot(b.x - p.x, b.y - p.y) < b.r)
    && !taken.some((t) => Math.hypot(t.x * w - p.x, t.y * h - p.y) < Math.max(4 * tight, degrees(1)))
    && known.filter((k) => Math.hypot(k.x - p.x, k.y - p.y) < 0.15 * long).length >= 4)
    .slice(0, 3).map((p) => ({ x: p.x / w, y: p.y / h, kind: 'unknown', name: { en: 'We do not know yet', pt: 'Não sabemos ainda' }, rank: 8, r: 0.012 }));
}

/** What the date adds. `when` in milliseconds, UTC. */
export function nightOf(place: Place, w: number, h: number, found: Point[], stars: Stars, things: Things, m: Measure, when: number): Night {
  const { at, degrees, tight } = where(place, w, h), out: Night = { marks: [], planets: [], moon: false, bursts: [], lists: { novae: false, supernovae: false } };
  const isStar = (p: Point) => place.matches.some((k) => stars.mag[k.star]! < 5 && found[k.point] === p);
  for (const b of planets(when)) {
    const p = at(b.ra, b.dec);
    if (b.body === 'moon') {
      if (p?.in) { out.moon = true; out.marks.push({ x: p.x / w, y: p.y / h, kind: 'moon', name: BODIES.moon, rank: 2, r: Math.min(0.06, degrees(1) / Math.max(w, h)) }); }
      continue;
    }
    if (!p?.in || b.sun < 8) continue; // too close to the Sun to show at night
    // half a day of error in the date moves a planet by half a degree or less
    const dot = found.slice(0, 80).find((q) => !isStar(q) && Math.hypot(q.x - p.x, q.y - p.y) < Math.max(tight, degrees(0.6)));
    out.planets.push({ name: BODIES[b.body], seen: !!dot });
    if (dot) out.marks.push({ x: dot.x / w, y: dot.y / h, kind: 'planet', name: BODIES[b.body], rank: 1, r: 0.012 });
  }
  const day = new Date(when).toISOString().slice(0, 10);
  out.lists = { novae: day >= '2008-03-07' && day <= things.read, supernovae: day >= '2008-01-01' && day <= things.supernovae_until };
  for (const [what, list] of [['nova', things.novae], ['supernova', things.supernovae]] as const) for (const e of list) {
    const since = (when - Date.parse(`${e.day}T12:00:00Z`)) / DAY, p = at(e.ra, e.dec);
    if (!p?.in || since < -3 || since > 60) continue;
    // A photo that goes deeper than our list has no limit measured: then the brightness of the last stars of the list is what we can promise
    const bright = m.limit !== null ? e.mag < m.limit - 0.3 : e.mag < DEEP - 0.3 && m.seen > m.inside / 2 ? true : null;
    out.bursts.push({ ...e, what, bright });
    if (bright) out.marks.push({ x: p.x / w, y: p.y / h, kind: 'event', name: { en: `${what} ${e.name}`, pt: `${what} ${e.name}` }, rank: 3, r: 0.014 });
  }
  out.bursts.sort((a, b) => a.mag - b.mag);
  return out;
}
