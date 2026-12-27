/** Asteroid (6478) Gault and its two tails: one photo of 8 February 2019 on the glass, the whole night added up in colour. */
import { bake, glow, inkRing, lay, mix, smooth } from '../../shared/paint';
import { HAND, INK, MODERN, WHITE } from '../../shared/theme';
import type { SceneFactory } from '../../shared/types';
import { caption, cover, dark, glass, negative, picture, put, table, tint, turn, turned, wash } from './photo';

const WORDS = {
  en: { one: 'one photo', sum: (n: number) => (n === 1 ? '1 photo' : `${n} photos added up`) },
  pt: { one: 'uma foto', sum: (n: number) => (n === 1 ? '1 foto' : `${n} fotos somadas`) },
} as const;
const START = 1.6, STEP = 1.1, HOLD = 6.4, BACK = 1;

const tail: SceneFactory = async (s) => {
  const { w, h, wide } = s, words = WORDS[s.lang], home = s.where === 'home', tall = h > w * 1.1;
  const { counts, at } = await table<{ counts: number[]; at: [number, number] }>('two-tails/night.json');
  const shown = home ? [counts.at(-1)!] : counts;
  const [photo, ...sums] = await Promise.all(['two-tails/photo.webp', ...shown.map((n) => `two-tails/sum-${n}.webp`)].map(picture));
  const size = photo!.naturalWidth, up = <T extends HTMLImageElement | HTMLCanvasElement>(c: T) => (tall ? turned(c) : c);
  const from = tall ? turn(at, size) : at;
  const to: [number, number] = tall ? [w * 0.7, h * 0.66] : [w * (wide ? 0.55 : 0.3), h * (wide ? 0.66 : 0.7)];
  const fit = cover(s, size, size, from, to, wide ? 1.5 : 0), [X, Y] = to;

  const old = glass(s, (g) => put(g, negative(up(photo!)), fit));
  const stars = bake(s, (g) => {
    dark(g, s);
    g.globalCompositeOperation = 'lighter';
    put(g, tint(up(photo!), wash('#7f93c4')), fit);
  });
  const layers = sums.map((image) => {
    const c = tint(up(image), (g, W, H) => {
      const q = g.createRadialGradient(from[0], from[1], 0, from[0], from[1], size * 0.62);
      for (const [k, color] of [[0, '#fff3d6'], [0.12, '#ffd27e'], [0.45, '#ff9d4d'], [1, '#c9506a']] as const) q.addColorStop(k, color);
      g.fillStyle = q;
      g.fillRect(0, 0, W, H);
    });
    return bake(s, (g) => put(g, c, fit));
  });
  const last = layers.length - 1, loop = START + last * STEP + HOLD + BACK;
  /** Which sum is on, from -1 (only the photo) to the last one. */
  const level = (t: number) => {
    if (s.still || home) return last;
    const u = t % loop;
    if (u > loop - BACK) return mix(last, -1, smooth(loop - BACK, loop, u));
    const v = (u - START) / STEP, i = Math.floor(v);
    return Math.max(-1, Math.min(last, i - 1 + smooth(0.35, 1, v - i) + 0));
  };
  const font = wide ? 34 : 27, tx = X + (wide ? 34 : tall ? -14 : 24), ty = Y + (wide ? 52 : 44), align: CanvasTextAlign = tall ? 'right' : 'left';
  return {
    drawOld: (g) => {
      lay(g, s, old);
      if (home) return;
      inkRing(g, X, Y, wide ? 24 : 19, 0.6);
      caption(g, words.one, tx, ty + 6, `${font + 4}px ${HAND}`, INK, 'rgba(205,207,211,.75)', align);
    },
    drawNew: (g, { t }) => {
      lay(g, s, stars);
      const v = level(t), i = Math.floor(v), part = v - i;
      g.globalCompositeOperation = 'lighter';
      for (const [k, a] of [[i, 1 - part], [i + 1, part]] as const)
        if (layers[k] && a > 0.01) {
          g.globalAlpha = a;
          lay(g, s, layers[k]!);
        }
      g.globalAlpha = 1;
      glow(g, X, Y, (wide ? 60 : 42) * (1 + 0.05 * Math.sin(t * 1.4)), '255,222,170', 0.5);
      g.globalCompositeOperation = 'source-over';
      if (home) return;
      const n = Math.round(v) < 0 ? 1 : shown[Math.round(v)]!;
      caption(g, words.sum(n), tx, ty, `800 ${wide ? 25 : 20}px ${MODERN}`, WHITE, 'rgba(19,14,22,.6)', align);
    },
    path: (t) => {
      const u = t % loop, hide = 0.96, open = tall ? 0.07 : Math.max(0.08, (X - (wide ? 70 : 60)) / w);
      const show = smooth(0.7, 2.6, u) - smooth(loop - 1.6, loop, u);
      return mix(hide, open + 0.02 * Math.sin(t * 0.8), show);
    },
    rest: tall ? 0.2 : Math.max(0.1, (X - 50) / w),
  };
};
export default tail;
