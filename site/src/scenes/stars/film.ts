/**
 * A film of real glass plates of one star, next to a modern photo of the same sky at the same scale.
 * Built by `modules/stars/stars/showcase.py`.
 */
import { dataUrl } from '../../shared/modules';
import { bake, canvas, clamp, context, fbm, glow, grain, lay, mix, pixels, say, smooth } from '../../shared/paint';
import { ANTIQUE, INK, MODERN, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';

interface Film {
  /** Arcminutes of sky across a plate picture, and across the colour photo. */
  view: number;
  sky: number;
  /** `mag` is the measured brightness. With `missing`, the star is not on the plate and `mag` is the faintest star it shows. */
  plates: { id: string; day: string; mag?: number; missing?: boolean }[];
}
interface Look {
  /** Seconds for a plate. The ones named in `hold` stay longer. */
  pace: number;
  hold: Record<string, number>;
  /** The plate shown when nothing may move. */
  key: string;
  /** Colour of the drawn light. Without it, the photo is shown as it is. */
  light?: string;
  /** The magnitude at which the drawn light is as big as an ordinary star of the photo. */
  faint?: number;
  /** The width of a plate, in heights and widths of the screen, for a galaxy that has to fit whole: [wide h, wide w, phone w]. */
  fit?: readonly [number, number, number];
  /** Where the band goes, in steps of [second, distance from the star]. The distance is a fraction of the width. */
  band: readonly (readonly [number, number])[];
}

const LOOKS: Record<string, Look> = {
  'supernova-1987a': {
    pace: 0.42, hold: { dsb2141: 0.9, dsb2159: 1.3, dsb2895: 9 }, key: 'dsb2159',
    band: [[0, 0.2], [5.6, 0.2], [7.4, -0.2], [13.2, -0.2], [14.4, 0.2]],
  },
  'supernova-1979c': {
    pace: 1.2, hold: { mc40124: 4.2, mc40555: 6.2 }, key: 'mc40124', fit: [1.15, 0.65, 1.9],
    band: [[0, 0.21], [8.4, 0.21], [10, -0.2], [11.6, -0.2], [12.8, 0.21]],
  },
  'su-tauri': {
    pace: 0.5, hold: { b53910: 0.7, mf14801: 0.7, mf16492: 1.4 }, key: 'mf15040', light: '255,214,140', faint: 13.5,
    band: [[0, 0.17], [4.6, 0.13], [6.6, -0.14], [8.4, -0.14], [9.8, 0.17]],
  },
  'chi-cygni': {
    pace: 0.42, hold: {}, key: 'dnb4129', light: '255,120,60', faint: 12.5,
    band: [[0, 0.17], [2.2, 0.13], [4.2, -0.14], [5.4, -0.14], [6.72, 0.17]],
  },
  'fu-orionis': {
    pace: 0.5, hold: { rh6957: 0.8, mf24183: 1.1, a20622: 1.1, mc40064: 3.6 }, key: 'mf24183', light: '255,226,170',
    band: [[0, 0.2], [7.6, 0.2], [9.2, -0.18], [12, -0.18], [13.2, 0.2]],
  },
};
/** The two Hubble photos: width in arcminutes, and how far north leans to the left. From their pages at esahubble.org. */
const HUBBLE = [{ file: 'hubble', width: 2.4, turn: 11.1 }, { file: 'ring', width: 0.14, turn: 6 }] as const;
/** Each credit has to stay with its photo, word for word. */
const CREDITS = [
  'NASA, ESA, and R. Kirshner (Harvard-Smithsonian Center for Astrophysics and Gordon and Betty Moore Foundation) and P. Challis (Harvard-Smithsonian Center for Astrophysics)',
  'NASA, ESA, and R. Kirshner (Harvard-Smithsonian Center for Astrophysics)',
];
const FADE = 0.16; // seconds between two plates

const picture = (file: string) =>
  new Promise<HTMLImageElement>((done, fail) => {
    const image = new Image();
    image.onload = () => done(image);
    image.onerror = () => fail(new Error(`Could not load ${file}`));
    image.src = dataUrl('stars', file);
  });
// Kept outside the factory, which runs again when the screen or the language changes
const kept = new Map<string, Promise<unknown>>();
const once = <T,>(name: string, load: () => Promise<T>): Promise<T> => {
  let job = kept.get(name) as Promise<T> | undefined;
  if (!job) {
    job = load();
    kept.set(name, job);
    job.catch(() => kept.delete(name));
  }
  return job;
};
const image = (file: string) => once(file, () => picture(file));

/** Fades the border of a picture to nothing, so that it melts into what lies under it. */
const melt = (source: HTMLImageElement, edge: number, round = false) => {
  const n = source.naturalWidth, m = source.naturalHeight, c = canvas(n, m), g = context(c);
  g.drawImage(source, 0, 0);
  g.globalCompositeOperation = 'destination-in';
  if (round) {
    g.scale(n / 2, m / 2);
    const q = g.createRadialGradient(1, 1, 1 - edge, 1, 1, 1);
    q.addColorStop(0, '#000');
    q.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = q;
    g.fillRect(0, 0, 2, 2);
    return c;
  }
  for (const [x, y] of [[n, 0], [0, m]] as const) {
    const q = g.createLinearGradient(0, 0, x, y);
    for (const [at, a] of [[0, 0], [edge, 1], [1 - edge, 1], [1, 0]] as const) q.addColorStop(at, `rgba(0,0,0,${a})`);
    g.fillStyle = q;
    g.fillRect(0, 0, n, m);
  }
  return c;
};

const film: SceneFactory = async (s) => {
  const { w, h, wide, lang } = s;
  const name = s.example, look = LOOKS[name]!;
  const deep = name === 'supernova-1987a';
  const [data, photo, ...close] = await Promise.all([
    once(`${name}/film.json`, async () => {
      const r = await fetch(dataUrl('stars', `${name}/film.json`));
      if (!r.ok) throw new Error(`${name}/film.json: ${r.status}`);
      return (await r.json()) as Film;
    }),
    image(`${name}/sky.webp`),
    ...(deep ? HUBBLE.map((q) => image(`${name}/${q.file}.webp`)) : []),
  ]);
  const plates = data.plates;
  const ready = new Map<string, HTMLCanvasElement>();
  const load = (id: string) => image(`${name}/${id}.webp`).then((q) => void ready.set(id, melt(q, 0.12)));
  if (s.still) await load(look.key);
  else if (s.where === 'clip') await Promise.all(plates.map((q) => load(q.id)));
  else {
    await load(plates[0]!.id);
    void Promise.allSettled(plates.slice(1).map((q) => load(q.id)));
  }

  // When each plate comes on. The film and the walk of the band last the same
  const starts: number[] = [];
  let length = 0;
  for (const q of plates) {
    starts.push(length);
    length += look.hold[q.id] ?? look.pace;
  }
  const loop = look.band.at(-1)![0];
  const key = plates.findIndex((q) => q.id === look.key);
  const at = (t: number) => {
    if (s.still) return key;
    const c = t % loop;
    return Math.max(0, starts.findLastIndex((v) => v <= c));
  };

  const sx = w * s.cx, sy = h * (wide ? 0.46 : 0.4);
  const [tall, broad, narrow] = look.fit ?? [1.3, 0.86, 0];
  const S = look.fit && !wide ? w * narrow : Math.max(h * tall, w * broad), k = S / data.view; // pixels across a plate, and in one arcminute

  const glass = bake(s, (g) => {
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
  const wideSky = (g: Ctx, zoom: number) => {
    const a = data.sky * k * zoom, b = (a * photo.naturalHeight) / photo.naturalWidth;
    g.drawImage(photo, sx - a / 2, sy - b / 2, a, b);
  };
  const night = bake(s, (g) => {
    g.fillStyle = '#0b090d';
    g.fillRect(0, 0, w, h);
    g.imageSmoothingQuality = 'high';
    wideSky(g, 1);
  });
  const layers = close.map((q, i) => melt(q, i ? 0.35 : 0.06, i > 0));
  // The last photo ends as wide as this
  const deepest = Math.min(w * (wide ? 0.62 : 1.35), h * 1.15) / (HUBBLE[1].width * k);
  const zoomAt = (t: number) => {
    if (s.still) return deepest;
    const c = t % loop;
    return deepest ** (smooth(6, 11, c) * (1 - smooth(13.4, 14.3, c)));
  };

  /** Bottom right, broken into lines that fit beside the band. */
  const credit = (g: Ctx) => {
    const size = wide ? 11 : 9, lines: string[] = [];
    g.font = `400 ${size}px ${MODERN}`;
    for (const text of CREDITS) {
      lines.push('');
      for (const word of text.split(' ')) {
        const longer = `${lines.at(-1)} ${word}`.trim();
        if (g.measureText(longer).width < w * (wide ? 0.36 : 0.66)) lines[lines.length - 1] = longer;
        else lines.push(word);
      }
    }
    lines.forEach((text, i) => say(g, text, w - 14, h * (wide ? 0.94 : 0.83) - (lines.length - 1 - i) * size * 1.25, g.font, 'rgba(255,246,230,.85)', 'right'));
  };

  const words = new Intl.DateTimeFormat(lang === 'pt' ? 'pt-BR' : 'en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
  const days = plates.map((q) => words.format(new Date(`${q.day}T12:00Z`)).replace(/ de |\./g, (v) => (v === '.' ? '' : ' ')));

  /** The plate on screen now, melting from the one before. Plates still on their way are skipped. */
  const show = (g: Ctx, t: number) => {
    const i = at(t);
    const now = ready.get(plates[i]!.id) ?? plates.slice(0, i).reverse().map((q) => ready.get(q.id)).find(Boolean);
    const before = ready.get(plates[(i || plates.length) - 1]!.id);
    const f = s.still || !before ? 1 : clamp(((t % loop) - starts[i]!) / FADE);
    g.imageSmoothingQuality = 'high';
    if (f < 1 && before) {
      g.globalAlpha = 1 - f;
      g.drawImage(before, sx - S / 2, sy - S / 2, S, S);
    }
    g.globalAlpha = f;
    if (now) g.drawImage(now, sx - S / 2, sy - S / 2, S, S);
    g.globalAlpha = 1;
  };
  /** The light of the star, as measured on the plates, gliding from one to the next. */
  const light = (t: number): [mag: number, seen: number] => {
    const i = at(t), a = plates[i]!, b = plates[(i + 1) % plates.length]!;
    const long = look.hold[a.id] ?? look.pace, f = s.still ? 0 : smooth(long - 0.45, long, (t % loop) - starts[i]!);
    return [mix(a.mag ?? 0, b.mag ?? 0, f), mix(a.missing ? 0 : 1, b.missing ? 0 : 1, f)];
  };

  return {
    rest: s.cx,
    path: (t) => {
      const c = t % loop, i = Math.max(1, look.band.findIndex((q) => q[0] > c)), a = look.band[i - 1]!, b = look.band[i]!;
      return clamp(s.cx + mix(a[1], b[1], smooth(a[0], b[0], c)) * (wide ? 1 : 1.6), 0.05, 0.95);
    },
    drawOld: (g, { t }) => {
      lay(g, s, glass);
      g.globalCompositeOperation = 'multiply';
      show(g, t);
      g.globalCompositeOperation = 'source-over';
    },
    drawNew: (g, { t }) => {
      if (!deep) lay(g, s, night);
      else {
        const zoom = zoomAt(t);
        if (zoom < 1.001) lay(g, s, night);
        else {
          g.fillStyle = '#0b090d';
          g.fillRect(0, 0, w, h);
          HUBBLE.forEach((q, i) => {
            const layer = layers[i]!, a = q.width * k * zoom, b = (a * layer.height) / layer.width;
            const seen = smooth(i ? w * 0.05 : w * 0.25, i ? w * 0.3 : w * 0.9, a);
            if (!i && seen < 1) wideSky(g, zoom);
            if (!seen) return;
            g.save();
            g.globalAlpha = seen;
            g.translate(sx, sy);
            g.rotate((q.turn * Math.PI) / 180);
            g.drawImage(layer, -a / 2, -b / 2, a, b);
            g.restore();
          });
          g.globalAlpha = smooth(3, 8, zoom);
          credit(g);
          g.globalAlpha = 1;
        }
      }
      if (look.light) {
        const [mag, seen] = look.faint ? light(t) : [10, 1];
        const r = S * (look.faint ? 0.04 : 0.055) * 10 ** (0.1 * ((look.faint ?? 10) - mag)) * (s.still ? 1 : 1 + 0.03 * Math.sin(t * 5.1) * Math.sin(t * 3.3));
        glow(g, sx, sy, r * 1.5, look.light, 0.7 * seen);
        glow(g, sx, sy, r * 0.75, '255,244,222', seen);
      }
    },
    drawOver: (g, { t, x }) => {
      const text = days[at(t)]!, z = clamp(w * 0.034, 24, 40), y = h * (look.fit ? 0.8 : 0.16) + z * 0.35; // under a galaxy, over a star
      g.font = `700 ${z}px ${ANTIQUE}`;
      const room = g.measureText(text).width + 30;
      // The date goes with the plate. Where the light follows the plates, both sides share it
      if (x > room) say(g, text, x - 16, y, `700 ${z}px ${ANTIQUE}`, INK, 'right');
      else if (look.faint && w - x > room) say(g, text, x + 16, y, `800 ${z}px ${MODERN}`, WHITE);
    },
    dispose: () => ready.clear(),
  };
};
export default film;
