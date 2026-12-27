/** TOI-6478 b as the catalog describes it, almost without light, and as its star would light it. */
import { gpuLayer } from '../../shared/gpu';
import { bake, canvas, clamp, context, fbm, glow, lay, mix, night, noise, plate, say, smooth, TAU } from '../../shared/paint';
import { dataUrl } from '../../shared/modules';
import { ANTIQUE, HAND, INK, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory, Stage } from '../../shared/types';

/** Written by `modules/planets/planets/build.py`. */
interface Data {
  energy: { listed: number; expected: number };
  sizes: { years: number[]; planets: { name: string; radii: number[] }[] };
}
let download: Promise<Data> | undefined;
const getData = () =>
  (download ??= fetch(dataUrl('planets', 'planets.json'))
    .then((r) => {
      if (!r.ok) throw new Error(`planets.json: ${r.status}`);
      return r.json() as Promise<Data>;
    })
    .catch((error) => {
      download = undefined; // the next resize tries again
      throw error;
    }));

const WORDS = {
  en: { listed: 'in the catalog', about: 'about', more: 'about a thousand times more', size: 'listed size in' },
  pt: { listed: 'no catálogo', about: 'cerca de', more: 'cerca de mil vezes mais', size: 'tamanho listado em' },
} as const;

/** Direction of the star's light: right, up, towards us. */
const LIGHT = [0.62, 0.4, 0.675] as const;
const TURN = 0.22; // radians per second

const scene: SceneFactory = async (s) => {
  const { w, h, wide } = s, words = WORDS[s.lang], full = s.where !== 'home'; // the preview keeps to one idea
  const low = full && h < (wide ? 680 : 380); // small phones and short windows
  const size = !full ? 0.31 : wide ? (low ? 0.22 : 0.24) : low ? 0.17 : 0.19;
  const R = Math.min(w * (wide ? 0.17 : 0.27), h * size);
  const x = s.cx * w, y = h * (full ? (wide ? (low ? 0.3 : 0.32) : 0.29) : wide ? 0.43 : 0.38);
  const short = !full && h < 300; // the card on a phone
  const least = low && !wide ? 26 : 34, under = low && !wide ? 18 : 22; // smallest number, and the gap to its caption
  // The home page stays light: it draws the planet without loading Three.js.
  // With reduced motion it stays 2D, because changing from one planet to the other is a jump.
  const sphere = full && !s.still ? sphere3d(s, R) : null; // loads while the data comes
  const { energy, sizes } = await getData().catch(async (error) => {
    (await sphere)?.dispose();
    throw error;
  });
  const tape = full ? sizeTape(s, sizes, words.size) : null;
  const digits = (v: number) => v.toLocaleString(s.lang === 'pt' ? 'pt-BR' : 'en', { maximumSignificantDigits: 1 });
  const left = wide ? x - R : 18, right = wide ? x + R : w - 18;

  const old = bake(s, (g) => {
    plate(g, s, 31);
    g.save();
    g.beginPath();
    g.arc(x, y, R, 0, TAU);
    g.clip();
    g.fillStyle = '#1b2036';
    g.fillRect(x - R, y - R, 2 * R, 2 * R);
    g.strokeStyle = 'rgba(211,213,207,.2)';
    g.lineWidth = 1;
    for (const [angle, step] of [[0.72, 6], [-0.5, 7.5]] as const) {
      g.save();
      g.translate(x, y);
      g.rotate(angle);
      for (let v = -R; v < R; v += step) {
        g.beginPath();
        g.moveTo(-R, v);
        g.quadraticCurveTo(0, v + R * 0.16, R, v);
        g.stroke();
      }
      g.restore();
    }
    g.restore();
    g.lineWidth = 2.2;
    g.strokeStyle = INK;
    g.beginPath();
    g.arc(x, y, R, 0, TAU);
    g.stroke();
    const z = clamp(R * 0.32, tape ? least : short ? 30 : 38, 62), line = y + R + z * (tape || short ? 1.2 : 1.5);
    say(g, digits(energy.listed), left, line, `${z}px ${HAND}`, INK);
    say(g, words.listed, left + 4, line + (tape || short ? under : 26), `17px ${ANTIQUE}`, SILVER);
  });

  const fresh = bake(s, (g) => {
    night(g, s, 61);
    const sx = Math.min(w * 0.985, x + R * 2.05), sy = y - R * 1.15;
    glow(g, sx, sy, R * 1.5, '255,120,72', 0.95);
    glow(g, sx, sy, R * 0.42, '255,226,190', 1);
    const z = clamp(R * 0.32, least, 58), line = y + R + z * 1.2;
    say(g, `${words.about} ${digits(energy.expected)}`, right, line, `800 ${z}px ${MODERN}`, WHITE, 'right');
    say(g, words.more, right, line + (tape || short ? under : 26), `400 16px ${MODERN}`, WHITE, 'right');
  });

  // A graphics card can take more than a second to wake up. The page opens with the light planet and changes over when the
  // other one is ready. The video starts with the final one.
  const simple = sphere2d(R);
  let round = s.where === 'clip' ? await sphere : null, since = -1, gone = false;
  if (s.where !== 'clip')
    void sphere?.then((ball) => {
      if (gone) return ball?.dispose();
      round = ball;
      s.repaint();
    });
  const put = (g: Ctx, ball: Ball, t: number, a: number) => {
    ball.turn(t);
    g.globalAlpha = a;
    g.drawImage(ball.canvas, x - R * ball.reach, y - R * ball.reach, 2 * R * ball.reach, 2 * R * ball.reach);
    g.globalAlpha = 1;
  };

  return {
    drawOld: (g) => {
      lay(g, s, old);
      tape?.old(g);
    },
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      glow(g, x + R * 0.2, y - R * 0.13, R * 1.55, '255,140,96', 0.34);
      const now = s.still ? 0 : t;
      if (round && since < 0) since = s.still || s.where === 'clip' ? t - 1 : t;
      const change = round ? smooth(since, since + 0.7, t) : 0;
      if (change < 1) put(g, simple, now, 1);
      if (round && change > 0) put(g, round, now, change);
      tape?.fresh(g, t);
    },
    dispose: () => {
      gone = true;
      simple.dispose();
      round?.dispose();
    },
  };
};
export default scene;

const TONES = ['#f2b277', '#8fb7d9', '#d98a7a', '#9fc7a8', '#e6cf8f', '#b79ad0', '#e08f5e', '#7fa6c4'];
const STEP = 0.62; // seconds for each year
const HOLD = 2.4; // seconds on the last year

/** Real planets in a row. Left of the band, the size first listed. Right of it, the list changes year by year. */
function sizeTape(s: Stage, { years, planets }: Data['sizes'], label: string) {
  const { w, h, wide } = s, last = years.length - 1;
  const from = wide ? w * 0.47 : 18, to = w - (wide ? 32 : 18), gap = wide ? 14 : 7;
  const widest = planets.map((p) => Math.max(...p.radii));
  const k = Math.min((to - from - gap * (planets.length - 1)) / (2 * widest.reduce((a, b) => a + b, 0)), (h * 0.058) / Math.max(...widest));
  const spread = (to - from - 2 * k * widest.reduce((a, b) => a + b, 0)) / (planets.length - 1);
  const floor = h - (wide ? 84 : 62), // the handle of the band sits below this line
    y = floor - k * Math.max(...widest);
  let edge = from;
  const spots = widest.map((r) => {
    const x = edge + r * k;
    edge += 2 * r * k + spread;
    return x;
  });
  const balls = TONES.map((tone) => {
    const c = canvas(128, 128), g = context(c), l = g.createRadialGradient(84, 44, 4, 64, 64, 64);
    l.addColorStop(0, '#fff3df');
    l.addColorStop(0.3, tone);
    l.addColorStop(1, '#1a1220');
    g.fillStyle = l;
    g.beginPath();
    g.arc(64, 64, 63, 0, TAU);
    g.fill();
    return c;
  });
  const text = y - k * Math.max(...widest) - (wide ? 20 : 12);
  const ring = (g: Ctx, i: number, color: string, width: number) => {
    g.strokeStyle = color;
    g.lineWidth = width;
    g.beginPath();
    g.arc(spots[i]!, y, planets[i]!.radii[0]! * k, 0, TAU);
    g.stroke();
  };
  return {
    old: (g: Ctx) => {
      planets.forEach((_, i) => ring(g, i, INK, 1.8));
      say(g, `${label} ${years[0]}`, from, text, `16px ${ANTIQUE}`, SILVER);
    },
    fresh: (g: Ctx, t: number) => {
      const at = s.still ? last : Math.min((t % (last * STEP + HOLD)) / STEP, last);
      const year = Math.floor(at), turn = smooth(0, 0.6, at - year);
      planets.forEach(({ radii }, i) => {
        const r = k * mix(radii[Math.max(0, year - 1)]!, radii[year]!, year === last || !year ? 1 : turn);
        g.drawImage(balls[i % balls.length]!, spots[i]! - r, y - r, 2 * r, 2 * r);
        ring(g, i, 'rgba(255,246,230,.6)', 1);
      });
      say(g, `${label} ${years[year]}`, to, text, `600 15px ${MODERN}`, WHITE, 'right');
    },
  };
}

interface Ball {
  canvas: HTMLCanvasElement;
  /** Half the canvas, in planet radii. */
  reach: number;
  turn(t: number): void;
  dispose(): void;
}

async function sphere3d(s: Stage, R: number): Promise<Ball | null> {
  const reach = 1.03;
  let spin = (_: number) => {};
  const layer = await gpuLayer({ w: 2 * R * reach, h: 2 * R * reach, dpr: s.dpr }, ({ three, tsl }) => {
    const { color, float, mix: blend, mx_fractal_noise_float, mx_noise_float, normalView, positionLocal, vec3 } = tsl;
    const scene = new three.Scene();
    const camera = new three.OrthographicCamera(-reach, reach, reach, -reach, 0.1, 10);
    camera.position.z = 4;
    const at = positionLocal;
    const swirl = mx_fractal_noise_float(at.mul(vec3(2.2, 4.6, 2.2)), 5);
    const bands = mx_noise_float(vec3(float(3.1), at.y.mul(7).add(swirl.mul(1.1)), float(1.7)));
    const tone = bands.mul(0.62).add(swirl.mul(0.24)).add(0.52).clamp(0, 1);
    const rim = float(1).sub(normalView.z.clamp(0, 1)).pow(3);
    const material = new three.MeshStandardNodeMaterial({ roughness: 1, metalness: 0 });
    material.colorNode = blend(color('#8a3f45'), color('#ffd9ac'), tone);
    const lit = normalView.dot(vec3(...LIGHT)).clamp(0, 1);
    material.emissiveNode = color('#ff9a6b').mul(rim).mul(lit).mul(0.55);
    const planet = new three.Mesh(new three.SphereGeometry(1, 128, 96), material);
    planet.rotation.z = -0.12;
    const sun = new three.DirectionalLight('#ffe6d2', 3.4);
    sun.position.set(...LIGHT);
    scene.add(planet, sun, new three.AmbientLight('#5a4a78', 0.18));
    spin = (t) => (planet.rotation.y = t * TURN);
    return { scene, camera };
  }, s.where === 'page' ? 12_000 : undefined);
  if (!layer) return null;
  return {
    canvas: layer.canvas,
    reach,
    turn: (t) => {
      spin(t);
      layer.render();
    },
    dispose: layer.dispose,
  };
}

function sphere2d(R: number): Ball {
  const D = Math.round(Math.min(300, R * 2)), TW = 256, TH = 128, map = new Float32Array(TW * TH);
  for (let j = 0; j < TH; j++)
    for (let i = 0; i < TW; i++) {
      const a = (i / TW) * TAU, l = (j / TH) * 9, v = fbm(3 + 1.6 * Math.cos(a), l * 0.7 + 1.6 * Math.sin(a), 4);
      map[j * TW + i] = noise(4, l * 1.5 + v * 2.4) * 0.72 + v * 0.38;
    }
  const c = canvas(D, D), g = context(c), m = g.createImageData(D, D), d = m.data, half = D / 2;
  return {
    canvas: c,
    reach: 1,
    turn: (t) => {
      const o = (t * TURN * TW) / TAU;
      for (let y = 0, i = 0; y < D; y++)
        for (let x = 0; x < D; x++, i += 4) {
          const X = (x + 0.5 - half) / half, Y = (y + 0.5 - half) / half, r = X * X + Y * Y;
          if (r >= 1) {
            d[i + 3] = 0;
            continue;
          }
          const Z = Math.sqrt(1 - r);
          const row = (clamp(Math.asin(clamp(Y * 0.97 + X * 0.12 * Z, -1, 1)) / Math.PI + 0.5) * 127) | 0;
          const v = map[row * TW + (((Math.atan2(X, Z) / TAU) * TW + o + 512) & 255)]!;
          const lit = clamp(X * LIGHT[0] - Y * LIGHT[1] + Z * LIGHT[2] + 0.06), n = lit ** 0.8, f = (1 - Z) ** 3 * lit * 150;
          d[i] = mix(120, 255, v) * n + f + 7;
          d[i + 1] = mix(66, 206, v) * n + f * 0.72 + 5;
          d[i + 2] = mix(74, 158, v) * n + f * 0.6 + 10;
          d[i + 3] = 255 * clamp(((1 - Math.sqrt(r)) * half) / 1.2);
        }
      g.putImageData(m, 0, 0);
    },
    dispose: () => {},
  };
}
