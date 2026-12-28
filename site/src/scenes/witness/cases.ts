/**
 * Five explosions that public photos had caught before anyone knew. All pictures are real, built by
 * modules/witness/witness/examples.py: a map of the sky with a known number of arcseconds per pixel.
 *
 * sn-1895b    four Harvard plates of 1895, one after the other, and the same sky today
 * abell-370   from a whole cluster of galaxies down to one, where the same explosion shows three times
 * sn-2008d    X-ray photons landing one by one, at the times and places Swift counted them
 * sn-2020cxd  the film of the TESS satellite, in its own big pixels, over a photo of the galaxy: a star lights up
 * sn-1996cr   a galaxy with an exploded star in it. The page waits a little before showing where
 */
import { bake, clamp, dot, fbm, glow, grain, inkRing, lay, mix, pixels, say, smooth, TAU } from '../../shared/paint';
import { HAND, INK, MODERN, NIGHT, WHITE } from '../../shared/theme';
import type { Ctx, SceneInstance, Stage } from '../../shared/types';
import { json, photo } from './files';

type Side = 'old' | 'new';
/** Pixels across, down, and arcseconds per pixel. North is up and east is to the left. */
interface Size { w: number; h: number; step: number }
/** What the screen shows: the point `e`, `n` (arcseconds east and north of the middle of the map) sits at `x`, `y`, `k` pixels per arcsecond. */
interface View { e: number; n: number; x: number; y: number; k: number }

/** The credit has to be on the picture: https://www.legacysurvey.org/acknowledgment/ */
const LEGACY = 'Legacy Surveys / D. Lang (Perimeter Institute)';

const tools = (s: Stage) => {
  const { w, h, wide } = s;
  const paper = bake(s, (g) => {
    const [R, G, B] = s.glass;
    g.drawImage(pixels(w / 3, h / 3, (i, j, o) => {
      const v = (fbm(i / 38, j / 38, 3) - 0.47) * 14 + (grain(i, j) - 0.5) * 6;
      o[0] = R + v;
      o[1] = G + v;
      o[2] = B + v * 0.96;
    }), 0, 0, w, h);
  });
  const x = s.cx * w, y = h * (wide ? 0.48 : 0.45);
  const text = wide ? { big: 26, small: 17, hand: 36, note: 28, x0: w * 0.445, x1: w - 40, y: h * 0.885 } : { big: 17, small: 13, hand: 25, note: 22, x0: 16, x1: w - 14, y: h - 88 };
  const base = (g: Ctx, side: Side) => {
    if (side === 'old') return lay(g, s, paper);
    g.fillStyle = '#0b0912';
    g.fillRect(0, 0, w, h);
  };
  /** Draws a map. `turned` puts south up, the way this part of the sky looks from Brazil. */
  const place = (g: Ctx, side: Side, image: CanvasImageSource, size: Size, v: View, a = 1, turned = false) => {
    if (a <= 0) return;
    const k = v.k * size.step, sign = turned ? -1 : 1;
    g.save();
    g.globalAlpha = a;
    g.globalCompositeOperation = side === 'old' ? 'multiply' : 'lighter';
    g.imageSmoothingQuality = 'high';
    g.translate(v.x + sign * v.e * v.k, v.y + sign * v.n * v.k);
    if (turned) g.rotate(Math.PI);
    g.drawImage(image, (-size.w * k) / 2, (-size.h * k) / 2, size.w * k, size.h * k);
    g.restore();
  };
  /** Quiets the left side on wide screens, where the sentence is. */
  const hush = (g: Ctx, side: Side) => {
    if (!wide) return;
    const l = g.createLinearGradient(w * 0.32, 0, w * 0.5, 0), c = side === 'old' ? s.glass.join() : '11,9,18';
    l.addColorStop(0, `rgba(${c},.93)`);
    l.addColorStop(1, `rgba(${c},0)`);
    g.fillStyle = l;
    g.fillRect(0, 0, w * 0.5, h);
  };
  /** The words of one side. They fade out before the band, at `p`, would cut them. */
  const words = (g: Ctx, side: Side, p: number, big: string, small = '') => {
    g.save();
    const long = (line: string, font: string) => ((g.font = font), g.measureText(line).width);
    if (side === 'old') g.globalAlpha = smooth(0, 26, p * w - text.x0 - Math.max(long(big, `${text.hand}px ${HAND}`), long(small, `${text.note}px ${HAND}`)) - 6);
    else g.globalAlpha = smooth(0, 26, text.x1 - Math.max(long(big, `800 ${text.big}px ${MODERN}`), long(small, `400 ${text.small}px ${MODERN}`)) - 14 - p * w);
    g.shadowColor = side === 'old' ? `rgb(${s.glass.join()})` : NIGHT;
    g.shadowBlur = 8;
    if (side === 'old') {
      say(g, big, text.x0, text.y + (wide ? 10 : small ? -6 : 16), `${text.hand}px ${HAND}`, INK);
      if (small) say(g, small, text.x0, text.y + (wide ? 44 : 18), `${text.note}px ${HAND}`, INK);
    } else {
      say(g, big, text.x1, text.y, `800 ${text.big}px ${MODERN}`, WHITE, 'right');
      if (small) say(g, small, text.x1, text.y + (wide ? 25 : 19), `400 ${text.small}px ${MODERN}`, WHITE, 'right');
    }
    g.restore();
  };
  const credit = (g: Ctx, side: Side, line: string) => {
    g.save();
    g.globalAlpha = 0.85;
    say(g, line, text.x1, h - (wide ? 16 : 12), `400 ${wide ? 12 : 10.5}px ${MODERN}`, side === 'old' ? INK : WHITE, 'right');
    g.restore();
  };
  const ring = (g: Ctx, side: Side, px: number, py: number, r: number, a: number, turn = 0) => {
    if (a <= 0) return;
    g.save();
    g.globalAlpha = a;
    if (side === 'old') inkRing(g, px, py, r, turn);
    else {
      g.strokeStyle = WHITE;
      g.lineWidth = wide ? 2.2 : 1.8;
      g.shadowColor = NIGHT;
      g.shadowBlur = 5;
      g.beginPath();
      g.arc(px, py, r, 0, TAU);
      g.stroke();
    }
    g.restore();
  };
  const at = (v: View, e: number, n: number, turned = false) => {
    const sign = turned ? -1 : 1;
    return [v.x - sign * (e - v.e) * v.k, v.y - sign * (n - v.n) * v.k] as const;
  };
  return { x, y, text, base, place, hush, words, credit, ring, at };
};

// ---- 1895 ----
const JUNE_TO_JULY = [
  { file: 'b13524', en: 'June 4, 1895', pt: '4 de junho de 1895' },
  { file: 'b13965', en: 'July 8, 1895', pt: '8 de julho de 1895' },
  { file: 'b14018', en: 'July 10, 1895', pt: '10 de julho de 1895' },
  { file: 'b14072', en: 'July 11, 1895', pt: '11 de julho de 1895' },
] as const;
const W1895 = { en: { star: 'a new star', today: 'today', gone: 'the star is gone' }, pt: { star: 'uma estrela nova', today: 'hoje', gone: 'a estrela sumiu' } };

async function harvard(s: Stage): Promise<SceneInstance> {
  const d = tools(s), words = W1895[s.lang];
  const [today, ...plates] = await Promise.all([photo('sn-1895b/today.webp'), ...JUNE_TO_JULY.map((p) => photo(`sn-1895b/${p.file}.webp`))]);
  const v: View = { e: 0, n: 0, x: d.x, y: d.y, k: s.h / (s.wide ? 380 : 330) }, spot = d.at(v, 25, 17), r = 26 * v.k;
  const olds = plates.map((image) => bake(s, (g) => {
    d.base(g, 'old');
    d.place(g, 'old', image, { w: 800, h: 800, step: 1.5 }, v);
    d.hush(g, 'old');
  }));
  const now = bake(s, (g) => {
    d.base(g, 'new');
    d.place(g, 'new', today!, { w: 1500, h: 1500, step: 0.8 }, v);
    d.hush(g, 'new');
  });
  const END = 15, starts = [0, 3, 5.4, 7.6], clock = (t: number) => (s.still ? 11 : t % END);
  const open = s.wide ? 0.59 : 0.2;
  const band = (c: number) => mix(0.965, open, smooth(9.8, 11.2, c) - smooth(END - 1, END, c));
  return {
    drawOld: (g, f) => {
      const c = clock(f.t), i = starts.findLastIndex((x) => c >= x), next = s.still ? 1 : smooth(starts[i]!, starts[i]! + 0.45, c);
      lay(g, s, olds[i ? i - 1 : 0]!);
      g.globalAlpha = next;
      lay(g, s, olds[i]!);
      g.globalAlpha = 1;
      const seen = s.still ? 1 : smooth(3.5, 4.1, c);
      d.ring(g, 'old', spot[0], spot[1], r, seen, 0.6);
      if (seen) {
        g.globalAlpha = seen;
        say(g, words.star, spot[0], spot[1] - r - (s.wide ? 16 : 11), `${d.text.note}px ${HAND}`, INK, 'center');
        g.globalAlpha = 1;
      }
      d.words(g, 'old', f.p, JUNE_TO_JULY[i]![s.lang]);
    },
    drawNew: (g, f) => {
      lay(g, s, now);
      d.ring(g, 'new', spot[0], spot[1], r, 1);
      d.words(g, 'new', f.p, words.today, words.gone);
      d.credit(g, 'new', LEGACY);
    },
    path: (t) => band(clock(t)),
    rest: s.wide ? 0.76 : 0.62, // right of the star, which stays whole
  };
}

// ---- one explosion, three times ----
/** Arcseconds east and north of the galaxy that bends the light, in the order in which the light shows the explosion. Measured in examples.py. */
const COPIES = [[-0.78, -0.9], [-2.13, 0.45], [1.98, -1.62]] as const;
const FROM_CLUSTER = [32.7, 56.5] as const; // that galaxy, from the middle of the cluster
const W370 = {
  en: { old: 'December 2010', same: 'the same star, 3 times', only: 'what changed', since: 'in five years', now: 'five years later', gone: 'only its galaxy is left' },
  pt: { old: 'dezembro de 2010', same: 'a mesma estrela, 3 vezes', only: 'o que mudou', since: 'em cinco anos', now: 'cinco anos depois', gone: 'só ficou a galáxia dela' },
};

async function lens(s: Stage): Promise<SceneInstance> {
  const d = tools(s), words = W370[s.lang];
  const [wideOld, wideNew, closeOld, closeNew, gone] = await Promise.all(['wide-old', 'wide-new', 'close-old', 'close-new', 'gone'].map((n) => photo(`abell-370/${n}.webp`)));
  const WIDE: Size = { w: 2000, h: 1800, step: 0.1 }, CLOSE: Size = { w: 1100, h: 700, step: 0.03 }, GONE: Size = { w: 600, h: 360, step: 0.03 };
  const far = s.h / (s.wide ? 105 : 100), near = Math.min(s.h / 7.6, s.w / (s.wide ? 13 : 6));
  const END = 20, clock = (t: number) => (s.still ? 9 : t % END);
  const zoom = (c: number) => smooth(2.2, 6.6, c) - smooth(END - 1.8, END, c);
  const draw = (g: Ctx, side: Side, c: number, p: number) => {
    const old = side === 'old', z = zoom(c), k = Math.exp(mix(Math.log(far), Math.log(near), z));
    const away = (1 / k - 1 / near) / (1 / far - 1 / near); // the target slides to the middle while the view closes in
    const v: View = { e: mix(FROM_CLUSTER[0], 6, away), n: mix(FROM_CLUSTER[1], 6, away), x: d.x, y: d.y, k };
    const close = smooth(s.h / 19, s.h / 12, k), here = { ...v, e: v.e - FROM_CLUSTER[0], n: v.n - FROM_CLUSTER[1] };
    const only = old ? smooth(10.2, 11.4, c) - smooth(16.4, 17, c) : 0;
    d.base(g, side);
    d.place(g, side, old ? wideOld! : wideNew!, WIDE, v, 1 - close);
    d.place(g, side, old ? closeOld! : closeNew!, CLOSE, here, close * (1 - only));
    d.place(g, side, gone!, GONE, here, only);
    d.hush(g, side);
    for (const [i, [e, n]] of COPIES.entries()) {
      const a = (s.still ? 1 : smooth(6.6 + i * 0.7, 7 + i * 0.7, c)) * smooth(0.97, 1, z);
      const [px, py] = d.at(v, FROM_CLUSTER[0] + e, FROM_CLUSTER[1] + n), r = 0.42 * k;
      d.ring(g, side, px, py, r, a, i * 1.9);
      if (a <= 0) continue;
      g.globalAlpha = a;
      if (old) say(g, `${i + 1}`, px, py - r - (s.wide ? 20 : 13), `${d.text.hand}px ${HAND}`, INK, 'center');
      else say(g, `${i + 1}`, px, py - r - (s.wide ? 18 : 12), `800 ${d.text.big}px ${MODERN}`, WHITE, 'center');
      g.globalAlpha = 1;
    }
    const told = s.still || (z > 0.98 && c > 8.3);
    if (!old) d.words(g, side, p, words.now, told ? words.gone : '');
    else if (only > 0.5) d.words(g, side, p, words.only, words.since);
    else d.words(g, side, p, words.old, told ? words.same : '');
  };
  const [open, end] = s.wide ? [0.62, 0.5] : [0.46, 0.06];
  return {
    drawOld: (g, f) => draw(g, 'old', clock(f.t), f.p),
    drawNew: (g, f) => draw(g, 'new', clock(f.t), f.p),
    // Colour first, then all of 2010 with its three points, what changed, and the same place five years later
    path: (t) => {
      const c = clock(t);
      return mix(mix(mix(open, 0.965, smooth(5.2, 6.8, c)), end, smooth(14.4, 16, c)), open, smooth(END - 1.6, END, c));
    },
    rest: s.wide ? 0.92 : 0.94, // the three points stay on one side
  };
}

// ---- the flash ----
type Photon = [t: number, e: number, n: number, kev: number];
interface Flash { spot: [number, number]; before: Photon[]; flash: Photon[] }
const W2008 = {
  en: { eye: 'the galaxy', light: 'in ordinary light', x: 'X-rays', days: ['January 6, 2008', 'January 9, 2008'], min: (m: string) => `minute ${m} of 10`, count: (n: number) => (n === 1 ? '1 hit on this spot' : `${n} hits on this spot`) },
  pt: { eye: 'a galáxia', light: 'em luz comum', x: 'raios X', days: ['6 de janeiro de 2008', '9 de janeiro de 2008'], min: (m: string) => `minuto ${m} de 10`, count: (n: number) => (n === 1 ? '1 raio neste ponto' : `${n} raios neste ponto`) },
};

async function flash(s: Stage): Promise<SceneInstance> {
  const d = tools(s), words = W2008[s.lang];
  const [plate, sky, data] = await Promise.all([photo('sn-2008d/old.webp'), photo('sn-2008d/new.webp'), json<Flash>('sn-2008d/photons.json')]);
  const [se, sn] = data.spot, size: Size = { w: 1700, h: 1700, step: 0.6 };
  const v: View = { e: se * 0.6, n: sn * 0.6, x: d.x, y: d.y, k: s.h / (s.wide ? 300 : 260) };
  const spot = d.at(v, se, sn), r = 47 * v.k;
  const old = bake(s, (g) => (d.base(g, 'old'), d.place(g, 'old', plate, size, v), d.hush(g, 'old')));
  const dim = bake(s, (g) => (d.base(g, 'new'), d.place(g, 'new', sky, size, v, 0.42), d.hush(g, 'new')));
  const visits = [data.before, data.flash].map((list) => list.map(([t, e, n, kev]) => {
    const [x, y] = d.at(v, e, n);
    return { t, x, y, color: kev < 1 ? '255,150,96' : kev < 2 ? '255,236,190' : '140,196,255', here: Math.hypot(e - se, n - sn) < 47 };
  }));
  // Ten minutes three days before, quickly, then the ten minutes of the flash
  const QUIET = 3.6, LIVE = 11, END = 18.5, clock = (t: number) => (s.still ? QUIET + LIVE + 1 : t % END);
  const open = s.wide ? 0.61 : 0.32;
  return {
    drawOld: (g, f) => {
      lay(g, s, old);
      d.ring(g, 'old', spot[0], spot[1], r, 1, 0.8);
      d.words(g, 'old', f.p, words.eye, s.wide ? words.light : '');
      d.credit(g, 'old', LEGACY);
    },
    drawNew: (g, f) => {
      const c = clock(f.t), day = c < QUIET ? 0 : 1, sec = day ? clamp((c - QUIET - 0.6) / LIVE) * 600 : clamp((c - 0.3) / (QUIET - 1.1)) * 600;
      const rate = day ? 600 / LIVE : 600 / (QUIET - 1.1), out = day ? 1 - smooth(END - 0.8, END, c) : 1 - smooth(QUIET - 0.5, QUIET, c);
      lay(g, s, dim);
      let count = 0;
      g.globalCompositeOperation = 'lighter';
      for (const p of visits[day]!) {
        if (p.t > sec) break;
        if (p.here) count++;
        const fresh = s.still ? 0 : clamp(1 - (sec - p.t) / rate / 0.45), q = s.wide ? 1 : 0.75;
        glow(g, p.x, p.y, (5 + 26 * fresh) * q, p.color, (0.5 + 0.5 * fresh) * out);
        g.globalAlpha = out;
        dot(g, p.x, p.y, 1.25 * q, `rgb(${p.color})`);
      }
      g.globalCompositeOperation = 'source-over';
      g.globalAlpha = 1;
      d.ring(g, 'new', spot[0], spot[1], r, 0.85);
      g.save();
      g.shadowColor = NIGHT;
      g.shadowBlur = 8;
      g.globalAlpha = out;
      say(g, words.count(count), spot[0], spot[1] + r + (s.wide ? 28 : 20), `800 ${s.wide ? 19 : 14}px ${MODERN}`, WHITE, 'center');
      g.restore();
      d.words(g, 'new', f.p, words.days[day]!, `${words.x}, ${words.min(String(Math.min(10, Math.floor(sec / 60) + 1)))}`);
      d.credit(g, 'new', LEGACY);
    },
    path: (t) => (clock(t) < 0.01 ? open : open + (s.wide ? 0.012 : 0.02) * Math.sin(t * 0.9)),
    rest: open,
  };
}

// ---- can you find it? ----
const W1996 = {
  en: { old: 'April 1999', now: 'July 2025' },
  pt: { old: 'abril de 1999', now: 'julho de 2025' },
};

async function hidden(s: Stage): Promise<SceneInstance> {
  const { w, h, wide } = s, d = tools(s), words = W1996[s.lang];
  const [oldMap, newMap, oldSpot, newSpot] = await Promise.all(['old', 'new', 'spot-old', 'spot-new'].map((n) => photo(`sn-1996cr/${n}.webp`)));
  const MAP: Size = { w: 1800, h: 1200, step: 0.08 };
  const v: View = { e: 0, n: 2, x: d.x, y: h * (wide ? 0.52 : 0.55), k: h / (wide ? 58 : 50) }, spot = d.at(v, 0.3, -15, true);
  const maps = {
    old: bake(s, (g) => (d.base(g, 'old'), d.place(g, 'old', oldMap!, MAP, v, 1, true), d.hush(g, 'old'))),
    new: bake(s, (g) => (d.base(g, 'new'), d.place(g, 'new', newMap!, MAP, v, 1, true), d.hush(g, 'new'))),
  };
  const glass = wide ? { r: clamp(h * 0.13, 80, 122), x: 0, y: 0 } : { r: Math.min(h * 0.14, 74), x: 0, y: 0 };
  glass.x = w - glass.r - (wide ? 62 : 14);
  glass.y = wide ? h * 0.3 : glass.r + 62;
  const END = 16, FOUND = 6, clock = (t: number) => (s.still ? 12 : t % END);
  const draw = (g: Ctx, side: Side, c: number, p: number) => {
    const old = side === 'old', line = old ? INK : WHITE;
    lay(g, s, maps[side]);
    const a = s.still ? 1 : smooth(FOUND, FOUND + 0.9, c) - smooth(END - 0.7, END, c), ring = mix(h * 0.5, wide ? 15 : 11, a);
    if (a > 0) {
      const from = Math.hypot(glass.x - spot[0], glass.y - spot[1]), ux = (glass.x - spot[0]) / from, uy = (glass.y - spot[1]) / from, shown = smooth(0.75, 1, a);
      g.save();
      g.strokeStyle = line;
      g.lineWidth = wide ? 2.2 : 1.8;
      g.globalAlpha = a;
      g.beginPath();
      g.arc(spot[0], spot[1], ring, 0, TAU);
      g.stroke();
      g.globalAlpha = shown;
      if (from > glass.r + ring) {
        g.beginPath();
        g.moveTo(spot[0] + ux * ring, spot[1] + uy * ring);
        g.lineTo(glass.x - ux * glass.r, glass.y - uy * glass.r);
        g.stroke();
      }
      g.save();
      g.beginPath();
      g.arc(glass.x, glass.y, glass.r, 0, TAU);
      g.fillStyle = old ? `rgb(${s.glass.join()})` : '#0b0912';
      g.fill();
      g.clip();
      if (old) g.globalCompositeOperation = 'multiply';
      g.imageSmoothingQuality = 'high';
      g.translate(glass.x, glass.y);
      g.rotate(Math.PI);
      g.drawImage(old ? oldSpot! : newSpot!, -glass.r * 1.25, -glass.r * 1.25, glass.r * 2.5, glass.r * 2.5);
      g.restore();
      g.lineWidth = wide ? 3 : 2.2;
      g.beginPath();
      g.arc(glass.x, glass.y, glass.r, 0, TAU);
      g.stroke();
      // Two ticks point at the star without covering it. In 2025 there are two dots, and we cannot tell which one it is
      if (old) {
        g.lineWidth = 1.6;
        g.beginPath();
        g.moveTo(glass.x + glass.r * 0.2, glass.y);
        g.lineTo(glass.x + glass.r * 0.42, glass.y);
        g.moveTo(glass.x, glass.y + glass.r * 0.2);
        g.lineTo(glass.x, glass.y + glass.r * 0.42);
        g.stroke();
      }
      g.restore();
    }
    d.words(g, side, p, old ? words.old : words.now);
  };
  const open = wide ? 0.62 : 0.46;
  return {
    drawOld: (g, f) => draw(g, 'old', clock(f.t), f.p),
    drawNew: (g, f) => draw(g, 'new', clock(f.t), f.p),
    // After the answer the band goes over the spot, so that both years show it
    path: (t) => {
      const c = clock(t);
      return mix(open + 0.02 * Math.sin(c * 0.9), 0.965, smooth(9, 10.6, c) - smooth(12.8, 14.4, c));
    },
    rest: open,
  };
}

// ---- a star lights up ----
/** `corner` is the first pixel, `column` and `row` one pixel to the side and one down, in arcseconds east and north of the star. */
interface Film { size: number; per: number; corner: Pair; column: Pair; row: Pair; times: number[]; frames: string }
type Pair = [number, number];
const W2020 = {
  en: { old: 'July 1935', galaxy: 'the galaxy, 85 years before', year: '2020', months: 'February', star: 'a star exploding', first: 'noticed only on February 19', film: 'filmed from space' },
  pt: { old: 'julho de 1935', galaxy: 'a galáxia, 85 anos antes', year: '2020', months: 'fevereiro', star: 'uma estrela explodindo', first: 'só notada em 19 de fevereiro', film: 'filmado do espaço' },
};

async function lighting(s: Stage): Promise<SceneInstance> {
  const d = tools(s), words = W2020[s.lang], pt = s.lang === 'pt';
  const [plate, sky, film] = await Promise.all([photo('sn-2020cxd/plate.webp'), photo('sn-2020cxd/today.webp'), json<Film>('sn-2020cxd/film.json')]);
  const v: View = { e: 0, n: 0, x: d.x, y: d.y, k: s.h / (s.wide ? 270 : 290) }, r = 30 * v.k, n = film.size;
  const old = bake(s, (g) => (d.base(g, 'old'), d.place(g, 'old', plate, { w: 900, h: 420, step: 1 }, v), d.hush(g, 'old')));
  const dim = bake(s, (g) => (d.base(g, 'new'), d.place(g, 'new', sky, { w: 1500, h: 700, step: 0.6 }, v, 0.55)));
  const bytes = Uint8Array.from(atob(film.frames), (c) => c.charCodeAt(0));
  // One little picture per step. Under 1.5 times the noise a pixel stays dark, and at 9 it is full
  const steps = film.times.map((_, i) => pixels(n, n, (x, y, o) => {
    const q = clamp((bytes[(i * n + y) * n + x]! / film.per - 1.5) / 7.5);
    o[0] = 255 * Math.min(1, q * 2.4);
    o[1] = 214 * Math.min(1, q * 1.5) + 30 * q;
    o[2] = 120 * q;
  }));
  const [e0, n0] = film.corner, [ec, nc] = film.column, [er, nr] = film.row;
  const tiles = (g: Ctx, image: CanvasImageSource, a: number) => {
    if (a <= 0) return;
    g.save();
    g.globalAlpha = a;
    g.globalCompositeOperation = 'lighter';
    g.imageSmoothingEnabled = false; // the pixels of the satellite, as they are
    g.transform(-ec * v.k, -nc * v.k, -er * v.k, -nr * v.k, v.x - e0 * v.k, v.y - n0 * v.k);
    g.drawImage(image, -0.5, -0.5, n, n);
    g.restore();
  };
  // First the galaxy in 1935, then the band opens and the film runs
  const START = 2.8, PLAY = 9.5, END = START + PLAY + 3.7, LIT = film.times.findIndex((t) => t > 58896.17); // 17 February, 04:00
  const clock = (t: number) => (s.still ? END - 1.5 : t % END);
  const open = s.wide ? 0.59 : 0.17;
  return {
    drawOld: (g, f) => {
      lay(g, s, old);
      d.ring(g, 'old', d.x, d.y, r, 0.9, 0.8);
      d.words(g, 'old', f.p, words.old, words.galaxy);
    },
    drawNew: (g, f) => {
      const c = clock(f.t), at = clamp((c - START) / PLAY) * (steps.length - 1), i = Math.floor(at), mixed = smooth(0.55, 1, at - i), out = s.still ? 1 : 1 - smooth(END - 0.6, END, c);
      lay(g, s, dim);
      tiles(g, steps[i]!, (1 - mixed) * out);
      if (steps[i + 1]) tiles(g, steps[i + 1]!, mixed * out);
      if (s.wide) d.hush(g, 'new');
      const seen = smooth(LIT + 0.5, LIT + 2, at) * out;
      d.ring(g, 'new', d.x, d.y, r, seen);
      if (seen > 0) {
        g.save();
        g.globalAlpha = seen;
        g.shadowColor = NIGHT;
        g.shadowBlur = 8;
        say(g, words.star, d.x, d.y + r + (s.wide ? 30 : 22), `800 ${s.wide ? 19 : 14}px ${MODERN}`, WHITE, 'center');
        g.restore();
      }
      const when = new Date((film.times[Math.round(at)]! - 40587) * 864e5), day = when.getUTCDate(), hour = `${when.toISOString().slice(11, 16)} UTC`;
      d.words(g, 'new', f.p, pt ? `${day} de ${words.months} de ${words.year}` : `${words.months} ${day}, ${words.year}`, s.still || c > START + PLAY + 0.4 ? words.first : `${words.film}, ${hour}`);
      d.credit(g, 'new', LEGACY);
    },
    path: (t) => mix(0.965, open, smooth(1.5, 2.9, clock(t)) - smooth(END - 1, END, clock(t))),
    rest: open,
  };
}

const CASES: Record<string, (s: Stage) => Promise<SceneInstance>> = { 'sn-1895b': harvard, 'abell-370': lens, 'sn-2008d': flash, 'sn-1996cr': hidden, 'sn-2020cxd': lighting };
export default (s: Stage): Promise<SceneInstance> => {
  const make = CASES[s.example];
  if (!make) throw new Error(`No drawing for ${s.example}`);
  return make(s);
};
