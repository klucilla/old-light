/** The certificate: a picture to keep. The name is drawn here, on the device, and goes nowhere. */
import { canvas, context, hexToRgb, pixels, fbm, grain, TAU } from '../../shared/paint';
import { ANTIQUE, HAND, INK, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Lang } from '../../shared/types';
import type { Loaded } from './piece';
import { disc, sumPicture } from './watch';

export const GLASS = '#d3d5cf';
const W = 1080, H = 1350;

export function paper(l: Loaded, seen: boolean, looked: boolean, name: string, lang: Lang): HTMLCanvasElement {
  const c = canvas(W, H), g = context(c), pt = lang === 'pt', [R, G, B] = hexToRgb(GLASS), n = l.photos.length;
  g.drawImage(pixels(W / 4, H / 4, (x, y, o) => {
    const v = (fbm(x / 38, y / 38, 3) - 0.47) * 16 + (grain(x, y) - 0.5) * 7;
    o[0] = R + v; o[1] = G + v; o[2] = B + v;
  }), 0, 0, W, H);
  g.strokeStyle = INK;
  g.lineWidth = 3;
  g.strokeRect(36, 36, W - 72, H - 72);
  g.lineWidth = 1;
  g.strokeRect(48, 48, W - 96, H - 96);
  g.textAlign = 'center';
  const say = (text: string, y: number, font: (size: number) => string, size: number, color = SILVER, widest = W - 190) => {
    g.font = font(size);
    const wide = g.measureText(text).width;
    if (wide > widest) g.font = font((size * widest) / wide);
    g.fillStyle = color;
    g.fillText(text, W / 2, y);
  };
  const antique = (k: number) => `700 ${k}px ${ANTIQUE}`, thin = (k: number) => `400 ${k}px ${ANTIQUE}`, hand = (k: number) => `${k}px ${HAND}`;
  say(pt ? 'Certidão de procura' : 'Certificate of search', 142, antique, 66);
  const x = W / 2, y = 500, r = 300;
  g.fillStyle = '#0c0910';
  g.beginPath();
  g.arc(x, y, r + 12, 0, TAU);
  g.fill();
  disc(g, sumPicture(l, n - 1), x, y, r);
  g.strokeStyle = WHITE;
  g.lineWidth = 4;
  g.beginPath();
  g.arc(x, y, (14 / l.side) * r, 0, TAU);
  g.stroke();
  say(name.trim() || (pt ? 'Alguém curioso' : 'Someone curious'), 925, hand, 104, INK);
  g.fillStyle = INK;
  g.fillRect(190, 962, W - 380, 2);
  say(pt ? `procurou o asteroide ${l.piece.name}` : `looked for asteroid ${l.piece.name}`, 1022, antique, 46);
  say(pt ? `em ${n} fotos de antes de alguém avisar que ele existe` : `in ${n} photos from before anyone reported it`, 1074, thin, 36);
  say(seen ? (pt ? 'e viu um ponto no círculo.' : 'and saw a dot in the circle.') : (pt ? 'e não viu um ponto no círculo.' : 'and saw no dot in the circle.'), 1122, thin, 36);
  say(new Date().toLocaleDateString(pt ? 'pt-BR' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric' }), 1204, hand, 44, INK);
  say(looked ? (pt ? 'Teste: este asteroide já tinha sido procurado. oldlight.refute.science' : 'Test: this asteroid had already been looked for. oldlight.refute.science') : 'oldlight.refute.science', 1268, (k) => `600 ${k}px ${MODERN}`, 25);
  return c;
}
export const toFile = (c: HTMLCanvasElement) => new Promise<Blob>((yes, no) => c.toBlob((b) => (b ? yes(b) : no(new Error('No picture'))), 'image/png'));
