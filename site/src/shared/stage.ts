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
  load: () => Promise<SceneFactory>;
  /** The hero keeps the band where the visitor leaves it. */
  hero?: boolean;
  onReady?: (stage: Stage, scene: SceneInstance) => void;
}

const mounted = new Set<(now: number) => void>();
let running = false;
function loop(now: number): void {
  running = !reduced.matches;
  if (!running) return;
  for (const tick of mounted) tick(now / 1000);
  requestAnimationFrame(loop);
}
function start(): void {
  if (running || reduced.matches) return;
  running = true;
  requestAnimationFrame(loop);
}
reduced.addEventListener('change', start);

export function mountStage({ section, where, load, hero = false, onReady }: MountOptions): void {
  const area = section.querySelector<HTMLElement>('.stage')!;
  const c = area.querySelector('canvas') ?? area.appendChild(makeCanvas(1, 1));
  const g = context(c);
  const glass = hexToRgb(getComputedStyle(section).getPropertyValue('--glass').trim());

  let factory: SceneFactory | undefined;
  let scene: SceneInstance | undefined;
  let stage: Stage | undefined;
  let build = 0;
  let t0: number | undefined;
  let t = 0;
  let near = false;
  let seen = false;

  const paint = () => {
    band.publish();
    if (!scene || !stage) return;
    const x = band.p * stage.w;
    g.setTransform(stage.dpr, 0, 0, stage.dpr, 0, 0);
    drawFrame(g, scene, stage, { t, p: band.p, x });
    beam(g, x, stage.h);
  };
  const band = new LightBand(area, section, paint);
  band.label(pick(BAND_LABEL));

  const make = async () => {
    const w = area.clientWidth, h = area.clientHeight;
    if (!near || !w || !h) return;
    const mine = ++build;
    const wide = w >= 760;
    const next: Stage = {
      w, h, wide, glass, where,
      dpr: Math.min(devicePixelRatio || 1, 2),
      cx: hero ? 0.5 : wide ? 0.705 : 0.5,
      lang: getLang(),
      still: reduced.matches,
    };
    try {
      factory ??= (await Promise.all([load(), fontsReady()]))[0];
      const made = await factory(next);
      if (mine !== build) return made.dispose?.(); // a newer build is on its way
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
      section.dataset.ready = 'error';
      console.error('This scene could not start', error);
    }
  };

  mounted.add((now) => {
    if (!scene || !stage || !seen) return;
    t0 ??= now;
    t = now - t0;
    if (!band.held && !band.paused) {
      const auto = scene.path?.(t) ?? sway(t, stage.cx, stage.wide);
      const idle = now - band.touched;
      if (idle === Infinity) band.p = auto;
      else if (!hero && idle > 4) band.p += (auto - band.p) * (idle > 5.5 ? 1 : 0.07); // eases back after the visitor lets go
    }
    paint();
  });

  let wait: ReturnType<typeof setTimeout> | undefined;
  const remake = () => {
    clearTimeout(wait);
    wait = setTimeout(make, scene ? 120 : 0);
  };
  new ResizeObserver(remake).observe(area);
  new IntersectionObserver(([e]) => (seen = !!e?.isIntersecting), { rootMargin: '80px' }).observe(section);
  const approach = new IntersectionObserver(
    ([e]) => {
      if (!e?.isIntersecting) return;
      near = true;
      approach.disconnect();
      remake();
    },
    { rootMargin: '600px' },
  );
  approach.observe(section);
  reduced.addEventListener('change', remake);
  onLang(() => {
    band.label(pick(BAND_LABEL));
    remake();
  });
}

/** The text of a scene exists twice, once for each side. The band decides which one shows. */
export function twinText(section: HTMLElement): HTMLElement {
  const old = section.querySelector<HTMLElement>('.layer.old')!;
  const twin = old.cloneNode(true) as HTMLElement;
  twin.classList.replace('old', 'new');
  twin.setAttribute('aria-hidden', 'true');
  for (const el of twin.querySelectorAll<HTMLElement>('a,button')) el.tabIndex = -1;
  section.append(twin);
  return twin;
}
