/**
 * The Moon turns, the camera dives to one spot, and the band swaps a photo from 1971 for one from 2009.
 * Both photos are real. `modules/worlds` lined them up and found the crater.
 */
import { dataUrl } from '../../shared/modules';
import { bake, canvas, clamp, context, lay, mix, night, plate, say, smooth, TAU } from '../../shared/paint';
import { ANTIQUE, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';

type Picture = HTMLCanvasElement;
interface Step {
  /** Kilometres across. */
  km: number;
  old: Picture;
  fresh: Picture;
}

const MOON = 1737.4; // radius in km
const PAIR = 0.8; // km across the two photos
const [LAT, LON] = [16.925, 40.504]; // the crater, from scene.json; the tests keep them equal
const TURN = 1.1; // second when the dive starts
const LAND = 4; // second when it ends

const files = new Map<string, Promise<HTMLImageElement>>();
const load = (name: string) => {
  let file = files.get(name);
  if (!file) {
    const image = new Image();
    image.src = dataUrl('worlds', `${name}.webp`);
    file = image.decode().then(() => image);
    file.catch(() => files.delete(name));
    files.set(name, file);
  }
  return file;
};

/** Fades the four edges out, so one step of the zoom melts into the next. */
const melt = (image: HTMLImageElement): Picture => {
  const n = image.naturalWidth, c = canvas(n, n), g = context(c);
  g.drawImage(image, 0, 0);
  g.globalCompositeOperation = 'destination-in';
  for (const [x, y] of [[n, 0], [0, n]] as const) {
    const q = g.createLinearGradient(0, 0, x, y);
    for (const [k, a] of [[0, 0], [0.16, 1], [0.84, 1], [1, 0]] as const) q.addColorStop(k, `rgba(0,0,0,${a})`);
    g.fillStyle = q;
    g.fillRect(0, 0, n, n);
  }
  return c;
};

let steps: Promise<Step[]> | undefined;
const loadSteps = () =>
  (steps ??= Promise.all(
    ([[1000, 'zoom-1-old', 'zoom-1-new'], [120, 'zoom-2-old', 'zoom-2-new'], [4, 'zoom-3-old', 'zoom-3-new'], [PAIR, 'before', 'after']] as const).map(
      async ([km, a, b]) => {
        const [old, fresh] = await Promise.all([load(a), load(b)]);
        return { km, old: melt(old), fresh: melt(fresh) };
      },
    ),
  ).catch((error: unknown) => {
    steps = undefined;
    throw error;
  }));

/** The whole Moon, painted pixel by pixel from the flat map, in the tones of both sides at once. */
const globe = (map: HTMLImageElement) => {
  const W = map.naturalWidth, H = map.naturalHeight, flat = canvas(W, H), q = context(flat);
  q.drawImage(map, 0, 0);
  const tone = q.getImageData(0, 0, W, H).data;
  const n = 420, R = n / 2 - 1.5;
  const old = canvas(n, n), fresh = canvas(n, n), go = context(old), gf = context(fresh);
  const mo = go.createImageData(n, n), mf = gf.createImageData(n, n);
  let last = '';
  const turn = (lat: number, lon: number) => {
    const key = `${lat.toFixed(2)} ${lon.toFixed(2)}`;
    if (key === last) return;
    last = key;
    const sin = Math.sin((lat * Math.PI) / 180), cos = Math.cos((lat * Math.PI) / 180);
    for (let y = 0, i = 0; y < n; y++)
      for (let x = 0; x < n; x++, i += 4) {
        const a = (x + 0.5 - n / 2) / R, b = (n / 2 - y - 0.5) / R, d = a * a + b * b;
        const edge = clamp((1 - Math.sqrt(d)) * R + 0.5);
        mo.data[i + 3] = mf.data[i + 3] = 255 * edge;
        if (!edge) continue;
        const c = Math.sqrt(Math.max(0, 1 - d));
        const la = Math.asin(clamp(b * cos + c * sin, -1, 1)), lo = (lon * Math.PI) / 180 + Math.atan2(a, c * cos - b * sin);
        const u = Math.floor((((lo / TAU + 0.5) % 1) + 1) * W) % W, v = Math.min(H - 1, Math.floor((0.5 - la / Math.PI) * H));
        // darker towards the rim, so it reads as a ball
        const light = clamp((tone[(v * W + u) * 4]! / 255 - 0.12) * 1.35 * (0.42 + 0.58 * c ** 0.6));
        mo.data[i] = 26 + 200 * light;
        mo.data[i + 1] = 27 + 200 * light;
        mo.data[i + 2] = 30 + 192 * light;
        mf.data[i] = 17 + 238 * light;
        mf.data[i + 1] = 14 + 233 * light;
        mf.data[i + 2] = 20 + 212 * light;
      }
    go.putImageData(mo, 0, 0);
    gf.putImageData(mf, 0, 0);
  };
  return { old, fresh, turn, size: n / R };
};

const scene: SceneFactory = async (s) => {
  const { w, h, wide, lang } = s;
  // The preview on the home page and the calm version start on the ground
  const dive = s.where !== 'home' && !s.still;
  const [before, after, zoom, map] = await Promise.all([load('before'), load('after'), dive ? loadSteps() : [], dive ? load('moon') : null]);
  const ball = map && globe(map);

  const x0 = wide ? w * 0.455 : 0, x = s.cx * w, y = h * 0.46;
  // The photos have to reach every edge of the free area
  const reach = Math.max(x - x0, w - x, y, h - y);
  const near = Math.max((reach * 2) / (PAIR * 0.98), Math.min(w - x0, h) / (wide ? 0.55 : 0.46)); // pixels per km on the ground
  const far = (Math.min(w - x0, h) * 0.37) / MOON; // and for the whole Moon
  const place = (g: Ctx, image: CanvasImageSource, km: number, scale: number) => g.drawImage(image, x - (km * scale) / 2, y - (km * scale) / 2, km * scale, km * scale);

  const backs = [bake(s, (g) => plate(g, s, 71)), bake(s, (g) => night(g, s, 37))] as const;
  /** The sheet the text is written on: solid behind the words, then it lets the Moon show. */
  const sheets = backs.map((back) =>
    bake(s, (g) => {
      if (!x0) return;
      lay(g, s, back);
      g.globalCompositeOperation = 'destination-in';
      const q = g.createLinearGradient(x0 - 26, 0, x0 + 26, 0);
      q.addColorStop(0, '#000');
      q.addColorStop(1, 'transparent');
      g.fillStyle = q;
      g.fillRect(0, 0, w, h);
    }),
  );

  /** Year and credit in a box of their own, clear of the grip at the bottom of a phone. */
  const label = (g: Ctx, year: string, credit: string, fresh: boolean) => {
    const at = fresh ? w - 18 : x0 + 18, align = fresh ? 'right' : 'left', top = wide ? h - (year ? 82 : 46) : 10;
    const big = fresh ? `800 38px ${MODERN}` : `700 40px ${ANTIQUE}`, small = `400 11px ${MODERN}`, tall = year ? 64 : 28;
    g.font = big;
    let width = g.measureText(year).width;
    g.font = small;
    width = Math.max(width, g.measureText(credit).width);
    g.fillStyle = fresh ? 'rgba(19,14,22,.82)' : 'rgba(218,219,215,.9)';
    g.fillRect((fresh ? at - width : at) - 10, top, width + 20, tall);
    say(g, year, at, top + 38, big, fresh ? WHITE : SILVER, align);
    say(g, credit, at, top + tall - 10, small, fresh ? WHITE : SILVER, align);
  };
  const sign = (g: Ctx, i: number) => (i ? label(g, '2009', 'NASA/GSFC/Arizona State University', true) : label(g, '1971', 'NASA/JSC/Arizona State University', false));
  const mapSign = (g: Ctx, fresh: boolean) => label(g, '', { en: 'Moon map: NASA/GSFC/Arizona State University', pt: 'Mapa da Lua: NASA/GSFC/Arizona State University' }[lang], fresh);
  const ground = [before, after].map((photo, i) =>
    bake(s, (g) => {
      place(g, photo, PAIR, near);
      lay(g, s, sheets[i]!);
      sign(g, i);
    }),
  );

  /** Pixels per km at second `t`. */
  const height = (t: number) => far * (near / far) ** smooth(TURN, LAND, t);
  /** From here on, what fills the view is a photo of 1971 or 2009, not the map. */
  const onPhotos = (t: number) => 1.5 * height(t) > reach;
  const draw = (g: Ctx, t: number, i: 0 | 1) => {
    if (!dive || !ball || t >= LAND) return lay(g, s, ground[i]!);
    const scale = height(t);
    lay(g, s, backs[i]);
    const facing = smooth(0, TURN + 0.5, t);
    ball.turn(mix(2, LAT, facing), mix(LON - 105, LON, facing));
    const view = 2 * reach;
    if (MOON * scale < view * 6) place(g, i ? ball.fresh : ball.old, MOON * ball.size, scale);
    zoom.forEach((step, n) => {
      const size = (step.km * scale) / view, next = zoom[n + 1];
      if (size < 0.1 || (next && (next.km * scale) / view > 1.8)) return;
      g.globalAlpha = smooth(0.1, 0.5, size);
      place(g, i ? step.fresh : step.old, step.km, scale);
      g.globalAlpha = 1;
    });
    lay(g, s, sheets[i]!);
if (onPhotos(t)) sign(g, i);
    else if (wide) mapSign(g, i === 1);
  };

  const R = 0.052 * near; // the ring, wide enough to leave the splash in view
  const ring = (g: Ctx, t: number, color: string, beat: boolean) => {
    const since = dive ? t - LAND : 1;
    if (since <= 0) return;
    g.strokeStyle = color;
    g.lineWidth = 2.2;
    g.globalAlpha = 0.9 * clamp(since * 2);
    g.beginPath();
    g.arc(x, y, R, 0, TAU);
    g.stroke();
    if (beat && !s.still) {
      const q = (t % 2.4) / 2.4;
      g.globalAlpha = 0.8 * (1 - q) * clamp(since * 2);
      g.beginPath();
      g.arc(x, y, R * (1 + 0.7 * q), 0, TAU);
      g.stroke();
    }
    g.globalAlpha = 1;
  };

  // The band waits on one side of the spot, crosses it, and waits on the other
  const span = Math.min(((w - x) / w) * 0.72, ((x - x0) / w) * 0.72, (R * 1.85) / w);
  const start = dive ? LAND : 0;
  return {
    drawOld: (g, { t }) => {
      draw(g, t, 0);
      ring(g, t, SILVER, false);
    },
    drawNew: (g, { t }) => {
      draw(g, t, 1);
      ring(g, t, WHITE, true);
    },
    // A phone has no room for the same line on both sides
    drawOver: (g, { t }) => {
      if (dive && !wide && !onPhotos(t)) mapSign(g, true);
    },
    path: (t) => {
      const u = t - start;
      if (u < 0) return s.cx + span * smooth(TURN, LAND, t);
      const c = u % 7.6; // 1971 for a second, sweep, 2009 for longer, and back
      return s.cx + span * (1 - 2 * smooth(0.6, 2, c) + 2 * smooth(5.4, 7, c));
    },
    rest: s.cx - span * 0.75,
  };
};
export default scene;
