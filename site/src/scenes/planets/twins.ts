/** Qatar-3 b going around its star: as hot as the star, as one catalog lists it, and as the paper worked it out. */
import { bake, clamp, glow, lay, mix, night, plate, TAU } from '../../shared/paint';
import { INK } from '../../shared/theme';
import type { SceneFactory } from '../../shared/types';
import { ball, blot, clouds, grains } from './ball';

const YEAR = 15; // seconds. The real one takes two and a half days.

const scene: SceneFactory = (s) => {
  const { w, h, wide } = s, home = s.where === 'home';
  const S = Math.min(w * (wide ? 0.09 : 0.17), h * (home ? 0.2 : 0.17));
  const x = s.cx * w, y = h * (home ? 0.42 : 0.46);
  const A = Math.min(S * 2.35, w * (wide ? 0.215 : 0.37)), B = S * 1.15; // half the orbit, as we see it
  const P = S * 0.62;
  /** On the screen, and how near to us, from -1 to 1. */
  const where = (t: number) => {
    const a = s.still ? 0.62 : 0.62 + (t * TAU) / YEAR, near = Math.sin(a);
    return { px: x + A * Math.cos(a), py: y + B * near, near, r: P * (1 + 0.16 * near), dx: Math.cos(a), dy: (B / A) * near };
  };
  const orbit = (from: number, to: number) => {
    const line = new Path2D();
    line.ellipse(x, y, A, B, 0, from, to);
    return line;
  };

  const old = bake(s, (g) => {
    plate(g, s, 83);
    g.strokeStyle = INK;
    g.lineWidth = 1.6;
    g.setLineDash([7, 7]);
    g.stroke(orbit(0, TAU));
  });
  const fresh = bake(s, (g) => {
    night(g, s, 71, [58, 26, 22]);
    g.strokeStyle = 'rgba(255,214,170,.28)';
    g.lineWidth = 1.4;
    g.stroke(orbit(0, TAU));
  });
  const sun = ball(S, grains(11), (v, _x, _y, z, out) => {
    const edge = 0.55 + 0.45 * z ** 0.6, hot = clamp((v - 0.36) * 3.6);
    out[0] = 255;
    out[1] = mix(206, 250, hot) * edge ** 0.6;
    out[2] = mix(120, 226, hot) * edge;
  });
  // The side that faces the star glows like iron in a forge. The other one is almost dark.
  let lx = 0, ly = 0, lz = 0;
  const planet = ball(P * 1.2, clouds(5), (v, X, Y, Z, out) => {
    const day = clamp(0.24 + 0.86 * (X * lx + Y * ly + Z * lz)), heat = clamp(day * (0.55 + 0.75 * v));
    out[0] = 34 + 221 * clamp(heat * 1.35);
    out[1] = 8 + 150 * heat ** 1.7;
    out[2] = 12 + 58 * heat ** 2.6;
  });

  return {
    drawOld: (g, { t }) => {
      lay(g, s, old);
      const { px, py, r, near } = where(t);
      if (near < 0) blot(g, px, py, r * 1.1);
      blot(g, x, y, S);
      if (near >= 0) blot(g, px, py, r * 1.1);
    },
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      const { px, py, r, near, dx, dy } = where(t), long = Math.hypot(dx, dy, near * 0.9);
      lx = -dx / long;
      ly = -dy / long;
      lz = (-near * 0.9) / long;
      const it = () => {
        glow(g, px, py, r * 2, '255,84,30', 0.42);
        planet.draw(g, px, py, r, s.still ? 0 : t * 0.35);
      };
      glow(g, x, y, S * 5.2, '255,190,110', 0.85);
      glow(g, x, y, S * 2.7, '255,236,196', 1);
      if (near < 0) it();
      sun.draw(g, x, y, S, s.still ? 0 : t * 0.06);
      if (near >= 0) it();
    },
    path: (t) => s.cx + (wide ? 0.15 : 0.3) * Math.sin(t * 0.5 + 0.5),
  };
};
export default scene;
