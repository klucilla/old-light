import { initClipButton } from '../shared/clip-button';
import { initLang } from '../shared/i18n';
import { isModule, loadScene } from '../shared/modules';
import { mountStage, twinText } from '../shared/stage';

const section = document.querySelector<HTMLElement>('.solo')!;
const id = section.dataset.scene;
if (!isModule(id)) throw new Error(`Unknown scene: ${id}`);

const load = async () => (await loadScene[id]()).default;
twinText(section);
mountStage({ section, where: 'page', load });
initClipButton(section, id, load);
initLang();
