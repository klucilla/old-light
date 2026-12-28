/** 2020 QG, almost seven hours after it passed 2,950 km above the ground, in five photos taken in 17 minutes. */
import { bake, clamp, glow, inkRing, lay, mix, smooth } from '../../shared/paint';
import { HAND, INK, MODERN, WHITE } from '../../shared/theme';
import type { SceneFactory } from '../../shared/types';
import { caption, cover, dark, glass, negative, picture, put, table, tint, turn, turned, wash } from './photo';

interface Pass { w: number; h: number; dashes: { from: [number, number]; to: [number, number]; at: string }[] }
const OPEN = 2.4, FLY = 5.2, HOLD = 3.6;

const flyby: SceneFactory = async (s) => {
  const { w, h, wide } = s, home = s.where === 'home', tall = h > w * 1.1;
  const [data, sky, streaks] = await Promise.all([table<Pass>('close-call/pass.json'), picture('close-call/sky.webp'), picture('close-call/streaks.webp')]);
  const up = (c: HTMLImageElement | HTMLCanvasElement) => (tall ? turned(c) : c), W = tall ? data.h : data.w, H = tall ? data.w : data.h;
  const spin = (p: readonly [number, number]) => (tall ? turn(p, data.w) : p);
  const ends = data.dashes.map((d) => [spin(d.from), spin(d.to)] as const), a0 = ends[0]![0], b0 = ends.at(-1)![1];
  const fit = cover(s, W, H, [(a0[0] + b0[0]) / 2, (a0[1] + b0[1]) / 2], [w * (wide ? 0.655 : 0.5), h * (home || wide ? 0.5 : 0.42)]);
  const at = (p: readonly [number, number]) => [fit.x + p[0] * fit.k, fit.y + p[1] * fit.k] as const;
  const dashes = ends.map(([a, b]) => [at(a), at(b)] as const), A = dashes[0]![0], B = dashes.at(-1)![1];
  const long = Math.hypot(B[0] - A[0], B[1] - A[1]), ux = (B[0] - A[0]) / long, uy = (B[1] - A[1]) / long;
  const along = (p: readonly [number, number]) => ((p[0] - A[0]) * ux + (p[1] - A[1]) * uy) / long;

  const clipTo = (n: number) => (g: CanvasRenderingContext2D) => {
    const e = dashes[n]!, m = 9;
    g.beginPath();
    g.rect(Math.min(e[0][0], e[1][0]) - m, Math.min(e[0][1], e[1][1]) - m, Math.abs(e[0][0] - e[1][0]) + 2 * m, Math.abs(e[0][1] - e[1][1]) + 2 * m);
    g.clip();
  };
  const old = glass(s, (g) => {
    put(g, negative(up(sky), 0.95), fit);
    g.save();
    clipTo(0)(g);
    put(g, negative(up(streaks), 1), fit);
    g.restore();
  });
  const stars = bake(s, (g) => {
    dark(g, s);
    g.globalCompositeOperation = 'lighter';
    put(g, tint(up(sky), wash('#a9bdf2')), fit);
  });
  const gold = tint(up(streaks), wash('#ffc060'));
  const lit = dashes.map((_, n) =>
    bake(s, (g) => {
      clipTo(n)(g);
      put(g, gold, fit);
    }),
  );
  const loop = OPEN + FLY + HOLD;
  const reach = (t: number) => (s.still || home ? 1.2 : -0.06 + 1.3 * clamp(((t % loop) - OPEN) / FLY));
  const font = `800 ${wide ? 19 : 16}px ${MODERN}`;
  return {
    drawOld: (g) => {
      lay(g, s, old);
      if (home) return;
      const [p, q] = dashes[0]!;
      inkRing(g, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, wide ? 34 : 24, 0.6);
      caption(g, data.dashes[0]!.at, (p[0] + q[0]) / 2 + (tall ? -30 : 42), (p[1] + q[1]) / 2 + 30, `${wide ? 34 : 28}px ${HAND}`, INK, 'rgba(208,206,196,.8)', tall ? 'right' : 'left');
    },
    drawNew: (g, { t }) => {
      const k = reach(t);
      lay(g, s, stars);
      const x = A[0] + ux * long * k, y = A[1] + uy * long * k;
      const line = g.createLinearGradient(A[0], A[1], x, y);
      line.addColorStop(0, 'rgba(255,192,96,.05)');
      line.addColorStop(1, 'rgba(255,192,96,.5)');
      g.strokeStyle = line;
      g.lineWidth = 1.4;
      g.setLineDash([2, 7]);
      g.beginPath();
      g.moveTo(A[0], A[1]);
      g.lineTo(x, y);
      g.stroke();
      g.setLineDash([]);
      g.globalCompositeOperation = 'lighter';
      dashes.forEach(([p, q], n) => {
        const a = smooth(along(p) - 0.01, along(q) + 0.02, k);
        if (!a) return;
        g.globalAlpha = a;
        lay(g, s, lit[n]!);
        glow(g, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, wide ? 46 : 32, '255,176,80', 0.34 * a);
      });
      if (!s.still && !home && k < 1.2) glow(g, x, y, wide ? 34 : 24, '255,232,190', 0.95 * smooth(-0.06, 0, k) * (1 - smooth(1.05, 1.2, k)));
      g.globalAlpha = 1;
      g.globalCompositeOperation = 'source-over';
      if (home) return;
      // The first and the last clock time are enough
      for (const n of [2, dashes.length - 1]) {
        const [p, q] = dashes[n]!, a = smooth(along(p), along(q) + 0.05, k), last = n > 2, left = tall !== last;
        if (!a) continue;
        g.globalAlpha = a;
        caption(g, data.dashes[n]!.at, (p[0] + q[0]) / 2 + (left ? -18 : tall ? 32 : 22), (p[1] + q[1]) / 2 + (last && !tall ? 34 : 24), font, WHITE, 'rgba(19,14,22,.7)', left ? 'right' : 'left');
        g.globalAlpha = 1;
      }
    },
    path: (t) => {
      const u = t % loop, left = wide ? 0.375 : 0.05;
      return mix(0.95, left, smooth(0.9, OPEN + 0.2, u) - smooth(loop - 1.2, loop, u));
    },
    rest: 0.5,
  };
};
export default flyby;
