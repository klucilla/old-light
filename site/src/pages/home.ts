import { initLang } from '../shared/i18n';
import { initShare } from '../shared/share';
import { isModule, loadScene } from '../shared/modules';
import { mountStage, twinText, type Mounted } from '../shared/stage';
import { sky } from '../scenes/home/sky';
import { initToday } from '../today/today';

const hero = document.querySelector<HTMLElement>('.hero')!;
const layers = [hero.querySelector<HTMLElement>('.layer.old')!, twinText(hero)] as const;

/** Both versions of the name stand on the same line. */
function alignName(): void {
  const [old, fresh] = layers;
  const title = fresh.querySelector<HTMLElement>('.name')!;
  title.style.translate = '';
  title.style.translate = `0 ${baseline(old) - baseline(fresh)}px`;
}
/** Down from the top of the first screen: the line where the name stands, and the first line of the sentence. */
function room(): [number, number] {
  const { top } = hero.getBoundingClientRect();
  return [baseline(layers[0]) - top, layers[0].querySelector('h1')!.getBoundingClientRect().top - top];
}
function baseline(layer: HTMLElement): number {
  const mark = document.createElement('i');
  mark.style.cssText = 'display:inline-block;width:0;height:0';
  layer.querySelector('.name span')!.append(mark);
  const y = mark.getBoundingClientRect().bottom;
  mark.remove();
  return y;
}

initToday(document.body); // also the button of the first screen, which may say "today"

const opening = mountStage({
  section: hero,
  where: 'home',
  example: '',
  hero: true,
  load: async () => sky(room),
  onReady: alignName,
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

/** The picture of the invitation. "lazy" alone is not enough: on a slow connection Chrome asks for it before the first screen is ready. It still keeps the one of the other language away. */
const invitation = document.querySelector<HTMLElement>('.your-sky')!;
new IntersectionObserver(([seen], me) => {
  if (!seen!.isIntersecting) return;
  me.disconnect();
  for (const img of invitation.querySelectorAll('img')) img.src = img.dataset.src!;
}, { rootMargin: '600px' }).observe(invitation);
initLang();
initShare();
