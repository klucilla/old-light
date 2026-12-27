import { initLang } from '../shared/i18n';
import { isModule, loadScene } from '../shared/modules';
import { mountStage, twinText } from '../shared/stage';
import type { Stage } from '../shared/types';
import { sky, type Sky } from '../scenes/home/sky';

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
  const title = fresh.querySelector<HTMLElement>('h1')!;
  title.style.translate = '';
  title.style.translate = `0 ${baseline(old) - baseline(fresh)}px`;
}
function baseline(layer: HTMLElement): number {
  const mark = document.createElement('i');
  mark.style.cssText = 'display:inline-block;width:0;height:0';
  layer.querySelector('h1 span')!.append(mark);
  const y = mark.getBoundingClientRect().bottom;
  mark.remove();
  return y;
}

mountStage({
  section: hero,
  where: 'home',
  hero: true,
  load: async () => sky,
  onReady: (stage, scene) => placeLabels(stage, scene as Sky),
});
for (const section of document.querySelectorAll<HTMLElement>('.m')) {
  const id = section.dataset.scene;
  if (!isModule(id)) continue;
  twinText(section);
  mountStage({ section, where: 'home', load: async () => (await loadScene[id]()).default });
}
initLang();
