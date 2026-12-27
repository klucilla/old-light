/** Adds up 64 noisy photos along the asteroid's path. The sum is real, the noise is random. */
import { bake, clamp, gauss, lay, mix, night, pixels, plate, rng, say, TAU } from '../../shared/paint';
import { HAND, INK, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';

const WORDS = {
  en: { one: 'one photo', count: (n: number) => (n === 1 ? '1 photo' : `${n} photos`) },
  pt: { one: 'uma foto', count: (n: number) => (n === 1 ? '1 foto' : `${n} fotos`) },
} as const;
const STEPS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64];
const W = 132, H = 96;
/** Where the asteroid is, as a fraction of the photo, and how far the sky slides per photo. */
const TARGET = [0.73, 0.4] as const, SLIDE = [0.52, 0.2] as const;

let stacked: { negative: HTMLCanvasElement; sums: HTMLCanvasElement[] } | undefined;

function stack() {
  if (stacked) return stacked;
  const r = rng((Math.random() * 2 ** 31) | 0), sum = new Float32Array(W * H), stars: [number, number, number][] = [];
  const tx = W * TARGET[0], ty = H * TARGET[1], step = SLIDE[0] ** 2 + SLIDE[1] ** 2;
  while (stars.length < 15) {
    const x = 8 + r() * (W + 22), y = 4 + r() * (H + 6), k = clamp(((x - tx) * SLIDE[0] + (y - ty) * SLIDE[1]) / step, 0, 63);
    // no star may drift over the asteroid
    if (Math.hypot(x - SLIDE[0] * k - tx, y - SLIDE[1] * k - ty) > 8) stars.push([x, y, 5 + 22 * r() ** 3]);
  }
  const stamp = (x: number, y: number, a: number) => {
    const X = Math.round(x), Y = Math.round(y);
    for (let j = -3; j < 4; j++)
      for (let i = -3; i < 4; i++) {
        const u = X + i, v = Y + j;
        if (u < 0 || v < 0 || u >= W || v >= H) continue;
        sum[v * W + u]! += a * Math.exp(-((u - x) ** 2 + (v - y) ** 2) / 2.6);
      }
  };
  const sums: HTMLCanvasElement[] = [];
  let negative!: HTMLCanvasElement;
  for (let k = 1; k <= 64; k++) {
    for (let i = 0; i < sum.length; i++) sum[i]! += gauss(r);
    for (const [x, y, a] of stars) stamp(x - SLIDE[0] * (k - 1), y - SLIDE[1] * (k - 1), a);
    stamp(tx, ty, 1.25);
    if (k === 1)
      negative = pixels(W, H, (x, y, o) => {
        const v = 206 - 26 * sum[y * W + x]!;
        o[0] = v;
        o[1] = v + 1;
        o[2] = v + 3;
      });
    if (!STEPS.includes(k)) continue;
    const q = Math.sqrt(k);
    sums.push(
      pixels(W, H, (x, y, o) => {
        const t = clamp((sum[y * W + x]! / q + 1.4) / 9.4), u = t * t * (3 - 2 * t);
        o[0] = 20 + 235 * t ** 0.85;
        o[1] = 14 + 226 * t ** 1.15;
        o[2] = 30 + 170 * mix(t, u, 0.6);
      }),
    );
  }
  return (stacked = { negative, sums });
}

const scene: SceneFactory = (s) => {
  const { w, h, wide } = s, words = WORDS[s.lang], { negative, sums } = stack();
  const rw = Math.min(w * (wide ? 0.46 : 0.88), (h * 0.72 * W) / H), rh = (rw * H) / W, x = s.cx * w - rw / 2, y = h * 0.42 - rh / 2;
  const photo = (g: Ctx, image: HTMLCanvasElement) => {
    g.imageSmoothingEnabled = false;
    g.drawImage(image, x, y, rw, rh);
    g.imageSmoothingEnabled = true;
  };
  const old = bake(s, (g) => {
    plate(g, s, 67);
    photo(g, negative);
    g.strokeStyle = SILVER;
    g.lineWidth = 1;
    g.strokeRect(x, y, rw, rh);
    say(g, words.one, x + 2, y + rh + 38, `32px ${HAND}`, INK);
  });
  const fresh = bake(s, (g) => night(g, s, 97));

  return {
    drawOld: (g) => lay(g, s, old),
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      const last = STEPS.length - 1, n = s.still ? last : Math.min(last, ((t % 9) / 0.42) | 0), count = STEPS[n]!;
      photo(g, sums[n]!);
      say(g, words.count(count), x + rw - 2, y + rh + 36, `800 26px ${MODERN}`, WHITE, 'right');
      if (count < 16) return;
      g.strokeStyle = WHITE;
      g.lineWidth = 2;
      g.beginPath();
      g.arc(x + rw * TARGET[0], y + rh * TARGET[1], rw * 0.045, 0, TAU);
      g.stroke();
    },
  };
};
export default scene;
