/** The Sun and the nearest stars with known planets, in 3D. One of them sits where NASA's table lists it, and where it is. */
import { bake, clamp, dot, glow, inkRing, lay, mix, night, plate, say, smooth, TAU } from '../../shared/paint';
import { dataUrl } from '../../shared/modules';
import { HAND, INK, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, SceneFactory } from '../../shared/types';

/** Written by `modules/planets/planets/neighbors.py`. Degrees, parsecs and kelvin. `listed` is NASA's distance when it is wrong. */
interface Star {
  name: string;
  ra: number;
  dec: number;
  pc: number;
  kelvin: number | null;
  listed?: number;
}
let download: Promise<Star[]> | undefined;
const getStars = () =>
  (download ??= fetch(dataUrl('planets', 'lalande-21185/neighbors.json'))
    .then((r) => {
      if (!r.ok) throw new Error(`neighbors.json: ${r.status}`);
      return r.json() as Promise<Star[]>;
    })
    .catch((error) => {
      download = undefined; // the next resize tries again
      throw error;
    }));

const HERO = 'Lalande 21185';
const WORDS = { en: { sun: 'Sun', here: 'over here?' }, pt: { sun: 'Sol', here: 'aqui longe?' } } as const;
const EDGE = 6.6; // parsecs from the Sun to the border of the picture
const DEG = Math.PI / 180, PITCH = 24 * DEG;
const LOOP = 2 * TAU; // seconds. The band goes and comes back in one loop.
const START = 5.6; // when the band is on its way to uncover the star

const scene: SceneFactory = async (s) => {
  const stars = await getStars(), hero = stars.find((x) => x.name === HERO)!, words = WORDS[s.lang];
  const { w, h, wide } = s, home = s.where === 'home';
  const x = s.cx * w, y = h * (home ? 0.54 : 0.6), k = Math.min(w * (wide ? 0.255 : 0.46), h * 0.5) / EDGE;
  const size = clamp(k / 30, 0.75, 1.5);
  /** Swings from side to side, with the star we follow always up and to the side of the Sun. */
  const swing = (t: number) => -hero.ra * DEG + 132 * DEG + (s.still ? 0 : 0.5 * Math.sin(t * 0.23));
  const place = (star: Star, pc: number, turn: number) => {
    const a = star.ra * DEG + turn, flat = pc * Math.cos(star.dec * DEG), up = pc * Math.sin(star.dec * DEG);
    const X = flat * Math.cos(a), far = flat * Math.sin(a);
    return { x: x + X * k, y: y - (up * Math.cos(PITCH) + far * Math.sin(PITCH)) * k, foot: y - far * Math.sin(PITCH) * k, far };
  };
  const rings = (g: Ctx, color: string, width: number) => {
    g.strokeStyle = color;
    g.lineWidth = width;
    for (const pc of [2, 4, 6]) {
      g.beginPath();
      g.ellipse(x, y, pc * k, pc * k * Math.sin(PITCH), 0, 0, TAU);
      g.stroke();
    }
  };
  const stick = (g: Ctx, p: { x: number; y: number; foot: number }) => {
    g.beginPath();
    g.moveTo(p.x, p.y);
    g.lineTo(p.x, p.foot);
    g.stroke();
  };
  const sorted = (turn: number, pc: (star: Star) => number) =>
    stars.filter((star) => star !== hero && pc(star) < EDGE + 0.4).map((star) => ({ star, ...place(star, pc(star), turn) })).sort((a, b) => b.far - a.far);
  const tone = (kelvin: number | null) => (!kelvin || kelvin < 3300 ? '255,120,78' : kelvin < 4200 ? '255,158,100' : kelvin < 5250 ? '255,205,140' : '255,240,205');

  const old = bake(s, (g) => {
    plate(g, s, 119);
    rings(g, 'rgba(38,54,110,.42)', 1.2);
  });
  const fresh = bake(s, (g) => {
    night(g, s, 87, [22, 30, 52]);
    rings(g, 'rgba(150,180,255,.3)', 1.2);
  });

  return {
    drawOld: (g, { t }) => {
      lay(g, s, old);
      const turn = swing(t);
      g.lineWidth = 1;
      for (const p of sorted(turn, (star) => star.listed ?? star.pc)) {
        g.strokeStyle = 'rgba(23,24,27,.3)';
        stick(g, p);
        dot(g, p.x, p.y, 3.2 * size, SILVER);
      }
      dot(g, x, y, 9 * size, SILVER);
      const p = place(hero, hero.listed!, turn);
      g.strokeStyle = INK;
      g.lineWidth = 1.6;
      g.setLineDash([6, 6]);
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(p.x, p.y);
      g.stroke();
      g.setLineDash([]);
      dot(g, p.x, p.y, 6 * size, SILVER);
      inkRing(g, p.x, p.y, 17 * size, 0.4);
      if (wide) say(g, words.here, p.x - 24 * size, p.y + 8, `30px ${HAND}`, INK, 'right');
      else say(g, words.here, p.x, p.y - 26 * size, `${home ? 22 : 27}px ${HAND}`, INK, 'center');
    },
    drawNew: (g, { t }) => {
      lay(g, s, fresh);
      const turn = swing(t);
      glow(g, x, y, 62 * size, '255,214,130', 0.9);
      let sun = false;
      const drawSun = () => {
        sun = true;
        glow(g, x, y, 26 * size, '255,240,200', 1);
        dot(g, x, y, 9 * size, '#fff3cf');
      };
      for (const p of sorted(turn, (star) => star.pc)) {
        if (!sun && p.far < 0) drawSun();
        const near = clamp(0.62 - p.far * 0.06, 0.3, 1);
        g.strokeStyle = `rgba(190,205,255,${0.28 * near})`;
        g.lineWidth = 1;
        stick(g, p);
        glow(g, p.x, p.y, 17 * size * (0.7 + 0.5 * near), tone(p.star.kelvin), near);
        dot(g, p.x, p.y, 2 * size, '#fff1e2');
      }
      if (!sun) drawSun();
      // The star starts where the table lists it and comes home.
      const at = s.still ? LOOP : (t - START + LOOP) % LOOP, back = smooth(1, 2.6, at);
      const far = place(hero, hero.listed!, turn), p = place(hero, mix(hero.listed!, hero.pc, back), turn);
      g.strokeStyle = 'rgba(255,190,150,.8)';
      g.lineWidth = 1.6;
      g.setLineDash([3, 7]);
      g.beginPath();
      g.moveTo(far.x, far.y);
      g.lineTo(p.x, p.y);
      g.stroke();
      g.setLineDash([]);
      g.beginPath();
      g.arc(far.x, far.y, 13 * size, 0, TAU);
      g.stroke();
      g.strokeStyle = 'rgba(255,230,210,.7)';
      stick(g, p);
      glow(g, p.x, p.y, 58 * size, '255,96,52', 1);
      glow(g, p.x, p.y, 22 * size, '255,226,200', 1);
      dot(g, p.x, p.y, 5 * size, '#fff4ea');
      if (!home) say(g, HERO, p.x + 18 * size, p.y - 12 * size, `700 ${wide ? 19 : 16}px ${MODERN}`, WHITE);
      say(g, words.sun, x + 16 * size, y + 24 * size, `600 ${wide ? 17 : 15}px ${MODERN}`, WHITE);
    },
    // With reduced motion the band rests between the listed place and the real one.
    rest: (place(hero, hero.listed!, swing(0)).x + place(hero, hero.pc, swing(0)).x) / 2 / w,
    path: (t) => s.cx + (wide ? 0.17 : 0.32) * Math.sin(t * 0.5 + 0.2),
  };
};
export default scene;
