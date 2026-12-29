/** The card on the home page: the sky turns, with a point on each place that waits for somebody. No photo is shown here, so the example appears only on its own page. */
import { lay } from '../../shared/paint';
import { NIGHT } from '../../shared/theme';
import type { SceneFactory, Stage } from '../../shared/types';
import { glass as clear } from '../asteroids/photo';
import { loadQueue } from './piece';
import { ball, INKED, LIT, loadSky, mark, PLACE } from './sky';

let data: Promise<[Awaited<ReturnType<typeof loadSky>>, Awaited<ReturnType<typeof loadQueue>>]> | undefined;
const scene: SceneFactory = async (s: Stage) => {
  const [sky, queue] = await (data ??= Promise.all([loadSky(), loadQueue()]));
  const places = [...queue.pieces, ...queue.later], x = s.cx * s.w, y = s.h / 2, r = Math.min(s.w * 0.62, s.h * 0.86);
  const glass = clear(s, () => {});
  const at = (t: number) => [(s.still ? 20 : 60 - t * 3 + 3600) % 360, 18] as const;
  return {
    drawOld(g, { t }) {
      lay(g, s, glass);
      const put = ball(g, sky, at(t), x, y, r, INKED);
      for (const p of places) {
        const q = put(p.ra, p.dec);
        if (q) mark(g, q[0], q[1], 3.5, '#a33a2c');
      }
    },
    drawNew(g, { t }) {
      g.fillStyle = NIGHT;
      g.fillRect(0, 0, s.w, s.h);
      const put = ball(g, sky, at(t), x, y, r, LIT);
      places.forEach((p, i) => {
        const q = put(p.ra, p.dec);
        if (q) mark(g, q[0], q[1], s.still ? 4 : 3.8 + 1.2 * Math.sin(t * 2 + i * 1.7), PLACE);
      });
    },
  };
};
export default scene;
