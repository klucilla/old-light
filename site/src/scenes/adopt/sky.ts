/** The map of the sky: it comes closer to the place of an asteroid, and later it keeps the places where this device has looked. */
import { dataUrl } from '../../shared/modules';
import { clamp, context, mix, smooth, TAU } from '../../shared/paint';
import { HAND, INK, NIGHT, WHITE } from '../../shared/theme';
import type { Ctx, Lang, Text } from '../../shared/types';
import names from './constellations.json';
import type { Piece } from './piece';

/** Tenths of a degree, as in sky.json. */
export interface Sky { lines: Record<string, number[][]> }
type Place = readonly [ra: number, dec: number];
type Point = readonly [number, number];
let sky: Promise<Sky> | undefined;
export const loadSky = () => (sky ??= fetch(dataUrl('adopt', 'sky.json')).then((r) => {
  if (!r.ok) throw new Error(`sky.json: ${r.status}`);
  return r.json() as Promise<Sky>;
}).catch((error: unknown) => {
  sky = undefined;
  throw error;
}));

/** "da Baleia", "the Whale": to go after "the constellation of". */
export const constellation = (con: string): Text => (names as Record<string, Text>)[con] ?? { en: con, pt: con };
const alone = (con: string, lang: Lang) => {
  const name = constellation(con)[lang].replace(/^(the|da|do|dos|das|de) /, '');
  return name[0]!.toUpperCase() + name.slice(1);
};

/** "from 22 June to 1 September 2021": the year only once, when it is the same. */
export function span(days: readonly string[], lang: Lang): string {
  const pt = lang === 'pt', a = days[0]!, b = days.at(-1)!;
  const say = (iso: string, more: Intl.DateTimeFormatOptions) => new Date(`${iso}T12:00:00Z`).toLocaleDateString(pt ? 'pt-BR' : 'en-GB', { day: 'numeric', month: 'long', timeZone: 'UTC', ...more });
  const full = { year: 'numeric' } as const;
  if (a === b) return `${pt ? 'todas de' : 'all from'} ${say(a, full)}`;
  return `${pt ? 'de' : 'from'} ${say(a, a.slice(0, 4) === b.slice(0, 4) ? {} : full)} ${pt ? 'a' : 'to'} ${say(b, full)}`;
}

const RAD = Math.PI / 180;
/** The angle between two places, in degrees. */
export const apart = (a: Place, b: Place) => {
  const h = Math.sin(((b[1] - a[1]) * RAD) / 2) ** 2 + Math.cos(a[1] * RAD) * Math.cos(b[1] * RAD) * Math.sin(((b[0] - a[0]) * RAD) / 2) ** 2;
  return (2 * Math.asin(Math.min(1, Math.sqrt(h)))) / RAD;
};
/** The half of the sky around `at`, as a round map: north up, east to the left, the edge at 1. Nothing for what is on the other half. */
export const half = (at: Place) => {
  const s = Math.sin(at[1] * RAD), c = Math.cos(at[1] * RAD);
  return (ra: number, dec: number): Point | undefined => {
    const d = dec * RAD, a = (ra - at[0]) * RAD, front = s * Math.sin(d) + c * Math.cos(d) * Math.cos(a);
    if (front < 0) return undefined;
    return [(-Math.cos(d) * Math.sin(a)) / (1 + front), -(c * Math.sin(d) - s * Math.cos(d) * Math.cos(a)) / (1 + front)];
  };
};
/** The whole sky in an oval twice as wide as it is high (Hammer), with every place in its true share of the sky. The edges at 1. */
export const whole = (ra: number, dec: number): Point => {
  const l = ((((ra + 180) % 360) + 360) % 360 - 180) * RAD, d = dec * RAD, z = Math.sqrt(1 + Math.cos(d) * Math.cos(l / 2));
  return [(-Math.cos(d) * Math.sin(l / 2)) / z, -Math.sin(d) / z];
};

interface Look { star: string; line: string; near: string }
export const LIT: Look = { star: WHITE, line: 'rgba(190,196,236,.26)', near: 'rgba(255,214,150,.8)' };
export const INKED: Look = { star: '#17181b', line: 'rgba(38,54,110,.28)', near: INK };
const DEEP = '#1b1a38';

/** Stars and lines. `put` gives the place on the screen, `size` is the radius of a star, and a line longer than `jump` is not drawn: it goes around the edge of the oval. */
function draw(g: Ctx, s: Sky, put: (ra: number, dec: number) => Point | undefined, size: number, look: Look, near?: string, jump = Infinity): void {
  const chain = (points: number[]) => {
    let before: Point | undefined;
    for (let i = 0; i < points.length; i += 2) {
      const p = put(points[i]! / 10, points[i + 1]! / 10);
      if (p && before && Math.hypot(p[0] - before[0], p[1] - before[1]) < jump) g.lineTo(...p);
      else if (p) g.moveTo(...p);
      before = p;
    }
  };
  g.lineJoin = g.lineCap = 'round';
  g.strokeStyle = look.line;
  g.lineWidth = 1;
  g.beginPath();
  for (const con in s.lines) if (con !== near) s.lines[con]!.forEach(chain);
  g.stroke();
  if (near) {
    g.strokeStyle = look.near;
    g.lineWidth = 2;
    g.beginPath();
    s.lines[near]!.forEach(chain);
    g.stroke();
  }
  // The stars that make the figures, in their real places. Their brightness is not in the file, so all have the same size
  g.fillStyle = look.star;
  g.beginPath();
  for (const con in s.lines) for (const chain of s.lines[con]!) for (let i = 0; i < chain.length; i += 2) {
    const p = put(chain[i]! / 10, chain[i + 1]! / 10);
    if (!p) continue;
    g.moveTo(p[0] + size, p[1]);
    g.arc(p[0], p[1], size, 0, TAU);
  }
  g.fill();
}
export const PLACE = '#ffb75e';
/** A place where somebody looked, or will look. */
export function mark(g: Ctx, x: number, y: number, r: number, color = PLACE): void {
  g.fillStyle = color;
  g.beginPath();
  g.arc(x, y, r, 0, TAU);
  g.fill();
}

/** A canvas as sharp as the screen, cleaned. Gives its size in CSS pixels. */
function fresh(c: HTMLCanvasElement): { g: Ctx; w: number; h: number } | undefined {
  const w = c.clientWidth, h = c.clientHeight, k = Math.min(devicePixelRatio || 1, 2);
  if (!w || !h) return undefined;
  if (c.width !== Math.round(w * k)) c.width = Math.round(w * k);
  if (c.height !== Math.round(h * k)) c.height = Math.round(h * k);
  const g = context(c);
  g.setTransform(k, 0, 0, k, 0, 0);
  g.clearRect(0, 0, w, h);
  return { g, w, h };
}

/** The round half of the sky around `at`, with its middle at `x`, `y`. */
export function ball(g: Ctx, s: Sky, at: Place, x: number, y: number, r: number, look: Look, near?: string): (ra: number, dec: number) => Point | undefined {
  const flat = half(at);
  const put = (ra: number, dec: number): Point | undefined => {
    const p = flat(ra, dec);
    return p && [x + p[0] * r, y + p[1] * r];
  };
  g.save();
  g.beginPath();
  g.arc(x, y, r, 0, TAU);
  if (look === LIT) {
    g.fillStyle = DEEP;
    g.fill();
  }
  g.strokeStyle = look.line;
  g.lineWidth = 1.5;
  g.stroke();
  g.clip();
  draw(g, s, put, clamp(r / 200, 1.3, 2.8), look, near);
  g.restore();
  return put;
}

const FLIGHT = 2.8;
/** Flies to the place of `piece`. `skip` puts the map there at once. The words of the page say the same as the map. */
export function fly(c: HTMLCanvasElement, s: Sky, piece: Piece, still: boolean, lang: () => Lang): { skip(): void; again(): void; stop(): void } {
  const target: Place = [piece.ra, piece.dec];
  const figure = s.lines[piece.con]!.flatMap((l) => l.flatMap((_, i) => (i % 2 ? [] : [[l[i]! / 10, l[i + 1]! / 10] as const])));
  // The whole figure on the screen, when it is not too large, and never closer than a wide hand held up to the sky
  const reach = clamp(Math.max(...figure.map((p) => apart(target, p))) * 1.12, 15, 34);
  const from: Place = [target[0] + 70, clamp(target[1] * 0.4 + 12, 5, 40)];
  let start = performance.now(), frame = 0, over = still;
  const paint = (now: number) => {
    const it = fresh(c);
    if (!it) return;
    const { g, w, h } = it, seconds = (now - start) / 1000, t = over ? 1 : clamp(seconds / FLIGHT);
    if (t === 1) over = true;
    const turn = smooth(0, 0.8, t), near = smooth(0.12, 1, t), small = Math.min(w, h) / 2;
    const at: Place = [mix(from[0], target[0], turn), mix(from[1], target[1], turn)];
    const r = Math.exp(mix(Math.log(small * 0.94), Math.log((small * 0.94) / Math.tan((reach * RAD) / 2)), near));
    g.fillStyle = NIGHT;
    g.fillRect(0, 0, w, h);
    const put = ball(g, s, at, w / 2, h / 2, r, LIT, piece.con), p = put(...target);
    if (!p) return;
    const beat = still ? 0 : Math.sin(seconds * 2.6), ring = mix(7, 26, near) * (1 + 0.07 * beat);
    mark(g, p[0], p[1], mix(4.5, 3.5, near));
    g.strokeStyle = PLACE;
    g.lineWidth = 3;
    g.beginPath();
    g.arc(p[0], p[1], ring, 0, TAU);
    g.stroke();
    const late = smooth(0.82, 1, t);
    if (!late) return;
    // The name beside the figure, on the side with more room, away from the ring
    const seen = figure.map(([ra, dec]) => put(ra, dec)).filter((q): q is Point => !!q && q[0] > 0 && q[0] < w && q[1] > 0 && q[1] < h);
    const size = clamp(w / 12, 30, 46), rows = [p[1] - ring - 6, p[1] + ring + 6, ...seen.map((q) => q[1])], up = Math.min(...rows), down = Math.max(...rows);
    const x = seen.length ? seen.reduce((a, q) => a + q[0], 0) / seen.length : w / 2, words = alone(piece.con, lang());
    g.font = `${size}px ${HAND}`;
    const wide = g.measureText(words).width / 2 + 12;
    g.globalAlpha = late;
    g.fillStyle = '#ffd696';
    g.textAlign = 'center';
    g.fillText(words, clamp(x, wide, w - wide), h - down > up ? Math.min(down + size * 1.15, h - 16) : Math.max(up - size * 0.5, size));
    g.globalAlpha = 1;
  };
  const loop = (now: number) => {
    if (!document.hidden) paint(now);
    frame = requestAnimationFrame(loop);
  };
  const again = () => paint(performance.now());
  if (still) again();
  else frame = requestAnimationFrame(loop);
  addEventListener('resize', again);
  return {
    skip() {
      over = true;
      again();
    },
    again,
    stop() {
      cancelAnimationFrame(frame);
      removeEventListener('resize', again);
    },
  };
}

/** The whole sky with a point on each place where this device has looked. The last one has a ring. */
export function keepsake(c: HTMLCanvasElement, s: Sky, places: readonly Piece[]): void {
  const it = fresh(c);
  if (!it) return;
  const { g, w, h } = it, rx = Math.min(w / 2, h) - 3, ry = rx / 2;
  const put = (ra: number, dec: number): Point => {
    const p = whole(ra, dec);
    return [w / 2 + p[0] * rx, h / 2 + p[1] * ry];
  };
  g.beginPath();
  g.ellipse(w / 2, h / 2, rx, ry, 0, 0, TAU);
  g.fillStyle = DEEP;
  g.fill();
  g.save();
  g.clip();
  draw(g, s, put, clamp(rx / 220, 0.8, 1.3), LIT, undefined, rx / 3);
  g.restore();
  places.forEach((p, i) => {
    const [x, y] = put(p.ra, p.dec), last = i === places.length - 1;
    g.shadowColor = PLACE;
    g.shadowBlur = 10;
    mark(g, x, y, last ? 5 : 4.5);
    g.shadowBlur = 0;
    if (!last) return;
    g.strokeStyle = WHITE;
    g.lineWidth = 2;
    g.beginPath();
    g.arc(x, y, 10, 0, TAU);
    g.stroke();
  });
}
