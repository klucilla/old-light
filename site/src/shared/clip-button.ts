import { getLang, onLang } from './i18n';
import { loadExample, type ModuleId } from './modules';
import type { SceneFactory, Text } from './types';

const IDLE: Text = { en: 'Save video', pt: 'Salvar vídeo' };
const BUSY = (k: number): Text => ({ en: `Making the video, ${k}%`, pt: `Fazendo o vídeo, ${k}%` });
const DONE: Text = { en: 'Video saved', pt: 'Vídeo salvo' };
const FAILED: Text = {
  en: 'This browser can\'t make videos. Try Chrome, Edge or Safari',
  pt: 'Este navegador não faz vídeos. Tente Chrome, Edge ou Safari',
};

/** Wires the "save video" button of one example. */
export function initClipButton(section: HTMLElement, id: ModuleId, example: string, load: () => Promise<SceneFactory>): void {
  const button = section.querySelector<HTMLButtonElement>('[data-action="clip"]')!;
  let state: Text = IDLE;
  let busy = false;
  const show = (text: Text) => {
    state = text;
    button.textContent = text[getLang()];
    button.setAttribute('aria-disabled', String(busy));
  };
  onLang(() => show(state));

  const save = async () => {
    if (busy) return;
    busy = true;
    show(BUSY(0));
    try {
      const [{ makeClip }, content, factory] = await Promise.all([import('./clip'), loadExample(id, example), load()]);
      const { blob, extension } = await makeClip(factory, example, content, getLang(), (k) => show(BUSY(Math.round(k * 100))));
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `old-light-${example}.${extension}`;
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
  button.addEventListener('click', save);
}
