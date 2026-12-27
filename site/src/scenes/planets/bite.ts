/** TOI-451 d in front of its star: as wide as one catalog lists it, and as wide as the paper measured it. */
import { bake, clamp, glow, lay, mix, night, plate, TAU } from '../../shared/paint';
import { INK, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';
import { ball, grains } from './ball';

/** Radii as parts of the star's. The star has 0.879 of the Sun's, the planet 4.03 Jupiters or 4.07 Earths. */
const STAR = 0.879 * 695_700;
const LISTED = (4.03 * 71_492) / STAR, PAPER = (4.07 * 6_378) / STAR;
const CROSSING = 16; // seconds. The real one takes hours.

const scene: SceneFactory = (s) => {
  const { w, h, wide } = s, home = s.where === 'home';
  const R = Math.min(w * (wide ? 0.235 : 0.4), h * (home ? 0.36 : wide ? 0.33 : 0.36));
  const x = s.cx * w, y = h * (home ? 0.42 : wide ? 0.45 : 0.45);
  const lane = -0.2 * R; // the shadow does not cross right through the middle

  const old = bake(s, (g) => {
    plate(g, s, 47);
    const l = g.createRadialGradient(x, y, 0, x, y, R * 1.3);
    for (const [k, a] of [[0, 0.96], [0.6, 0.93], [0.755, 0.84], [0.775, 0.3], [0.86, 0.1], [1, 0]] as const) l.addColorStop(k, `rgba(23,24,27,${a})`);
    g.fillStyle = l;
    g.fillRect(x - R * 1.3, y - R * 1.3, R * 2.6, R * 2.6);
  });
  const fresh = bake(s, (g) => {
    night(g, s, 23);
    glow(g, x, y, R * 2.5, '255,150,60', 0.9);
    glow(g, x, y, R * 1.7, '255,214,140', 0.8);
  });
  const sun = ball(R, grains(3), (v, _x, _y, z, out) => {
    const edge = 0.42 + 0.58 * z ** 0.55, hot = clamp((v - 0.36) * 3.6);
    out[0] = 255 * Math.min(1, edge * 1.12);
    out[1] = mix(150, 238, hot) * edge;
    out[2] = mix(36, 150, hot) * edge * edge;
  });
  /** Where the planet is, from just outside one edge to just outside the other. */
  const at = (t: number) => x + (s.still ? 0.16 : mix(-1.62, 1.62, ((t + CROSSING * 0.17) % CROSSING) / CROSSING)) * R;
  const disc = (g: Ctx, px: number, r: number) => {
    g.beginPath();
    g.arc(px, y + lane, r, 0, TAU);
  };

  return {
    drawOld: (g, { t }) => {
      lay(g, s, old);
      const px = at(t), r = LISTED * R;
      disc(g, px, r);
      g.fillStyle = `rgb(${s.glass.join()})`;
      g.fill();
      g.strokeStyle = INK;
      g.lineWidth = 2.4;
      g.stroke();
      g.save();
      g.clip();
      g.strokeStyle = SILVER;
      g.globalAlpha = 0.2;
      g.lineWidth = 1;
      for (let v = -r; v < r; v += 7) {
        g.beginPath();
        g.moveTo(px - r, y + lane + v);
        g.quadraticCurveTo(px, y + lane + v + r * 0.2, px + r, y + lane + v);
        g.stroke();
      }
      g.restore();
    },
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      sun.draw(g, x, y, R, s.still ? 0 : t * 0.05);
      const px = at(t), r = Math.max(PAPER * R, 2.5);
      disc(g, px, r);
      g.fillStyle = '#160a08';
      g.fill();
      const pulse = s.still ? 0.5 : 0.5 + 0.5 * Math.sin(t * 2.6);
      disc(g, px, r + 9 + 4 * pulse);
      g.strokeStyle = WHITE;
      g.globalAlpha = 0.95 - 0.35 * pulse;
      g.lineWidth = 2;
      g.stroke();
      g.globalAlpha = 1;
    },
    path: (t) => s.cx + (wide ? 0.15 : 0.3) * Math.sin(t * 0.5 + 0.5),
  };
};
export default scene;
