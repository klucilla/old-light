/** Opens the photo that was chosen, on this device. Everything here works on the memory of the page: nothing is sent. */
import { LONGEST } from './points';
import { readWhen, type When } from './when';

export type Photo = { /** to show and to save */ picture: HTMLCanvasElement; w: number; h: number; gray: Uint8Array; when: When | null };
export class Refused extends Error { constructor(readonly why: 'heic' | 'not-photo') { super(why); } }
const SHOWN = 2400; // pixels on the longest side of the picture that is shown and saved

const canvas = (w: number, h: number) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const fit = (w: number, h: number, most: number): [number, number] => { const k = Math.min(1, most / Math.max(w, h)); return [Math.max(1, Math.round(w * k)), Math.max(1, Math.round(h * k))]; };

/** HEIC, by the first letters of the file and not by its name. */
async function isHeic(file: Blob): Promise<boolean> {
  const s = String.fromCharCode(...new Uint8Array(await file.slice(4, 12).arrayBuffer()));
  return /^ftyp(hei|hev|mif|msf)/.test(s);
}

export async function openPhoto(file: Blob): Promise<Photo> {
  const url = URL.createObjectURL(file), img = new Image();
  try {
    img.src = url;
    try { await img.decode(); } catch { throw new Refused((await isHeic(file)) ? 'heic' : 'not-photo'); }
    // The browser turns the photo the way the phone wrote in it
    const [w, h] = fit(img.naturalWidth, img.naturalHeight, LONGEST);
    if (Math.min(w, h) < 64) throw new Refused('not-photo');
    const work = canvas(w, h), g = work.getContext('2d', { willReadFrequently: true })!;
    g.imageSmoothingQuality = 'high';
    g.drawImage(img, 0, 0, w, h);
    const gray = new Uint8Array(w * h), rows = 128;
    // A few rows at a time: a phone has little memory
    for (let y = 0; y < h; y += rows) {
      const n = Math.min(rows, h - y), d = g.getImageData(0, y, w, n).data;
      for (let i = 0, o = y * w; i < w * n; i++) gray[o + i] = (d[4 * i]! * 19595 + d[4 * i + 1]! * 38470 + d[4 * i + 2]! * 7471 + 32768) >> 16;
    }
    const [pw, ph] = fit(w, h, SHOWN), picture = canvas(pw, ph), p = picture.getContext('2d')!;
    p.imageSmoothingQuality = 'high';
    p.drawImage(work, 0, 0, pw, ph);
    work.width = work.height = 1; // gives the memory back now
    return { picture, w, h, gray, when: readWhen(new Uint8Array(await file.slice(0, 262144).arrayBuffer())) };
  } finally {
    URL.revokeObjectURL(url);
    img.removeAttribute('src');
  }
}
