/** Every asteroid our search found in one square of sky on 9 February 2019, at the places and speeds it measured in the photos. */
import { bake, clamp, glow, inkRing, lay, mix, smooth, TAU } from '../../shared/paint';
import { HAND, INK, MODERN, WHITE } from '../../shared/theme';
import type { SceneFactory } from '../../shared/types';
import { caption, cover, dark, glass, negative, picture, put, table, tint, wash } from './photo';

/** `rocks`: place at the start and at the end of the night, in pixels, and brightness (magnitude). */
interface Crowd { size: number; hours: number; rocks: [number, number, number, number, number][] }
const WORDS = {
  en: { old: 'which ones are not stars?', count: (n: number) => `${n} asteroids`, clock: (h: number) => `+${h.toFixed(1)} h` },
  pt: { old: 'quais não são estrelas?', count: (n: number) => `${n} asteroides`, clock: (h: number) => `+${h.toFixed(1).replace('.', ',')} h` },
} as const;
const REST = 1.8, RUN = 5.4, HOLD = 3.4, FADE = 0.9;
const COLORS = ['255,196,104', '255,158,92', '255,226,160', '255,132,112', '250,206,134'];

const crowd: SceneFactory = async (s) => {
  const { w, h, wide } = s, words = WORDS[s.lang], home = s.where === 'home';
  const [data, sky] = await Promise.all([table<Crowd>('all-the-same-way/rocks.json'), picture('all-the-same-way/sky.webp')]);
  const n = data.size, fit = cover(s, n, n, [n / 2, n * 0.56], [w / 2, h / 2]);
  const rocks = data.rocks.map(([x0, y0, x1, y1, mag], i) => {
    const X0 = fit.x + x0 * fit.k, Y0 = fit.y + y0 * fit.k;
    return { x0: X0, y0: Y0, dx: (x1 - x0) * fit.k, dy: (y1 - y0) * fit.k, r: clamp((23.6 - mag) / 4, 0.25, 1), color: COLORS[i % COLORS.length]! };
  });
  const old = glass(s, (g) => put(g, negative(sky, 0.95), fit));
  const stars = bake(s, (g) => {
    dark(g, s);
    g.globalCompositeOperation = 'lighter';
    put(g, tint(sky, wash('#8494c8')), fit);
  });
  // The square is larger than the screen: count the ones that are on it
  const here = rocks.filter((q) => q.x0 > 0 && q.x0 < w && q.y0 > 0 && q.y0 < h).length;
  const loop = REST + RUN + HOLD + FADE, unit = wide ? 1.25 : 1;
  // On a short phone the note at the top takes the first 50 pixels
  const words0: [number, number] = [w * (wide ? 0.62 : 0.5), wide ? h * 0.16 : Math.max(h * 0.2, 78)];
  return {
    drawOld: (g) => {
      lay(g, s, old);
      if (home) return;
      for (const q of rocks) if (q.r > 0.75 && (!wide || q.x0 > w * 0.4)) inkRing(g, q.x0, q.y0, 11 * unit, q.x0);
      caption(g, words.old, words0[0], words0[1], `${wide ? 36 : 29}px ${HAND}`, INK, 'rgba(206,207,208,.8)', 'center');
    },
    drawNew: (g, { t }) => {
      lay(g, s, stars);
      const u = s.still ? REST + RUN : t % loop, k = clamp((u - REST) / RUN), a = smooth(0.2, REST - 0.2, u) * (1 - smooth(loop - FADE, loop, u));
      g.globalCompositeOperation = 'lighter';
      g.lineCap = 'round';
      for (const q of rocks) {
        const x = q.x0 + q.dx * k, y = q.y0 + q.dy * k;
        if (k > 0.005) {
          const line = g.createLinearGradient(q.x0, q.y0, x, y);
          line.addColorStop(0, `rgba(${q.color},0.08)`);
          line.addColorStop(1, `rgba(${q.color},0.95)`);
          g.strokeStyle = line;
          g.globalAlpha = a;
          g.lineWidth = (1.2 + 2.6 * q.r) * unit;
          g.beginPath();
          g.moveTo(q.x0, q.y0);
          g.lineTo(x, y);
          g.stroke();
        }
        glow(g, x, y, (12 + 20 * q.r) * unit, q.color, a * (0.6 + 0.4 * q.r));
        g.globalAlpha = a;
        g.fillStyle = WHITE;
        g.beginPath();
        g.arc(x, y, (0.9 + 1.5 * q.r) * unit, 0, TAU);
        g.fill();
      }
      g.globalAlpha = 1;
      g.globalCompositeOperation = 'source-over';
      if (home) return;
      caption(g, words.count(here), words0[0], words0[1], `800 ${wide ? 28 : 23}px ${MODERN}`, WHITE, 'rgba(19,14,22,.7)', 'center');
      caption(g, words.clock(data.hours * k), words0[0], words0[1] + (wide ? 30 : 25), `600 ${wide ? 18 : 16}px ${MODERN}`, '#ffd79a', 'rgba(19,14,22,.7)', 'center');
    },
    path: (t) => {
      const u = t % loop;
      return mix(0.94, wide ? 0.37 : 0.06, smooth(0.3, REST + 0.6, u) - smooth(loop - FADE - 0.3, loop, u));
    },
    rest: 0.45,
  };
};
export default crowd;
