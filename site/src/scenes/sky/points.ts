/** The bright points of a photo, in order of brightness. No page here, only the sums, so that the same code runs on the phone and in the tests. */

export type Gray = { w: number; h: number; at: Float32Array };
export type Point = { x: number; y: number; flux: number };

const TILE = 32; // pixels. The light behind the stars is measured in squares of this side
const STRONG = 5; // times the noise around
const REACH = 3; // pixels to each side of a point that count for its place and its light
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
  return { level: smooth(level), noise: smooth(noise) };
}

export function points(photo: Gray): Point[] {
  const { w, h, at } = photo;
  const { level, noise } = behind(photo);
  // a soft copy: a star covers a few pixels, a hot pixel only one
  const soft = new Float32Array(w * h);
  for (let y = 1; y < h - 1; y++)
    for (let x = 1, k = y * w + 1; x < w - 1; x++, k++)
      soft[k] = (4 * at[k]! + 2 * (at[k - 1]! + at[k + 1]! + at[k - w]! + at[k + w]!) + at[k - w - 1]! + at[k - w + 1]! + at[k + w - 1]! + at[k + w + 1]!) / 16;
  const out: Point[] = [];
  for (let y = REACH + 1; y < h - REACH - 1; y++)
    for (let x = REACH + 1, k = y * w + x; x < w - REACH - 1; x++, k++) {
      const v = soft[k]!;
      if (v < soft[k - 1]! || v <= soft[k + 1]! || v < soft[k - w]! || v <= soft[k + w]! || v < soft[k - w - 1]! || v < soft[k - w + 1]! || v <= soft[k + w - 1]! || v <= soft[k + w + 1]!) continue;
      const base = level(x, y);
      if (v - base < STRONG * Math.max(0.375 * noise(x, y), 0.4)) continue; // the soft copy has 0.375 of the noise
      let sx = 0, sy = 0, s = 0;
      for (let j = -REACH; j <= REACH; j++)
        for (let i = -REACH; i <= REACH; i++) {
          if (i * i + j * j > REACH * REACH + 1) continue;
          const a = Math.max(0, soft[k + j * w + i]! - base);
          s += a; sx += a * i; sy += a * j;
        }
      if (s > 0) out.push({ x: x + sx / s, y: y + sy / s, flux: s });
    }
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
