/** One real night: 144 small photos, and the sum of them along any direction and speed. */
import { dataUrl } from '../../shared/modules';

export interface Known {
  name: string;
  V: number;
  /** Place in the middle of the night, in pixels, and speed in pixels per hour. */
  x: number;
  y: number;
  vx: number;
  vy: number;
}
interface Meta {
  w: number;
  h: number;
  files: string[];
  noise: number;
  known: Known[];
  hours: number[];
  dx: number[];
  dy: number[];
}
export interface Night extends Meta {
  /** Photos in memory, from the middle of the night outwards. Grows while the rest downloads. */
  ready: number;
  levels: Uint8Array;
  /** The stars alone and one untouched photo, half a unit of noise per level. */
  stars: Uint8Array;
  photo: Uint8Array;
}

/** The files are gzip under a neutral name, so no server unpacks them on the way. */
async function unpack(file: string): Promise<Uint8Array> {
  const answer = await fetch(dataUrl('asteroids', file));
  if (!answer.ok || !answer.body) throw new Error(`${file}: ${answer.status}`);
  return new Uint8Array(await new Response(answer.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}

/** Two pixels in a byte, from -7 to 7. In memory each one has its own byte, around 128. */
async function photos(file: string): Promise<Uint8Array> {
  const pairs = await unpack(file), out = new Uint8Array(pairs.length * 2);
  for (let i = 0; i < pairs.length; i++) {
    out[2 * i] = (pairs[i]! >> 4) + 120;
    out[2 * i + 1] = (pairs[i]! & 15) + 120;
  }
  return out;
}

let first: Promise<Night> | undefined;
let rest: Promise<void> | undefined;

/** The first quarter of the photos, enough to start. */
export function openNight(): Promise<Night> {
  return (first ??= (async () => {
    const [meta, sky, start] = await Promise.all([
      fetch(dataUrl('asteroids', 'night.json')).then((r) => r.json() as Promise<Meta>),
      unpack('sky.bin'),
      photos('photos-0.bin'),
    ]);
    const size = meta.w * meta.h, levels = new Uint8Array(size * meta.hours.length);
    levels.set(start);
    return { ...meta, levels, ready: start.length / size, stars: sky.subarray(0, size), photo: sky.subarray(size) };
  })().catch((error) => {
    first = undefined;
    throw error;
  }));
}
/** The other photos, one file after the other. */
export function restOfNight(n: Night): Promise<void> {
  return (rest ??= (async () => {
    for (const file of n.files.slice(1)) {
      const more = await photos(file);
      n.levels.set(more, n.ready * n.w * n.h);
      n.ready += more.length / (n.w * n.h);
    }
  })().catch((error) => {
    rest = undefined;
    throw error;
  }));
}

const KERNEL = [-2, -1, 0, 1, 2].map((i) => Math.exp(-0.5 * (i / 0.8) ** 2));
const TOTAL = KERNEL.reduce((a, b) => a + b);

/** Slides each photo to follow one direction and speed, and adds it to the others. */
export class Sum {
  vx = NaN;
  vy = NaN;
  count = 0;
  private readonly movers: Int32Array;
  private readonly trails: Int32Array;
  private trailCount = 0;
  private readonly half: Float32Array;
  private readonly soft: Float32Array;

  constructor(private readonly n: Night) {
    const size = n.w * n.h;
    this.movers = new Int32Array(size);
    this.trails = new Int32Array(size);
    this.half = new Float32Array(size);
    this.soft = new Float32Array(size);
  }

  /** Returns false when nothing changed. */
  to(vx: number, vy: number, count: number): boolean {
    count = Math.min(count, this.n.ready);
    if (vx === this.vx && vy === this.vy && count === this.count) return false;
    if (vx !== this.vx || vy !== this.vy || count < this.count) {
      this.movers.fill(0);
      this.trails.fill(0);
      this.count = this.trailCount = 0;
    }
    this.vx = vx;
    this.vy = vy;
    const { hours, dx, dy, levels, stars } = this.n;
    for (let k = this.count; k < count; k++) {
      const x = vx * hours[k]!, y = vy * hours[k]!;
      this.add(this.movers, levels, k, Math.round(x + dx[k]!), Math.round(y + dy[k]!), 128);
      this.add(this.trails, stars, 0, Math.round(x), Math.round(y), 0);
      this.trailCount++;
    }
    this.count = count;
    return true;
  }

  private add(out: Int32Array, photos: Uint8Array, k: number, sx: number, sy: number, zero: number): void {
    const { w, h } = this.n, base = k * w * h, x0 = Math.max(0, -sx), x1 = Math.min(w, w - sx);
    for (let y = Math.max(0, -sy), end = Math.min(h, h - sy); y < end; y++) {
      const from = base + (y + sy) * w + sx, to = y * w;
      for (let x = x0; x < x1; x++) out[to + x]! += photos[from + x]! - zero;
    }
  }

  /** What moves, in units of the noise of one photo. */
  average(): Float32Array {
    const { w, h, noise } = this.n, { movers, half, soft } = this, k = 1 / (TOTAL * TOTAL * noise * this.count);
    const [a, b, c] = KERNEL as [number, number, number];
    for (let y = 0; y < h; y++)
      for (let x = 2, i = y * w + 2; x < w - 2; x++, i++)
        half[i] = a * (movers[i - 2]! + movers[i + 2]!) + b * (movers[i - 1]! + movers[i + 1]!) + c * movers[i]!;
    for (let i = 2 * w; i < w * (h - 2); i++)
      soft[i] = k * (a * (half[i - 2 * w]! + half[i + 2 * w]!) + b * (half[i - w]! + half[i + w]!) + c * half[i]!);
    return soft;
  }

  /** Stars, smeared by the same path, in half units of noise of one photo. */
  trail = (i: number): number => this.trails[i]! / this.trailCount;

  /** The brightest pixel near a place, after `average`, and its signal to noise. */
  peak(x: number, y: number): { x: number; y: number; snr: number } {
    const best = { x, y, snr: 0 }, q = Math.sqrt(this.count);
    for (let j = Math.round(y) - 3; j <= y + 3; j++)
      for (let i = Math.round(x) - 3; i <= x + 3; i++) {
        const snr = (this.soft[j * this.n.w + i] ?? 0) * q;
        if (snr > best.snr) Object.assign(best, { x: i, y: j, snr });
      }
    return best;
  }
}
