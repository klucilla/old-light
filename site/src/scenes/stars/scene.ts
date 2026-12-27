/**
 * T Coronae Borealis from 1890 to 2020, from real measurements. The light band is the calendar.
 * Old side: the real glass plate of that date, and the curve in ink. New side: a modern photo of the same sky,
 * where the star shines as bright as it was measured. Built by `modules/stars/stars/build.py`.
 */
import { dataUrl } from '../../shared/modules';
import { bake, canvas, clamp, context, dot, fbm, glow, grain, lay, mix, pixels, say, smooth } from '../../shared/paint';
import { ANTIQUE, INK, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory, Text } from '../../shared/types';

type Point = [year: number, magnitude: number];
interface Data {
  yearly: [year: number, magnitude: number, error: number, plates: number][];
  in1946: [year: number, magnitude: number, error: number][];
  /** Plates where the star was too bright to measure. It was at least this bright. */
  burnt: Point[];
  lab: [year: number, magnitude: number, error: number][];
  peak: Point;
  modern: Point[];
  modernError: number;
  points: Point[];
  /** What the star on screen follows. */
  track: Point[];
  plates: { id: string; year: number; day: string }[];
}

const PLATE_SKY = 20, SKY_W = 48, SKY_H = 24; // arcminutes covered by a plate picture and by the modern photo
/** Year and place on the axis, from 0 to 1. The days of the explosion run in slow motion. */
const AXIS: readonly Point[] = [
  [1890, 0], [1946, 0.37], [1946.1, 0.4], [1946.1055, 0.42], [1946.1135, 0.55], [1946.16, 0.66], [1947, 0.71], [2020.2, 1],
];
const STAR = 0.5; // where the star sits on the axis: the band cuts it in half on 10 February 1946
const SLOW = [0.4, 0.66] as const;
const PLATE: Text = { en: 'Glass plate of', pt: 'Chapa de vidro de' };
const FEBRUARY: Text = { en: 'Feb 1946', pt: 'fev 1946' };
const BURNT: Record<'en' | 'pt', string[]> = {
  en: ['Too bright', 'for the glass:', 'at least this'],
  pt: ['Brilho demais', 'para a chapa:', 'pelo menos isto'],
};
/** The home page is a preview, so it loads fewer plates. */
const PREVIEW = new Set(['i6455', 'mc16809', 'i58796', 'ai40047', 'ac39496', 'ai40062', 'ee2387', 'ee2404', 'mc37081', 'dnb6205']);

/** Straight lines between points, in either direction. */
function along(points: readonly Point[], v: number, from: 0 | 1 = 0): number {
  const to = from ? 0 : 1;
  let i = 1;
  while (i < points.length - 1 && points[i]![from] < v) i++;
  const a = points[i - 1]!, b = points[i]!;
  return mix(a[to], b[to], clamp((v - a[from]) / (b[from] - a[from] || 1)));
}

const picture = (file: string) =>
  new Promise<HTMLImageElement>((done, fail) => {
    const image = new Image();
    image.onload = () => done(image);
    image.onerror = () => fail(new Error(`Could not load ${file}`));
    image.src = dataUrl('stars', file);
  });
// Kept outside the factory, which runs again when the screen or the language changes
let base: Promise<[Data, HTMLImageElement]> | undefined;
const loaded = new Map<string, HTMLImageElement>();
const loading = new Map<string, Promise<void>>();
const loadPlate = (id: string) => {
  let job = loading.get(id);
  if (!job) loading.set(id, (job = picture(`plates/${id}.webp`).then((image) => void loaded.set(id, image))));
  return job;
};
const loadBase = () =>
  (base ??= Promise.all([
    fetch(dataUrl('stars', 'curve.json')).then((r) => {
      if (!r.ok) throw new Error(`curve.json: ${r.status}`);
      return r.json() as Promise<Data>;
    }),
    picture('sky.webp'),
  ]).catch((error) => {
    base = undefined;
    throw error;
  }));

const scene: SceneFactory = async (s) => {
  const { w, h, wide, lang } = s;
  const [data, sky] = await loadBase();
  const plates = s.where === 'home' ? data.plates.filter((q) => PREVIEW.has(q.id)) : data.plates;
  if (s.where === 'clip' || s.still) await Promise.all(plates.map((q) => loadPlate(q.id)));
  else {
    await loadPlate(plates[0]!.id);
    void Promise.allSettled(plates.map((q) => loadPlate(q.id)));
  }

  const a = w * (wide ? 0.475 : 0.07), b = w * (wide ? 0.955 : 0.93);
  const top = h * (wide ? 0.63 : 0.58), base0 = h * (wide ? 0.86 : 0.79), foot = base0 + 8;
  const U = (u: number) => mix(a, b, u);
  const X = (y: number) => U(along(AXIS, y));
  const Y = (m: number) => mix(top, base0, (m - 2) / 10.6);
  const year = (p: number) => along(AXIS, clamp((p * w - a) / (b - a)), 1);
  const sx = U(STAR), sy = h * 0.35;
  // One plate covers this many pixels. Both sides share the scale, so the same stars line up
  const S = Math.max(h * 1.09, sx / 1.2, (w - sx) / 1.2);
  const small = `${wide ? 15 : 13}px`;

  const axis = (g: Ctx, color: string, family: string) => {
    g.strokeStyle = color;
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(a, foot);
    g.lineTo(b, foot);
    for (const y of [1890, 1900, 1910, 1920, 1930, 1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020]) {
      g.moveTo(X(y), foot);
      g.lineTo(X(y), foot + 6);
    }
    g.stroke();
    g.lineWidth = 3;
    g.beginPath();
    g.moveTo(U(SLOW[0]), foot);
    g.lineTo(U(SLOW[1]), foot);
    g.stroke();
    const font = `400 ${small} ${family}`;
    for (const y of wide ? [1890, 1910, 1930, 1960, 1990, 2020] : [1890, 1920, 2020]) say(g, String(y), X(y), foot + 23, font, color, 'center');
    say(g, FEBRUARY[lang], U((SLOW[0] + SLOW[1]) / 2), foot + 23, font.replace('400', '700'), color, 'center');
  };
  const bar = (g: Ctx, x: number, m: number, e: number) => {
    g.moveTo(x, Y(m - e));
    g.lineTo(x, Y(m + e));
  };
  /** The line through the measurements. It breaks where years are missing and turns to dots where nobody measured. */
  const line = (g: Ctx) => {
    let before: Point | undefined;
    for (const q of data.track) {
      if (before && q[0] - before[0] < 3) {
        const guess = before[0] > 1946.09 && q[0] < 1946.17;
        g.setLineDash(guess ? [2, 4] : []);
        g.beginPath();
        g.moveTo(X(before[0]), Y(before[1]));
        g.lineTo(X(q[0]), Y(q[1]));
        g.stroke();
      }
      before = q;
    }
    g.setLineDash([]);
  };

  const old = bake(s, (g) => {
    const [R, G, B] = s.glass;
    g.drawImage(
      pixels(w / 3, h / 3, (x, y, o) => {
        const v = (fbm(x / 38, y / 38, 3) - 0.47) * 12 + (grain(x, y) - 0.5) * 6;
        o[0] = R + v;
        o[1] = G + v;
        o[2] = B + v * 0.96;
      }),
      0, 0, w, h,
    );
  });
  /** The curve in ink: every good plate is a dot, every year has its margin of error. */
  const ink = bake(s, (g) => {
    axis(g, INK, ANTIQUE);
    g.globalAlpha = 0.2;
    for (const [y, m] of data.points) dot(g, X(y), Y(m), 1.1, SILVER);
    g.globalAlpha = 1;
    g.strokeStyle = INK;
    g.lineWidth = 1.3;
    line(g);
    g.beginPath();
    for (const [y, m, e] of data.yearly) bar(g, X(y), m, e);
    for (const [y, m, e] of data.in1946) bar(g, X(y), m, e);
    for (const [y, m] of data.modern) bar(g, X(y), m, data.modernError);
    g.stroke();
    for (const [y, m] of data.modern) dot(g, X(y), Y(m), 2, INK);
    for (const [y, m] of data.lab) dot(g, X(y), Y(m), 3, INK);
    // An arrow means "at least this bright"
    g.strokeStyle = SILVER;
    g.lineWidth = 1.4;
    g.beginPath();
    for (const [y, m] of data.burnt) {
      const x = X(y), q = Y(m);
      g.moveTo(x, q);
      g.lineTo(x, q - 11);
      g.moveTo(x - 3, q - 7);
      g.lineTo(x, q - 11);
      g.lineTo(x + 3, q - 7);
    }
    g.stroke();
    BURNT[lang].forEach((text, i) => say(g, text, U(SLOW[0]) - 4, Y(5.4) + i * (wide ? 18 : 15), `400 ${small} ${ANTIQUE}`, SILVER, 'right'));
  });
  const fresh = bake(s, (g) => {
    g.fillStyle = '#0b090d';
    g.fillRect(0, 0, w, h);
    const k = S / PLATE_SKY;
    g.imageSmoothingQuality = 'high';
    g.drawImage(sky, sx - (SKY_W / 2) * k, sy - (SKY_H / 2) * k, SKY_W * k, SKY_H * k);
    const shade = g.createLinearGradient(0, top - h * 0.1, 0, h);
    shade.addColorStop(0, 'rgba(11,9,13,0)');
    shade.addColorStop(0.35, 'rgba(11,9,13,.72)');
    shade.addColorStop(1, 'rgba(11,9,13,.9)');
    g.fillStyle = shade;
    g.fillRect(0, 0, w, h);
  });
  /** The same curve in light. */
  const light = bake(s, (g) => {
    axis(g, 'rgba(255,246,230,.72)', MODERN);
    g.strokeStyle = 'rgba(255,214,160,.45)';
    g.lineWidth = 4;
    g.beginPath();
    for (const [y, m, e] of data.yearly) bar(g, X(y), m, e);
    for (const [y, m] of data.modern) bar(g, X(y), m, data.modernError);
    g.stroke();
    g.strokeStyle = '#ffe2b4';
    g.lineWidth = 1.8;
    g.lineJoin = 'round';
    line(g);
    for (const [y, m] of data.lab) dot(g, X(y), Y(m), 3.2, WHITE);
  });

  const words = new Intl.DateTimeFormat(lang === 'pt' ? 'pt-BR' : 'en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
  const dayOf = (date: Date) => words.format(date).replace(/ de |\./g, (k) => (k === '.' ? '' : ' '));
  /** The day each plate was taken. After 1988 the last plate stays on screen, so the caption has to say so. */
  const days = new Map(plates.map((q) => [q.id, `${PLATE[lang]} ${dayOf(new Date(`${q.day.slice(0, 10)}T12:00Z`))} ${q.day.slice(0, 4)}`]));
  // Plates with soft edges. Only the last few stay in memory
  const soft = new Map<string, HTMLCanvasElement>();
  const plateAt = (y: number): [HTMLCanvasElement, string] => {
    let i = plates.findLastIndex((q) => q.year <= y);
    i = Math.max(i, 0);
    let id = plates[i]!.id;
    if (!loaded.has(id)) id = (plates.slice(0, i).reverse().find((q) => loaded.has(q.id)) ?? plates[0]!).id;
    const taken = days.get(id)!;
    let c = soft.get(id);
    if (c) return [c, taken];
    const image = loaded.get(id)!, n = image.naturalWidth;
    c = canvas(n, n);
    const g = context(c);
    g.drawImage(image, 0, 0);
    for (const [x0, y0, x1, y1] of [[0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 1, 0, 0]] as const) {
      const q = g.createLinearGradient(x0 * n, y0 * n, x1 * n, y1 * n);
      q.addColorStop(0, '#fff');
      q.addColorStop(0.16, 'rgba(255,255,255,0)');
      g.fillStyle = q;
      g.fillRect(0, 0, n, n);
    }
    if (soft.size > 5) soft.delete(soft.keys().next().value!);
    soft.set(id, c);
    return [c, taken];
  };
  const label = (y: number, p: number) => {
    const u = (p * w - a) / (b - a);
    if (u < SLOW[0] || u > SLOW[1]) return String(Math.floor(y));
    const date = new Date(Date.UTC(2000, 0, 1, 12) + ((y - 1900) * 365.25 + 2415020.5 - 2451545) * 864e5);
    return `${dayOf(date)} 1946`;
  };

  return {
    rest: sx / w,
    path: (t) => {
      const c = t % 13.4;
      let u: number;
      if (c < 3) u = mix(0, 0.415, smooth(0, 3, c));
      else if (c < 5.2) u = mix(0.415, STAR, smooth(3, 5.2, c));
      else if (c < 8) u = mix(STAR, 0.66, smooth(5.2, 8, c));
      else if (c < 10.4) u = mix(0.66, 1, smooth(8, 10.4, c));
      else u = c < 12 ? 1 : mix(1, 0, smooth(12, 13.4, c));
      return U(u) / w;
    },
    drawOld: (g, { p }) => {
      lay(g, s, old);
      g.globalCompositeOperation = 'multiply';
      const [plate, taken] = plateAt(year(p));
      g.drawImage(plate, sx - S / 2, sy - S / 2, S, S);
      g.globalCompositeOperation = 'source-over';
      lay(g, s, ink);
      if (s.where !== 'home') say(g, taken, a, top - h * 0.04, `400 ${small} ${ANTIQUE}`, SILVER, 'left');
    },
    drawNew: (g, { p, t }) => {
      lay(g, s, fresh);
      const m = along(data.track, year(p)), f = clamp((9.5 - m) / 6);
      const r = S * 0.034 * 10 ** (0.115 * (11.4 - m)) * (s.still ? 1 : 1 + 0.03 * Math.sin(t * 5.1) * Math.sin(t * 3.3));
      glow(g, sx, sy, r * 1.5, '255,138,84', 0.55 + 0.4 * f);
      glow(g, sx, sy, r * 0.8, '255,226,184', 1);
      if (f > 0.03) {
        glow(g, sx, sy, r * 0.5, '255,255,250', f);
        const ray = g.createRadialGradient(sx, sy, 0, sx, sy, r * 0.68);
        ray.addColorStop(0, `rgba(255,248,232,${0.9 * f})`);
        ray.addColorStop(1, 'rgba(255,248,232,0)');
        g.strokeStyle = ray;
        g.lineWidth = 2;
        g.beginPath();
        for (const [i, j] of [[0.68, 0], [0, 0.68], [0.25, 0.25], [0.25, -0.25]] as const) {
          g.moveTo(sx - i * r, sy - j * r);
          g.lineTo(sx + i * r, sy + j * r);
        }
        g.stroke();
      }
      lay(g, s, light);
    },
    drawOver: (g, { p, x }) => {
      const text = label(year(p), p), z = clamp(w * 0.045, 28, 46);
      g.font = `800 ${z}px ${MODERN}`;
      const late = x + g.measureText(text).width + 30 > w;
      const font = `${late ? 700 : 800} ${z}px ${late ? ANTIQUE : MODERN}`;
      say(g, text, x + (late ? -16 : 16), h * (wide ? 0.11 : 0.08) + z * 0.35, font, late ? INK : WHITE, late ? 'right' : 'left');
    },
    dispose: () => soft.clear(),
  };
};
export default scene;
