/** Real photos that fill the whole stage: the old side as a glass plate, the new side in colour. */
import { dataUrl } from '../../shared/modules';
import { bake, canvas, context, fbm, grain, pixels } from '../../shared/paint';
import { NIGHT } from '../../shared/theme';
import type { Ctx, Stage } from '../../shared/types';

// Kept outside the factories, which run again when the screen or the language changes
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
export const picture = (file: string) =>
  once(file, async () => {
    const image = new Image();
    image.src = dataUrl('asteroids', file);
    await image.decode();
    return image;
  });
export const table = <T,>(file: string) =>
  once(file, async () => {
    const r = await fetch(dataUrl('asteroids', file));
    if (!r.ok) throw new Error(`${file}: ${r.status}`);
    return (await r.json()) as T;
  });

export interface Fit { x: number; y: number; k: number }
/** Where to put a picture of `w` by `h` so that it covers the stage and its point `at` falls on `to` (in CSS pixels). */
export const cover = (s: Stage, w: number, h: number, at: readonly [number, number], to: readonly [number, number], least = 0): Fit => {
  const k = Math.max(to[0] / at[0], (s.w - to[0]) / (w - at[0]), to[1] / at[1], (s.h - to[1]) / (h - at[1]), least);
  return { k, x: to[0] - at[0] * k, y: to[1] - at[1] * k };
};
export const put = (g: Ctx, image: HTMLImageElement | HTMLCanvasElement, f: Fit) => {
  g.imageSmoothingQuality = 'high';
  g.drawImage(image, f.x, f.y, image.width * f.k, image.height * f.k);
};

/** A quarter turn to the left, for tall screens. There is no up in space. */
export const turned = (image: HTMLImageElement | HTMLCanvasElement) => {
  const c = canvas(image.height, image.width), g = context(c);
  g.translate(0, c.height);
  g.rotate(-Math.PI / 2);
  g.drawImage(image, 0, 0);
  return c;
};
export const turn = (at: readonly [number, number], w: number): [number, number] => [at[1], w - at[0]];

/** A grey photo in one colour, or in the colours of a gradient drawn over it. */
export const tint = (image: HTMLImageElement | HTMLCanvasElement, paint: (g: Ctx, w: number, h: number) => void) => {
  const c = canvas(image.width, image.height), g = context(c);
  g.drawImage(image, 0, 0);
  g.globalCompositeOperation = 'multiply';
  paint(g, c.width, c.height);
  return c;
};
export const wash = (color: string) => (g: Ctx, w: number, h: number) => {
  g.fillStyle = color;
  g.fillRect(0, 0, w, h);
};
/** Black stars on white. */
export const negative = (image: HTMLImageElement | HTMLCanvasElement, strength = 0.9) => {
  const c = canvas(image.width, image.height), g = context(c);
  g.fillStyle = '#000';
  g.fillRect(0, 0, c.width, c.height);
  g.globalAlpha = strength;
  g.drawImage(image, 0, 0);
  g.globalAlpha = 1;
  g.globalCompositeOperation = 'difference';
  g.fillStyle = '#fff';
  g.fillRect(0, 0, c.width, c.height);
  return c;
};
/** The glass of the old side, without drawn stars: here every star is in the photo. */
export const glass = (s: Stage, draw: (g: Ctx) => void) =>
  bake(s, (g) => {
    const [R, G, B] = s.glass;
    g.drawImage(pixels(s.w / 3, s.h / 3, (i, j, o) => {
      const v = (fbm(i / 38, j / 38, 3) - 0.47) * 14 + (grain(i, j) - 0.5) * 6;
      o[0] = R + v;
      o[1] = G + v;
      o[2] = B + v * 0.96;
    }), 0, 0, s.w, s.h);
    g.globalCompositeOperation = 'multiply';
    draw(g);
    g.globalCompositeOperation = 'source-over';
    if (!s.wide || s.where !== 'page') return;
    // The sentence lies on this side: the glass gets clearer under it
    g.save();
    g.translate(s.w * 0.16, s.h * 0.5);
    g.scale(s.w * 0.27, s.h * 0.36);
    const q = g.createRadialGradient(0, 0, 0, 0, 0, 1);
    for (const [at, a] of [[0, 0.88], [0.6, 0.8], [1, 0]] as const) q.addColorStop(at, `rgba(${R},${G},${B},${a})`);
    g.fillStyle = q;
    g.fillRect(-1, -1, 2, 2);
    g.restore();
  });
/** A caption with a soft shadow of the background behind it, so it reads over stars. */
export const caption = (g: Ctx, text: string, x: number, y: number, font: string, color: string, halo: string, align: CanvasTextAlign = 'left') => {
  g.font = font;
  g.textAlign = align;
  g.lineJoin = 'round';
  g.lineWidth = 6;
  g.strokeStyle = halo;
  g.strokeText(text, x, y);
  g.fillStyle = color;
  g.fillText(text, x, y);
};
export const dark = (g: Ctx, s: Stage) => {
  g.fillStyle = NIGHT;
  g.fillRect(0, 0, s.w, s.h);
};
