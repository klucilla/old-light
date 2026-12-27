/** Drawing tools shared by the scenes: soft noise, glows, the glass plate and the night sky. */
import { INK, SILVER } from './theme';
import type { Ctx, Rgb, Stage } from './types';

export const TAU = Math.PI * 2;
export const clamp = (v: number, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const smooth = (a: number, b: number, v: number) => {
  const t = clamp((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};

/** Seeded random numbers, so a drawing looks the same on every visit. */
export const rng = (seed: number) => () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
export const gauss = (r: () => number) => (r() + r() + r() + r() - 2) * 1.73;

const lattice = new Float32Array(65536);
{
  const r = rng(7);
  for (let i = 0; i < 65536; i++) lattice[i] = r();
}
export const grain = (i: number, j: number) => lattice[(i & 255) + ((j & 255) << 8)]!;
export const noise = (x: number, y: number) => {
  const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j;
  const a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
  return (grain(i, j) * (1 - a) + grain(i + 1, j) * a) * (1 - b) + (grain(i, j + 1) * (1 - a) + grain(i + 1, j + 1) * a) * b;
};
export const fbm = (x: number, y: number, octaves = 5) => {
  let s = 0, a = 0.5;
  while (octaves--) {
    s += a * noise(x, y);
    a /= 2;
    x = x * 2.03 + 17;
    y = y * 2.03 + 9;
  }
  return s;
};

export const canvas = (w: number, h: number) => {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w));
  c.height = Math.max(1, Math.round(h));
  return c;
};
export const context = (c: HTMLCanvasElement): Ctx => {
  const g = c.getContext('2d');
  if (!g) throw new Error('This browser has no 2D canvas');
  return g;
};

/** Fills a canvas pixel by pixel. `f` writes red, green, blue and alpha into `out`. */
export const pixels = (w: number, h: number, f: (x: number, y: number, out: number[]) => void) => {
  const c = canvas(w, h), g = context(c), m = g.createImageData(c.width, c.height), d = m.data, o = [0, 0, 0, 255];
  for (let y = 0, i = 0; y < c.height; y++)
    for (let x = 0; x < c.width; x++, i += 4) {
      o[3] = 255;
      f(x, y, o);
      d[i] = o[0]!;
      d[i + 1] = o[1]!;
      d[i + 2] = o[2]!;
      d[i + 3] = o[3];
    }
  g.putImageData(m, 0, 0);
  return c;
};

/** Draws something once at full resolution. Put it on screen every frame with `lay`. */
export const bake = (s: Stage, draw: (g: Ctx) => void) => {
  const c = canvas(s.w * s.dpr, s.h * s.dpr), g = context(c);
  g.scale(s.dpr, s.dpr);
  draw(g);
  return c;
};
export const lay = (g: Ctx, s: Stage, image: CanvasImageSource) => g.drawImage(image, 0, 0, s.w, s.h);

const sprites = new Map<string, HTMLCanvasElement>();
export const glow = (g: Ctx, x: number, y: number, r: number, rgb: string, a = 1) => {
  let s = sprites.get(rgb);
  if (!s) {
    s = canvas(128, 128);
    const q = context(s), l = q.createRadialGradient(64, 64, 0, 64, 64, 64);
    for (const [k, v] of [[0, 1], [0.08, 0.85], [0.22, 0.32], [0.5, 0.08], [1, 0]] as const) l.addColorStop(k, `rgba(${rgb},${v})`);
    q.fillStyle = l;
    q.fillRect(0, 0, 128, 128);
    sprites.set(rgb, s);
  }
  g.globalAlpha = clamp(a);
  g.drawImage(s, x - r, y - r, r * 2, r * 2);
  g.globalAlpha = 1;
};
export const dot = (g: Ctx, x: number, y: number, r: number, color: string) => {
  g.fillStyle = color;
  g.beginPath();
  g.arc(x, y, r, 0, TAU);
  g.fill();
};
/** A circle drawn by hand, in ink. */
export const inkRing = (g: Ctx, x: number, y: number, r: number, turn = 0) => {
  g.strokeStyle = INK;
  g.lineWidth = 1.7;
  g.lineCap = 'round';
  g.beginPath();
  for (let i = 0; i <= 80; i++) {
    const a = (i / 80) * TAU * 1.13 + turn, q = r * (1 + 0.06 * Math.sin(a * 2 + turn) + (0.05 * i) / 80);
    if (i) g.lineTo(x + q * Math.cos(a), y + q * Math.sin(a));
    else g.moveTo(x + q * Math.cos(a), y + q * Math.sin(a));
  }
  g.stroke();
};
export const say = (g: Ctx, text: string, x: number, y: number, font: string, color: string, align: CanvasTextAlign = 'left') => {
  g.font = font;
  g.fillStyle = color;
  g.textAlign = align;
  g.fillText(text, x, y);
};

export const hexToRgb = (hex: string): Rgb => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as unknown as Rgb;

/** The old side: a glass plate with black stars. */
export const plate = (g: Ctx, s: Stage, seed = 170) => {
  const [R, G, B] = s.glass;
  g.drawImage(
    pixels(s.w / 3, s.h / 3, (x, y, o) => {
      const v = (fbm(x / 38, y / 38, 3) - 0.47) * 16 + (grain(x, y) - 0.5) * 7;
      o[0] = R + v;
      o[1] = G + v;
      o[2] = B + v * 0.96;
    }),
    0, 0, s.w, s.h,
  );
  const r = rng(seed);
  for (let i = 0; i < (s.w * s.h) / 2600; i++) {
    const u = r(), x = r() * s.w, y = r() * s.h;
    if (s.wide && x < s.w * 0.45 && Math.abs(y / s.h - 0.48) < 0.32) continue; // keeps stars away from the text
    g.globalAlpha = 0.25 + 0.55 * u;
    dot(g, x, y, 0.4 + 1.5 * u ** 7, SILVER);
  }
  g.globalAlpha = 1;
};

/** The new side: a dark sky in colour. */
export const night = (g: Ctx, s: Stage, seed: number, tint: Rgb = [44, 30, 36]) => {
  g.drawImage(
    pixels(s.w / 4, s.h / 4, (x, y, o) => {
      const t = smooth(0.3, 0.75, fbm(x / 60 + seed, y / 60, 4));
      o[0] = mix(14, tint[0], t);
      o[1] = mix(11, tint[1], t);
      o[2] = mix(20, tint[2], t);
    }),
    0, 0, s.w, s.h,
  );
  const r = rng(seed);
  for (let i = 0; i < (s.w * s.h) / 2600; i++) {
    const u = r(), x = r() * s.w, y = r() * s.h;
    glow(g, x, y, 1.6 + 7 * u ** 8, u > 0.7 ? '255,214,170' : '214,226,255', 0.35 + 0.6 * u);
  }
};
