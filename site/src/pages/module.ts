import { initClipButton } from '../shared/clip-button';
import { initLang } from '../shared/i18n';
import { isModule, loadScene, type ModuleId } from '../shared/modules';
import { initParade, type Slide } from '../shared/parade';
import { mountStage, twinText } from '../shared/stage';

const factoryOf = (id: ModuleId) => async () => (await loadScene[id]()).default;
const sceneOf = (el: HTMLElement) => {
  const { scene, example } = el.dataset;
  if (!isModule(scene) || !example) throw new Error(`Unknown scene: ${scene} ${example}`);
  return { id: scene, example, load: factoryOf(scene) };
};

const slides = [...document.querySelectorAll<HTMLElement>('.ex')].map((section): Slide => {
  const { id, example, load } = sceneOf(section);
  twinText(section);
  initClipButton(section, id, example, load);

  const how = section.querySelector<HTMLDialogElement>('dialog')!;
  for (const b of section.querySelectorAll('[data-action="how"]')) b.addEventListener('click', () => how.showModal());
  how.addEventListener('click', (e) => {
    if (e.target === how || (e.target as Element).closest('[data-action="close"]')) how.close(); // the backdrop counts as the dialog itself
  });
  return { section, seconds: Number(section.dataset.seconds), scene: mountStage({ section, where: 'page', example, load }) };
});

const end = document.querySelector<HTMLElement>('.end')!;
const next = end.querySelector<HTMLElement>('.card')!;
const invitation = mountStage({ section: next, where: 'home', ...sceneOf(next) });
slides.push({ section: end, seconds: 10, near: () => void invitation.wake() });

initParade(document.querySelector<HTMLElement>('.parade')!, slides);
initLang();
