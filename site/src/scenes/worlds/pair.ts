/**
 * Two real photos of the same ground, before and after. The camera comes closer while the band swaps one for the other.
 * `modules/worlds/worlds/showcase.py` lined them up.
 */
import { bake, lay, smooth } from '../../shared/paint';
import type { Ctx, SceneInstance, Stage, Text } from '../../shared/types';
import { leftEdge, load, paper } from './kit';

interface Side {
  year: string | Text;
  credit: string;
}
export interface PairOfPhotos {
  /** Where the change is in the picture, from 0 to 1. */
  at: readonly [number, number];
  /** How much closer the camera is at the end. */
  zoom: number;
  before: Side;
  after: Side;
  /** A sharper colour photo of the middle, on the new side: its size as a share of the picture, and its credit. */
  color?: { size: number; credit: string };
}

const LRO = 'NASA/GSFC/Intuitive Machines', CTX = 'NASA/JPL-Caltech/MSSS', GALILEO = 'NASA/JPL/University of Arizona';
export const PAIRS: Record<string, PairOfPhotos> = {
  mcgetchin: { at: [0.662, 0.5], zoom: 1.3, before: { year: '2022', credit: LRO }, after: { year: '2026', credit: LRO } },
  'mars-star': {
    at: [0.5, 0.5], zoom: 3.2, before: { year: '2010', credit: CTX }, after: { year: '2013', credit: CTX },
    color: { size: 105 / 420, credit: 'NASA/JPL-Caltech/Univ. of Arizona' },
  },
  io: {
    at: [0.55, 0.42], zoom: 1.15,
    before: { year: { en: 'Apr 1997', pt: 'abr. 1997' }, credit: GALILEO }, after: { year: { en: 'Sep 1997', pt: 'set. 1997' }, credit: GALILEO },
  },
  'mars-ice': { at: [0.5, 0.5], zoom: 1.5, before: { year: '2011', credit: CTX }, after: { year: '2023', credit: CTX } },
};

const START = 1.6, NEAR = 5.4; // seconds: the camera leaves and arrives
const LOOP = 9;
/** From 1, all before, to -1, all after: the change shows within two seconds and stays for five. */
const swing = (t: number) => {
  const c = t % LOOP;
  return 1 - 2 * smooth(0.4, 1.6, c) + 2 * smooth(6.8, 8.2, c);
};

export const pair = async (s: Stage, p: PairOfPhotos): Promise<SceneInstance> => {
  const { w, h } = s, x0 = leftEdge(s), x = s.cx * w, y = h * 0.46;
  const [before, after, color] = await Promise.all([load(`${s.example}/before`), load(`${s.example}/after`), p.color ? load(`${s.example}/color`) : null]);
  const { sheets, label } = paper(s);
  // The picture has to reach every edge of the free area, whatever part of it is in view
  const [u, v] = p.at, tall = after.naturalHeight / after.naturalWidth;
  const least = Math.max((x - x0) / u, (w - x) / (1 - u), y / v / tall, (h - y) / (1 - v) / tall);
  const settled = s.still || s.where === 'home';
  const width = (t: number) => least * p.zoom ** (settled ? 1 : smooth(START, NEAR, t));
  const signs = [p.before, p.after].map((side, i) =>
    bake(s, (g) => {
      lay(g, s, sheets[i]!);
      const credit = i && p.color && p.color.credit !== side.credit ? `${side.credit}, ${p.color.credit}` : side.credit;
      label(g, typeof side.year === 'string' ? side.year : side.year[s.lang], credit, i === 1);
    }),
  );
  const place = (g: Ctx, photo: HTMLImageElement, n: number, m: number) => g.drawImage(photo, x - u * n, y - v * m, n, m);
  const draw = (g: Ctx, t: number, i: 0 | 1) => {
    const n = width(t);
    g.imageSmoothingQuality = 'high';
    place(g, i ? after : before, n, n * tall);
    if (i && color) place(g, color, n * p.color!.size, n * p.color!.size);
    lay(g, s, signs[i]!);
  };
  const span = Math.min(((w - x) / w) * 0.8, ((x - x0) / w) * 0.8);
  return {
    drawOld: (g, { t }) => draw(g, t, 0),
    drawNew: (g, { t }) => draw(g, t, 1),
    path: (t) => s.cx + span * swing(t),
    rest: s.cx - span * 0.6,
  };
};
