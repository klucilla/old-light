/** The bright points of a photo, in order of brightness. No page here, only the sums, so that the same code runs on the phone and in the tests. */

export type Gray = { w: number; h: number; at: Float32Array };
/** `clear` when it stands on an even background, with nothing beside it: sure to be no leaf, but a star among many stars can fail. */
export type Point = { x: number; y: number; flux: number; clear?: boolean };

const TILE = 32; // pixels. The light behind the stars is measured in squares of this side
const STRONG = 5; // times the noise around
const REACH = 3; // pixels to each side of a point that count for its place and its light
const PLOT = 64; // pixels, the side of the pieces that are told apart as sky or ground
const WIDEST = 14; // pixels from the middle of a star to half of its light
export const LONGEST = 3000; // pixels on the longest side of the photo that is worked on

const middle = (v: Float32Array, n: number): number => {
  const s = v.subarray(0, n).sort();
  return n ? s[n >> 1]! : 0;
};

/** The light behind the stars and its noise, one number for each square, by the median. */
function behind({ w, h, at }: Gray) {
  const nx = Math.max(1, Math.round(w / TILE)), ny = Math.max(1, Math.round(h / TILE));
  const level = new Float32Array(nx * ny), noise = new Float32Array(nx * ny);
  const some = new Float32Array(4096);
  for (let j = 0; j < ny; j++)
    for (let i = 0; i < nx; i++) {
      const x0 = Math.floor((i * w) / nx), x1 = Math.floor(((i + 1) * w) / nx), y0 = Math.floor((j * h) / ny), y1 = Math.floor(((j + 1) * h) / ny);
      let n = 0;
      for (let y = y0; y < y1; y += 2) for (let x = x0 + (y & 2 ? 1 : 0); x < x1 && n < 4096; x += 2) some[n++] = at[y * w + x]!;
      const m = middle(some, n);
      for (let k = 0; k < n; k++) some[k] = Math.abs(some[k]! - m);
      level[j * nx + i] = m;
      noise[j * nx + i] = 1.4826 * middle(some, n);
    }
  const smooth = (v: Float32Array) => (x: number, y: number): number => {
    const u = Math.min(nx - 1, Math.max(0, ((x + 0.5) * nx) / w - 0.5)), t = Math.min(ny - 1, Math.max(0, ((y + 0.5) * ny) / h - 0.5));
    const i = Math.min(nx - 1, Math.floor(u)), j = Math.min(ny - 1, Math.floor(t)), i1 = Math.min(nx - 1, i + 1), j1 = Math.min(ny - 1, j + 1), a = u - i, b = t - j;
    return (v[j * nx + i]! * (1 - a) + v[j * nx + i1]! * a) * (1 - b) + (v[j1 * nx + i]! * (1 - a) + v[j1 * nx + i1]! * a) * b;
  };
  return { level: smooth(level), noise: smooth(noise), usual: middle(noise.slice(), noise.length) };
}

const RING = new Float32Array(32);
const WAYS = Array.from({ length: 16 }, (_, k) => [Math.cos((k * Math.PI) / 8), Math.sin((k * Math.PI) / 8)] as const);

/**
 * A star is a small round spot that stands alone. Leaves, snow and roofs are bright too, but they have something as bright beside them.
 * Its light is summed up to one and a half times its own size, because a bright star in a photo is a larger spot, and not a whiter one.
 */
function shape(soft: Float32Array, w: number, h: number, x: number, y: number, base: number): Point | null {
  const top = soft[y * w + x]! - base, far: number[] = [];
  for (const [c, s] of WAYS) {
    let r = 1;
    while (r <= WIDEST) {
      const i = Math.round(x + c * r), j = Math.round(y + s * r);
      if (i < 0 || j < 0 || i >= w || j >= h) return null;
      if (soft[j * w + i]! - base < top / 2) break;
      r++;
    }
    far.push(r);
  }
  const order = [...far].sort((a, b) => a - b), size = order[8]!, ring = 2.5 * size + 2;
  if (size > WIDEST || order[13]! > 3 * order[2]! + 1) return null;
  // what is around it: two rings, that have to be even. At the edge of a roof or of a tree, one side is dark and the other is not
  let n = 0;
  for (const [c, s] of WAYS) for (const r of [ring, ring * 1.35 + 1]) {
    const i = Math.round(x + c * r), j = Math.round(y + s * r);
    if (i >= 0 && j >= 0 && i < w && j < h) RING[n++] = soft[j * w + i]!;
  }
  if (n < 20) return null;
  const sorted = RING.subarray(0, n).sort(), under = sorted[n >> 1]!, tall = soft[y * w + x]! - under;
  if (sorted[Math.floor(n * 0.75)]! - sorted[Math.floor(n * 0.2)]! > 0.4 * tall) return null;
  const clear = sorted[Math.floor(n * 0.88)]! - sorted[Math.floor(n * 0.12)]! <= 0.4 * tall;
  const reach = Math.max(REACH, Math.ceil(1.5 * size)), limit = reach * reach + 1;
  let sx = 0, sy = 0, sum = 0;
  for (let j = -reach; j <= reach; j++)
    for (let i = -reach; i <= reach; i++) {
      if (i * i + j * j > limit || x + i < 0 || y + j < 0 || x + i >= w || y + j >= h) continue;
      const a = Math.max(0, soft[(y + j) * w + x + i]! - under);
      sum += a; sx += a * i; sy += a * j;
    }
  return sum > 0 ? { x: x + sx / sum, y: y + sy / sum, flux: sum, clear } : null;
}

export function points(photo: Gray): Point[] {
  const { w, h, at } = photo;
  const { level, noise, usual } = behind(photo), plain = 12 * Math.max(0.375 * usual, 0.4); // what is weaker than this may be only noise, and says nothing about the ground
  // a soft copy: a star covers a few pixels, a hot pixel only one
  const soft = new Float32Array(w * h);
  for (let y = 1; y < h - 1; y++)
    for (let x = 1, k = y * w + 1; x < w - 1; x++, k++)
      soft[k] = (4 * at[k]! + 2 * (at[k - 1]! + at[k + 1]! + at[k - w]! + at[k + w]!) + at[k - w - 1]! + at[k - w + 1]! + at[k + w - 1]! + at[k + w + 1]!) / 16;
  const plots = Math.ceil(w / PLOT), rows = Math.ceil(h / PLOT), tally = () => new Int32Array(plots * rows), good = tally(), bad = tally(), even = tally(), odd = tally();
  let out: Point[] = [];
  for (let y = REACH + 1; y < h - REACH - 1; y++)
    for (let x = REACH + 1, k = y * w + x; x < w - REACH - 1; x++, k++) {
      const v = soft[k]!;
      if (v < soft[k - 1]! || v <= soft[k + 1]! || v < soft[k - w]! || v <= soft[k + w]! || v < soft[k - w - 1]! || v < soft[k - w + 1]! || v <= soft[k + w - 1]! || v <= soft[k + w + 1]!) continue;
      const base = level(x, y);
      if (v - base < STRONG * Math.max(0.375 * noise(x, y), 0.4)) continue; // the soft copy has 0.375 of the noise
      const p = shape(soft, w, h, x, y, base), g = Math.floor(y / PLOT) * plots + Math.floor(x / PLOT);
      if (p) { out.push(p); good[g]!++; } else if (v - base > plain) bad[g]!++;
      if (p?.clear) even[g]!++; else if (v - base > plain) odd[g]!++;
    }
  // ground: a piece of the photo where most of what is bright does not look like a star
  const ground = (p: Point, good: Int32Array, bad: Int32Array) => {
    const i = Math.floor(p.x / PLOT), j = Math.floor(p.y / PLOT);
    let yes = 0, no = 0;
    for (let b = Math.max(0, j - 1); b <= Math.min(rows - 1, j + 1); b++) for (let a = Math.max(0, i - 1); a <= Math.min(plots - 1, i + 1); a++) { yes += good[b * plots + a]!; no += bad[b * plots + a]!; }
    return no > 8 && no > 1.5 * yes;
  };
  out = out.filter((p) => !ground(p, good, bad));
  for (const p of out) p.clear &&= !ground(p, even, odd);
  out.sort((a, b) => b.flux - a.flux);
  // two tops of the same blurred star are one point
  const near = new Map<number, Point[]>(), cell = REACH + 1, kept: Point[] = [];
  for (const p of out) {
    const i = Math.floor(p.x / cell), j = Math.floor(p.y / cell);
    let free = true;
    for (let b = -1; b <= 1 && free; b++) for (let a = -1; a <= 1 && free; a++) for (const q of near.get((j + b) * 100000 + i + a) ?? []) if (Math.hypot(p.x - q.x, p.y - q.y) < REACH) { free = false; break; }
    if (!free) continue;
    const key = j * 100000 + i;
    (near.get(key) ?? near.set(key, []).get(key)!).push(p);
    kept.push(p);
  }
  return kept;
}
