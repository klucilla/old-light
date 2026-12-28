/** How large, in things everybody knows. Drawings: only the size of the rock comes from data, and it is a guess from the brightness. */
import { clamp, fbm, mix, pixels, smooth, TAU } from '../../shared/paint';
import { INK } from '../../shared/theme';
import type { Ctx, Text } from '../../shared/types';

/** Metres across, for a rock that sends back 14% of the light. */
export const metres = (H: number) => (1329e3 / Math.sqrt(0.14)) * 10 ** (-H / 5);

interface Thing { size: number; text: Text; w: number; h: number; draw(g: Ctx): void }
const shape = (points: readonly (readonly [number, number])[]) => (g: Ctx) => {
  g.beginPath();
  points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
  g.closePath();
  g.fill();
};
/** Each one stands on y = 0 and goes up to negative y. Its longest side measures 1. */
const THINGS: Thing[] = [
  { size: 12, w: 1, h: 0.3, text: { en: 'a bus', pt: 'um ônibus' }, draw(g) {
    g.beginPath();
    g.roundRect(-0.5, -0.29, 1, 0.24, 0.03);
    for (const x of [-0.3, 0.3]) g.roundRect(x - 0.05, -0.1, 0.1, 0.1, 0.05);
    g.fill();
    g.globalCompositeOperation = 'destination-out';
    for (let i = 0; i < 6; i++) g.fillRect(-0.45 + i * 0.152, -0.25, 0.12, 0.08);
  } },
  { size: 38, w: 0.8, h: 1, text: { en: 'Christ the Redeemer', pt: 'o Cristo Redentor' }, draw(g) {
    shape([[-0.13, 0], [-0.11, -0.21], [-0.085, -0.22], [-0.075, -0.72], [-0.4, -0.745], [-0.4, -0.79], [-0.05, -0.85], [0.05, -0.85], [0.4, -0.79], [0.4, -0.745], [0.075, -0.72], [0.085, -0.22], [0.11, -0.21], [0.13, 0]])(g);
    g.beginPath();
    g.ellipse(0, -0.92, 0.042, 0.075, 0, 0, TAU);
    g.fill();
  } },
  { size: 70, w: 1, h: 0.3, text: { en: 'a jumbo jet', pt: 'um avião jumbo' }, draw(g) {
    shape([[-0.5, -0.12], [-0.46, -0.15], [-0.36, -0.175], [-0.24, -0.15], [0.32, -0.15], [0.42, -0.3], [0.49, -0.3], [0.45, -0.13], [0.5, -0.115], [0.42, -0.1], [0.3, -0.08], [0.16, -0.07], [0.12, -0.02], [-0.02, -0.055], [-0.4, -0.06], [-0.48, -0.09]])(g);
    g.beginPath();
    for (const [x, y] of [[-0.35, -0.02], [0.02, -0.02], [0.06, -0.02]] as const) {
      g.rect(x - 0.006, y - 0.05, 0.012, 0.05);
      g.roundRect(x - 0.02, y - 0.02, 0.04, 0.04, 0.02);
    }
    g.fill();
  } },
  { size: 139, w: 1.58, h: 1, text: { en: 'the Great Pyramid', pt: 'a Grande Pirâmide' }, draw(g) {
    shape([[-0.79, 0], [0, -1], [0.79, 0]])(g);
    g.globalAlpha = 0.45;
    g.globalCompositeOperation = 'destination-out';
    shape([[0.25, 0], [0, -1], [0.79, 0]])(g);
  } },
  { size: 330, w: 0.42, h: 1, text: { en: 'the Eiffel Tower', pt: 'a Torre Eiffel' }, draw(g) {
    g.beginPath();
    g.moveTo(-0.2, 0);
    g.quadraticCurveTo(-0.05, -0.3, -0.018, -0.86);
    g.lineTo(0, -1);
    g.lineTo(0.018, -0.86);
    g.quadraticCurveTo(0.05, -0.3, 0.2, 0);
    g.lineTo(0.12, 0);
    g.quadraticCurveTo(0, -0.24, -0.12, 0);
    g.fill();
    g.fillRect(-0.13, -0.19, 0.26, 0.025);
    g.fillRect(-0.075, -0.37, 0.15, 0.02);
    g.fillRect(-0.03, -0.86, 0.06, 0.018);
  } },
  { size: 828, w: 0.32, h: 1, text: { en: 'the tallest building on Earth', pt: 'o prédio mais alto do mundo' }, draw(g) {
    const steps = [[0.15, 0.16], [0.125, 0.29], [0.1, 0.42], [0.075, 0.54], [0.05, 0.66], [0.028, 0.77], [0.01, 1]] as const;
    let from = 0;
    for (const [half, to] of steps) {
      g.fillRect(-half, -to, half * 2, to - from + 0.004);
      from = to;
    }
  } },
  { size: 2737, w: 1, h: 0.13, text: { en: 'the Golden Gate Bridge', pt: 'a ponte Golden Gate' }, draw(g) {
    g.fillRect(-0.5, -0.04, 1, 0.009);
    for (const x of [-0.234, 0.234]) g.fillRect(x - 0.006, -0.13, 0.012, 0.13);
    g.lineWidth = 0.006;
    g.beginPath();
    g.moveTo(-0.5, -0.04);
    g.quadraticCurveTo(-0.32, -0.05, -0.234, -0.128);
    g.quadraticCurveTo(0, 0.03, 0.234, -0.128);
    g.quadraticCurveTo(0.32, -0.05, 0.5, -0.04);
    g.stroke();
  } },
  { size: 8849, w: 2.2, h: 1, text: { en: 'Mount Everest', pt: 'o monte Everest' }, draw: shape([[-1.1, 0], [-0.72, -0.4], [-0.6, -0.36], [-0.26, -0.78], [-0.16, -0.76], [0, -1], [0.2, -0.66], [0.34, -0.7], [0.66, -0.32], [0.78, -0.34], [1.1, 0]]) },
];
export const like = (H: number): Thing => {
  const d = Math.log(metres(H));
  return THINGS.reduce((best, t) => (Math.abs(Math.log(t.size) - d) < Math.abs(Math.log(best.size) - d) ? t : best));
};

/** In words. The drawing shows the same: at a glance, larger, smaller or alike. */
export function inWords(H: number): Text {
  const { size, text: { en, pt } } = like(H), k = metres(H) / size;
  if (k > 1.2) return { en: `Larger than ${en}`, pt: `Maior que ${pt}` };
  if (k < 0.83) return { en: `Smaller than ${en}`, pt: `Menor que ${pt}` };
  return { en: `The size of ${en}`, pt: `Do tamanho ${pt.replace(/^o /, 'do ').replace(/^a /, 'da ').replace(/^um /, 'de um ')}` };
}

/** A rock that turns. Every asteroid gets its own shape from `seed`. */
function rock(size: number, seed: number, t: number): HTMLCanvasElement {
  const c = (size - 1) / 2;
  return pixels(size, size, (i, j, o) => {
    const x = (i - c) / c, y = (j - c) / c, a = Math.atan2(y, x);
    const edge = 0.8 + 0.34 * (fbm(3 + Math.cos(a + t * 0.12) * 1.1 + seed, 3 + Math.sin(a + t * 0.12) * 1.1, 2) - 0.36), r = Math.hypot(x, y) / edge;
    o[3] = 255 * smooth(1.02, 0.98, r);
    if (r > 1.03) return;
    const z = Math.sqrt(Math.max(0, 1 - r * r)), u = Math.atan2(x / edge, z) + t * 0.12, v = y / edge;
    const bump = fbm(u * 3 + seed * 7, v * 3 + 9, 4), slope = bump - fbm(u * 3 + seed * 7 + 0.14, v * 3 + 9.14, 4);
    const light = clamp(0.12 + 0.95 * Math.max(0, (-0.62 * x - 0.5 * y) / edge + 0.6 * z) + slope * 3.4), dark = 0.72 + 0.5 * bump;
    o[0] = mix(34, 226, light) * dark;
    o[1] = mix(28, 196, light) * dark;
    o[2] = mix(38, 164, light) * dark;
  });
}
/** The rock beside the thing it looks like, both on the same line and to the same scale. */
export function compare(g: Ctx, w: number, h: number, H: number, seed: number, t: number): void {
  const thing = like(H), d = metres(H) / thing.size, gap = 0.12, tall = Math.max(thing.h, d * 1.06);
  const k = Math.min((w * 0.86) / (thing.w + gap + d), (h * 0.8) / tall), ground = (h + tall * k) / 2;
  const left = (w - (thing.w + gap + d) * k) / 2, r = (d * k) / 2, shown = pixels(1, 1, () => {});
  const ratio = g.canvas.width / w;
  shown.width = Math.ceil(thing.w * 1.1 * k * ratio);
  shown.height = Math.ceil(thing.h * 1.1 * k * ratio);
  const q = shown.getContext('2d')!;
  q.scale(ratio * k, ratio * k);
  q.translate(thing.w * 0.55, thing.h * 1.08);
  q.fillStyle = q.strokeStyle = INK;
  thing.draw(q);
  g.drawImage(shown, left - thing.w * 0.05 * k, ground - thing.h * 1.08 * k, shown.width / ratio, shown.height / ratio);
  g.strokeStyle = INK;
  g.lineWidth = 1.5;
  g.beginPath();
  g.moveTo(w * 0.04, ground);
  g.lineTo(w * 0.96, ground);
  g.stroke();
  const x = left + (thing.w + gap) * k + r;
  g.imageSmoothingQuality = 'high';
  const full = r / 0.86; // the drawing leaves room around the rock for its bumps
  g.drawImage(rock(Math.round(clamp(full * 2 * ratio * 0.6, 40, 170)), seed, t), x - full, ground - r - full, full * 2, full * 2);
}
