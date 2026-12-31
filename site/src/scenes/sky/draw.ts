/** Draws the names over a photo, the same way on the screen and in the picture that is saved. */
import { MODERN } from '../../shared/theme';
import type { Ctx, Lang } from '../../shared/types';
import type { Kind, Mark } from './names';

const COLOR: Record<Kind, string> = { figure: '#aebcff', star: '#fff6e6', cluster: '#ffc9a3', planet: '#ffe07a', moon: '#ffe07a', event: '#ff9d8a', unknown: '#9ff0d0' };
export type Box = [number, number, number, number];
const hits = (a: Box, b: Box) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];

/** `size` is the height of the letters, in the pixels of the drawing. A small drawing gets fewer names, and one that would cover another is left out, the least important first. `kept` are places with something else on top, such as the handle of the light. */
export function drawNames(g: Ctx, w: number, h: number, lines: number[][], marks: Mark[], lang: Lang, size: number, kept: Box[] = []): void {
  const long = Math.max(w, h), k = size / 15;
  g.save();
  g.lineCap = 'round';
  g.strokeStyle = 'rgba(174,188,255,.62)';
  g.lineWidth = 1.3 * k;
  g.beginPath();
  for (const [a, b, c, d] of lines as [number, number, number, number][]) {
    const x0 = a * w, y0 = b * h, x1 = c * w, y1 = d * h, l = Math.hypot(x1 - x0, y1 - y0), gap = Math.min(l / 3, 5 * k); // the line stops before the star
    g.moveTo(x0 + ((x1 - x0) * gap) / l, y0 + ((y1 - y0) * gap) / l);
    g.lineTo(x1 - ((x1 - x0) * gap) / l, y1 - ((y1 - y0) * gap) / l);
  }
  g.stroke();
  let room = Math.round(w / size / 2);
  const shown = [...marks].sort((a, b) => a.rank - b.rank).filter((m) => m.kind === 'figure' || m.rank <= 9 || room-- > 0);
  // No name goes over the ring of another star
  const ring = (m: Mark): Box => [m.x * w - 6 * k, m.y * h - 6 * k, m.x * w + 6 * k, m.y * h + 6 * k], rings = new Map(shown.filter((m) => m.kind !== 'figure').map((m) => [m, ring(m)])), used: Box[] = [...kept];
  g.textBaseline = 'middle';
  g.lineJoin = 'round';
  for (const m of shown) {
    const big = m.kind === 'figure', bold = big || m.rank < 5, s = big ? size * 1.12 : size, text = big ? m.name[lang].toUpperCase() : m.name[lang];
    g.font = `${bold ? 700 : 600} ${s}px ${MODERN}`;
    g.letterSpacing = big ? `${s * 0.12}px` : '0px';
    const tw = g.measureText(text).width, x = m.x * w, y = m.y * h, r = big ? 0 : Math.max(m.r * long, 5 * k), o = r + 5 * k, up = r + s * 0.75;
    const tries: [number, number][] = big ? [[-tw / 2, 0], [-tw / 2, -2 * s], [-tw / 2, 2 * s], [-tw / 2, -4 * s], [-tw / 2, 4 * s]] : [[o, 0], [-o - tw, 0], [-tw / 2, -up], [-tw / 2, up], [o * 0.7, -up], [o * 0.7, up], [-o * 0.7 - tw, -up], [-o * 0.7 - tw, up]];
    const edge = 4 * k, others = [...rings].filter(([other]) => other !== m).map(([, box]) => box);
    const at = tries.map(([a, b]) => [x + a, y + b] as const).find(([a, b]) => {
      const box: Box = [a - 2 * k, b - s * 0.62, a + tw + 2 * k, b + s * 0.62];
      return box[0] > edge && box[1] > edge && box[2] < w - edge && box[3] < h - edge && ![...used, ...others].some((u) => hits(u, box));
    });
    if (!at && m.rank > 9) { rings.delete(m); continue; }
    if (r) {
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.lineWidth = 3.2 * k; g.strokeStyle = 'rgba(19,14,22,.5)'; g.stroke();
      g.lineWidth = 1.5 * k; g.strokeStyle = COLOR[m.kind]; g.stroke();
    }
    if (!at) continue;
    used.push([at[0] - 2 * k, at[1] - s * 0.62, at[0] + tw + 2 * k, at[1] + s * 0.62]);
    g.lineWidth = 4 * k;
    g.strokeStyle = 'rgba(19,14,22,.78)';
    g.strokeText(text, at[0], at[1]);
    g.fillStyle = COLOR[m.kind];
    g.fillText(text, at[0], at[1]);
  }
  g.restore();
}
