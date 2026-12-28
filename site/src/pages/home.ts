import { initLang } from '../shared/i18n';
import { isModule, loadScene } from '../shared/modules';
import { mountStage, twinText, type Mounted } from '../shared/stage';
import type { Stage } from '../shared/types';
import { sky, type Sky } from '../scenes/home/sky';
import { initToday } from '../today/today';

const hero = document.querySelector<HTMLElement>('.hero')!;
const layers = [hero.querySelector<HTMLElement>('.layer.old')!, twinText(hero)] as const;

/** Puts each label next to its star, and both versions of the name on the same line. */
function placeLabels(stage: Stage, { stars }: Sky): void {
  for (const layer of layers)
    for (const a of layer.querySelectorAll<HTMLElement>('.star')) {
      const { x, y, r } = stars[Number(a.dataset.i)]!;
      const under = stage.w < 480 && a.dataset.i === '1'; // no room beside this star on a phone
      a.classList.toggle('u', under);
      a.style.left = `${under ? x : a.classList.contains('l') ? x - r - 16 : x + r + 16}px`;
      a.style.top = `${under ? y + r + 16 : y}px`;
    }
  const [old, fresh] = layers;
  const title = fresh.querySelector<HTMLElement>('.name')!;
  title.style.translate = '';
  title.style.translate = `0 ${baseline(old) - baseline(fresh)}px`;
}
function baseline(layer: HTMLElement): number {
  const mark = document.createElement('i');
  mark.style.cssText = 'display:inline-block;width:0;height:0';
  layer.querySelector('.name span')!.append(mark);
  const y = mark.getBoundingClientRect().bottom;
  mark.remove();
  return y;
}

const today = document.querySelector<HTMLElement>('.today');
if (today) initToday(today);

const opening = mountStage({
  section: hero,
  where: 'home',
  example: '',
  hero: true,
  load: async () => sky,
  onReady: (stage, scene) => placeLabels(stage, scene as Sky),
}).wake();

/** The cards come one at a time, after the sky, so that none of them slows the first screen. */
let line = opening;
const near = new IntersectionObserver(
  (all) => {
    for (const { isIntersecting, target } of all) {
      if (!isIntersecting) continue;
      near.unobserve(target);
      line = line.then(cards.get(target)!.wake);
    }
  },
  { rootMargin: '600px' },
);
const cards = new Map<Element, Mounted>();
for (const section of document.querySelectorAll<HTMLElement>('.card')) {
  const { scene: id, example = '' } = section.dataset;
  const scene = id === 'adopt' ? () => import('../scenes/adopt/card') : isModule(id) ? loadScene[id] : undefined;
  if (!scene) continue;
  cards.set(section, mountStage({ section, where: 'home', example, load: async () => (await scene()).default }));
  near.observe(section);
}
initLang();
