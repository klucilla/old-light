/** Comet 3I/ATLAS, which came from another star, in two photos of 28 June 2025, an hour apart, three days before anyone reported it. */
import { bake, glow, inkRing, lay, mix, smooth, TAU } from '../../shared/paint';
import { HAND, INK, MODERN, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';
import { caption, cover, dark, glass, negative, picture, put, table } from './photo';

interface Pair { w: number; h: number; first: [number, number]; second: [number, number]; times: [string, string]; near: number }
const HERE = 2.9, HOP = 1.1;

const visitor: SceneFactory = async (s) => {
  const { w, h, wide } = s, home = s.where === 'home';
  const [data, both, one, near] = await Promise.all([table<Pair>('from-another-star/pair.json'), ...['both', 'first', 'near'].map((n) => picture(`from-another-star/${n}.webp`))]) as [Pair, HTMLImageElement, HTMLImageElement, HTMLImageElement];
  const middle: [number, number] = [(data.first[0] + data.second[0]) / 2, (data.first[1] + data.second[1]) / 2];
  const lens = home ? h * 0.2 : wide ? Math.min(h * 0.17, 150) : Math.min(w * 0.23, (h - 40) * 0.13);
  // On a short phone the note at the top takes the first 50 pixels: the lens starts below it
  const gap = home ? 26 : wide ? 74 : Math.min(60, h * 0.18);
  const centre: [number, number] = [s.cx * w, home ? h * 0.68 : wide ? h * 0.62 : Math.max(h * 0.56, 54 + 2 * lens + gap)];
  const fit = cover(s, data.w, data.h, middle, centre, wide ? 2 : 1.5);
  const at = (p: readonly [number, number]): [number, number] => [fit.x + p[0] * fit.k, fit.y + p[1] * fit.k];
  const A = at(data.first), B = at(data.second), lx = centre[0], ly = centre[1] - lens - gap;

  const old = glass(s, (g) => put(g, negative(one, 0.95), fit));
  const fresh = bake(s, (g) => {
    dark(g, s);
    g.globalCompositeOperation = 'lighter';
    put(g, both, fit);
  });
  const dim = negative(near, 0.95);
  const loop = 2 * (HERE + HOP);
  /** 0 on the first photo, 1 on the second. */
  const when = (t: number) => {
    if (s.still) return 1;
    const u = t % loop;
    return smooth(HERE, HERE + HOP, u) - smooth(loop - HOP, loop, u);
  };
  /** The place under the ring, seven times larger. `near.webp` has four squares: each photo at each place. */
  const loupe = (g: Ctx, from: HTMLImageElement | HTMLCanvasElement, line: string, k: number) => {
    const n = data.near, second = k > 0.5 ? 1 : 0, x = mix(A[0], B[0], k), y = mix(A[1], B[1], k);
    g.save();
    g.beginPath();
    g.arc(lx, ly, lens, 0, TAU);
    g.clip();
    g.imageSmoothingQuality = 'high';
    g.globalAlpha = 1;
    g.drawImage(from, second * n * 3, 0, n, n, lx - lens, ly - lens, lens * 2, lens * 2);
    g.restore();
    g.strokeStyle = line;
    g.lineWidth = 2;
    g.beginPath();
    g.arc(lx, ly, lens, 0, TAU);
    g.stroke();
    // Four small marks around the middle, where the visitor is
    g.beginPath();
    for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) {
      g.moveTo(lx + i * lens * 0.17, ly + j * lens * 0.17);
      g.lineTo(lx + i * lens * 0.3, ly + j * lens * 0.3);
    }
    g.stroke();
    const a = Math.atan2(y - ly, x - lx), r = wide ? 17 : 14;
    g.globalAlpha = 0.6;
    g.lineWidth = 1.2;
    g.beginPath();
    g.moveTo(lx + lens * Math.cos(a), ly + lens * Math.sin(a));
    g.lineTo(x - r * Math.cos(a), y - r * Math.sin(a));
    g.stroke();
    g.globalAlpha = 1;
  };
  const r = wide ? 17 : 14, size = wide ? 21 : 18, ty = centre[1] + (wide ? 52 : 44);
  return {
    drawOld: (g) => {
      lay(g, s, old);
      loupe(g, dim, INK, 0);
      inkRing(g, A[0], A[1], r, 0.6);
      if (!home) caption(g, data.times[0], A[0], ty, `${size + 12}px ${HAND}`, INK, 'rgba(208,209,203,.8)', 'center');
    },
    drawNew: (g, { t }) => {
      const k = when(t), x = mix(A[0], B[0], k), y = mix(A[1], B[1], k);
      lay(g, s, fresh);
      g.strokeStyle = '#ffd79a';
      g.lineWidth = 2;
      g.setLineDash([3, 6]);
      g.beginPath();
      g.moveTo(A[0] + (r + 3) * Math.sign(B[0] - A[0]), A[1]);
      g.lineTo(B[0] - (r + 3) * Math.sign(B[0] - A[0]), B[1]);
      g.stroke();
      g.setLineDash([]);
      loupe(g, near, WHITE, k);
      glow(g, x, y, r * 2.6, '255,206,140', 0.45);
      g.strokeStyle = WHITE;
      g.lineWidth = 2.2;
      g.beginPath();
      g.arc(x, y, r, 0, TAU);
      g.stroke();
      if (!home) caption(g, data.times[k > 0.5 ? 1 : 0], x, ty, `800 ${size}px ${MODERN}`, WHITE, 'rgba(19,14,22,.7)', 'center');
    },
    path: (t) => {
      const u = t % (loop * 2), left = (A[0] - lens * 1.5) / w;
      return mix(0.95, Math.max(wide ? 0.4 : 0.07, left) + 0.015 * Math.sin(t), smooth(0.8, 2.4, u) - smooth(loop * 2 - 1.4, loop * 2, u));
    },
    rest: (A[0] + B[0]) / 2 / w,
  };
};
export default visitor;
