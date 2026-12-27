/**
 * Two real photos of the same spot, two days apart, and the night the second one comes from.
 *
 * The story, over and over: the band uncovers a star that was not there. The view pulls back to the whole sky,
 * the 439 photos of that night appear at the pace they were taken, time runs back, and only the one that
 * caught the star stays lit. Then in again. The home page only shows the two photos.
 *
 * South is up, the way this part of the sky looks from Brazil. Built by modules/witness.
 */
import { dataUrl } from '../../shared/modules';
import { bake, clamp, dot, fbm, glow, grain, lay, mix, pixels, say, smooth, TAU } from '../../shared/paint';
import { HAND, INK, MODERN, NIGHT, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, Frame, SceneFactory, Stage } from '../../shared/types';

const WORDS = {
  en: {
    old: 'May 17', nothing: 'nothing here', now: 'May 19, 07:45 UTC', before: 'almost 10 hours before the discovery', star: 'a star exploding',
    night: 'one night,', scope: 'one telescope', count: (n: number, all: number) => `photo ${n} of ${all}`, all: (n: number) => `${n} photos`, one: 'Only one caught it.',
  },
  pt: {
    old: '17 de maio', nothing: 'nada aqui', now: '19 de maio, 07:45 UTC', before: 'quase 10 horas antes da descoberta', star: 'estrela explodindo',
    night: 'uma noite,', scope: 'um telescópio', count: (n: number, all: number) => `foto ${n} de ${all}`, all: (n: number) => `${n} fotos`, one: 'Só uma pegou.',
  },
} as const;

/** Same numbers as WIDE and CLOSE in modules/witness/witness/build.py. `step` is arcseconds per pixel. */
const WIDE = { w: 2450, h: 2200, cx: 1775, cy: 1200, step: 1.2 }, CLOSE = { size: 256, step: 1 };
const M101 = [210.802267, 54.34895] as const, STAR = [210.91075, 54.311694] as const;
const ARCSEC = 206265; // in one radian
const RAD = Math.PI / 180;

type Vec = readonly [number, number, number];
const direction = (ra: number, dec: number): Vec => [Math.cos(dec * RAD) * Math.cos(ra * RAD), Math.cos(dec * RAD) * Math.sin(ra * RAD), Math.sin(dec * RAD)];
const AT_STAR = direction(...STAR);

/** sky.json: minutes after midnight UTC, filter, then four corners. */
interface Raw { photos: number[][]; witness: number; piece: number[]; stars: [number, number, number, number][]; dipper: number[] }
interface Night {
  photos: { at: number; filter: number; edge: Vec[] }[];
  witness: number;
  piece: Vec[];
  stars: { at: Vec; mag: number; color: string }[];
  dipper: Vec[];
}
/** The outline of a photo, with extra points so that its sides bend with the sky. */
const outline = (c: number[]): Vec[] =>
  [0, 1, 2, 3].flatMap((i) => {
    const a = direction(c[i * 2]!, c[i * 2 + 1]!), b = direction(c[((i + 1) % 4) * 2]!, c[((i + 1) % 4) * 2 + 1]!);
    return [0, 1 / 3, 2 / 3].map((k): Vec => {
      const v = [mix(a[0], b[0], k), mix(a[1], b[1], k), mix(a[2], b[2], k)] as const, l = Math.hypot(...v);
      return [v[0] / l, v[1] / l, v[2] / l];
    });
  });
const pairs = (list: number[]) => Array.from({ length: list.length / 2 }, (_, i) => direction(list[i * 2]!, list[i * 2 + 1]!));

// Downloads stay here, because the scene is built again on every resize
const kept = new Map<string, Promise<unknown>>();
const keep = <T>(name: string, get: (url: string) => Promise<T>): Promise<T> => {
  let file = kept.get(name) as Promise<T> | undefined;
  if (!file) {
    file = get(dataUrl('witness', name));
    file.catch(() => kept.delete(name));
    kept.set(name, file);
  }
  return file;
};
const photo = (name: string) =>
  keep(name, async (url) => {
    const image = new Image();
    image.src = url;
    await image.decode();
    return image;
  });
const wholeNight = () =>
  keep('sky.json', async (url): Promise<Night> => {
    const raw = (await (await fetch(url)).json()) as Raw;
    return {
      photos: raw.photos.map(([at, filter, ...corners]) => ({ at: at!, filter: filter!, edge: outline(corners) })),
      witness: raw.witness,
      piece: outline(raw.piece),
      stars: raw.stars.map(([ra, dec, mag, bv]) => ({ at: direction(ra, dec), mag, color: bv < 0.2 ? '190,210,255' : bv < 0.8 ? '255,246,230' : '255,206,160' })),
      dipper: pairs(raw.dipper),
    };
  });

/** Moments of the story, in seconds. */
const T = { sweep: 1.6, seen: 3.8, leave: 7.4, sky: 9.7, full: 13.3, back: 16.6, end: 19 };
const HOME = { back: 7.8, end: 9.8 };

const scene: SceneFactory = async (s) => {
  const { w, h, wide } = s, words = WORDS[s.lang], home = s.where === 'home';
  const [oldWide, newWide, oldClose, newClose] = await Promise.all([
    photo(home ? 'plate-home.webp' : 'plate.webp'), photo(home ? 'sky-home.webp' : 'sky.webp'), photo('close-plate.webp'), photo('close-sky.webp'),
  ]);
  // The page opens on the photos. The night can arrive a little later, or never: then the photos stay
  let night: Night | undefined;
  if (s.where === 'clip') night = await wholeNight();
  else if (!home && !s.still) wholeNight().then((n) => (night = n), (e: unknown) => console.info('The whole night did not load', e));

  const x = s.cx * w, photoY = h * (wide ? 0.46 : 0.47), skyY = h * (wide ? 0.46 : 0.39);
  const galaxy = Math.min(w * (wide ? 0.26 : 0.42), h * 0.42); // 12 arcminutes, about half the galaxy
  const near = (galaxy / 720) * ARCSEC, far = Math.min(w * (wide ? 0.25 : 0.42), h * (wide ? 0.4 : 0.36)); // pixels per radian
  const lens = wide ? { r: clamp(h * 0.14, 84, 132), x: Math.min(w - 40 - clamp(h * 0.14, 84, 132), x + galaxy * 0.86), y: h * 0.27 } : home ? { r: h * 0.15, x: w - h * 0.15 - 14, y: h * 0.15 + 26 } : { r: Math.min(h * 0.15, 78), x: w - Math.min(h * 0.15, 78) - 14, y: Math.min(h * 0.15, 78) + 56 };
  const open = s.wide ? 0.66 : 0.43, shut = 0.97;

  const paper = bake(s, (g) => {
    const [R, G, B] = s.glass;
    g.drawImage(pixels(w / 3, h / 3, (i, j, o) => {
      const v = (fbm(i / 38, j / 38, 3) - 0.47) * 14 + (grain(i, j) - 0.5) * 6;
      o[0] = R + v;
      o[1] = G + v;
      o[2] = B + v * 0.96;
    }), 0, 0, w, h);
  });

  /** One of the wide photos, `scale` pixels per arcsecond, turned so that south is up. */
  const place = (g: Ctx, image: HTMLImageElement, px: number, py: number, scale: number, blend: GlobalCompositeOperation) => {
    const k = WIDE.step * scale;
    g.save();
    g.globalCompositeOperation = blend;
    g.imageSmoothingQuality = 'high';
    g.translate(px, py);
    g.rotate(Math.PI);
    g.drawImage(image, -(WIDE.cx + 0.5) * k, -(WIDE.cy + 0.5) * k, WIDE.w * k, WIDE.h * k);
    g.restore();
  };
  const still = {
    old: bake(s, (g) => (lay(g, s, paper), place(g, oldWide, x, photoY, near / ARCSEC, 'multiply'))),
    new: bake(s, (g) => (dark(g, s), place(g, newWide, x, photoY, near / ARCSEC, 'lighter'))),
  };

  // ---- the story ----
  const story = (t: number) => {
    const at = { zoom: 0, turn: 0, clock: 0, others: 0, done: false, band: open };
    if (s.still) return at;
    const short = home || !night, end = short ? HOME.end : T.end, back = short ? HOME.back : T.back, c = t % end;
    at.band = mix(shut, open + 0.012 * Math.sin(c * 1.3), smooth(T.sweep, T.seen, c) - smooth(back + 0.1, end - 0.1, c));
    if (short) return at;
    const { photos, witness } = night!, first = photos[0]!.at - 1, last = photos.at(-1)!.at + 1, caught = photos[witness]!.at;
    at.zoom = smooth(T.leave, T.sky, c) - smooth(T.back, T.end - 0.2, c);
    at.turn = smooth(T.sky - 0.9, T.sky + 0.4, c) - smooth(T.back - 0.6, T.back, c);
    // Back to the start of the night, through all of it, then back again to the photo that caught the star
    at.clock = c < T.sky ? mix(caught, first, smooth(T.sky - 0.5, T.sky, c)) : c < T.full ? mix(first, last, clamp((c - T.sky) / (T.full - T.sky - 0.4))) : mix(last, caught, smooth(T.full, T.full + 1.1, c));
    at.others = smooth(T.sky - 0.1, T.sky, c) - smooth(T.full + 0.8, T.full + 1.3, c);
    at.done = c > T.full + 1.1;
    return at;
  };
  // When someone moves the band to look at the star, the story waits for them
  let lag = 0, before = 0;
  const now = (f: Frame) => {
    const dt = clamp(f.t - before, 0, 0.1);
    before = f.t;
    const here = story(f.t - lag);
    if (dt && here.zoom === 0 && Math.abs(f.p - here.band) > 0.015) lag += dt;
    return here;
  };

  /** Pixels per radian, and where the middle is. */
  const zoomed = (at: { zoom: number }) => ({ R: Math.exp(mix(Math.log(near), Math.log(far), at.zoom)), y: mix(photoY, skyY, at.zoom) });

  // ---- the two photos ----
  const [ex, ey] = [(STAR[0] - M101[0]) * Math.cos(STAR[1] * RAD) * 3600, (STAR[1] - M101[1]) * 3600];
  const star = [x + (ex * near) / ARCSEC, photoY + (ey * near) / ARCSEC] as const;
  const text = wide ? { label: 26, small: 17, hand: 36, note: 28, x0: x - galaxy, x1: w - 40, y: h * 0.885 } : { label: 17, small: 13, hand: 25, note: 21, x0: 16, x1: w - 14, y: h - 88 };

  const magnify = (g: Ctx, side: 'old' | 'new', a: number) => {
    const old = side === 'old', line = old ? INK : WHITE, { r } = lens, ring = wide ? 11 : 7;
    g.save();
    g.globalAlpha = a;
    g.strokeStyle = line;
    g.lineWidth = 1.5;
    const d = Math.hypot(lens.x - star[0], lens.y - star[1]), ux = (lens.x - star[0]) / d, uy = (lens.y - star[1]) / d;
    g.beginPath();
    g.arc(star[0], star[1], ring, 0, TAU);
    if (d > r + ring) {
      g.moveTo(star[0] + ux * ring, star[1] + uy * ring);
      g.lineTo(lens.x - ux * r, lens.y - uy * r);
    }
    g.stroke();
    g.save();
    g.beginPath();
    g.arc(lens.x, lens.y, r, 0, TAU);
    g.shadowColor = old ? 'rgba(23,24,27,.35)' : 'rgba(0,0,0,.8)';
    g.shadowBlur = 22;
    g.fillStyle = old ? `rgb(${s.glass.join()})` : '#000';
    g.fill();
    g.shadowBlur = 0;
    g.clip();
    g.imageSmoothingQuality = 'high';
    if (old) g.globalCompositeOperation = 'multiply';
    const k = CLOSE.step * (r / 34), mid = (CLOSE.size / 2 + 0.5) * k; // the glass shows 34 arcseconds each way
    g.translate(lens.x, lens.y);
    g.rotate(Math.PI);
    g.drawImage(old ? oldClose : newClose, -mid, -mid, CLOSE.size * k, CLOSE.size * k);
    g.restore();
    g.lineWidth = wide ? 3 : 2.2;
    g.beginPath();
    g.arc(lens.x, lens.y, r, 0, TAU);
    g.stroke();
    g.lineWidth = 1.5;
    g.beginPath();
    for (const [i, j] of [[1, 0], [0, 1]] as const) {
      g.moveTo(lens.x + i * r * 0.2, lens.y + j * r * 0.2);
      g.lineTo(lens.x + i * r * 0.42, lens.y + j * r * 0.42);
    }
    g.stroke();
    g.shadowColor = old ? `rgb(${s.glass.join()})` : NIGHT;
    g.shadowBlur = 8;
    const under = lens.y + r + (wide ? 30 : 21);
    if (old) say(g, words.nothing, lens.x, under + 2, `${text.note}px ${HAND}`, INK, 'center');
    else if (wide) say(g, words.star, lens.x, under, `800 19px ${MODERN}`, WHITE, 'center');
    else say(g, words.star, text.x1, under, `800 13px ${MODERN}`, WHITE, 'right');
    if (old) say(g, words.old, text.x0, text.y + (wide ? 10 : 16), `${text.hand}px ${HAND}`, INK);
    else {
      say(g, words.now, text.x1, text.y, `800 ${text.label}px ${MODERN}`, WHITE, 'right');
      say(g, wide ? words.before : words.before.replace(/horas|hours/, 'h'), text.x1, text.y + (wide ? 25 : 19), `400 ${text.small}px ${MODERN}`, WHITE, 'right');
    }
    g.restore();
  };

  // ---- the whole sky ----
  const drawSky = (g: Ctx, side: 'old' | 'new', at: ReturnType<typeof story>, n: Night) => {
    const old = side === 'old', { R, y } = zoomed(at);
    const caught = n.photos[n.witness]!;
    // The sky turns through the night, a little slower here than the real one
    const ra = (M101[0] + (at.clock - caught.at) * 0.15 * at.turn) * RAD, dec = mix(M101[1], 40, at.turn) * RAD;
    const e: Vec = [-Math.sin(ra), Math.cos(ra), 0], u: Vec = [-Math.sin(dec) * Math.cos(ra), -Math.sin(dec) * Math.sin(ra), Math.cos(dec)];
    const c: Vec = [Math.cos(dec) * Math.cos(ra), Math.cos(dec) * Math.sin(ra), Math.sin(dec)];
    const to = (v: Vec) => [x + (v[0] * e[0] + v[1] * e[1]) * R, y + (v[0] * u[0] + v[1] * u[1] + v[2] * u[2]) * R, v[0] * c[0] + v[1] * c[1] + v[2] * c[2]] as const;
    const trace = (points: Vec[], close: boolean) => {
      g.beginPath();
      let drawing = false;
      for (const p of points) {
        const [px, py, depth] = to(p);
        if (depth < 0) drawing = false;
        else if (drawing) g.lineTo(px, py);
        else {
          g.moveTo(px, py);
          drawing = true;
        }
      }
      if (close && drawing) g.closePath();
    };
    const globe = smooth(0.4, 0.9, at.zoom), ink = '38,54,110';
    if (globe > 0) {
      const ball = g.createRadialGradient(x, y, R * 0.2, x, y, R);
      ball.addColorStop(0, old ? 'rgba(255,255,255,.26)' : 'rgba(58,66,112,.5)');
      ball.addColorStop(1, old ? 'rgba(120,130,140,.2)' : 'rgba(26,28,58,.5)');
      g.globalAlpha = globe;
      g.fillStyle = ball;
      g.strokeStyle = old ? INK : 'rgba(190,206,255,.6)';
      g.lineWidth = 1.4;
      g.beginPath();
      g.arc(x, y, R, 0, TAU);
      g.fill();
      g.stroke();
      g.globalAlpha = smooth(0.7, 0.95, at.zoom);
      g.strokeStyle = old ? `rgba(${ink},.2)` : 'rgba(170,190,255,.15)';
      g.lineWidth = 1;
      for (const line of GRID) {
        trace(line, false);
        g.stroke();
      }
      g.globalAlpha = 1;
    }
    const size = clamp(far / 300, 0.6, 1.2), faintest = wide ? 5 : 4.3;
    for (const q of n.stars) {
      if (q.mag > faintest) continue;
      const [px, py, depth] = to(q.at);
      if (depth < 0.02 || px < -20 || px > w + 20 || py < -20 || py > h + 20) continue;
      // Stars stay out of the text while the view pulls back
      const b = (5.4 - q.mag) * size, a = clamp(depth * 3) * clamp(at.zoom * 6) * (wide ? smooth(0.4, 0.46, px / w) : 1);
      g.globalAlpha = a;
      if (old) dot(g, px, py, 0.4 + b * 0.42, SILVER);
      else {
        dot(g, px, py, 0.3 + b * 0.3, `rgb(${q.color})`);
        if (q.mag < 2.6) glow(g, px, py, 3 + b * 2.4, q.color, 0.6 * a);
      }
    }
    g.globalAlpha = smooth(0.65, 0.9, at.zoom);
    g.strokeStyle = old ? `rgba(${ink},.55)` : 'rgba(255,246,230,.5)';
    g.lineWidth = 1.2;
    trace(n.dipper, false);
    g.stroke();

    g.lineWidth = 1;
    for (const [i, p] of n.photos.entries()) {
      if (p.at > at.clock || i === n.witness) continue;
      const fresh = clamp(1 - (at.clock - p.at) / 14), a = at.others * globe, tint = TINT[p.filter] ?? TINT[1]!;
      if (a <= 0) break;
      trace(p.edge, true);
      g.globalAlpha = a;
      g.fillStyle = old ? `rgba(${ink},${0.06 + 0.4 * fresh})` : `rgba(${fresh ? '255,255,255' : tint},${0.1 + 0.6 * fresh})`;
      g.strokeStyle = old ? `rgba(${ink},.5)` : `rgba(${tint},.55)`;
      g.fill();
      g.stroke();
    }

    // The one that caught it
    const lit = at.clock >= caught.at, alone = at.done ? 1 - at.others : 0;
    const [sx, sy] = to(AT_STAR);
    if (lit) {
      const a = clamp(at.zoom * 3);
      if (!old) glow(g, sx, sy, far * 0.3, '255,214,140', globe * (0.5 + 0.4 * alone));
      trace(caught.edge, true);
      g.globalAlpha = a;
      g.fillStyle = old ? `rgba(${ink},${(0.3 + 0.2 * alone) * globe})` : `rgba(255,224,160,${(0.34 + 0.2 * alone) * globe})`;
      g.fill();
      g.strokeStyle = old ? INK : WHITE;
      g.lineWidth = 2.4;
      g.stroke();
      trace(n.piece, true);
      g.globalAlpha = a * smooth(0.95, 0.6, at.zoom);
      g.lineWidth = 1.6;
      g.stroke();
      g.globalAlpha = 1;
    }
    // Where the star is, whether or not a photo is there
    const beat = (at.clock * 0.05) % 1, mark = globe * (1 - beat);
    g.globalAlpha = mark;
    g.strokeStyle = old ? INK : WHITE;
    g.lineWidth = 1.6;
    g.beginPath();
    g.arc(sx, sy, 3 + far * 0.11 * beat, 0, TAU);
    g.stroke();
    g.globalAlpha = globe;
    dot(g, sx, sy, wide ? 3.4 : 2.6, old ? INK : WHITE);

    // Words
    const seen = n.photos.findLastIndex((p) => p.at <= at.clock) + 1, minutes = Math.round(at.clock), told = smooth(0.8, 1, at.zoom);
    g.globalAlpha = told;
    if (old) {
      say(g, words.night, text.x0, text.y - (wide ? 24 : 12), `${text.hand}px ${HAND}`, INK);
      say(g, words.scope, text.x0, text.y + (wide ? 10 : 16), `${text.hand}px ${HAND}`, INK);
    } else {
      const { done } = at, big = done ? words.one : `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')} UTC`;
      say(g, big, text.x1, text.y, `800 ${text.label}px ${MODERN}`, WHITE, 'right');
      say(g, done ? words.all(n.photos.length) : words.count(Math.max(seen, 1), n.photos.length), text.x1, text.y + (wide ? 25 : 19), `400 ${text.small}px ${MODERN}`, WHITE, 'right');
    }
    g.globalAlpha = 1;
  };

  const draw = (g: Ctx, side: 'old' | 'new', at: ReturnType<typeof story>) => {
    const old = side === 'old';
    if (at.zoom === 0 || !night) lay(g, s, still[side]);
    else {
      if (old) lay(g, s, paper);
      else dark(g, s);
      const { R, y } = zoomed(at), k = R / ARCSEC;
      if (WIDE.w * WIDE.step * k > 3 && at.turn === 0) place(g, old ? oldWide : newWide, x, y, k, old ? 'multiply' : 'lighter');
      drawSky(g, side, at, night);
    }
    const a = 1 - smooth(0, 0.1, at.zoom);
    if (a > 0) magnify(g, side, a);
  };
  let at = story(0);
  return {
    drawOld: (g, f) => draw(g, 'old', (at = now(f))),
    drawNew: (g, f) => draw(g, 'new', (at = f.t === before ? at : now(f))),
    path: (t) => story(t - lag).band,
    rest: open,
  };
};
export default scene;

const TINT: Record<number, string> = { 1: '96,214,190', 2: '255,132,104', 3: '196,140,255' }; // green, red and infrared filters
const GRID: Vec[][] = [
  ...Array.from({ length: 12 }, (_, i) => Array.from({ length: 33 }, (_, j) => direction(i * 30, -80 + j * 5))),
  ...[-60, -30, 0, 30, 60].map((dec) => Array.from({ length: 73 }, (_, j) => direction(j * 5, dec))),
];
function dark(g: Ctx, s: Stage): void {
  g.fillStyle = '#0b0912';
  g.fillRect(0, 0, s.w, s.h);
}
