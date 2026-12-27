/** T Coronae Borealis from 1890 to today. The light band is the calendar. The curve is a sketch, not measurements. */
import { bake, clamp, dot, gauss, glow, inkRing, lay, mix, night, noise, plate, rng, say, smooth } from '../../shared/paint';
import { ANTIQUE, INK, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';

const FROM = 1890, TO = 2026;

/** Rough brightness by year, in magnitudes: smaller is brighter. */
function magnitude(y: number): number {
  let m = 10 + 0.12 * Math.sin(y * 10.1) + 0.1 * (noise(y * 1.7, 3) - 0.5);
  m -= 0.75 * (smooth(1935, 1937, y) - smooth(1944.6, 1945.2, y)) + 0.75 * (smooth(2014, 2016, y) - smooth(2022.8, 2023.6, y));
  m += 0.7 * (smooth(1945, 1945.4, y) - smooth(1945.9, 1946.1, y));
  if (y >= 1946.1) m -= 7.4 * Math.exp(-(y - 1946.1) / 0.16) + 1.9 * Math.exp(-(((y - 1946.6) / 0.14) ** 2));
  return m;
}
/** How much of the 1946 explosion is showing, from 0 to 1. */
const flare = (y: number) => (y >= 1946.1 ? Math.exp(-(y - 1946.1) / 2.1) : Math.exp((y - 1946.1) / 0.06));

const scene: SceneFactory = (s) => {
  const { w, h, wide } = s;
  const a = w * (wide ? 0.475 : 0.075), b = w * (wide ? 0.955 : 0.925), base = h * (wide ? 0.72 : 0.66), top = h * (wide ? 0.3 : 0.34);
  const sx = w * (wide ? 0.83 : 0.72), sy = h * (wide ? 0.27 : 0.24);
  const year = (p: number) => FROM + (TO - FROM) * clamp((p * w - a) / (b - a));
  const X = (y: number) => a + ((y - FROM) / (TO - FROM)) * (b - a);
  const Y = (m: number) => mix(top, base, (m - 2.4) / 8.8);
  const P = (y: number) => X(y) / w;

  const axis = (g: Ctx, color: string, font: string) => {
    g.strokeStyle = color;
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(a, base + 14);
    g.lineTo(b, base + 14);
    g.stroke();
    for (let y = FROM; y <= 2020; y += 10) {
      const major = !((y - FROM) % 30);
      g.beginPath();
      g.moveTo(X(y), base + 14);
      g.lineTo(X(y), base + (major ? 24 : 19));
      g.stroke();
      if (major) say(g, String(y), X(y), base + 42, font, color, 'center');
    }
  };

  const old = bake(s, (g) => {
    plate(g, s, 59);
    axis(g, INK, `16px ${ANTIQUE}`);
    g.strokeStyle = INK;
    g.lineWidth = 1.4;
    g.lineJoin = 'round';
    g.beginPath();
    for (let y = FROM; y < 2026.9; y += 0.08) g.lineTo(X(y), Y(magnitude(y)));
    g.stroke();
    const r = rng(77);
    for (let i = 0; i < 230; i++) {
      const y = FROM + r() * 99;
      if (y > 1953 && y < 1966) continue; // Harvard stopped taking plates for some years
      dot(g, X(y), Y(magnitude(y) + 0.22 * gauss(r)), 1.7, SILVER);
    }
    for (let i = 0; i < 120; i++) {
      const y = 1998 + r() * 28.5;
      dot(g, X(y), Y(magnitude(y) + 0.06 * gauss(r)), 1.5, SILVER);
    }
  });
  const fresh = bake(s, (g) => {
    night(g, s, 29);
    axis(g, 'rgba(255,246,230,.5)', `400 15px ${MODERN}`);
  });

  return {
    rest: P(1946.3),
    path: (t) => {
      const c = t % 13;
      if (c < 3.4) return mix(P(FROM), P(1944.5), smooth(0, 1, c / 3.4));
      if (c < 6.6) return mix(P(1944.5), P(1949), (c - 3.4) / 3.2);
      if (c < 10) return mix(P(1949), b / w, smooth(0, 1, (c - 6.6) / 3.4));
      return c < 11.6 ? b / w : mix(b / w, a / w, smooth(0, 1, (c - 11.6) / 1.4));
    },
    drawOld: (g) => lay(g, s, old),
    drawNew: (g, { p }) => {
      lay(g, s, fresh);
      const f = flare(year(p));
      glow(g, sx, sy, 26 + Math.min(w * 0.42, h * 0.6) * f, '255,150,92', 0.55 + 0.45 * f);
      glow(g, sx, sy, 10 + Math.min(w * 0.2, h * 0.3) * f, '255,240,214', 1);
      if (f < 0.05) return;
      g.strokeStyle = `rgba(255,250,236,${0.75 * f})`;
      g.lineWidth = 1.3;
      const L = Math.min(w * 0.36, h * 0.42) * f;
      for (const [i, j] of [[1, 0], [0, 1], [0.3, 0.3], [0.3, -0.3]] as const) {
        g.beginPath();
        g.moveTo(sx - i * L, sy - j * L);
        g.lineTo(sx + i * L, sy + j * L);
        g.stroke();
      }
    },
    drawOver: (g, { p, x }) => {
      const y = year(p), f = y >= 1946.1 ? flare(y) : 0;
      if (x > sx - 22) {
        // the star as a black dot, once the band has passed over it
        g.save();
        g.beginPath();
        g.rect(0, 0, x, h);
        g.clip();
        dot(g, sx, sy, 5 + 5 * f, SILVER);
        inkRing(g, sx, sy, 18, 0.4);
        g.restore();
      }
      const z = clamp(w * 0.05, 30, 50), late = x > w - z * 2.6;
      const font = `${late ? 700 : 800} ${z}px ${late ? ANTIQUE : MODERN}`;
      say(g, String(Math.floor(y)), x + (late ? -16 : 16), h * (wide ? 0.13 : 0.2) + z * 0.3, font, late ? INK : WHITE, late ? 'right' : 'left');
    },
  };
};
export default scene;
