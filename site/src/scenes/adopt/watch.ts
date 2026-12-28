/** The photos adding up, as through an eyepiece: one old photo on the glass at the left, the sum of them all at the right. */
import { bake, canvas, clamp, inkRing, lay, mix, pixels, smooth, TAU } from '../../shared/paint';
import { HAND, INK, MODERN, WHITE } from '../../shared/theme';
import type { Ctx, Lang, SceneFactory } from '../../shared/types';
import { dark, glass as clear } from '../asteroids/photo';
import { enlarge, type Loaded } from './piece';

const START = 1.4;
/** Colours of the sum, from the empty sky to a sure dot, in units of noise. */
const HEAT = [[-1, 15, 11, 21], [1, 40, 26, 48], [2.6, 104, 48, 74], [4.4, 214, 108, 70], [6.4, 255, 196, 112], [10, 255, 250, 232]] as const;
const heat = (v: number, o: number[]) => {
  let k = 1;
  while (k < HEAT.length - 1 && v > HEAT[k]![0]) k++;
  const a = HEAT[k - 1]!, b = HEAT[k]!, t = clamp((v - a[0]) / (b[0] - a[0]));
  for (const i of [0, 1, 2] as const) o[i] = mix(a[i + 1]!, b[i + 1]!, t);
};
export function sumPicture(l: Loaded, k: number): HTMLCanvasElement {
  const { v, side } = enlarge(l.sums[k]!, l.side);
  return pixels(side, side, (x, y, o) => heat(v[y * side + x]!, o));
}
const inkPicture = (l: Loaded, k: number) => {
  const { v, side } = enlarge(l.photos[k]!, l.side);
  return pixels(side, side, (x, y, o) => {
    o[0] = 23; o[1] = 24; o[2] = 27;
    o[3] = 255 * clamp(0.1 + v[y * side + x]! / 9, 0, 0.92);
  });
};
export const day = (iso: string, lang: Lang, short = false) => new Date(`${iso}T12:00:00Z`).toLocaleDateString(lang === 'pt' ? 'pt-BR' : 'en-GB',
  { day: 'numeric', month: !short ? 'long' : lang === 'pt' ? 'numeric' : 'short', year: 'numeric', timeZone: 'UTC' });

/** Arcseconds around the middle where the orbit may put it, with some room. */
const CIRCLE = 7;
export function disc(g: Ctx, image: CanvasImageSource, x: number, y: number, r: number): void {
  g.save();
  g.beginPath();
  g.arc(x, y, r, 0, TAU);
  g.clip();
  g.imageSmoothingQuality = 'high';
  g.drawImage(image, x - r, y - r, r * 2, r * 2);
  g.restore();
}

/** `seconds` is how long the sum takes. `ended` tells the page that it is time for the question. */
export const watch = (l: Loaded, seconds: number, ended: () => void): SceneFactory => (s) => {
  const { w, h, wide } = s, last = l.photos.length - 1, x = s.cx * w;
  const above = s.where !== 'page' ? 12 : wide ? 52 : 48, below = wide ? 88 : 50, r = Math.min(wide ? w * 0.25 : w * 0.46, (h - above - below) / 2), y = (h + above - below) / 2;
  const ring = (CIRCLE / l.side) * 2 * r, end = START + seconds;
  // No stars around it: the only dots on this screen are the ones in the photos
  const glass = clear(s, (g) => {
    g.strokeStyle = INK;
    g.globalAlpha = 0.7;
    g.lineWidth = 1.5;
    g.beginPath();
    g.arc(x, y, r, 0, TAU);
    g.stroke();
  });
  const sky = bake(s, (g) => {
    dark(g, s);
    g.fillStyle = '#0c0910';
    g.beginPath();
    g.arc(x, y, r + 5, 0, TAU);
    g.fill();
    g.strokeStyle = 'rgba(255,246,230,.5)';
    g.lineWidth = 1.5;
    g.stroke();
  });
  let shown = -1, told = false, sum = canvas(1, 1), ink = canvas(1, 1);
  /** The photo that is being added at second `t`. The first ones go slower, because there the eye learns what is going on. */
  const photo = (t: number) => (s.still ? last : clamp(Math.floor(last * smooth(-0.25, 1, (t - START) / seconds) * 1.0001), 0, last));
  const turnTo = (t: number) => {
    const k = photo(t);
    if (k !== shown) {
      sum = sumPicture(l, k);
      ink = inkPicture(l, k);
      shown = k;
    }
    if (!told && (s.still || t > end + 0.5)) {
      told = true;
      ended();
    }
  };
  /** The caption under the picture. It makes room for the band, `to` one side or the other. */
  const line = (g: Ctx, text: string, font: string, color: string, band: number, to: -1 | 1) => {
    g.font = font;
    g.fillStyle = color;
    g.textAlign = 'center';
    const half = g.measureText(text).width / 2, free = band + to * (half + 38);
    const at = to > 0 ? Math.max(x, free) : Math.min(x, free);
    // Where the band leaves no room, the words fade instead of being cut by the edge
    g.globalAlpha = clamp((Math.min(at, w - at) - half) / 16);
    g.fillText(text, at, y + r + (wide ? 38 : 34));
    g.globalAlpha = 1;
  };
  const size = wide ? 22 : 18;
  return {
    drawOld(g, { t, x: band }) {
      turnTo(t);
      lay(g, s, glass);
      disc(g, ink, x, y, r);
      inkRing(g, x, y, ring, 0.6);
      line(g, day(l.piece.days[shown]!, s.lang, !wide), `${size + 9}px ${HAND}`, INK, band, -1);
    },
    drawNew(g, { t, x: band }) {
      turnTo(t);
      lay(g, s, sky);
      disc(g, sum, x, y, r);
      const late = s.still ? 1 : smooth(end - 0.6, end + 0.4, t);
      g.strokeStyle = WHITE;
      g.lineWidth = 2.2;
      g.globalAlpha = 0.35 + 0.65 * late;
      g.beginPath();
      g.arc(x, y, ring * (1 + 0.35 * (1 - late) + (s.still ? 0 : 0.05 * late * Math.sin(t * 2.4))), 0, TAU);
      g.stroke();
      g.globalAlpha = 1;
      const n = shown + 1, all = last + 1;
      line(g, s.lang === 'pt' ? (n === all ? `${all} fotos somadas` : `${n} de ${all} fotos`) : n === all ? `${all} photos added up` : `${n} of ${all} photos`, `800 ${size}px ${MODERN}`, WHITE, band, 1);
    },
    path: (t) => {
      const near = clamp((x - r * 1.12) / w, 0.03, 0.9), open = mix(0.95, x / w, smooth(0.5, 2.6, t));
      return mix(open, near, smooth(START + seconds * 0.45, end - 0.2, t));
    },
    rest: clamp((x - r * 1.12) / w, 0.03, 0.9),
  };
};
