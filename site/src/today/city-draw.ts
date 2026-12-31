/** The sky over a city, drawn as someone sees it who stands there and looks to one side: houses, horizon, stars, planets and the Moon. */
import type { Ctx, Lang } from '../shared/types';
import { clamp, dot, glow, mix, rng, smooth, TAU } from '../shared/paint';
import { bodies, canSee, DARKER, up, type Here, type Star, type Tonight } from './heaven';
import { BODY, middle, side, type Figure } from './tonight';

const DEG = Math.PI / 180, FONT = '"Schibsted Grotesk Variable",system-ui,sans-serif';
const COLOR: Record<string, string> = { mercury: '#ffe2c4', venus: '#fffdf4', mars: '#ff9c70', jupiter: '#ffe9c2', saturn: '#f6d58c', star: '#fff6e6' };
export interface Scene { sky: Tonight; here: Here; stars: Star[]; figures: Figure[] }
type Place = { x: number; y: number };
type Box = [number, number, number, number];
/** The circle around the target grows from 12 pixels to this one. No name enters it. */
const RING = 28;

/** The town is invented, and it is always the same one. Each house: side, half its width, height. All in degrees, all lower than what we count as hidden. */
const TOWN = (() => {
  const r = rng(77), out: { az: number; half: number; top: number; roof: boolean; lit: number[] }[] = [];
  for (let az = 0; az < 360;) {
    const half = mix(1.1, 2.8, r());
    out.push({ az: az + half, half, top: mix(1.4, 5.6, r() ** 1.7), roof: r() < 0.55, lit: [r(), r(), r()] });
    az += 2 * half + (r() < 0.3 ? r() * 3 : 0);
  }
  return out;
})();

export class Drawing {
  private g: Ctx;
  private base: HTMLCanvasElement;
  private w = 0;
  private h = 0;
  private twinkle: { x: number; y: number; r: number; at: number }[] = [];
  private goal: Place | null = null;
  constructor(private canvas: HTMLCanvasElement) {
    this.g = canvas.getContext('2d')!;
    this.base = document.createElement('canvas');
  }

  /** Measures the canvas again. True when it changed. */
  size(): boolean {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight, k = Math.min(2, devicePixelRatio || 1);
    if (!w || (w === this.w && h === this.h)) return false;
    [this.w, this.h] = [w, h];
    for (const c of [this.canvas, this.base]) (c.width = Math.round(w * k)), (c.height = Math.round(h * k)), c.getContext('2d')!.setTransform(k, 0, 0, k, 0, 0);
    return true;
  }

  /** How many degrees one pixel is, in the middle of the horizon. */
  get degrees(): number {
    return 57.3 / this.scale(78).S;
  }
  private scale(top: number) {
    const tilt = (top - 9) / 2, S = this.h / (4 * Math.tan(((top + 9) / 4) * DEG));
    return { tilt, S };
  }

  /** Everything that stands still. `face`: the side that the person looks to, in degrees. */
  paint({ sky, here, stars, figures }: Scene, face: number, lang: Lang): void {
    const g = this.base.getContext('2d') as Ctx, { w, h } = this, t = sky.target;
    const { tilt, S } = this.scale(Math.max(78, Math.min(90, (t?.alt ?? 0) + 10)));
    const put = (alt: number, az: number): Place & { front: number } => {
      const a = alt * DEG, d = (az - face) * DEG, o = tilt * DEG, c = Math.sin(o) * Math.sin(a) + Math.cos(o) * Math.cos(a) * Math.cos(d), k = 2 / Math.max(0.05, 1 + c);
      return { x: w / 2 + S * k * Math.cos(a) * Math.sin(d), y: h / 2 - S * k * (Math.cos(o) * Math.sin(a) - Math.sin(o) * Math.cos(a) * Math.cos(d)), front: c };
    };
    const onScreen = (p: Place & { front: number }, m = 0) => p.front > -0.3 && p.x > -m && p.x < w + m && p.y > -m && p.y < h + m;
    const dusk = smooth(-12, -5, sky.sunAt.alt), dark = 1 - smooth(-10, -5, sky.sunAt.alt), day = smooth(-6, 3, sky.sunAt.alt);

    const air = g.createLinearGradient(0, 0, 0, h * 0.93);
    const tint = (a: number[], b: number[], c: number[]) => `rgb(${a.map((v, i) => Math.round(mix(mix(v, b[i]!, dusk), c[i]!, day))).join(',')})`;
    air.addColorStop(0, tint([10, 9, 26], [38, 44, 92], [92, 128, 178]));
    air.addColorStop(0.62, tint([27, 23, 52], [92, 84, 132], [168, 180, 198]));
    air.addColorStop(1, tint([58, 43, 70], [214, 150, 128], [240, 206, 160]));
    g.fillStyle = air;
    g.fillRect(0, 0, w, h);
    if (sky.sunAt.alt > -18) {
      const p = put(0, sky.sunAt.az);
      if (p.front > -0.2) glow(g, p.x, p.y, S * 0.9, '255,170,110', 0.5 * smooth(-18, -4, sky.sunAt.alt));
      if (sky.sunAt.alt > -0.8) dot(g, p.x, put(sky.sunAt.alt, sky.sunAt.az).y, S * 0.05, '#fff4d6');
    }

    // The figures, under the stars
    g.lineCap = 'round';
    g.lineWidth = 1.2;
    g.strokeStyle = `rgba(174,188,255,${0.42 * dark})`;
    const words: { x: number; y: number; text: string; size: number; color: string; weight: number; pad: number; must?: boolean; free?: boolean }[] = [];
    for (const f of figures) {
      if (sky.sunAt.alt > DARKER) break; // the words name them only when it is dark
      g.beginPath();
      for (const l of f.lines) for (let i = 0; i + 3 < l.length; i += 2) {
        const a = put(...as(up(l[i]! / 10, l[i + 1]! / 10, sky.when, here))), b = put(...as(up(l[i + 2]! / 10, l[i + 3]! / 10, sky.when, here)));
        if (a.front < 0 || b.front < 0 || (!onScreen(a, 60) && !onScreen(b, 60))) continue;
        const n = Math.hypot(b.x - a.x, b.y - a.y), q = 5 / Math.max(11, n);
        g.moveTo(mix(a.x, b.x, q), mix(a.y, b.y, q));
        g.lineTo(mix(b.x, a.x, q), mix(b.y, a.y, q));
      }
      g.stroke();
      const m = middle(f, sky.when, here), p = m && put(m.alt, m.az);
      if (p && onScreen(p, -24)) words.push({ x: p.x, y: p.y, text: f.name[lang].toUpperCase(), size: 12.5, color: '#aebcff', weight: 700, pad: 0, free: true });
    }

    this.twinkle = [];
    const taken: Box[] = [[0, 0, Math.min(w * 0.62, 250), 34]], // the label of the drawing
       big = clamp(S / 300, 0.95, 1.4);
    for (const [ra, dec, mag, name] of stars) {
      const o = up(ra, dec, sky.when, here);
      if (o.alt < 0) continue;
      const p = put(o.alt, o.az), seen = clamp((dark - (mag + 1.5) / 8) * 3);
      if (!onScreen(p) || !seen) continue;
      const r = big * clamp(3.1 - 0.52 * mag, 0.55, 4);
      g.globalAlpha = seen * clamp(1.15 - mag * 0.13, 0.5, 1);
      if (mag < 1.7) glow(g, p.x, p.y, r * 4, '255,246,230', 0.35);
      dot(g, p.x, p.y, r, '#fff6e6');
      g.globalAlpha = 1;
      if (mag < 2.6) this.twinkle.push({ x: p.x, y: p.y, r, at: ra });
      if (name && mag < 1.3 && canSee('star', o.alt, sky.sunAt.alt)) words.push({ x: p.x, y: p.y, text: name, size: 14, color: '#fff6e6', weight: 500, pad: t?.name === name ? RING + 4 : r + 7, must: t?.name === name });
    }

    this.goal = null;
    if (t) {
      const p = put(t.alt, t.az);
      if (onScreen(p, -8)) this.goal = p;
    }
    for (const b of bodies(sky.when, here)) {
      if (!canSee(b.body, b.alt, sky.sunAt.alt)) continue;
      const p = put(b.alt, b.az);
      if (!onScreen(p, 10)) continue;
      const r = b.body === 'moon' ? big * 14 : big * clamp(4.6 - 0.55 * b.mag, 3.6, 7);
      if (b.body === 'moon') moon(g, p, r, sky, put, b);
      else glow(g, p.x, p.y, r * 4.5, '255,236,200', 0.5), dot(g, p.x, p.y, r, COLOR[b.body]!);
      words.push({ x: p.x, y: p.y, text: BODY[b.body][lang], size: 17, color: b.body === 'moon' ? '#fff6e6' : '#ffd977', weight: 750, pad: t?.body === b.body ? RING + 4 : r + 8, must: true });
      taken.push([p.x - r - 2, p.y - r - 2, p.x + r + 2, p.y + r + 2]);
    }

    // The town and the ground
    g.fillStyle = '#08070d';
    g.beginPath();
    g.moveTo(-10, h + 10);
    for (let d = -100; d <= 100; d += 2) {
      const p = put(0, face + d);
      if (p.front > -0.2) g.lineTo(p.x, p.y);
    }
    g.lineTo(w + 10, h + 10);
    g.fill();
    for (const c of TOWN) {
      const mid = put(0, c.az);
      if (mid.front < 0.05 || mid.x < -60 || mid.x > w + 60) continue;
      const at = (alt: number, az: number) => put(alt, c.az + az), poly = (all: Place[]) => (g.beginPath(), all.forEach((q) => g.lineTo(q.x, q.y)), g.fill());
      g.fillStyle = '#08070d';
      poly([at(-3, -c.half), at(c.top, -c.half), ...(c.roof ? [at(c.top + 1.3, 0)] : []), at(c.top, c.half), at(-3, c.half)]);
      g.fillStyle = 'rgba(255,205,130,.8)';
      c.lit.forEach((v, i) => {
        const x = (i - 1) * c.half * 0.55, y = c.top * 0.55;
        if (v < 0.3 && c.top > 1.8 && day < 0.5) poly([at(y - 0.35, x - 0.25), at(y + 0.35, x - 0.25), at(y + 0.35, x + 0.25), at(y - 0.35, x + 0.25)]);
      });
    }

    // The names. A name that does not fit is left out, and the list under the drawing has it
    g.textBaseline = 'middle';
    const box = (x: number, y: number, a: number, b: number): Box => [x, y - b / 2, x + a, y + b / 2];
    const apart = (b: Box) => (o: Box) => b[2] < o[0] || b[0] > o[2] || b[3] < o[1] || b[1] > o[3];
    const out = RING + 3, ring: Box | null = this.goal && [this.goal.x - out, this.goal.y - out, this.goal.x + out, this.goal.y + out]; // 3: the accents
    const free = (b: Box) => b[0] > 4 && b[2] < w - 4 && b[1] > 4 && b[3] < h * 0.93 && taken.every(apart(b));
    for (let k = 0; k < 8; k++) {
      const p = put(-4.6, k * 45);
      if (p.front < 0.05 || p.x < -20 || p.x > w + 20) continue;
      const main = k % 2 === 0, text = side(k * 45)[lang];
      g.font = `${main ? 750 : 500} ${main ? 16 : 13}px ${FONT}`;
      g.textAlign = 'center';
      g.fillStyle = main ? '#fff6e6' : '#b9aeb8';
      const half = g.measureText(text).width / 2;
      if (p.x - half > 2 && p.x + half < w - 2) g.fillText(main ? text[0]!.toUpperCase() + text.slice(1) : text, p.x, Math.min(p.y, h - 12));
    }
    g.textAlign = 'left';
    g.lineJoin = 'round';
    for (const n of words.sort((a, b) => Number(b.pad > RING) - Number(a.pad > RING) || Number(!!b.must) - Number(!!a.must) || Number(!!a.free) - Number(!!b.free) || b.size - a.size)) {
      g.font = `${n.weight} ${n.size}px ${FONT}`;
      g.letterSpacing = n.free ? '1.5px' : '0px';
      const a = g.measureText(n.text).width, b = n.size * 1.25;
      const spots: Box[] = n.free ? [0, -22, 22, -44, 44].map((dy) => box(n.x - a / 2, n.y + dy, a, b)) : [box(n.x + n.pad, n.y, a, b), box(n.x - n.pad - a, n.y, a, b), box(n.x - a / 2, n.y + n.pad + b / 2, a, b), box(n.x - a / 2, n.y - n.pad - b / 2, a, b)];
      const spot = spots.find((b) => free(b) && (!ring || apart(b)(ring)));
      if (!spot) continue;
      taken.push([spot[0] - 3, spot[1], spot[2] + 3, spot[3]]);
      g.strokeStyle = 'rgba(14,11,28,.75)';
      g.lineWidth = 4;
      g.strokeText(n.text, spot[0], spot[1] + b / 2);
      g.fillStyle = n.color;
      g.fillText(n.text, spot[0], spot[1] + b / 2);
    }
    g.letterSpacing = '0px';
  }

  /** One frame. `t` in seconds; `out`: how much of the night has come, from 0 to 1. */
  frame(t: number, out: number, still: boolean): void {
    const { g, w, h } = this;
    g.clearRect(0, 0, w, h);
    g.drawImage(this.base, 0, 0, w, h);
    if (!still) for (const s of this.twinkle) {
      const v = Math.sin(t * 2.1 + s.at * 7.3) * Math.sin(t * 1.3 + s.at * 3.1);
      if (v > 0.25) glow(g, s.x, s.y, s.r * 5, '255,246,230', (v - 0.25) * 0.5);
    }
    if (this.goal) {
      const beat = still ? 0.4 : (t * 0.45) % 1;
      g.strokeStyle = `rgba(255,217,119,${still ? 0.9 : 0.95 * (1 - beat)})`;
      g.lineWidth = 2;
      g.beginPath();
      g.arc(this.goal.x, this.goal.y, 12 + beat * (RING - 12), 0, TAU);
      g.stroke();
    }
    if (out < 1) {
      // The light of the day goes away from the top to the horizon
      const day = g.createLinearGradient(0, 0, 0, h);
      day.addColorStop(0, `rgba(211,213,207,${clamp(1 - out * 1.9)})`);
      day.addColorStop(1, `rgba(240,214,190,${clamp(1.5 - out * 1.5)})`);
      g.fillStyle = day;
      g.fillRect(0, 0, w, h);
    }
  }
}

const as = (p: { alt: number; az: number }): [number, number] => [p.alt, p.az];

/** The Moon, bigger than it looks, with its real phase. The lit side points to the Sun, so it is turned as the person sees it, in the north and in the south. */
function moon(g: Ctx, p: Place, r: number, sky: Tonight, put: (alt: number, az: number) => Place, m: { alt: number; az: number }): void {
  const a = m.alt * DEG, s = sky.sunAt.alt * DEG, d = (sky.sunAt.az - m.az) * DEG;
  const right = Math.sin(d) * Math.cos(s), above = Math.cos(a) * Math.sin(s) - Math.sin(a) * Math.cos(s) * Math.cos(d);
  const n = put(m.alt + 0.5, m.az), upward = Math.atan2(n.y - p.y, n.x - p.x);
  glow(g, p.x, p.y, r * 5, '255,240,214', 0.16 + 0.4 * sky.lit);
  dot(g, p.x, p.y, r, '#3b3548');
  g.save();
  g.translate(p.x, p.y);
  g.rotate(upward + Math.atan2(right, above));
  g.fillStyle = '#fff3dc';
  g.beginPath();
  g.arc(0, 0, r, -Math.PI / 2, Math.PI / 2);
  g.ellipse(0, 0, Math.abs(1 - 2 * sky.lit) * r, r, 0, Math.PI / 2, -Math.PI / 2, sky.lit < 0.5);
  g.fill();
  g.restore();
}
