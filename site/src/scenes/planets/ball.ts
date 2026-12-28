/** Balls that turn, drawn pixel by pixel, and the black blot that a star leaves on a glass plate. */
import { canvas, clamp, context, fbm, noise, TAU } from '../../shared/paint';
import type { Ctx } from '../../shared/types';

const TW = 512, TH = 256; // the map that wraps the ball
export type Shade = (v: number, x: number, y: number, z: number, out: Float32Array) => void;

/** Bands and swirls, for planets with clouds. */
export const clouds = (seed: number) =>
  wrap((a, l) => {
    const v = fbm(seed + 1.6 * Math.cos(a), l * 6.3 + 1.6 * Math.sin(a), 4);
    return noise(seed + 1, l * 13.5 + v * 2.4) * 0.72 + v * 0.38;
  });
/** Grains of boiling gas, for stars. */
export const grains = (seed: number) =>
  wrap((a, l) => {
    const out = Math.sin(l * Math.PI), X = seed + 5 * Math.cos(a) * out, Y = seed + 20 + 5 * Math.sin(a) * out, Z = seed + 40 - 5 * Math.cos(l * Math.PI);
    return (fbm(X, Y, 5) + fbm(Y, Z, 5) + fbm(Z, X, 5)) / 3 + (fbm(X * 4, Y * 4, 2) + fbm(Y * 4, Z * 4, 2) + fbm(Z * 4, X * 4, 2) - 1.1) * 0.12;
  });
function wrap(f: (angle: number, latitude: number) => number) {
  const map = new Float32Array(TW * TH);
  for (let j = 0; j < TH; j++) for (let i = 0; i < TW; i++) map[j * TW + i] = f((i / TW) * TAU, j / TH);
  return map;
}

/** `shade` gets the map's value and where the pixel is on the ball: right, down, towards us. It writes red, green, blue. */
export function ball(R: number, map: Float32Array, shade: Shade, most = 340) {
  const D = Math.max(8, Math.round(Math.min(most, R * 2))), half = D / 2;
  const c = canvas(D, D), g = context(c), m = g.createImageData(D, D), d = m.data, out = new Float32Array(3);
  return {
    draw(to: Ctx, x: number, y: number, r: number, turn: number) {
      const o = (turn * TW) / TAU;
      for (let j = 0, i = 0; j < D; j++)
        for (let k = 0; k < D; k++, i += 4) {
          const X = (k + 0.5 - half) / half, Y = (j + 0.5 - half) / half, q = X * X + Y * Y;
          if (q >= 1) {
            d[i + 3] = 0;
            continue;
          }
          const Z = Math.sqrt(1 - q);
          // Between four points of the map, so that a big ball shows no squares.
          const v = clamp(Math.asin(clamp(Y * 0.97 + X * 0.12 * Z, -1, 1)) / Math.PI + 0.5) * (TH - 1.001), u = (Math.atan2(X, Z) / TAU) * TW + o;
          const row = v | 0, dv = v - row, col = Math.floor(u), du = u - col, a = col & (TW - 1), b = (col + 1) & (TW - 1), up = row * TW, down = up + TW;
          shade((map[up + a]! * (1 - du) + map[up + b]! * du) * (1 - dv) + (map[down + a]! * (1 - du) + map[down + b]! * du) * dv, X, Y, Z, out);
          d[i] = out[0]!;
          d[i + 1] = out[1]!;
          d[i + 2] = out[2]!;
          d[i + 3] = 255 * clamp(((1 - Math.sqrt(q)) * half) / 1.2);
        }
      g.putImageData(m, 0, 0);
      to.drawImage(c, x - r, y - r, 2 * r, 2 * r);
    },
  };
}

/** A bright star on a plate: black in the middle, with a soft edge and rays. */
export function blot(g: Ctx, x: number, y: number, r: number, reach = 2.1) {
  const l = g.createRadialGradient(x, y, 0, x, y, r * reach);
  for (const [k, a] of [[0, 1], [0.92 / reach, 0.97], [1.08 / reach, 0.5], [1.5 / reach, 0.14], [1, 0]] as const) l.addColorStop(k, `rgba(23,24,27,${a})`);
  g.fillStyle = l;
  g.fillRect(x - r * reach, y - r * reach, 2 * r * reach, 2 * r * reach);
  g.lineCap = 'round';
  for (const [dx, dy] of [[1, 0], [0, 1]] as const)
    for (const [far, width, a] of [[2.5, 1.2, 0.5], [1.7, 3, 0.35]] as const) {
      g.strokeStyle = `rgba(23,24,27,${a})`;
      g.lineWidth = width;
      g.beginPath();
      g.moveTo(x - dx * r * far, y - dy * r * far);
      g.lineTo(x + dx * r * far, y + dy * r * far);
      g.stroke();
    }
}
