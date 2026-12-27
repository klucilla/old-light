/** The compass under the photo: the arrow points where the asteroid goes, and its length is the speed. */
import type { Lang } from '../../shared/types';
import type { Known } from './night';

/** Pixels per hour at the edge. One pixel is about one arcsecond. */
export const FASTEST = 50;
const MAGNET = 2.2;
const ARCSECONDS = 1.0125;

type Aim = Pick<Known, 'vx' | 'vy'>;
export interface Choice {
  /** When the visitor last moved the arrow, in seconds. */
  at: number;
  vx: number;
  vy: number;
}
const LABEL = { en: 'Direction and speed of the asteroid', pt: 'Direção e velocidade do asteroide' };
const VALUE = {
  en: (a: number, v: number) => `${a} degrees, ${v} arcseconds per hour`,
  pt: (a: number, v: number) => `${a} graus, ${v} segundos de arco por hora`,
};

/** Near a known asteroid the arrow clicks into place: the right speed is one pixel wide on a phone. */
export function magnet(vx: number, vy: number, targets: Aim[]): [number, number] {
  const off = (o: Aim) => Math.hypot(o.vx - vx, o.vy - vy), near = targets.filter((o) => off(o) < MAGNET).sort((a, b) => off(a) - off(b))[0];
  return near ? [near.vx, near.vy] : [vx, vy];
}

/**
 * Under reduced motion the stage only paints when the light band moves, and it offers no other way to ask.
 * So the band takes one step and comes straight back.
 */
export function repaint(): void {
  const grip = document.querySelector('.solo .grip');
  const keys = Number(grip?.getAttribute('aria-valuenow')) < 50 ? ['ArrowRight', 'ArrowLeft'] : ['ArrowLeft', 'ArrowRight'];
  for (const key of keys) grip?.dispatchEvent(new KeyboardEvent('keydown', { key }));
}

export function dialControl(o: { x: number; y: number; d: number; lang: Lang; choice: Choice; targets: Aim[]; shown: () => [number, number]; changed: () => void }): HTMLElement {
  const { choice } = o, el = document.createElement('div');
  // Above the text, which covers the stage, and clear of the light band
  el.style.cssText = `position:absolute;z-index:2;left:${o.x - o.d / 2}px;top:${o.y - o.d / 2}px;width:${o.d}px;height:${o.d}px;border-radius:50%;cursor:grab;touch-action:none`;
  el.className = 'dial';
  el.tabIndex = 0;
  el.setAttribute('role', 'slider');
  el.setAttribute('aria-label', LABEL[o.lang]);
  el.setAttribute('aria-valuemin', '0');
  el.setAttribute('aria-valuemax', '359');
  const tell = () => {
    const a = Math.round((Math.atan2(-choice.vy, choice.vx) * 180) / Math.PI + 360) % 360;
    el.setAttribute('aria-valuenow', String(a));
    el.setAttribute('aria-valuetext', VALUE[o.lang](a, Math.round(Math.hypot(choice.vx, choice.vy) * ARCSECONDS)));
  };
  const set = (vx: number, vy: number, pull: boolean) => {
    const v = Math.hypot(vx, vy), limit = v > FASTEST ? FASTEST / v : 1;
    [choice.vx, choice.vy] = pull ? magnet(vx * limit, vy * limit, o.targets) : [vx * limit, vy * limit];
    choice.at = performance.now() / 1000;
    tell();
    o.changed();
  };
  const follow = (e: PointerEvent) => {
    const b = el.getBoundingClientRect(), r = b.width / 2 - 3;
    set(((e.clientX - b.left - b.width / 2) / r) * FASTEST, ((e.clientY - b.top - b.height / 2) / r) * FASTEST, true);
  };
  let held = false;
  el.addEventListener('pointerdown', (e) => {
    if (e.button) return;
    e.stopPropagation(); // the light band listens on the whole stage
    held = true;
    el.setPointerCapture(e.pointerId);
    follow(e);
  });
  el.addEventListener('pointermove', (e) => held && follow(e));
  for (const end of ['pointerup', 'pointercancel'] as const) el.addEventListener(end, () => (held = false));
  el.addEventListener('keydown', (e) => {
    const turn = { ArrowLeft: -3, ArrowRight: 3 }[e.key], faster = { ArrowUp: 1, ArrowDown: -1 }[e.key];
    if (turn === undefined && faster === undefined) return;
    e.preventDefault();
    const [vx, vy] = o.shown(); // go on from the arrow on screen, also when the scene was moving it
    const v = Math.max(0.01, Math.hypot(vx, vy) + (faster ?? 0)), a = Math.atan2(vy, vx) + ((turn ?? 0) * Math.PI) / 180;
    set(v * Math.cos(a), v * Math.sin(a), false);
  });
  tell();
  document.querySelector('.solo .stage')?.append(el);
  return el;
}
