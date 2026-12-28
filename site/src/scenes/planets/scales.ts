/** KMT-2023-BLG-1431L b on a balance: against 13 Jupiters, as one catalog lists it, and against 13 and a half Earths. */
import { bake, canvas, clamp, context, lay, mix, night, plate, smooth, TAU } from '../../shared/paint';
import { INK } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';
import { ball, clouds } from './ball';

const EARTHS = 13.5;
const TILT = 0.3; // radians, with one side much heavier
const LOOP = 2 * TAU, DROP = 0.32; // seconds. The band goes and comes back in one loop.
const START = 5; // when the band is on its way to uncover the empty pan

const scene: SceneFactory = (s) => {
  const { w, h, wide } = s, home = s.where === 'home';
  const x = s.cx * w, L = Math.min(w * (wide ? 0.16 : 0.255), h * (wide ? 0.32 : 0.22)); // half of the beam
  const pan = L * (wide ? 1.2 : 1.68), hang = Math.min(pan * 1.12, h * 0.46);
  const top = h * (home ? 0.44 : 0.45) - hang / 2, floor = Math.min(h * (home ? 0.94 : 0.85), top + hang + L * 0.75);
  const big = pan / 10, small = big * 0.55, planet = big * 0.95;

  const jupiter = engraved(big);
  const paint = (r: number, seed: number, low: string, high: string) => {
    const c = canvas(r * 4, r * 4), a = rgb(low), b = rgb(high);
    ball(r * 2, clouds(seed), (v, X, Y, Z, out) => {
      const lit = 0.16 + 0.95 * clamp(X * -0.45 + Y * -0.55 + Z * 0.7), k = clamp(v * 1.5 - 0.35);
      for (let i = 0; i < 3; i++) out[i] = mix(a[i]!, b[i]!, k) * lit;
    }).draw(context(c), r * 2, r * 2, r * 2, 1);
    return c;
  };
  const earth = paint(small, 9, '#1f5fae', '#e9f4f2'), world = paint(planet, 21, '#1d7f86', '#c9f3dc');

  const spots = pile([5, 4, 3, 1], big), eggs = pile([5, 4, 3, 2], small);
  /** The beam turned by `a`: right side down when positive. `load` draws what lies on each pan, from its surface up. */
  const balance = (g: Ctx, a: number, look: { line: string; metal: CanvasGradient | string; width: number }, load: (side: -1 | 1) => void) => {
    g.lineCap = g.lineJoin = 'round';
    g.strokeStyle = look.metal;
    g.lineWidth = look.width * 1.5;
    g.beginPath();
    g.moveTo(x, top - 8);
    g.lineTo(x, floor);
    g.moveTo(x - L * 0.42, floor);
    g.lineTo(x + L * 0.42, floor);
    g.stroke();
    for (const side of [-1, 1] as const) {
      const ex = x + side * L * Math.cos(a), ey = top + side * L * Math.sin(a), py = ey + hang;
      g.strokeStyle = look.line;
      g.lineWidth = 1.4;
      g.beginPath();
      g.moveTo(ex - pan / 2, py);
      g.lineTo(ex, ey);
      g.lineTo(ex + pan / 2, py);
      g.stroke();
      g.save();
      g.translate(ex, py);
      load(side);
      g.restore();
      g.strokeStyle = look.metal;
      g.lineWidth = look.width;
      g.beginPath();
      g.moveTo(ex - pan / 2 - 4, py);
      g.quadraticCurveTo(ex, py + pan * 0.24, ex + pan / 2 + 4, py);
      g.closePath();
      g.stroke();
    }
    g.lineWidth = look.width * 1.6;
    g.beginPath();
    g.moveTo(x - L * Math.cos(a), top - L * Math.sin(a));
    g.lineTo(x + L * Math.cos(a), top + L * Math.sin(a));
    g.stroke();
    g.fillStyle = look.metal;
    g.beginPath();
    g.arc(x, top, look.width * 2.2, 0, TAU);
    g.fill();
  };

  const old = bake(s, (g) => plate(g, s, 91)), fresh = bake(s, (g) => night(g, s, 37, [24, 38, 58]));
  const brass = (g: Ctx) => {
    const l = g.createLinearGradient(x - L, 0, x + L, 0);
    for (const [k, c] of [[0, '#b98637'], [0.3, '#ffe3a1'], [0.55, '#c08d3f'], [0.8, '#ffd98c'], [1, '#a3722b']] as const) l.addColorStop(k, c);
    return l;
  };
  let metal: CanvasGradient | undefined;

  return {
    drawOld: (g, { t }) => {
      lay(g, s, old);
      balance(g, TILT + (s.still ? 0 : 0.012 * Math.sin(t * 2.1)), { line: INK, metal: INK, width: 2.4 }, (side) => {
        if (side > 0) {
          g.fillStyle = INK;
          g.beginPath();
          g.arc(0, -planet, planet, 0, TAU);
          g.fill();
        } else for (const [dx, dy] of spots) g.drawImage(jupiter, dx - big, dy - big, 2 * big, 2 * big);
      });
    },
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      // One Earth after another drops on the empty pan until the beam is level.
      const on = s.still ? EARTHS : ((t - START + LOOP) % LOOP) / DROP, whole = clamp(on, 0, EARTHS);
      const settle = Math.max(0, on - EARTHS) * DROP;
      const a = TILT * (1 - whole / EARTHS) + (s.still ? 0 : 0.05 * Math.sin(settle * 3.4) * Math.exp(-settle * 0.7));
      metal ??= brass(g);
      balance(g, a, { line: 'rgba(255,226,170,.75)', metal, width: 3 }, (side) => {
        if (side > 0) return g.drawImage(world, -planet, -2 * planet, 2 * planet, 2 * planet);
        eggs.forEach(([dx, dy], i) => {
          if (i >= whole) return;
          const fall = smooth(0, 1, on - i), y = dy - (1 - fall) * hang * 0.5;
          g.globalAlpha = clamp((on - i) * 3);
          if (i + 1 > EARTHS) g.drawImage(earth, 0, 0, earth.width, earth.height / 2, dx - small, y, 2 * small, small);
          else g.drawImage(earth, dx - small, y - small, 2 * small, 2 * small);
          g.globalAlpha = 1;
        });
      });
    },
    rest: s.cx - (wide ? 0.03 : 0.06), // so that the pole shows
    path: (t) => s.cx + (wide ? 0.17 : 0.34) * Math.sin(t * 0.5 + 0.7),
  };
};
export default scene;

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));

/** Centres of balls of radius `r` in a pile, from the pan up. */
function pile(rows: number[], r: number) {
  return rows.flatMap((n, j) => Array.from({ length: n }, (_, i) => [(i - (n - 1) / 2) * 2 * r, -r - j * r * 1.74] as const));
}

/** A big planet with bands, in ink. */
function engraved(r: number) {
  const k = 3, c = canvas(2 * r * k, 2 * r * k), g = context(c);
  g.scale(k, k);
  g.beginPath();
  g.arc(r, r, r - 0.8, 0, TAU);
  g.fillStyle = '#e4e3da';
  g.fill();
  g.save();
  g.clip();
  g.strokeStyle = INK;
  for (const [v, width] of [[-0.62, 1], [-0.32, 3], [-0.12, 1], [0.14, 3.6], [0.4, 1], [0.64, 1.8]] as const) {
    g.globalAlpha = 0.65;
    g.lineWidth = (width * r) / 22;
    g.beginPath();
    g.moveTo(0, r + v * r);
    g.quadraticCurveTo(r, r + v * r + r * 0.14, 2 * r, r + v * r);
    g.stroke();
  }
  g.beginPath();
  g.ellipse(r * 1.34, r * 1.38, r * 0.2, r * 0.11, 0, 0, TAU);
  g.stroke();
  g.restore();
  g.globalAlpha = 1;
  g.strokeStyle = INK;
  g.lineWidth = 1.5;
  g.beginPath();
  g.arc(r, r, r - 0.8, 0, TAU);
  g.stroke();
  return c;
}
