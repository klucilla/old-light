/** The photos adding up, as through an eyepiece: one old photo on the glass at the left, the sum of them all at the right. */
import { bake, canvas, clamp, inkRing, lay, mix, pixels, smooth, TAU } from '../../shared/paint';
import { ANTIQUE, INK, MODERN, WHITE } from '../../shared/theme';
import type { Ctx, Lang, SceneFactory } from '../../shared/types';
import { dark, glass as clear } from '../asteroids/photo';
import { enlarge, type Loaded } from './piece';
import { span } from './sky';

const START = 1.4;
/** Colours of the sum, from the empty sky to a sure dot, in units of noise. */
const WARM = [[-1, 15, 11, 21], [1, 40, 26, 48], [2.6, 104, 48, 74], [4.4, 214, 108, 70], [6.4, 255, 196, 112], [10, 255, 250, 232]] as const;
/** The example has its own colours, its own shape and its own word, so that nobody takes it for the real thing. */
export const SAMPLE = '#f0c955';
const COOL = [[-1, 10, 62, 72], [1, 16, 82, 92], [2.6, 34, 122, 124], [4.4, 104, 190, 160], [6.4, 214, 240, 170], [10, 255, 255, 235]] as const;
const heat = (v: number, o: number[], HEAT: typeof WARM | typeof COOL) => {
  let k = 1;
  while (k < HEAT.length - 1 && v > HEAT[k]![0]) k++;
  const a = HEAT[k - 1]!, b = HEAT[k]!, t = clamp((v - a[0]) / (b[0] - a[0]));
  for (const i of [0, 1, 2] as const) o[i] = mix(a[i + 1]!, b[i + 1]!, t);
};
export function sumPicture(l: Loaded, k: number, example = false): HTMLCanvasElement {
  const { v, side } = enlarge(l.sums[k]!, l.side);
  return pixels(side, side, (x, y, o) => heat(v[y * side + x]!, o, example ? COOL : WARM));
}
const inkPicture = (l: Loaded, k: number) => {
  const { v, side } = enlarge(l.photos[k]!, l.side);
  return pixels(side, side, (x, y, o) => {
    o[0] = 23; o[1] = 24; o[2] = 27;
    o[3] = 255 * clamp(0.1 + v[y * side + x]! / 9, 0, 0.92);
  });
};
export const day = (iso: string, lang: Lang) => new Date(`${iso}T12:00:00Z`).toLocaleDateString(lang === 'pt' ? 'pt-BR' : 'en-GB',
  { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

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
export const watch = (l: Loaded, seconds: number, ended: () => void, example = false): SceneFactory => (s) => {
  const { w, h, wide } = s, last = l.photos.length - 1, x = s.cx * w;
  const above = example ? (wide ? 124 : 78) : s.where !== 'page' ? 12 : wide ? 82 : 64, below = wide ? 112 : 78;
  const r = Math.min(wide ? w * 0.25 : w * 0.46, (h - above - below) / 2), y = (h + above - below) / 2;
  /** Where the light rests in the end: beside the picture, and beside the words under it. */
  const near = wide ? clamp((x - r * 1.12) / w, 0.03, 0.9) : 0.03;
  const ring = (CIRCLE / l.side) * 2 * r, end = START + seconds;
  /** A square with a thick broken edge, and the word above it. The real photos are round, with a thin line. */
  const frame = (g: Ctx, color: string) => {
    g.save();
    g.strokeStyle = g.fillStyle = color;
    g.lineWidth = 6;
    g.setLineDash([22, 12]);
    g.strokeRect(x - r - 6, y - r - 6, r * 2 + 12, r * 2 + 12);
    const word = s.lang === 'pt' ? 'EXEMPLO' : 'EXAMPLE';
    g.font = `900 100px ${MODERN}`;
    g.font = `900 ${Math.min(((r * 2 + 12) / g.measureText(word).width) * 100, above * 0.82)}px ${MODERN}`;
    g.textAlign = 'center';
    g.fillText(word, x, y - r - 24);
    g.restore();
  };
  // No stars around it: the only dots on this screen are the ones in the photos
  const glass = clear(s, (g) => {
    if (example) return frame(g, INK);
    g.strokeStyle = INK;
    g.globalAlpha = 0.7;
    g.lineWidth = 1.5;
    g.beginPath();
    g.arc(x, y, r, 0, TAU);
    g.stroke();
  });
  const sky = bake(s, (g) => {
    if (example) {
      g.fillStyle = '#0b3a45';
      g.fillRect(0, 0, s.w, s.h);
      return frame(g, SAMPLE);
    }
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
      sum = sumPicture(l, k, example);
      ink = inkPicture(l, k);
      shown = k;
    }
    if (!told && (s.still || t > end + 0.5)) {
      told = true;
      ended();
    }
  };
  const at = l.piece.days.map((d) => Date.parse(d)), from = at[0]!, long = at[last]! - from || 1, half = Math.min(r * 0.92, 230);
  const size = wide ? 34 : Math.min(26, w / 14), pt = s.lang === 'pt';
  /**
   * Under the picture: the day of this photo, large, and a line of time with a mark on each photo.
   * Both sides say the same in the same place, so the band only changes the colours, as in every sentence of the site.
   */
  const time = (g: Ctx, color: string, now: string, font: string, t: number) => {
    const all = last + 1, done = s.still || t > end, top = y + r + (wide ? 44 : 30), bar = top + (wide ? 24 : 17);
    g.textAlign = 'center';
    g.fillStyle = color;
    const words = done ? (pt ? `${all} fotos somadas` : `${all} photos added up`) : day(l.piece.days[shown]!, s.lang);
    g.font = `${font.replace('$', String(size))}`;
    const room = Math.min(w - 24, 2 * Math.min(x, w - x) - 16), wide_ = g.measureText(words).width;
    if (wide_ > room) g.font = font.replace('$', String((size * room) / wide_));
    g.fillText(words, x, top);
    g.fillRect(x - half, bar, half * 2, 1.5);
    const spot = (k: number) => x + half * (2 * ((at[k]! - from) / long) - 1);
    for (let k = 0; k < all; k++) {
      g.globalAlpha = k <= shown ? 1 : 0.35;
      g.fillRect(spot(k) - 1, bar - 5, 2, 11);
    }
    g.globalAlpha = 1;
    if (!done) {
      g.fillStyle = now;
      g.beginPath();
      g.arc(spot(shown), bar + 0.75, 6.5, 0, TAU);
      g.fill();
      g.fillStyle = color;
    }
    g.font = `600 ${wide ? 16 : 14}px ${MODERN}`;
    g.fillText(done ? span(l.piece.days, s.lang) : pt ? `foto ${shown + 1} de ${all}` : `photo ${shown + 1} of ${all}`, x, bar + (wide ? 30 : 23));
  };
  const put = (g: Ctx, image: CanvasImageSource) => {
    if (!example) return disc(g, image, x, y, r);
    g.imageSmoothingQuality = 'high';
    g.drawImage(image, x - r, y - r, r * 2, r * 2);
  };
  return {
    drawOld(g, { t }) {
      turnTo(t);
      lay(g, s, glass);
      put(g, ink);
      inkRing(g, x, y, ring, 0.6);
      time(g, INK, '#a33a2c', `700 $px ${ANTIQUE}`, t);
    },
    drawNew(g, { t }) {
      turnTo(t);
      lay(g, s, sky);
      put(g, sum);
      const late = s.still ? 1 : smooth(end - 0.6, end + 0.4, t);
      g.strokeStyle = WHITE;
      g.lineWidth = 2.2;
      g.globalAlpha = 0.35 + 0.65 * late;
      g.beginPath();
      g.arc(x, y, ring * (1 + 0.35 * (1 - late) + (s.still ? 0 : 0.05 * late * Math.sin(t * 2.4))), 0, TAU);
      g.stroke();
      g.globalAlpha = 1;
      time(g, WHITE, '#ffb75e', `800 $px ${MODERN}`, t);
    },
    path: (t) => {
      const open = mix(0.95, x / w, smooth(0.5, 2.6, t));
      return mix(open, near, smooth(START + seconds * 0.45, end - 0.2, t));
    },
    rest: near,
  };
};
