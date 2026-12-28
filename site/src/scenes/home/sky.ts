/** The Southern Cross. The five stars keep the shape of the real cross, the rest is drawn. */
import { bake, dot, fbm, glow, grain, lay, mix, noise, pixels, rng, smooth, TAU } from '../../shared/paint';
import { SILVER } from '../../shared/theme';
import type { SceneFactory, SceneInstance, Stage } from '../../shared/types';

/** Right ascension, declination (degrees), size on screen, colour. */
const CRUX = [
  [187.79, -57.11, 8.5, '255,176,112'],
  [191.93, -59.69, 9.5, '186,208,255'],
  [183.79, -58.75, 6, '200,216,255'],
  [185.34, -60.4, 4.8, '255,190,130'],
  [186.65, -63.1, 11, '190,212,255'],
] as const;

/** `room` says where the name of the page ends and where the sentence begins. */
export const sky = (room: () => [above: number, below: number]): SceneFactory => (s) => draw(s, ...room());

function draw(s: Stage, above: number, below: number): SceneInstance {
  const { w, h } = s;
  const k = Math.min((h * 0.46) / 6, w * 0.118), cy = h * 0.325;
  const at = (ra: number, de: number) => [w / 2 - (ra - 187.5) * 0.5 * k, cy - (de + 60.1) * k] as const;
  // The cross hangs from the name down to the sentence, so that no big star touches a dark letter
  const u = Math.max(20, Math.min((below - above - 30) / 3.4, w * 0.118)), middle = above + 30 + 0.41 * u;
  const stars = CRUX.map(([ra, de, r, color]) => ({ x: w / 2 - (ra - 187.5) * 0.5 * u, y: middle - (de + 60.1) * u, r, color }));
  const [sx, sy] = at(192.6, -62.5), by = at(187.5, -61.9)[1], [cx, cn] = at(161.3, -59.9);
  const band = (x: number, y: number) => Math.exp(-(((y - by - (x - w / 2) * 0.12) / (4.6 * k)) ** 2));
  const sack = (x: number, y: number) =>
    1 - smooth(0.55, 1.15, Math.hypot((x - sx) / 1.25, y - sy) / (2 * k) + (fbm(x / 70, y / 70, 3) - 0.47) * 0.7);

  const field: [number, number, number, number][] = [];
  const r = rng(23), n = Math.min(3400, (w * h) / 230);
  for (let i = 0; i < n; i++) {
    const x = r() * w, y = r() * h, u = r();
    if (r() < 0.2 + 0.8 * band(x, y) * (1 - 0.9 * sack(x, y))) field.push([x, y, u, r()]);
  }

  const old = bake(s, (g) => {
    const [R, G, B] = s.glass;
    g.drawImage(
      pixels(w / 3, h / 3, (x, y, o) => {
        const X = x * 3, Y = y * 3, b = band(X, Y) * (1 - sack(X, Y));
        const edge = smooth(26, 0, Math.min(X, Y, w - X, h - Y));
        const v = (fbm(x / 40, y / 40, 3) - 0.47) * 18 + (grain(x, y) - 0.5) * 9 - b * 46 * fbm(X / 90, Y / 90, 4) - edge * 26;
        o[0] = R + v + 3;
        o[1] = G + v + 2;
        o[2] = B + v;
      }),
      0, 0, w, h,
    );
    for (const [x, y, u] of field) {
      g.globalAlpha = 0.3 + 0.6 * u;
      dot(g, x, y, 0.4 + 0.5 * u + 2.6 * u ** 16, SILVER);
    }
    g.globalAlpha = 1;
    stars.forEach((q) => {
      glow(g, q.x, q.y, q.r * 3.4, '23,24,27', 0.7);
      dot(g, q.x, q.y, q.r * 0.86, SILVER);
    });
    // scratches on the glass
    const v = rng(5);
    g.globalAlpha = 0.35;
    g.strokeStyle = '#fff';
    g.lineWidth = 0.8;
    for (let i = 0; i < 7; i++) {
      const x = v() * w, y = v() * h, a = v() * TAU;
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x + 90 * Math.cos(a), y + 90 * Math.sin(a));
      g.stroke();
    }
    g.globalAlpha = 1;
  });

  const fresh = bake(s, (g) => {
    g.drawImage(
      pixels(w / 3, h / 3, (x, y, o) => {
        const X = x * 3, Y = y * 3, f = fbm(X / 150, Y / 150, 5), d = fbm(X / 80 + 40, Y / 60, 5), b = band(X, Y), k2 = sack(X, Y);
        const q = b * smooth(0.28, 0.72, f) * (1 - 0.55 * smooth(0.42, 0.7, d)) * (1 - 0.94 * k2);
        const c = Math.exp(-((Math.hypot(X - cx, Y - cn) / (2.6 * k)) ** 2)), t = smooth(0.45, 0.75, fbm(X / 210 + 9, Y / 210 + 3, 3));
        o[0] = 15 + 176 * q + 130 * c * f + 10 * t;
        o[1] = 12 + 112 * q + 34 * c * f + 20 * t;
        o[2] = 23 + 92 * q + 52 * c * f + 34 * t + 14 * b;
      }),
      0, 0, w, h,
    );
    for (const [x, y, u, c] of field)
      glow(g, x, y, 1.5 + 2 * u + 11 * u ** 16, c < 0.24 ? '255,196,140' : c < 0.5 ? '255,238,214' : '206,221,255', 0.35 + 0.65 * u);
    for (const q of stars) {
      glow(g, q.x, q.y, q.r * 7, q.color, 0.8);
      glow(g, q.x, q.y, q.r * 2.1, '255,255,255', 1);
      g.strokeStyle = `rgba(${q.color},.55)`;
      g.lineWidth = 1;
      for (const [a, b] of [[1, 0], [0, 1]] as const) {
        g.beginPath();
        g.moveTo(q.x - a * q.r * 4, q.y - b * q.r * 4);
        g.lineTo(q.x + a * q.r * 4, q.y + b * q.r * 4);
        g.stroke();
      }
    }
  });

  return {
    rest: 0.5,
    // opens on the glass plate, then the light walks in and stops in the middle
    path: (t) => (t < 0.7 ? 1.02 : mix(1.02, 0.5, smooth(0, 1, (t - 0.7) / 2.6))),
    drawOld: (g) => lay(g, s, old),
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      if (s.still) return;
      for (const [i, q] of stars.entries()) {
        const a = 0.5 + 0.5 * Math.sin(t * 1.7 + i * 1.9);
        glow(g, q.x, q.y, q.r * (7 + 3 * a), q.color, 0.28 * a);
      }
      // a few faint stars twinkle, so the sky is never still
      for (let i = 0; i < field.length; i += 37) {
        const [x, y] = field[i]!;
        glow(g, x, y, 7, '255,246,230', 0.55 * noise(t * 1.3 + i, i));
      }
    },
  };
}
