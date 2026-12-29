/** The photos of one asteroid, and their sum. Every photo is a small square with the asteroid's place in the middle. */
import { dataUrl } from '../../shared/modules';
import { clamp } from '../../shared/paint';

export interface Piece { id: string; name: string; H: number; found: string; weights: number[]; days: string[]; /** Where it was on the middle one of the photos, and in which constellation. */ ra: number; dec: number; con: string; /** It went farther than 20 degrees from there, so the place is the one of the first photo. */ far?: true }
export interface Queue { side: number; scale: number; looked: boolean; first: number; example: Piece; pieces: Piece[]; later: Piece[] }
export interface Loaded { piece: Piece; side: number; photos: Float32Array[]; sums: Float32Array[] }

const get = async (file: string) => {
  const r = await fetch(dataUrl('adopt', file));
  if (!r.ok) throw new Error(`${file}: ${r.status}`);
  return r;
};
export const loadQueue = async () => (await (await get('queue.json')).json()) as Queue;

/** Light in units of its own noise. A hole counts for nothing: NaN in a photo, and no weight in the sum. */
export function unpack(bytes: Uint8Array, piece: Piece, side: number, scale: number): Loaded {
  const n = side * side, top = new Float32Array(n), bottom = new Float32Array(n);
  if (bytes.length !== n * piece.weights.length) throw new Error(`${piece.id} has the wrong size`);
  const photos: Float32Array[] = [], sums: Float32Array[] = [];
  piece.weights.forEach((weight, k) => {
    const photo = new Float32Array(n), sum = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const b = bytes[k * n + i]!;
      photo[i] = b ? (b - 128) / scale : NaN;
      if (b) {
        top[i]! += photo[i]! * weight;
        bottom[i]! += weight * weight;
      }
      sum[i] = bottom[i] ? top[i]! / Math.sqrt(bottom[i]!) : 0;
    }
    photos.push(photo);
    sums.push(sum);
  });
  return { piece, side, photos, sums };
}
export const load = async (q: Queue, piece: Piece) => unpack(new Uint8Array(await (await get(`${piece.id}.bin`)).arrayBuffer()), piece, q.side, q.scale);

/** Four pixels out of one, along a smooth curve. */
const FINE = 4;
export function enlarge(from: Float32Array, side: number): { v: Float32Array; side: number } {
  const big = side * FINE, across = new Float32Array(big * side), v = new Float32Array(big * big);
  const spots = Array.from({ length: big }, (_, i) => {
    const x = (i + 0.5) / FINE - 0.5, k = Math.floor(x), t = x - k;
    const w = [((2 - t) * t - 1) * t / 2, ((3 * t - 5) * t * t + 2) / 2, ((4 - 3 * t) * t + 1) * t / 2, (t - 1) * t * t / 2];
    return w.map((share, j) => [clamp(k - 1 + j, 0, side - 1), share] as const);
  });
  const value = (i: number) => (Number.isNaN(from[i]!) ? 0 : from[i]!);
  for (let y = 0; y < side; y++) for (let x = 0; x < big; x++) for (const [k, w] of spots[x]!) across[y * big + x]! += value(y * side + k) * w;
  for (let y = 0; y < big; y++) for (const [k, w] of spots[y]!) for (let x = 0; x < big; x++) v[y * big + x]! += across[k * big + x]! * w;
  return { v, side: big };
}
/**
 * The asteroids to choose from: the first group that still has something for this device. The front of the queue comes first, then the rest.
 * The last group opens only when every asteroid before it has all its answers.
 */
export function open(q: Queue, taken: readonly string[], mine: readonly string[]): Piece[] {
  const full = new Set(taken), gone = new Set([...taken, ...mine]);
  const groups = [q.pieces.slice(0, q.first), q.pieces.slice(q.first), q.pieces.every((p) => full.has(p.id)) ? q.later : []];
  return groups.map((g) => g.filter((p) => !gone.has(p.id))).find((g) => g.length) ?? [];
}
/** A few of `all`, by lot. */
export function lot<T>(all: readonly T[], n: number, random: () => number = Math.random): T[] {
  const left = [...all], out: T[] = [];
  while (left.length && out.length < n) out.push(...left.splice(Math.floor(random() * left.length), 1));
  return out;
}
