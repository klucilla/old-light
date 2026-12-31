/**
 * Which piece of the sky is in a photo. The rule for "it fits" is in modules/sky/README.md and was written before this file.
 *
 * The idea is the one of tetra3 (ESA, https://github.com/esa/tetra3) and cedar-solve (https://github.com/smroid/cedar-solve), both
 * under Apache 2.0: shapes made by a few stars, and a chance of being wrong that decides. The code is ours. Here the shape is a
 * triangle with its real size, and the zoom of the photo is tried in steps, because a phone sees too wide for shapes without a size.
 */
import type { Point } from './points.ts';

/** Stars from the brightest to the faintest: x, y, z on a ball, and the magnitude. */
export type Stars = { n: number; at: Float64Array; mag: Float32Array };
/** Turn, zoom, bend. `cx` and `cy` say how far from the middle of the photo the axis of the lens falls: only after the photo was accepted. */
export type Lens = { r: number[]; f: number; a: number; b: number; cx?: number; cy?: number };
export type Match = { point: number; star: number; off: number };
export type Place = {
  ra: number; dec: number;
  /** degrees from the top of the photo to the north, towards the left */
  turn: number;
  mirrored: boolean;
  /** degrees on the long side */
  wide: number;
  lens: Lens; matches: Match[]; tried: number;
  /** base 10 */
  chance: number;
  judged: number; median: number; size: number;
};
export type Answer = { place: Place | null; why: string; tried: number };

export const RULE = { near: 0.002, points: 200, matches: 12, judged: 5, chance: -9, median: 0.5, narrow: 8, wide: 120 };
const DEG = Math.PI / 180;

export function ball(ra: ArrayLike<number>, dec: ArrayLike<number>, mag: ArrayLike<number>): Stars {
  const n = ra.length, at = new Float64Array(3 * n);
  for (let i = 0; i < n; i++) {
    const a = ra[i]! * DEG, d = dec[i]! * DEG;
    at[3 * i] = Math.cos(d) * Math.cos(a); at[3 * i + 1] = Math.cos(d) * Math.sin(a); at[3 * i + 2] = Math.sin(d);
  }
  return { n, at, mag: Float32Array.from(mag) };
}

/** `stars.bin`, as modules/sky/sky/stars.py writes it: how many, all the RA, all the Dec, and the magnitudes. */
export function unpack(b: Uint8Array): Stars {
  const n = new DataView(b.buffer, b.byteOffset, b.byteLength).getUint32(0, true), three = (o: number) => (b[o]! | (b[o + 1]! << 8) | (b[o + 2]! << 16)) / 2 ** 24, all = range(n);
  return ball(all.map((i) => three(4 + 3 * i) * 360), all.map((i) => three(4 + 3 * n + 3 * i) * 180 - 90), all.map((i) => b[4 + 6 * n + i]! / 20 - 2));
}

/** From an angle to the axis of the lens, to a distance on the photo in units of `f`. A straight lens has a = 1/3 and b = 2/15. */
const bend = (t: number, l: Lens) => t * (1 + t * t * (l.a + t * t * l.b));
const unbend = (r: number, l: Lens): number => {
  let t = Math.atan(r);
  for (let i = 0; i < 12; i++) {
    const t2 = t * t, slope = 1 + t2 * (3 * l.a + 5 * t2 * l.b);
    if (slope < 0.05) return NaN;
    const step = (bend(t, l) - r) / slope;
    t -= step;
    if (Math.abs(step) < 1e-10) break;
  }
  return t;
};

/** Where a star falls, from the center of the photo, to the right and down. Null behind the camera or past the edge of what the lens describes. */
export function project(l: Lens, x: number, y: number, z: number): [number, number] | null {
  const r = l.r, u = r[0]! * x + r[1]! * y + r[2]! * z, v = r[3]! * x + r[4]! * y + r[5]! * z, c = r[6]! * x + r[7]! * y + r[8]! * z;
  if (c < 0.2) return null;
  const s = Math.hypot(u, v), t = Math.atan2(s, c), t2 = t * t;
  if (1 + t2 * (3 * l.a + 5 * t2 * l.b) < 0.05) return null;
  const k = s < 1e-12 ? l.f : (l.f * bend(t, l)) / s;
  return [u * k + (l.cx ?? 0), v * k + (l.cy ?? 0)];
}

const ray = (x: number, y: number, l: Lens): [number, number, number] => {
  const d = Math.hypot(x, y), t = unbend(d / l.f, l), s = d < 1e-9 ? 0 : Math.sin(t) / d;
  return [x * s, y * s, Math.cos(t)];
};

/** The frame that a pair of directions makes: the middle, the way from one to the other, and the one that stands on both. */
function frame(out: Float64Array, ax: number, ay: number, az: number, bx: number, by: number, bz: number): Float64Array {
  let mx = ax + bx, my = ay + by, mz = az + bz, dx = bx - ax, dy = by - ay, dz = bz - az;
  const m = 1 / Math.sqrt(mx * mx + my * my + mz * mz), d = 1 / Math.sqrt(dx * dx + dy * dy + dz * dz);
  mx *= m; my *= m; mz *= m; dx *= d; dy *= d; dz *= d;
  out[0] = mx; out[1] = my; out[2] = mz; out[3] = dx; out[4] = dy; out[5] = dz;
  out[6] = my * dz - mz * dy; out[7] = mz * dx - mx * dz; out[8] = mx * dy - my * dx;
  return out;
}

/** The turn from the sky to the photo, when frame S on the sky is frame P on the photo. */
function turnOf(r: Float64Array, S: Float64Array, P: Float64Array, flip: number): void {
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r[3 * i + j] = P[i]! * S[j]! + P[3 + i]! * S[3 + j]! + flip * P[6 + i]! * S[6 + j]!;
}

/** Chance (base 10) that at least `k` of `n` points fall near a star by luck. */
export function luck(n: number, k: number, p: number): number {
  if (k <= 0) return 0;
  if (p <= 0) return -Infinity;
  if (p >= 1) return 0;
  let log = 0;
  for (let i = 0; i < k; i++) log += Math.log((n - i) / (i + 1));
  log += k * Math.log(p) + (n - k) * Math.log1p(-p);
  let sum = 1, term = 1;
  for (let i = k; i < n; i++) { term *= ((n - i) / (i + 1)) * (p / (1 - p)); sum += term; if (term < 1e-12 * sum) break; }
  return Math.min(0, (log + Math.log(sum)) / Math.LN10);
}

/** `low` is how far down from the middle this reading goes: the whole photo, or only its upper half. */
type Frame = { w: number; h: number; low: number; px: Float64Array; py: Float64Array; n: number };

/** The stars of the list that a lens puts inside the photo, the brightest first, at most `most`. */
function inside(stars: Stars, l: Lens, fr: Frame, most: number, upTo = stars.n): { id: number; x: number; y: number }[] {
  const out = [], hw = fr.w / 2, hh = fr.h / 2, reach = Math.cos(Math.min(1.35, unbend(Math.hypot(hw, hh) / l.f, l) * 1.05 || 1.35)), r = l.r, at = stars.at;
  for (let i = 0; i < upTo && out.length < most; i++) {
    const x = at[3 * i]!, y = at[3 * i + 1]!, z = at[3 * i + 2]!;
    if (r[6]! * x + r[7]! * y + r[8]! * z < reach) continue;
    const p = project(l, x, y, z);
    if (p && Math.abs(p[0]) < hw && p[1] > -hh && p[1] < fr.low) out.push({ id: i, x: p[0], y: p[1] });
  }
  return out;
}

/** Each point with its nearest star and each star with its nearest point, when both agree. */
function pair(fr: Frame, use: ArrayLike<number>, there: { id: number; x: number; y: number }[], near: number): Match[] {
  const cell = near, map = new Map<number, number[]>(), key = (i: number, j: number) => (j + 5000) * 10007 + i + 5000;
  there.forEach((s, i) => { const k = key(Math.floor(s.x / cell), Math.floor(s.y / cell)); const c = map.get(k); if (c) c.push(i); else map.set(k, [i]); });
  const best = new Map<number, Match>();
  for (let u = 0; u < use.length; u++) {
    const p = use[u]!, x = fr.px[p]!, y = fr.py[p]!, i = Math.floor(x / cell), j = Math.floor(y / cell);
    let who = -1, off = near;
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) for (const s of map.get(key(i + a, j + b)) ?? []) { const d = Math.hypot(there[s]!.x - x, there[s]!.y - y); if (d < off) { off = d; who = s; } }
    if (who < 0) continue;
    const id = there[who]!.id, old = best.get(id);
    if (!old || off < old.off) best.set(id, { point: p, star: id, off });
  }
  return [...best.values()];
}

/** The lens that brings the matches closest, by least squares: three turns, the zoom, and the bend when there are enough stars. */
function fit(l: Lens, stars: Stars, fr: Frame, m: Match[], free: number, rounds = 4): Lens {
  let now: Lens = { ...l, r: [...l.r] };
  const scale = fr.w / 2;
  for (let round = 0; round < rounds; round++) {
    const A = Array.from({ length: free }, () => new Float64Array(free + 1));
    const row = (g: number[], d: number, w: number) => { for (let i = 0; i < free; i++) { for (let j = 0; j < free; j++) A[i]![j]! += w * g[i]! * g[j]!; A[i]![free]! += w * g[i]! * d; } };
    for (const { point, star } of m) {
      const s = [stars.at[3 * star]!, stars.at[3 * star + 1]!, stars.at[3 * star + 2]!] as const, p0 = project(now, ...s);
      if (!p0) continue;
      const gx: number[] = [], gy: number[] = [];
      for (let q = 0; q < free; q++) {
        const h = 1e-5, p1 = project(nudge(now, q, h), ...s) ?? p0;
        gx.push((p1[0] - p0[0]) / h); gy.push((p1[1] - p0[1]) / h);
      }
      const dx = fr.px[point]! - p0[0], dy = fr.py[point]! - p0[1], w = 1 / (1 + (dx * dx + dy * dy) / (scale * 0.0015) ** 2);
      row(gx, dx, w); row(gy, dy, w);
    }
    // a soft hold on the bend, so that a few stars cannot twist it
    if (free > 4) { const hold = (scale * 0.002) ** 2; A[4]![4]! += hold / 0.3 ** 2; if (free > 5) A[5]![5]! += hold / 0.3 ** 2; for (let q = 6; q < free; q++) A[q]![q]! += hold / 0.02 ** 2; }
    const step = gauss(A, free);
    if (!step) return now;
    for (let q = 0; q < free; q++) now = nudge(now, q, step[q]!);
  }
  return now;
}

function nudge(l: Lens, q: number, h: number): Lens {
  if (q === 3) return { ...l, f: l.f * Math.exp(h) };
  if (q === 4) return { ...l, a: l.a + h };
  if (q === 5) return { ...l, b: l.b + h };
  if (q === 6) return { ...l, cx: (l.cx ?? 0) + h * l.f };
  if (q === 7) return { ...l, cy: (l.cy ?? 0) + h * l.f };
  const c = Math.cos(h), s = Math.sin(h), i = (q + 1) % 3, j = (q + 2) % 3, r = [...l.r];
  for (let k = 0; k < 3; k++) { const a = l.r[3 * i + k]!, b = l.r[3 * j + k]!; r[3 * i + k] = c * a - s * b; r[3 * j + k] = s * a + c * b; }
  return { ...l, r };
}

function gauss(A: Float64Array[], n: number): number[] | null {
  for (let i = 0; i < n; i++) {
    let p = i;
    for (let k = i + 1; k < n; k++) if (Math.abs(A[k]![i]!) > Math.abs(A[p]![i]!)) p = k;
    if (Math.abs(A[p]![i]!) < 1e-12) return null;
    [A[i], A[p]] = [A[p]!, A[i]!];
    for (let k = 0; k < n; k++) if (k !== i) { const c = A[k]![i]! / A[i]![i]!; for (let j = i; j <= n; j++) A[k]![j]! -= c * A[i]![j]!; }
  }
  return A.map((row, i) => row[n]! / row[i]!);
}

const range = (n: number) => Array.from({ length: n }, (_, i) => i);
const median = (v: number[]) => (v.length ? [...v].sort((a, b) => a - b)[v.length >> 1]! : Infinity);

/** From a rough place to the best lens: close to the center first, then everything, each time with less room. */
function settle(l: Lens, stars: Stars, fr: Frame, use: number[], near: number): { lens: Lens; m: Match[] } {
  let lens = l, m: Match[] = [];
  const all = Math.hypot(fr.w, fr.h) / 2;
  for (const [part, room, free] of [[0.55, 5, 4], [0.75, 4, 4], [1, 3.5, 5], [1, 2, 6], [1, 1.3, 6], [1, 1, 6]] as const) {
    const some = use.filter((p) => Math.hypot(fr.px[p]!, fr.py[p]!) < part * all), there = inside(stars, lens, fr, Math.max(20, use.length));
    m = pair(fr, some, there, near * room);
    if (m.length < 5) return { lens, m };
    lens = fit(lens, stars, fr, m, m.length < 8 ? 4 : m.length < 12 ? Math.min(5, free) : free);
  }
  return { lens, m: pair(fr, use, inside(stars, lens, fr, use.length), near) };
}

/** The rule. The lens comes from one half of the points, and the other half judges it. */
function judge(l: Lens, stars: Stars, fr: Frame, near: number, tried: number) {
  const { lens, m } = settle(l, stars, fr, range(fr.n), near);
  if (m.length < RULE.matches) return { lens, m, chance: 0, judged: 0, median: Infinity };
  const order = [...m].sort((a, b) => a.point - b.point), makes = order.filter((_, i) => i % 2 === 0), makers = new Set(makes.map((x) => x.point)), taken = new Set(makes.map((x) => x.star));
  const half = fit(lens, stars, fr, makes, makes.length < 8 ? 4 : 6, 6);
  const judges = range(fr.n).filter((p) => !makers.has(p)), there = inside(stars, half, fr, fr.n).filter((s) => !taken.has(s.id));
  const right = pair(fr, judges, there, near), p = (there.length * Math.PI * near * near) / (fr.w * (fr.h / 2 + fr.low));
  return { lens, m, chance: Math.min(0, luck(judges.length, right.length, p) + Math.log10(Math.max(1, tried))), judged: right.length, median: median(m.map((x) => x.off)) };
}

/** After a photo was accepted by the rule: the same lens measured again with more stars, and with its axis free. It never decides if a photo fits. */
export function refine(place: Place, w: number, h: number, found: Point[], stars: Stars, most = 800): Place {
  const n = Math.min(most, found.length), fr: Frame = { w, h, low: h / 2, n, px: Float64Array.from(found.slice(0, n), (p) => p.x + 0.5 - w / 2), py: Float64Array.from(found.slice(0, n), (p) => p.y + 0.5 - h / 2) };
  const near = RULE.near * Math.max(w, h);
  let lens = place.lens, m = place.matches;
  for (const room of [1, 1, 0.7, 0.7]) {
    const more = pair(fr, range(n), inside(stars, lens, fr, n), near * room);
    if (more.length < 40) break;
    m = more;
    lens = fit(lens, stars, fr, m, 8, 3);
  }
  return { ...place, lens, matches: m };
}

const STEP = 1.06, SUB = 0.022; // from one width to the next, and the three zooms tried inside each step
const LOOSE = 0.038, TIGHT = 0.015; // how far the first side of a triangle may be from the width that is tried, and the other two from the first

/** The sky as the six faces of a cube, `side` cells wide each. Which cells have a bright star within `near` (radians). One look says if a point of the photo could be a star. */
function map(stars: Stars, n: number, near: number, side: number): Uint8Array {
  const m = new Uint8Array(6 * side * side), at = stars.at, k = Math.ceil(near * 1.8 * side) + 1;
  for (let i = 0; i < n; i++) {
    const x = at[3 * i]!, y = at[3 * i + 1]!, z = at[3 * i + 2]!, big = Math.max(Math.abs(x), Math.abs(y), Math.abs(z)), e = Math.abs(x) === big ? 0 : 1;
    // points of a small square on the sky, close enough to leave no hole
    const u = e === 0 ? [0, 1, 0] : [1, 0, 0], dot = u[0]! * x + u[1]! * y, a = [u[0]! - dot * x, u[1]! - dot * y, -dot * z], al = Math.hypot(a[0]!, a[1]!, a[2]!);
    a[0]! /= al; a[1]! /= al; a[2]! /= al;
    const b = [y * a[2]! - z * a[1]!, z * a[0]! - x * a[2]!, x * a[1]! - y * a[0]!];
    for (let p = -k; p <= k; p++) for (let q = -k; q <= k; q++) {
      const s = (p / k) * near, t = (q / k) * near;
      if (s * s + t * t <= near * near) m[cellOf(x + s * a[0]! + t * b[0]!, y + s * a[1]! + t * b[1]!, z + s * a[2]! + t * b[2]!, side)] = 1;
    }
  }
  return m;
}

function cellOf(x: number, y: number, z: number, side: number): number {
  const ax = Math.abs(x), ay = Math.abs(y), az = Math.abs(z);
  let face, u, v;
  if (ax >= ay && ax >= az) { face = x > 0 ? 0 : 1; u = y / ax; v = z / ax; }
  else if (ay >= az) { face = y > 0 ? 2 : 3; u = x / ay; v = z / ay; }
  else { face = z > 0 ? 4 : 5; u = x / az; v = y / az; }
  return (face * side + Math.min(side - 1, ((v + 1) * side) >> 1)) * side + Math.min(side - 1, ((u + 1) * side) >> 1);
}

type Shape = { to: Int32Array; far: Float64Array }[];

/** For the brightest `n` stars, the others closer than `reach`, in order of distance. */
function around(stars: Stars, n: number, reach: number): Shape {
  const at = stars.at, c = Math.cos(reach), next: Shape = [], order = Int32Array.from(range(n)).sort((a, b) => at[3 * a + 2]! - at[3 * b + 2]!), z = Float64Array.from(order, (i) => at[3 * i + 2]!);
  for (let i = 0; i < n; i++) {
    const x = at[3 * i]!, y = at[3 * i + 1]!, h = at[3 * i + 2]!, list: number[] = [], far: number[] = [];
    for (let k = from(z, h - reach); k < n && z[k]! <= h + reach; k++) {
      const j = order[k]!, d = x * at[3 * j]! + y * at[3 * j + 1]! + h * z[k]!;
      if (d > c && j !== i) { list.push(j); far.push(Math.acos(Math.min(1, d))); }
    }
    const by = range(list.length).sort((a, b) => far[a]! - far[b]!);
    next.push({ to: Int32Array.from(by, (k) => list[k]!), far: Float64Array.from(by, (k) => far[k]!) });
  }
  return next;
}

const from = (v: Float64Array, x: number) => { let a = 0, b = v.length; while (a < b) { const m = (a + b) >> 1; if (v[m]! < x) a = m + 1; else b = m; } return a; };

/** `against` is a place already found, when what is wanted is the sky of the other hand. */
export type Choice = { zooms?: number[]; limit?: number; now?: () => number; against?: Place };

/** The points that the search uses, from the brightest. No more than three of them in the same small corner: a row of lights or a branch is not a constellation. */
export function chosen(found: Point[], long: number): Point[] {
  const out: Point[] = [], room = 0.012 * long;
  for (const p of found) {
    if (out.length === RULE.points) break;
    let near = 0;
    for (const q of out) if (Math.abs(q.x - p.x) < room && Math.abs(q.y - p.y) < room) near++;
    if (near < 3) out.push(p);
  }
  return out;
}

/** `w` and `h` of the work image, its points from the brightest, and the stars. */
export function solve(w: number, h: number, found: Point[], stars: Stars, choice: Choice = {}): Answer {
  const now = choice.now ?? (() => performance.now()), end = now() + (choice.limit ?? 60_000), long = Math.max(w, h), near = RULE.near * long;
  // three readings of the same photo: only its upper half, without the ground or the water. What is clear, for a photo with trees and roofs. And everything, for a sky full of stars
  const read = (l: Point[], low: number): Frame[] => {
    const c = chosen(l, long);
    return c.length < RULE.matches ? [] : [{ w, h, low, n: c.length, px: Float64Array.from(c, (p) => p.x + 0.5 - w / 2), py: Float64Array.from(c, (p) => p.y + 0.5 - h / 2) }];
  };
  const frames = [...read(found.filter((p) => p.y + 0.5 < h / 2), 0), ...read(found.filter((p) => p.clear), h / 2), ...read(found, h / 2)];
  if (!frames.length) return { place: null, why: 'few points', tried: 0 };
  let tried = choice.against?.tried ?? 0;
  const seen = new Set<string>();
  const at = stars.at, S = new Float64Array(9), r = new Float64Array(9), angle = (a: number[], b: number[]) => Math.acos(Math.min(1, a[0]! * b[0]! + a[1]! * b[1]! + a[2]! * b[2]!));
  // all the widths with the brightest points first, and only then deeper, in the wide ones: there are fewer places to try, and more stars to choose from
  const all = choice.zooms ?? zooms(), deep = all.filter((z) => z > 60).sort((a, b) => (a < 75 ? 1000 - a : a) - (b < 75 ? 1000 - b : b));
  for (const [round, widths] of [all, deep].entries()) for (const zoom of widths) {
    const l0 = { r: [], f: long / 2 / Math.tan((zoom / 2) * DEG), a: 1 / 3, b: 2 / 15 }, corner = Math.atan(Math.hypot(w, h) / 2 / l0.f);
    // the list down to where a photo of this width would hold about 25 stars, and the corners of the triangles from the brightest 16
    const part = (4 * Math.atan(w / 2 / l0.f) * Math.atan(h / 2 / l0.f)) / (4 * Math.PI), many = Math.min(stars.n, Math.max(round ? 450 : 120, Math.round(25 / part))), tops = Math.min(many, Math.max(round ? 250 : 80, Math.round(16 / part)));
    const next = around(stars, tops, Math.min(1.4, 2 * corner * 1.05)), first = round ? 16 : tops > 2000 ? 9 : 11, before = round ? 11 : 2;
    const net = 0.024 * Math.tan((zoom / 2) * DEG), side = Math.min(1024, 2 ** Math.ceil(Math.log2(2 / net))), there = map(stars, many, net, side);
    for (const fr of frames) {
    const n = fr.n, top = Math.min(n, first);
    // the same points through three zooms, so that the step between two widths can be large
    const views = [-1, 0, 1].map((v) => range(Math.min(n, 40)).map((i) => ray(fr.px[i]!, fr.py[i]!, { ...l0, f: l0.f / (1 + v * SUB) }))), rays = views[1]!, flat = views.map((v) => Float64Array.from(v.flat()));
    for (let c = before; c < top; c++) {
      const rough: { hits: number; l: Lens }[] = [];
      for (let b = 1; b < c; b++) for (let a = 0; a < b; a++) {
        const A = rays[a]!, B = rays[b]!, C = rays[c]!, ab = angle(A, B), ac = angle(A, C), bc = angle(B, C);
        if (Math.min(ab, ac, bc) < 0.12 * corner) continue;
        const hand = A[0]! * (B[1]! * C[2]! - B[2]! * C[1]!) + A[1]! * (B[2]! * C[0]! - B[0]! * C[2]!) + A[2]! * (B[0]! * C[1]! - B[1]! * C[0]!);
        const P = views.map((v) => frame(new Float64Array(9), ...(v[a]! as [number, number, number]), ...(v[b]! as [number, number, number])));
        for (let i = 0; i < tops; i++) {
          const { to, far } = next[i]!, sx = at[3 * i]!, sy = at[3 * i + 1]!, sz = at[3 * i + 2]!;
          for (let u = from(far, ab * (1 - LOOSE)); u < far.length && far[u]! < ab * (1 + LOOSE); u++) {
            // the first side gives the zoom, and the other two have to follow it
            const size = far[u]! / ab, end = ac * size * (1 + TIGHT);
            let v = from(far, ac * size * (1 - TIGHT));
            if (v === far.length || far[v]! > end) continue;
            const j = to[u]!, tx = at[3 * j]!, ty = at[3 * j + 1]!, tz = at[3 * j + 2]!, least = Math.cos(bc * size * (1 + TIGHT)), most = Math.cos(bc * size * (1 - TIGHT));
            for (; v < far.length && far[v]! < end; v++) {
              const k = to[v]!;
              if (k === j) continue;
              const ux = at[3 * k]!, uy = at[3 * k + 1]!, uz = at[3 * k + 2]!, d = tx * ux + ty * uy + tz * uz;
              if (d < least || d > most) continue;
              // seen from inside, with y down, the sky keeps the hand of the photo. A mirrored photo changes it
              const flip = hand * (sx * (ty * uz - tz * uy) + sy * (tz * ux - tx * uz) + sz * (tx * uy - ty * ux)) > 0 ? 1 : -1, view = size < 1 - SUB / 2 ? 0 : size > 1 + SUB / 2 ? 2 : 1, q = flat[view]!;
              turnOf(r, frame(S, sx, sy, sz, tx, ty, tz), P[view]!, flip);
              tried++;
              // the points of the photo, turned to the sky. Most wrong places show after the first 14
              let hits = 0;
              for (let g = 0; g < q.length; g += 3) {
                const x = q[g]!, y = q[g + 1]!, e = q[g + 2]!;
                hits += there[cellOf(r[0]! * x + r[3]! * y + r[6]! * e, r[1]! * x + r[4]! * y + r[7]! * e, r[2]! * x + r[5]! * y + r[8]! * e, side)]!;
                if (g === 39 && hits < 5) break;
              }
              if (hits < 9) continue;
              const l: Lens = { ...l0, r: Array.from(r), f: l0.f / size }, sure = quick(stars, l, fr, rays.length, many);
              if (sure >= 7) rough.push({ hits: sure, l });
            }
          }
        }
      }
      rough.sort((x, y) => y.hits - x.hits);
      for (const { l } of rough.slice(0, 20)) {
        const id = frames.indexOf(fr) + [l.r[6]!, l.r[7]!, l.r[8]!, l.r[0]!, l.r[1]!].map((x) => Math.round(x * 25)).join() + Math.round(Math.log(l.f) * 12);
        if (seen.has(id)) continue;
        seen.add(id);
        const j = judge(l, stars, fr, near, tried), wide = (2 * unbend(long / 2 / j.lens.f, j.lens)) / DEG;
        if (j.m.length < RULE.matches || j.judged < RULE.judged || j.chance > RULE.chance || j.median > RULE.median * near || !(wide >= RULE.narrow && wide <= RULE.wide)) continue;
        const place = tell(j.lens, j.m, tried, j, wide, near);
        if (choice.against) { if (place.mirrored === choice.against.mirrored) continue; return { place, why: '', tried }; }
        // A lake shows the sky twice, once in each hand. When that may be, the other one is looked for with the same lens, and the stronger stays: water shows fewer stars
        if (!place.mirrored && place.matches.some((m) => fr.py[m.point]! < 0)) return { place, why: '', tried };
        const other = solve(w, h, found, stars, { now, limit: end - now(), zooms: [wide, wide / STEP, wide * STEP], against: place });
        return { place: other.place && other.place.chance < place.chance ? other.place : place, why: '', tried: other.tried };
      }
      if (now() > end) return { place: null, why: 'time', tried };
    }
    }
  }
  return { place: null, why: 'no fit', tried };
}

/** How many of the brightest points have a star near, with a wide net: the lens is not known yet. */
function quick(stars: Stars, l: Lens, fr: Frame, top: number, many: number): number {
  const there = inside(stars, l, fr, 60, many), net = 0.012 * Math.max(fr.w, fr.h), used = new Uint8Array(there.length);
  let hits = 0;
  for (let p = 0; p < top; p++) for (let s = 0; s < there.length; s++) if (!used[s] && Math.abs(there[s]!.x - fr.px[p]!) < net && Math.abs(there[s]!.y - fr.py[p]!) < net) { used[s] = 1; hits++; break; }
  return hits;
}

/** The widths to try, in degrees on the long side. The usual ones of a phone come first. */
export function zooms(): number[] {
  const all: number[] = [];
  for (let z = RULE.narrow; z < RULE.wide; z *= STEP) all.push(z);
  return all.sort((a, b) => Math.abs(Math.log(a / 68)) - Math.abs(Math.log(b / 68)));
}

function tell(lens: Lens, matches: Match[], tried: number, j: { chance: number; judged: number; median: number }, wide: number, size: number): Place {
  const r = lens.r, det = r[0]! * (r[4]! * r[8]! - r[5]! * r[7]!) - r[1]! * (r[3]! * r[8]! - r[5]! * r[6]!) + r[2]! * (r[3]! * r[7]! - r[4]! * r[6]!);
  const ra = (Math.atan2(r[7]!, r[6]!) / DEG + 360) % 360, dec = Math.asin(Math.max(-1, Math.min(1, r[8]!))) / DEG;
  return { ra, dec, turn: Math.atan2(-r[2]!, -r[5]!) / DEG, mirrored: det < 0, wide, lens, matches, tried, chance: j.chance, judged: j.judged, median: j.median, size };
}
