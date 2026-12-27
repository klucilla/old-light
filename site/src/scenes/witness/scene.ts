/** The galaxy M101 before and during the explosion of SN 2023ixf. */
import { bake, clamp, dot, gauss, glow, lay, mix, night, plate, rng, say, smooth, TAU } from '../../shared/paint';
import { HAND, INK, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';

const WORDS = {
  en: { before: 'before', day: 'May 18', hour: 'May 18, 20:29 UTC' },
  pt: { before: 'antes', day: '18 de maio', hour: '18 de maio, 20:29 UTC' },
} as const;
const LOOP = 4.6; // seconds between two explosions

const scene: SceneFactory = (s) => {
  const { w, h, wide } = s, words = WORDS[s.lang];
  const R = Math.min(w * (wide ? 0.23 : 0.41), h * (wide ? (s.where === 'page' ? 0.34 : 0.38) : 0.4)), x = s.cx * w, y = h * (wide ? 0.45 : 0.43);
  const r = rng(101), fog: number[][] = [], stars: number[][] = [];
  const arm = (u: number, k: number, spread: number) => {
    const l = 0.1 + 0.95 * u;
    const a = (k * TAU) / 5 + (k % 2) * 0.22 + 2.3 * Math.log(l * 5) + (gauss(r) * spread * (0.35 + 0.5 * l)) / (l + 0.25);
    return [l * Math.cos(a), l * Math.sin(a) * 0.93, l] as const;
  };
  for (let i = 0; i < 1500; i++) {
    const [a, b, l] = arm(r() ** 0.8, i % 5, 0.11);
    fog.push([a, b, (0.05 + 0.1 * r()) * (1.25 - 0.5 * l), l]);
  }
  for (let i = 0; i < 9500; i++) {
    const u = r(), k = i % 5;
    if (k === 4 && u > 0.62 && r() < 0.6) continue;
    const [a, b, l] = arm(u ** 0.75, k, 0.13);
    stars.push([a, b, r(), l]);
  }
  for (let i = 0; i < 4200; i++) {
    const l = Math.abs(gauss(r)) * 0.46, a = r() * TAU;
    stars.push([l * Math.cos(a), l * Math.sin(a) * 0.93, r() * 0.55, l * 0.6]);
  }
  const nova = [x + R * 0.52, y - R * 0.42] as const;
  const box = [x - R * 1.12, y - R * 1.06, R * 2.24, R * 2.12] as const;
  const corners = (g: Ctx, color: string) => {
    const [a, b, bw, bh] = box, q = 22;
    g.strokeStyle = color;
    g.lineWidth = 1.8;
    for (const [cx, cy, i, j] of [[a, b, 1, 1], [a + bw, b, -1, 1], [a, b + bh, 1, -1], [a + bw, b + bh, -1, -1]] as const) {
      g.beginPath();
      g.moveTo(cx + i * q, cy);
      g.lineTo(cx, cy);
      g.lineTo(cx, cy + j * q);
      g.stroke();
    }
  };

  const old = bake(s, (g) => {
    plate(g, s, 47);
    glow(g, x, y, R * 1.1, '23,24,27', 0.45);
    for (const [a, b, q] of fog) glow(g, x + a! * R, y + b! * R, q! * R * 1.5, '40,42,48', 0.09);
    for (const [a, b, u] of stars) {
      g.globalAlpha = 0.16 + 0.4 * u!;
      dot(g, x + a! * R, y + b! * R, 0.5 + 0.8 * u!, SILVER);
    }
    g.globalAlpha = 1;
    glow(g, x, y, R * 0.3, '23,24,27', 1);
    corners(g, INK);
    say(g, words.before, box[0] + 2, box[1] + box[3] + 34, `30px ${HAND}`, INK);
  });

  const fresh = bake(s, (g) => {
    night(g, s, 83, [30, 32, 46]);
    glow(g, x, y, R * 1.3, '120,140,200', 0.4);
    for (const [a, b, q, l] of fog) glow(g, x + a! * R, y + b! * R, q! * R * 1.9, l! < 0.35 ? '206,184,176' : '128,146,200', 0.095);
    for (const [a, b, u, l] of stars) {
      const color = l! < 0.22 ? '255,222,170' : u! > 0.965 ? '255,112,132' : u! > 0.5 ? '186,206,255' : '236,230,240';
      glow(g, x + a! * R, y + b! * R, 1.2 + (u! > 0.965 ? 6 : 2.4 * u! * u!), color, 0.16 + 0.4 * u!);
    }
    glow(g, x, y, R * 0.42, '255,224,176', 0.95);
    corners(g, WHITE);
    say(g, wide ? words.hour : words.day, box[0] + box[2], box[1] + box[3] + 32, `800 20px ${MODERN}`, WHITE, 'right');
  });

  return {
    drawOld: (g) => lay(g, s, old),
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      const [nx, ny] = nova, c = t % LOOP;
      const a = s.still ? 1 : smooth(0, 0.22, c) * mix(1, 0.42, smooth(0.3, 3.6, c));
      glow(g, nx, ny, R * 0.5 * a + 6, '190,214,255', a);
      glow(g, nx, ny, R * 0.13 * a + 4, '255,255,255', a);
      g.strokeStyle = `rgba(255,255,255,${0.75 * a})`;
      g.lineWidth = 1.3;
      const L = R * 0.34 * a;
      g.beginPath();
      g.moveTo(nx - L, ny);
      g.lineTo(nx + L, ny);
      g.moveTo(nx, ny - L);
      g.lineTo(nx, ny + L);
      g.stroke();
      const q = s.still ? 0.5 : clamp(c / 1.6);
      g.strokeStyle = `rgba(255,246,230,${0.7 * (1 - q)})`;
      g.lineWidth = 1.6;
      g.beginPath();
      g.arc(nx, ny, 8 + R * 0.4 * q, 0, TAU);
      g.stroke();
    },
  };
};
export default scene;
