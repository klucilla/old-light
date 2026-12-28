/** Puts a scene on the page: size, animation loop, light band, reduced motion and language. */
import { beam, LightBand, sway } from './band';
import { getLang, onLang, pick } from './i18n';
import { canvas as makeCanvas, context, hexToRgb } from './paint';
import { fontsReady } from './theme';
import type { Ctx, Frame, SceneFactory, SceneInstance, Stage } from './types';

export const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const BAND_LABEL = {
  en: 'Light band: old on the left, new on the right',
  pt: 'Faixa de luz: antigo à esquerda, novo à direita',
};

/** Draws one frame: old side, new side, what goes over both. The band comes after. */
export function drawFrame(g: Ctx, scene: SceneInstance, s: Stage, f: Frame): void {
  const side = (x: number, w: number, draw: () => void) => {
    if (w <= 0) return;
    g.save();
    g.beginPath();
    g.rect(x, 0, w, s.h);
    g.clip();
    draw();
    g.restore();
  };
  side(0, Math.min(f.x, s.w), () => scene.drawOld(g, f));
  side(Math.max(f.x, 0), s.w - f.x, () => scene.drawNew(g, f));
  g.save();
  scene.drawOver?.(g, f);
  g.restore();
}

export interface MountOptions {
  section: HTMLElement;
  where: 'home' | 'page';
  /** The name of the example to draw. */
  example: string;
  load: () => Promise<SceneFactory>;
  /** The hero keeps the band where the visitor leaves it. */
  hero?: boolean;
  onReady?: (stage: Stage, scene: SceneInstance) => void;
}

/** Nothing is downloaded or drawn until `wake`. */
export interface Mounted {
  readonly band: LightBand;
  /** Loads and draws the scene. Done when it is on the screen, or when it could not start. */
  wake(): Promise<void>;
  /** Lets go of the scene and its memory. `wake` brings it back. */
  sleep(): void;
}

type Tick = (now: number) => void;
const mounted = new Set<Tick>();
/** Cards on the screen. They share the time of one or two scenes, because all of them can be in view at once. */
const cards = new Set<Tick>();
const CARDS_PER_FRAME = 2;
let turn = 0;
let running = false;
function loop(now: number): void {
  running = !reduced.matches;
  if (!running) return;
  for (const tick of mounted) tick(now / 1000);
  const hand = [...cards];
  for (let k = 0; k < Math.min(CARDS_PER_FRAME, hand.length); k++) hand[turn++ % hand.length]!(now / 1000);
  requestAnimationFrame(loop);
}
function start(): void {
  if (running || reduced.matches) return;
  running = true;
  requestAnimationFrame(loop);
}
reduced.addEventListener('change', start);

export function mountStage({ section, where, example, load, hero = false, onReady }: MountOptions): Mounted {
  const area = section.querySelector<HTMLElement>('.stage')!;
  const c = area.querySelector('canvas') ?? area.appendChild(makeCanvas(1, 1));
  const g = context(c);
  const glass = hexToRgb(getComputedStyle(section).getPropertyValue('--glass').trim());
  const card = where === 'home' && !hero;

  let factory: SceneFactory | undefined;
  let scene: SceneInstance | undefined;
  let stage: Stage | undefined;
  let build = 0;
  let t0: number | undefined;
  let t = 0;
  let awake = false;

  const paint = () => {
    band.publish();
    if (!scene || !stage) return;
    const x = band.p * stage.w;
    g.setTransform(stage.dpr, 0, 0, stage.dpr, 0, 0);
    drawFrame(g, scene, stage, { t, p: band.p, x });
    beam(g, x, stage.h);
  };
  const band = new LightBand(area, section, paint, !card);
  band.label(pick(BAND_LABEL));

  /** The newest build. An older one that finds itself replaced waits for it, so that `wake` ends with the scene on the screen. */
  let latest: Promise<void> = Promise.resolve();
  const make = () => (latest = construct());
  const construct = async (): Promise<void> => {
    if (!awake || !area.clientWidth || !area.clientHeight) return;
    const mine = ++build;
    const replaced = () => (awake ? latest : undefined);
    try {
      factory ??= (await Promise.all([load(), fontsReady()]))[0];
      if (mine !== build) return replaced();
      // Measured only now: when the fonts arrive the words change height, and the picture takes what is left
      const w = area.clientWidth, h = area.clientHeight;
      if (!w || !h) return;
      const wide = !card && w >= 760; // a card has its words below, so the whole picture is free
      const next: Stage = {
        w, h, wide, glass, where, example,
        dpr: Math.min(devicePixelRatio || 1, 2),
        cx: hero ? 0.5 : wide ? 0.705 : 0.5,
        lang: getLang(),
        still: reduced.matches,
        host: card ? null : area,
        tools: card ? null : section.querySelector<HTMLElement>('.tools'),
        repaint: () => paint(),
      };
      const made = await factory(next);
      if (mine !== build) { // a newer build is on its way, or the scene went to sleep
        made.dispose?.();
        return replaced();
      }
      scene?.dispose?.();
      const first = !scene;
      scene = made;
      stage = next;
      c.width = Math.round(w * next.dpr);
      c.height = Math.round(h * next.dpr);
      if (next.still) band.p = made.rest ?? next.cx;
      else if (first) band.p = made.path?.(0) ?? sway(0, next.cx, wide);
      paint();
      section.dataset.ready = 'true';
      onReady?.(next, made);
      start();
    } catch (error) {
      if (mine !== build) return;
      section.dataset.ready = 'error';
      console.error('This scene could not start', error);
    }
  };

  const tick: Tick = (now) => {
    if (!scene || !stage) return;
    t0 ??= now;
    t = now - t0;
    if (!band.held && !band.paused) {
      const auto = scene.path?.(t) ?? sway(t, stage.cx, stage.wide);
      const idle = now - band.touched;
      if (idle === Infinity) band.p = auto;
      else if (!hero && idle > 4) band.p += (auto - band.p) * (idle > 5.5 ? 1 : 0.07); // eases back after the visitor lets go
    }
    paint();
  };
  const startOver = () => {
    t0 = undefined;
    band.reset();
  };
  new IntersectionObserver((all) => {
    const seen = all.at(-1)!.isIntersecting;
    (card ? cards : mounted)[seen ? 'add' : 'delete'](tick);
    if (!seen && !hero) startOver(); // every visit sees the scene from its beginning
  }).observe(section);

  let wait: ReturnType<typeof setTimeout> | undefined;
  const remake = () => {
    clearTimeout(wait);
    if (scene) wait = setTimeout(make, 120);
    else void make();
  };
  // The observer also speaks once at the start, when the scene may already be there with the right size
  new ResizeObserver(() => {
    if (!stage || area.clientWidth !== stage.w || area.clientHeight !== stage.h) remake();
  }).observe(area);
  reduced.addEventListener('change', remake);
  onLang(() => {
    band.label(pick(BAND_LABEL));
    remake();
  });

  return {
    band,
    wake() {
      if (awake) return Promise.resolve();
      awake = true;
      return make();
    },
    sleep() {
      if (!awake) return;
      awake = false;
      build++;
      scene?.dispose?.();
      scene = stage = undefined;
      startOver();
      c.width = c.height = 1;
      delete section.dataset.ready;
    },
  };
}

/** The text of a scene exists twice, once for each side. The band decides which one shows. */
export function twinText(section: HTMLElement): HTMLElement {
  const old = section.querySelector<HTMLElement>('.layer.old')!;
  const twin = old.cloneNode(true) as HTMLElement;
  twin.classList.replace('old', 'new');
  twin.setAttribute('aria-hidden', 'true');
  for (const el of twin.querySelectorAll<HTMLElement>('a,button')) el.tabIndex = -1;
  old.after(twin);
  return twin;
}
