/** Adds up 144 real photos of one night along the direction and speed the visitor picks. */
import { bake, canvas, clamp, context, glow, inkRing, lay, mix, night, pixels, plate, say, smooth, TAU } from '../../shared/paint';
import { ANTIQUE, HAND, INK, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';
import { dialControl, FASTEST, type Choice } from './dial';
import { help, helpButton } from './help';
import { openNight, restOfNight, Sum, type Known } from './night';

const WORDS = {
  en: { one: 'one photo', count: (n: number) => (n === 1 ? '1 photo' : `${n} photos`), still: 'Arrow at zero: only stars', turn: 'Drag the arrow', near: 'Asteroid', candidate: 'Candidate, no name yet', tried: (a: number, b: number) => `Path ${a} of ${b}` },
  pt: { one: 'uma foto', count: (n: number) => (n === 1 ? '1 foto' : `${n} fotos`), still: 'Seta no zero: só estrelas', turn: 'Arraste a seta', near: 'Asteroide', candidate: 'Candidato, ainda sem nome', tried: (a: number, b: number) => `Rumo ${a} de ${b}` },
} as const;
const LIT = 7; // the same limit as the answer key
const OPEN = 1.2, GROW = 4, HOLD = 2.2, MOVE = 1.9;

/** What the visitor chose, kept when the page changes size or language. */
const choice: Choice = { at: -Infinity, vx: 0, vy: 0 };
const IDLE = 15; // seconds before the scene goes on by itself

const scene: SceneFactory = async (s) => {
  const { w, h, wide, where } = s, words = WORDS[s.lang], n = await openNight();
  if (where === 'clip') await restOfNight(n);
  // The home page stays light: a quarter of the photos, which is not enough for the faintest one
  const listed = where === 'home' ? n.known.filter((o) => o.V < 22) : n.known;
  /** Where the arrow goes by itself. After the visitor helped, to every dot their own card found. */
  type Target = Pick<Known, 'name' | 'x' | 'y' | 'vx' | 'vy'>;
  const tour = (): Target[] => (where === 'page' && help.tracks?.length ? help.tracks.map((o) => n.known.find((k) => k.name === o.name) ?? o) : listed);
  const targets = [...tour()]; // the compass keeps this list too
  const total = () => (where === 'home' ? n.files.length && Math.min(36, n.ready) : n.ready);

  // A card has no light band to grab at the bottom, and little height
  const card = where === 'home', D = card ? clamp(h * 0.25, 60, 104) : wide ? clamp(h * 0.2, 108, 156) : 104;
  const gap = wide ? 20 : 12, foot = card ? 12 : wide ? 86 : 66, top = where === 'page' && wide ? 78 : wide ? 34 : 12;
  const rw = Math.min(w * (wide ? 0.53 : 0.9), ((h - top - gap - D - foot) * n.w) / n.h), rh = (rw * n.h) / n.w;
  const x = s.cx * w - rw / 2, y = top + Math.max(0, (h - top - gap - D - foot - rh) / 2), k = rw / n.w;
  // On a short, narrow phone the photo is small and in the middle: the compass goes left, so the words beside it fit
  const dx = Math.min(x, Math.max(8, w - D - 178)) + D / 2, dy = y + rh + gap + D / 2;

  const [R, G, B] = s.glass;
  const negative = pixels(n.w, n.h, (i, j, o) => {
    const v = (n.photo[j * n.w + i]! - 20) / 2, d = 13 * v * (v < 0 ? 1 : 1 / (1 + v / 14));
    o[0] = R - 14 - d;
    o[1] = G - 14 - d;
    o[2] = B - 12 - d;
  });
  const old = bake(s, (g) => {
    plate(g, s, 67);
    g.drawImage(negative, x, y, rw, rh);
    g.strokeStyle = SILVER;
    g.lineWidth = 1;
    g.strokeRect(x, y, rw, rh);
  });
  const fresh = bake(s, (g) => night(g, s, 97));

  const sum = new Sum(n), picture = canvas(n.w, n.h), q = context(picture), image = q.createImageData(n.w, n.h);
  let lit: { name: string; x: number; y: number } | undefined;
  const develop = () => {
    const moving = sum.average(), d = image.data;
    for (let i = 0, p = 0; i < moving.length; i++, p += 4) {
      const m = clamp((moving[i]! - 0.12) / 1.7) ** 0.75, st = 0.8 * clamp(Math.log1p(sum.trail(i) * 0.5) / 4.2);
      d[p] = 17 + 238 * m + 92 * st;
      d[p + 1] = 14 + 208 * m + 128 * st;
      d[p + 2] = 27 + 128 * m + 205 * st;
      d[p + 3] = 255;
    }
    q.putImageData(image, 0, 0);
    lit = undefined;
    // The nearest speed first: two dots may go almost the same way
    const off = (o: Target) => Math.hypot(o.vx - sum.vx, o.vy - sum.vy);
    for (const o of targets.filter((o) => off(o) < 3).sort((a, b) => off(b) - off(a))) {
      const { x, y, snr } = sum.peak(o.x, o.y);
      if (snr > LIT) lit = { name: o.name, x: x + 0.5, y: y + 0.5 };
    }
  };

  /** The story: one photo, all of them along the first path, then on to the next asteroids by way of standing still. */
  const loop = () => OPEN + GROW + HOLD + (targets.length - 1) * (MOVE + HOLD);
  const story = (t: number) => {
    const u = t % loop();
    if (u < OPEN + GROW + HOLD) return { o: targets[0]!, k: 1, grow: smooth(OPEN - 0.4, OPEN + GROW, u) };
    const v = u - (OPEN + GROW + HOLD), i = Math.floor(v / (MOVE + HOLD)), part = v % (MOVE + HOLD);
    // Twenty steps a second are enough, and phones stay cool
    const m = Math.min(1, Math.round((part / MOVE) * MOVE * 20) / 20 / MOVE);
    return m < 0.5 ? { o: targets[i]!, k: 1 - smooth(0, 0.42, m), grow: 1 } : { o: targets[i + 1]!, k: smooth(0.58, 1, m), grow: 1 };
  };
  const chosen = () => where === 'page' && (s.still ? choice.at > -Infinity : performance.now() / 1000 - choice.at < IDLE);
  /** For who asked for no motion: one asteroid, and the candidate once the visitor's card found it. */
  const best = () => targets.find((o) => !o.name) ?? targets[1] ?? targets[0]!;
  /** While the card searches, the arrow shows some of the paths it tries. */
  const trying = () => (where === 'page' && !s.still && help.phase === 'busy' ? help.progress : undefined);
  let tried = 0;
  const update = (t: number) => {
    const all = total();
    let changed: boolean;
    const p = trying();
    if (p) {
      if (performance.now() - tried < 150) return;
      tried = performance.now();
      const [vx, vy] = p.speeds[Math.min(p.done, p.speeds.length) - 1]!;
      changed = sum.to(vx, vy, all);
    } else if (chosen()) changed = sum.to(choice.vx, choice.vy, all);
    else if (s.still) changed = sum.to(best().vx, best().vy, all);
    else {
      const a = story(t);
      changed = sum.to(a.o.vx * a.k, a.o.vy * a.k, Math.max(1, Math.round(all ** a.grow)));
    }
    if (changed) develop();
  };
  /** The asteroid of the moment, also when it is not lit yet. */
  const subject = (t: number) => lit ?? (chosen() || trying() ? undefined : s.still ? best() : story(t).o);

  /** The same spot, seven times larger, on both sides of the light: nothing in one photo, a dot in the sum. */
  const zoom = Math.min(D, rw - D - (wide ? 240 : 178)), zx = x + rw - zoom / 2, zy = dy, part = 26;
  const loupe = (g: Ctx, from: HTMLCanvasElement, at: { x: number; y: number } | undefined, line: string) => {
    if (!at || zoom < 40) return; // the narrowest phones have no room for it
    const ring = Math.max(13, rw * 0.028), X = x + at.x * k, Y = y + at.y * k;
    g.save();
    g.beginPath();
    g.arc(zx, zy, zoom / 2, 0, TAU);
    g.clip();
    g.drawImage(from, at.x - part / 2, at.y - part / 2, part, part, zx - zoom / 2, zy - zoom / 2, zoom, zoom);
    g.restore();
    g.strokeStyle = line;
    g.lineWidth = 2;
    g.beginPath();
    g.arc(zx, zy, zoom / 2, 0, TAU);
    g.stroke();
    const a = Math.atan2(zy - Y, zx - X), c = Math.cos(a), e = Math.sin(a);
    g.globalAlpha = 0.55;
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(X + ring * c, Y + ring * e);
    g.lineTo(zx - (zoom / 2) * c, zy - (zoom / 2) * e);
    g.stroke();
    g.globalAlpha = 1;
  };

  const compass = (g: Ctx, color: string, strong: string, thin: number) => {
    const r = D / 2 - 3, ax = dx + (sum.vx / FASTEST) * r, ay = dy + (sum.vy / FASTEST) * r, a = Math.atan2(ay - dy, ax - dx);
    g.strokeStyle = color;
    g.lineWidth = thin;
    g.beginPath();
    g.arc(dx, dy, r, 0, TAU);
    g.stroke();
    g.globalAlpha = 0.4;
    g.beginPath();
    g.arc(dx, dy, r / 2, 0, TAU);
    for (let i = 0; i < 8; i++) {
      const c = Math.cos((i * TAU) / 8), e = Math.sin((i * TAU) / 8);
      g.moveTo(dx + c * r * 0.88, dy + e * r * 0.88);
      g.lineTo(dx + c * r, dy + e * r);
    }
    g.stroke();
    g.globalAlpha = 1;
    // Every path the visitor's card has tried, and where it found something
    const p = where === 'page' ? help.progress : undefined;
    if (p) {
      const at = (v: number) => (v / FASTEST) * r, cell = at(0.7);
      g.fillStyle = strong;
      for (let i = 0; i < p.done; i++) {
        const [vx, vy] = p.speeds[i]!, snr = p.best.get(i) ?? 0;
        g.globalAlpha = 0.14 + 0.86 * clamp((snr - LIT) / 26) ** 1.6;
        g.fillRect(dx + at(vx) - cell / 2, dy + at(vy) - cell / 2, cell, cell);
      }
      g.globalAlpha = 1;
      for (const o of help.tracks ?? []) {
        g.beginPath();
        g.arc(dx + at(o.vx), dy + at(o.vy), 2.6, 0, TAU);
        g.fill();
      }
    }
    g.strokeStyle = g.fillStyle = strong;
    g.lineWidth = 3;
    g.lineCap = 'round';
    g.beginPath();
    g.moveTo(dx, dy);
    g.lineTo(ax, ay);
    g.stroke();
    g.beginPath();
    g.arc(dx, dy, 3.5, 0, TAU);
    g.fill();
    if (Math.hypot(ax - dx, ay - dy) < 9) return;
    g.beginPath();
    g.moveTo(ax + 7 * Math.cos(a), ay + 7 * Math.sin(a));
    for (const side of [2.4, -2.4]) g.lineTo(ax + 10 * Math.cos(a + side), ay + 10 * Math.sin(a + side));
    g.fill();
  };
  const tx = dx + D / 2 + 18, ty = dy - 8;
  const second = () => {
    if (lit) return lit.name ? `${words.near} ${lit.name}` : words.candidate;
    const p = trying();
    if (p) return words.tried(p.done, p.speeds.length);
    return Math.hypot(sum.vx, sum.vy) < 2 ? words.still : '';
  };
  const cue = () => (where === 'page' && !(chosen() && lit) && !trying() ? words.turn : '');

  if (where === 'page' && !s.still) void restOfNight(n).catch((e) => console.info('Going on with fewer photos', e));
  if (s.still && where === 'page') await restOfNight(n);
  const control = where === 'page' ? dialControl({ host: s.host, x: dx, y: dy, d: D, lang: s.lang, choice, targets, shown: () => [sum.vx || 0, sum.vy || 0], changed: () => s.still && s.repaint() }) : undefined;
  const removeHelp = where === 'page' ? helpButton({
    n, lang: s.lang, host: s.host, tools: s.tools, x: x + rw - 10, y: y + 10,
    changed: () => {
      targets.splice(0, targets.length, ...tour());
      choice.at = -Infinity;
      if (s.still) s.repaint();
    },
  }) : undefined;

  return {
    drawOld: (g, { t }) => {
      update(t);
      lay(g, s, old);
      const o = subject(t);
      if (o) inkRing(g, x + o.x * k, y + o.y * k, Math.max(13, rw * 0.028), 0.6);
      loupe(g, negative, o, INK);
      compass(g, SILVER, INK, 1.2);
      say(g, words.one, tx, ty, `${wide ? 36 : 30}px ${HAND}`, INK);
      const line = second();
      if (line) say(g, line, tx, ty + 28, `${wide ? 18 : 16}px ${ANTIQUE}`, SILVER);
      say(g, cue(), tx, ty + 50, `${wide ? 18 : 16}px ${ANTIQUE}`, INK);
    },
    drawNew: (g, { t }) => {
      update(t);
      lay(g, s, fresh);
      g.imageSmoothingQuality = 'high';
      g.drawImage(picture, x, y, rw, rh);
      if (lit) {
        const X = x + lit.x * k, Y = y + lit.y * k;
        glow(g, X, Y, Math.max(26, rw * 0.05), '255,214,150', 0.75);
        g.strokeStyle = WHITE;
        g.lineWidth = 2;
        g.beginPath();
        g.arc(X, Y, Math.max(13, rw * 0.028), 0, TAU);
        g.stroke();
      }
      loupe(g, picture, subject(t), WHITE);
      compass(g, 'rgba(255,246,230,.75)', '#ffd79a', 1.2);
      say(g, words.count(sum.count), tx, ty, `800 ${wide ? 30 : 25}px ${MODERN}`, WHITE);
      const line = second();
      if (line) say(g, line, tx, ty + 28, `${lit ? 600 : 400} ${wide ? 17 : 15}px ${MODERN}`, lit ? '#ffd79a' : WHITE);
      say(g, cue(), tx, ty + 50, `400 ${wide ? 16 : 14}px ${MODERN}`, WHITE);
    },
    // The light sweeps over the photo, and the sum begins behind it
    path: (t) => {
      const L = loop(), u = t % L, a = where === 'clip' ? 0.97 : 0.88, b = 0.09 + 0.035 * Math.sin(t * 0.9);
      const at = u < L - 0.8 ? mix(a, b, smooth(OPEN - 0.5, OPEN + 1.3, u)) : mix(b, a, smooth(L - 0.8, L, u));
      return (x + rw * at) / w;
    },
    rest: (x + rw * 0.5) / w,
    dispose: () => {
      control?.remove();
      removeHelp?.();
    },
  };
};
export default scene;
