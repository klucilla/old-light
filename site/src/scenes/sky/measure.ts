/** How many stars a photo shows, and how faint. What falls near a point by luck is measured in the same photo and taken away. */
import type { Point } from './points.ts';
import { RULE, project, type Lens, type Place, type Stars } from './solve.ts';

export type Measure = {
  /** stars of the list inside the photo, those with a point near, and those left after taking away the lucky ones */
  inside: number; near: number; seen: number;
  /** part of the empty places of the sky that have a point near by luck, 0 to 1 */
  luck: number;
  /** the magnitude where half of the stars still show, or null when the photo goes deeper than the list */
  limit: number | null;
};
const BIN = 0.5;

/** `luck` comes from the same photo with the sky moved 2 to 5 degrees, eight times: the stars are as many, but none is in its place. */
export function measure(place: Place, w: number, h: number, found: Point[], stars: Stars, upTo = 6.5): Measure {
  // three times the usual distance of this photo, and never more than the rule allows
  const offs = place.matches.map((m) => m.off).sort((a, b) => a - b), most = RULE.near * Math.max(w, h), near = Math.min(most, Math.max(most / 4, 3 * (offs[offs.length >> 1] ?? most))), cells = new Map<number, Point[]>();
  for (const p of found) { const k = Math.floor(p.y / near) * 100003 + Math.floor(p.x / near), c = cells.get(k); if (c) c.push(p); else cells.set(k, [p]); }
  const hit = (x: number, y: number) => {
    const i = Math.floor(x / near), j = Math.floor(y / near);
    for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) for (const p of cells.get((j + b) * 100003 + i + a) ?? []) if (Math.hypot(p.x - x, p.y - y) < near) return true;
    return false;
  };
  const count = (lens: Lens) => {
    const bins: [number, number][] = Array.from({ length: 24 }, () => [0, 0]);
    let all = 0, hits = 0;
    for (let i = 0; i < stars.n; i++) {
      const p = project(lens, stars.at[3 * i]!, stars.at[3 * i + 1]!, stars.at[3 * i + 2]!);
      if (!p) continue;
      const x = p[0] + w / 2 - 0.5, y = p[1] + h / 2 - 0.5;
      if (x < 0 || y < 0 || x >= w || y >= h) continue;
      const yes = hit(x, y), b = bins[Math.max(0, Math.min(23, Math.floor((stars.mag[i]! + 2) / BIN)))]!;
      b[0]++; if (yes) b[1]++;
      if (stars.mag[i]! <= upTo) { all++; if (yes) hits++; }
    }
    return { bins, all, hits };
  };
  let there = 0, lucky = 0;
  for (let k = 0; k < 8; k++) {
    const far = ((2 + (3 * k) / 7) * Math.PI) / 180, way = (k * Math.PI) / 4 + 0.3, c = Math.cos(far), s = Math.sin(far), u = Math.cos(way), v = Math.sin(way), r = place.lens.r, m = [...r];
    // turn the camera by `far` towards `way`
    for (let i = 0; i < 3; i++) { const a = r[i]! * u + r[3 + i]! * v, z = r[6 + i]!, d = a * (c - 1) - z * s; m[i] = r[i]! + u * d; m[3 + i] = r[3 + i]! + v * d; m[6 + i] = a * s + z * c; }
    const n = count({ ...place.lens, r: m });
    for (const b of n.bins) { there += b[0]; lucky += b[1]; }
  }
  const luck = there ? lucky / there : 0, real = (n: number, k: number) => Math.max(0, (k - luck * n) / (1 - luck)), got = count(place.lens);
  let limit: number | null = null;
  const part = got.bins.map(([n, k]) => (n >= 5 ? real(n, k) / n : null));
  // from the faint end: a very bright star can be a large blot, with its middle out of place
  let last = part.length - 1;
  while (last >= 0 && (part[last] === null || part[last]! < 0.5)) last--;
  const next = part.findIndex((v, i) => i > last && v !== null);
  if (last >= 0 && next > 0) limit = -2 + (last + 0.5 + ((part[last]! - 0.5) / (part[last]! - part[next]!)) * (next - last)) * BIN;
  return { inside: got.all, near: got.hits, seen: Math.round(real(got.all, got.hits)), luck, limit };
}
