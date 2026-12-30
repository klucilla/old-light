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

/** The turn that takes the stars s1, s2 to the rays p1, p2, by the frame that each pair makes. */
function turnOf(s1: number[], s2: number[], p1: number[], p2: number[], flip: number): number[] {
  const frame = (a: number[], b: number[], sign: number) => {
    const m = [a[0]! + b[0]!, a[1]! + b[1]!, a[2]! + b[2]!], d = [b[0]! - a[0]!, b[1]! - a[1]!, b[2]! - a[2]!];
    const ml = Math.hypot(m[0]!, m[1]!, m[2]!), dl = Math.hypot(d[0]!, d[1]!, d[2]!);
    for (let i = 0; i < 3; i++) { m[i]! /= ml; d[i]! /= dl; }
    return [m, d, [sign * (m[1]! * d[2]! - m[2]! * d[1]!), sign * (m[2]! * d[0]! - m[0]! * d[2]!), sign * (m[0]! * d[1]! - m[1]! * d[0]!)]];
  };
  const S = frame(s1, s2, 1), P = frame(p1, p2, flip), r = new Array<number>(9).fill(0);
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) for (let k = 0; k < 3; k++) r[3 * i + j]! += P[k]![i]! * S[k]![j]!;
  return r;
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

type Frame = { w: number; h: number; px: Float64Array; py: Float64Array; n: number };

/** The stars of the list that a lens puts inside the photo, the brightest first, at most `most`. */
function inside(stars: Stars, l: Lens, fr: Frame, most: number, upTo = stars.n): { id: number; x: number; y: number }[] {
  const out = [], hw = fr.w / 2, hh = fr.h / 2, reach = Math.cos(Math.min(1.35, unbend(Math.hypot(hw, hh) / l.f, l) * 1.05 || 1.35)), r = l.r, at = stars.at;
  for (let i = 0; i < upTo && out.length < most; i++) {
    const x = at[3 * i]!, y = at[3 * i + 1]!, z = at[3 * i + 2]!;
    if (r[6]! * x + r[7]! * y + r[8]! * z < reach) continue;
    const p = project(l, x, y, z);
    if (p && Math.abs(p[0]) < hw && Math.abs(p[1]) < hh) out.push({ id: i, x: p[0], y: p[1] });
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
  const right = pair(fr, judges, there, near), p = (there.length * Math.PI * near * near) / (fr.w * fr.h);
  return { lens, m, chance: Math.min(0, luck(judges.length, right.length, p) + Math.log10(Math.max(1, tried))), judged: right.length, median: median(m.map((x) => x.off)) };
}

/** After a photo was accepted by the rule: the same lens measured again with more stars, and with its axis free. It never decides if a photo fits. */
export function refine(place: Place, w: number, h: number, found: Point[], stars: Stars, most = 800): Place {
  const n = Math.min(most, found.length), fr: Frame = { w, h, n, px: Float64Array.from(found.slice(0, n), (p) => p.x + 0.5 - w / 2), py: Float64Array.from(found.slice(0, n), (p) => p.y + 0.5 - h / 2) };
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

type Shape = { stars: number; next: { to: Int32Array; far: Float64Array }[] };

/** For the brightest `n` stars, the others closer than `reach`, in order of distance. */
function around(stars: Stars, n: number, reach: number): Shape {
  const at = stars.at, c = Math.cos(reach), next = [];
  for (let i = 0; i < n; i++) {
    const list: [number, number][] = [];
    for (let j = 0; j < n; j++) {
      if (i === j) continue;
      const d = at[3 * i]! * at[3 * j]! + at[3 * i + 1]! * at[3 * j + 1]! + at[3 * i + 2]! * at[3 * j + 2]!;
      if (d > c) list.push([Math.acos(Math.min(1, d)), j]);
    }
    list.sort((a, b) => a[0] - b[0]);
    next.push({ to: Int32Array.from(list, (x) => x[1]), far: Float64Array.from(list, (x) => x[0]) });
  }
  return { stars: n, next };
}

const from = (v: Float64Array, x: number) => { let a = 0, b = v.length; while (a < b) { const m = (a + b) >> 1; if (v[m]! < x) a = m + 1; else b = m; } return a; };

export type Choice = { zooms?: number[]; limit?: number; now?: () => number };

/** `w` and `h` of the work image, its points from the brightest, and the stars. */
export function solve(w: number, h: number, found: Point[], stars: Stars, choice: Choice = {}): Answer {
  const n = Math.min(RULE.points, found.length), now = choice.now ?? (() => performance.now()), end = now() + (choice.limit ?? 60_000);
  if (n < RULE.matches) return { place: null, why: 'few points', tried: 0 };
  const fr: Frame = { w, h, n, px: Float64Array.from(found, (p) => p.x + 0.5 - w / 2), py: Float64Array.from(found, (p) => p.y + 0.5 - h / 2) };
  const long = Math.max(w, h), near = RULE.near * long;
  let tried = 0, kept: Place | null = null;
  const seen = new Set<string>();
  for (const zoom of choice.zooms ?? zooms()) {
    const l0 = { r: [], f: long / 2 / Math.tan((zoom / 2) * DEG), a: 1 / 3, b: 2 / 15 }, corner = Math.atan(Math.hypot(w, h) / 2 / l0.f);
    // as many stars of the list as would give about 25 in a photo of this width
    const part = ((2 * Math.atan(w / 2 / l0.f)) * (2 * Math.atan(h / 2 / l0.f))) / (4 * Math.PI), many = Math.min(stars.n, Math.max(120, Math.round(25 / part)));
    const shape = around(stars, many, Math.min(1.4, 2 * corner)), top = Math.min(n, many > 3000 ? 9 : 14), rays = range(Math.min(n, 40)).map((i) => ray(fr.px[i]!, fr.py[i]!, l0));
    const angle = (a: number[], b: number[]) => Math.acos(Math.min(1, a[0]! * b[0]! + a[1]! * b[1]! + a[2]! * b[2]!)), at = stars.at, star = (i: number) => [at[3 * i]!, at[3 * i + 1]!, at[3 * i + 2]!];
    const loose = 0.035, rough: { hits: number; l: Lens }[] = [];
    for (let c = 2; c < top; c++) for (let b = 1; b < c; b++) for (let a = 0; a < b; a++) {
      const A = rays[a]!, B = rays[b]!, C = rays[c]!, ab = angle(A, B), ac = angle(A, C), bc = angle(B, C);
      if (Math.min(ab, ac, bc) < 0.12 * corner) continue;
      const hand = A[0]! * (B[1]! * C[2]! - B[2]! * C[1]!) + A[1]! * (B[2]! * C[0]! - B[0]! * C[2]!) + A[2]! * (B[0]! * C[1]! - B[1]! * C[0]!);
      for (let i = 0; i < many; i++) {
        const { to, far } = shape.next[i]!;
        const c0 = from(far, ac * (1 - loose)), c1 = from(far, ac * (1 + loose));
        if (c0 === c1) continue;
        for (let u = from(far, ab * (1 - loose)); u < far.length && far[u]! < ab * (1 + loose); u++) {
          const j = to[u]!;
          for (let v = c0; v < c1; v++) {
            const k = to[v]!;
            if (k === j) continue;
            const d = Math.acos(Math.min(1, at[3 * j]! * at[3 * k]! + at[3 * j + 1]! * at[3 * k + 1]! + at[3 * j + 2]! * at[3 * k + 2]!));
            if (Math.abs(d / bc - 1) > loose) continue;
            const S = star(i), T = star(j), U = star(k), sky = S[0]! * (T[1]! * U[2]! - T[2]! * U[1]!) + S[1]! * (T[2]! * U[0]! - T[0]! * U[2]!) + S[2]! * (T[0]! * U[1]! - T[1]! * U[0]!);
            // seen from inside, with y down, the sky keeps the hand of the photo. A mirrored photo changes it
            const flip = hand * sky > 0 ? 1 : -1, r = turnOf(S, T, A, B, flip);
            tried++;
            const l: Lens = { ...l0, r, f: l0.f * ((far[u]! ? ab / far[u]! : 1)) };
            const hits = quick(stars, l, fr, rays.length, many);
            if (hits >= 7) rough.push({ hits, l });
          }
        }
      }
    }
    rough.sort((x, y) => y.hits - x.hits);
    for (const { l } of rough.slice(0, 40)) {
      const id = [l.r[6]!, l.r[7]!, l.r[8]!, l.r[0]!, l.r[1]!].map((x) => Math.round(x * 25)).join() + Math.round(Math.log(l.f) * 12);
      if (seen.has(id)) continue;
      seen.add(id);
      const j = judge(l, stars, fr, near, tried);
      const wide = (2 * unbend(long / 2 / j.lens.f, j.lens)) / DEG;
      if (j.m.length < RULE.matches || j.judged < RULE.judged || j.chance > RULE.chance || j.median > RULE.median * near || !(wide >= RULE.narrow && wide <= RULE.wide)) continue;
      const place = tell(j.lens, j.m, tried, j, wide, near);
      if (!place.mirrored) return { place, why: '', tried };
      if (!kept || place.chance < kept.chance) kept = place; // the mirrored sky only counts when the other one fails
    }
    if (now() > end) return { place: kept, why: kept ? '' : 'time', tried };
  }
  return { place: kept, why: kept ? '' : 'no fit', tried };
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
  for (let z = RULE.narrow; z < RULE.wide; z *= 1.045) all.push(z);
  return all.sort((a, b) => Math.abs(Math.log(a / 68)) - Math.abs(Math.log(b / 68)));
}

function tell(lens: Lens, matches: Match[], tried: number, j: { chance: number; judged: number; median: number }, wide: number, size: number): Place {
  const r = lens.r, det = r[0]! * (r[4]! * r[8]! - r[5]! * r[7]!) - r[1]! * (r[3]! * r[8]! - r[5]! * r[6]!) + r[2]! * (r[3]! * r[7]! - r[4]! * r[6]!);
  const ra = (Math.atan2(r[7]!, r[6]!) / DEG + 360) % 360, dec = Math.asin(Math.max(-1, Math.min(1, r[8]!))) / DEG;
  return { ra, dec, turn: Math.atan2(-r[2]!, -r[5]!) / DEG, mirrored: det < 0, wide, lens, matches, tried, chance: j.chance, judged: j.judged, median: j.median, size };
}
