/** The same patch of the Moon in 1971 and in 2009, with a new crater in the second. */
import { bake, clamp, fbm, grain, lay, mix, night, noise, pixels, plate, rng, say, TAU } from '../../shared/paint';
import { ANTIQUE, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';

const scene: SceneFactory = (s) => {
  const { w, h, wide } = s;
  const x0 = wide ? w * 0.455 : 0, rw = w - x0, scale = wide ? 2.1 : 1.5, W = Math.round(rw / scale), H = Math.round(h / scale);
  const height = new Float32Array(W * H), r = rng(404);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) height[y * W + x] = fbm(x / 70, y / 70, 5) * 26 + fbm(x / 14 + 5, y / 14, 3) * 3.2;
  const dig = (cx: number, cy: number, R: number, depth: number) => {
    const q = R * 1.7;
    for (let y = Math.max(0, (cy - q) | 0); y < Math.min(H, cy + q); y++)
      for (let x = Math.max(0, (cx - q) | 0); x < Math.min(W, cx + q); x++) {
        const l = Math.hypot(x - cx, y - cy) / R;
        height[y * W + x]! += l < 1 ? (l * l - 1) * depth * R + 0.2 * depth * R * l ** 6 : 0.2 * depth * R * Math.exp(-(l - 1) * 4.6);
      }
  };
  for (let i = 0, n = (W * H) / 330; i < n; i++) dig(r() * W, r() * H, 1.7 + 4 * r() ** 3 + 24 * r() ** 22, 0.34 + 0.2 * r());
  dig(W * 0.2, H * 0.24, H * 0.13, 0.36);
  dig(W * 0.86, H * 0.8, H * 0.17, 0.32);
  const nx = ((s.cx + (wide ? 0.1 : 0.16)) * w - x0) / scale, ny = H * 0.46, nr = Math.max(7, H * 0.035);
  const crater = [x0 + nx * scale, ny * scale, nr * scale] as const;
  const shade = (tone: (light: number, x: number, y: number, o: number[]) => void) =>
    pixels(W, H, (x, y, o) => {
      const gx = height[y * W + Math.min(W - 1, x + 1)]! - height[y * W + Math.max(0, x - 1)]!;
      const gy = height[Math.min(H - 1, y + 1) * W + x]! - height[Math.max(0, y - 1) * W + x]!;
      tone(0.52 + gx * 0.155 + gy * 0.05 + (fbm(x / 45 + 3, y / 45, 3) - 0.47) * 0.22, x, y, o);
    });

  const before = shade((light, x, y, o) => {
    const v = clamp(mix(light, 0.56, 0.22) + (grain(x * 3, y * 5) - 0.5) * 0.14);
    o[0] = 34 + 190 * v;
    o[1] = 35 + 192 * v;
    o[2] = 36 + 186 * v;
  });
  dig(nx, ny, nr, 0.62);
  const after = shade((light, x, y, o) => {
    const a = Math.atan2(y - ny, x - nx), l = Math.hypot(x - nx, y - ny) / nr;
    const ray = noise(a * 3.2 + 20, 2) ** 2.2 * 1.5 + noise(a * 8 + 50, 6) ** 3;
    const v = clamp(light * 1.02 - 0.06 + (l > 1 ? 0.36 * Math.exp(-(l - 1) * 1.1) + ray * 0.62 * Math.exp(-(l - 1) * 0.2) : -0.04), 0, 1.02);
    o[0] = 16 + 232 * v ** 1.1;
    o[1] = 16 + 227 * v ** 1.12;
    o[2] = 20 + 218 * v ** 1.13;
  });

  const year = (g: Ctx, text: string, x: number, font: string, color: string, back: string, align: 'left' | 'right') => {
    g.font = font;
    const width = g.measureText(text).width, y = h - 34;
    g.fillStyle = back;
    g.fillRect(align === 'left' ? x - 10 : x - width - 10, y - 36, width + 20, 48);
    say(g, text, x, y, font, color, align);
  };
  const old = bake(s, (g) => {
    plate(g, s, 71);
    g.drawImage(before, x0, 0, rw, h);
    // the small crosses Apollo cameras left on every photo
    g.strokeStyle = 'rgba(15,16,18,.75)';
    g.lineWidth = 1.2;
    const step = wide ? 118 : 92;
    for (let y = step * 0.55; y < h; y += step)
      for (let x = x0 + step * 0.45; x < w; x += step) {
        g.beginPath();
        g.moveTo(x - 7, y);
        g.lineTo(x + 7, y);
        g.moveTo(x, y - 7);
        g.lineTo(x, y + 7);
        g.stroke();
      }
    year(g, '1971', x0 + 18, `700 40px ${ANTIQUE}`, SILVER, 'rgba(218,219,215,.9)', 'left');
  });
  const fresh = bake(s, (g) => {
    if (x0) night(g, s, 37);
    g.drawImage(after, x0, 0, rw, h);
    year(g, '2009', w - 18, `800 38px ${MODERN}`, WHITE, 'rgba(19,14,22,.86)', 'right');
  });

  return {
    drawOld: (g) => lay(g, s, old),
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      const [x, y, R] = crater, q = s.still ? 0.35 : (t % 3) / 3;
      g.strokeStyle = `rgba(255,246,230,${0.95 * (1 - q)})`;
      g.lineWidth = 2.4;
      g.beginPath();
      g.arc(x, y, R * (2 + 2.6 * q), 0, TAU);
      g.stroke();
    },
  };
};
export default scene;
