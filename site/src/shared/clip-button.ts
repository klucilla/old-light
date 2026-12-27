import { getLang, onLang } from './i18n';
import type { ModuleId } from './modules';
import type { Content, SceneFactory, Text } from './types';

const contents = import.meta.glob<Content>('../scenes/*/content.json', { import: 'default' });
const IDLE: Text = { en: 'Save video', pt: 'Salvar vídeo' };
const BUSY = (k: number): Text => ({ en: `Making the video, ${k}%`, pt: `Fazendo o vídeo, ${k}%` });
const DONE: Text = { en: 'Video saved', pt: 'Vídeo salvo' };
const FAILED: Text = {
  en: 'This browser can\'t make videos. Try Chrome, Edge or Safari',
  pt: 'Este navegador não faz vídeos. Tente Chrome, Edge ou Safari',
};

/** Wires every copy of the "save video" button of a scene. */
export function initClipButton(section: HTMLElement, id: ModuleId, load: () => Promise<SceneFactory>): void {
  const buttons = [...section.querySelectorAll<HTMLButtonElement>('[data-action="clip"]')];
  let state: Text = IDLE;
  let busy = false;
  const show = (text: Text) => {
    state = text;
    for (const b of buttons) {
      b.textContent = text[getLang()];
      b.setAttribute('aria-disabled', String(busy));
    }
  };
  onLang(() => show(state));

  const save = async () => {
    if (busy) return;
    busy = true;
    show(BUSY(0));
    try {
      const [{ makeClip }, content, factory] = await Promise.all([import('./clip'), contents[`../scenes/${id}/content.json`]!(), load()]);
      const { blob, extension } = await makeClip(factory, content, getLang(), (k) => show(BUSY(Math.round(k * 100))));
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `old-light-${id}.${extension}`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 60_000);
      busy = false;
      show(DONE);
      setTimeout(() => !busy && show(IDLE), 4000);
    } catch (error) {
      console.error(error);
      busy = false;
      show(FAILED);
    }
  };
  for (const b of buttons) b.addEventListener('click', save);
}
