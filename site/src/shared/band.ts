/** The light band: the sideways gesture of the whole site. Up and down belong to the parade. It knows nothing about what is drawn. */
import { clamp } from './paint';

export const MIN = 0.02;
export const MAX = 0.98;
const STEP = 0.03;
/** How far a finger goes before we know if it moves the band or the page, in pixels. */
const SLACK = 8;

/** Where a key press takes the band, or null when the key means nothing here. */
export function keyMove(p: number, key: string): number | null {
  if (key === 'ArrowLeft') return clamp(p - STEP, MIN, MAX);
  if (key === 'ArrowRight') return clamp(p + STEP, MIN, MAX);
  if (key === 'Home') return MIN;
  if (key === 'End') return MAX;
  return null;
}

/** What a key asks for: a step to another example, a step of the light band, or nothing. */
export function keyMeaning(e: Pick<KeyboardEvent, 'key' | 'shiftKey'>): 'next' | 'previous' | 'left' | 'right' | null {
  switch (e.key) {
    case 'ArrowDown': case 'PageDown': return 'next';
    case 'ArrowUp': case 'PageUp': return 'previous';
    case ' ': return e.shiftKey ? 'previous' : 'next';
    case 'ArrowLeft': return 'left';
    case 'ArrowRight': return 'right';
    default: return null;
  }
}

/** The band's own motion when a scene has no `path`. */
export const sway = (t: number, cx: number, wide: boolean) => cx + (wide ? 0.075 : 0.13) * Math.sin(t * 0.62 + 2.4);

export class LightBand {
  /** Position from 0 to 1. */
  p = 0.5;
  /** True while a finger or the mouse holds the band. */
  held = false;
  /** True after Enter stops the automatic motion. */
  paused = false;
  /** When a person last moved the band, in seconds. */
  touched = -Infinity;
  readonly grip = document.createElement('div');

  /** Without `hands` the band only moves by itself, as on the cards of the home page. */
  constructor(
    area: HTMLElement,
    private readonly section: HTMLElement,
    private readonly moved: () => void,
    hands: boolean,
  ) {
    if (!hands) return;
    const { grip } = this;
    grip.className = 'grip';
    grip.tabIndex = 0;
    grip.setAttribute('role', 'slider');
    grip.setAttribute('aria-valuemin', '0');
    grip.setAttribute('aria-valuemax', '100');
    grip.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 7l-5 5 5 5M16 7l5 5-5 5"/></svg>';
    area.append(grip);

    const follow = (e: PointerEvent) => {
      const box = area.getBoundingClientRect();
      this.move((e.clientX - box.left) / box.width);
    };
    // A finger may be on its way up to the next example, so it only takes the band once it goes sideways, or on a tap
    let from: number | null = null;
    const take = (e: PointerEvent) => {
      from = null;
      this.held = true;
      area.setPointerCapture(e.pointerId);
      follow(e);
    };
    area.addEventListener('pointerdown', (e) => {
      if (e.button || (e.target as Element).closest('a,button')) return;
      if (e.pointerType === 'touch' && !grip.contains(e.target as Element)) from = e.clientX;
      else take(e);
    });
    area.addEventListener('pointermove', (e) => {
      if (this.held) follow(e);
      else if (from !== null && Math.abs(e.clientX - from) > SLACK) take(e);
    });
    area.addEventListener('pointerup', (e) => from !== null && follow(e));
    for (const end of ['pointerup', 'pointercancel'] as const)
      area.addEventListener(end, () => {
        from = null;
        this.held = false;
      });
    grip.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') this.paused = !this.paused;
      else if (!this.press(e.key)) return;
      e.preventDefault();
    });
  }

  /** Moves the band as a key asks. False when the key means nothing here. */
  press(key: string): boolean {
    const to = keyMove(this.p, key);
    if (to === null) return false;
    this.move(to);
    return true;
  }

  label(text: string): void {
    this.grip.setAttribute('aria-label', text);
  }

  /** Moves the band because a person asked for it. */
  move(p: number): void {
    this.p = clamp(p, MIN, MAX);
    this.touched = performance.now() / 1000;
    this.moved();
  }

  /** Forgets the visitor, so that the scene starts over with the band moving by itself. */
  reset(): void {
    this.touched = -Infinity;
    this.paused = false;
  }

  /** Tells the page where the band is, so text can change side with it. */
  publish(): void {
    this.section.style.setProperty('--p', (this.p * 100).toFixed(2));
    this.grip.setAttribute('aria-valuenow', String(Math.round(clamp(this.p) * 100)));
  }
}

/** Draws the band itself, from the top of the canvas to `h`. */
export function beam(g: CanvasRenderingContext2D, x: number, h: number): void {
  g.save();
  g.globalCompositeOperation = 'screen';
  const q = g.createLinearGradient(x - 60, 0, x + 60, 0);
  for (const [k, v] of [[0, 0], [0.28, 0.07], [0.42, 0.3], [0.5, 0.95], [0.58, 0.3], [0.72, 0.07], [1, 0]] as const)
    q.addColorStop(k, `rgba(255,238,200,${v})`);
  g.fillStyle = q;
  g.fillRect(x - 60, 0, 120, h);
  g.restore();
  g.fillStyle = '#fffdf4';
  g.fillRect(x - 1.25, 0, 2.5, h);
}
