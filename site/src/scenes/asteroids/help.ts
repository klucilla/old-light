/** The "help" button, inside "How do we know?": only its click wakes the graphics card. While it works, "Stop" lies on the photo. */
import type { Lang } from '../../shared/types';
import { restOfNight, type Night } from './night';
import { NoCard, searchNight, type Progress, type Track } from './search';

const WORDS = {
  en: { idle: 'Help search (uses your graphics card)', busy: 'Stop the search', done: 'Search again', none: 'No graphics card here. The page works without it', failed: 'The search stopped. Try again', stop: 'Stop' },
  pt: { idle: 'Ajudar a procurar (usa a placa de vídeo)', busy: 'Parar a busca', done: 'Procurar de novo', none: 'Sem placa de vídeo aqui. A página funciona sem ela', failed: 'A busca parou. Tentar de novo', stop: 'Parar' },
} as const;

/** Kept when the page changes size or language, so a search goes on. */
export const help: { phase: 'idle' | 'busy' | 'done' | 'none' | 'failed'; progress?: Progress; tracks?: Track[]; stop?: AbortController } = { phase: 'idle' };
/** Every button on the page. A scene can be built twice in a row, and the one thrown away may be the last to come. */
const buttons = new Set<() => void>();
const refresh = () => buttons.forEach((show) => show());

async function run(n: Night): Promise<void> {
  const stop = (help.stop = new AbortController());
  Object.assign(help, { phase: 'busy', progress: undefined, tracks: undefined });
  refresh();
  try {
    await restOfNight(n);
    const tracks = await searchNight(n, stop.signal, (progress) => {
      help.progress = progress;
      refresh();
    });
    Object.assign(help, { phase: 'done', tracks });
  } catch (error) {
    if (!stop.signal.aborted && !(error instanceof NoCard)) console.info('The search stopped', error);
    Object.assign(help, { phase: stop.signal.aborted ? 'idle' : error instanceof NoCard ? 'none' : 'failed', progress: undefined });
  }
  refresh();
}

/** `x` and `y` are the top right corner of "Stop". `changed` runs when a search begins, ends or stops. Returns what takes it all away. */
export function helpButton(o: { n: Night; lang: Lang; host: HTMLElement | null; tools: HTMLElement | null; x: number; y: number; changed: () => void }): () => void {
  const words = WORDS[o.lang], pill = document.createElement('button'), stop = document.createElement('button');
  pill.type = stop.type = 'button';
  pill.className = 'pill help';
  stop.className = 'pill help-stop';
  stop.style.cssText = `position:absolute;z-index:3;top:${o.y}px;left:${o.x}px;translate:-100% 0;min-width:128px`;
  let shown = '';
  const show = () => {
    const { phase, progress } = help;
    pill.textContent = words[phase];
    pill.setAttribute('aria-disabled', String(phase === 'none'));
    stop.textContent = `${words.stop} (${Math.round(progress ? (100 * progress.done) / progress.speeds.length : 0)}%)`;
    if (phase !== shown) {
      const focused = document.activeElement === stop;
      if (phase === 'busy') o.host?.append(stop);
      else stop.remove();
      if (focused) o.host?.querySelector<HTMLElement>('.grip')?.focus({ preventScroll: true });
      o.changed();
    }
    shown = phase;
  };
  // The light band listens on the whole stage
  stop.addEventListener('pointerdown', (e) => e.stopPropagation());
  stop.addEventListener('click', () => help.stop?.abort());
  pill.addEventListener('click', () => {
    if (help.phase === 'none') return;
    if (help.phase === 'busy') return help.stop?.abort();
    const sheet = pill.closest('dialog');
    sheet?.close();
    // When it could not search, the reason is on the button, so the sheet comes back
    void run(o.n).then(() => (help.phase === 'none' || help.phase === 'failed') && pill.isConnected && sheet?.showModal());
    stop.focus({ preventScroll: true });
  });
  shown = help.phase;
  if (shown === 'busy') o.host?.append(stop);
  buttons.add(show);
  show();
  o.tools?.append(pill);
  return () => {
    pill.remove();
    stop.remove();
    buttons.delete(show);
    // Out of sight, the card must not go on working. But a new size or language builds the scene again at once
    setTimeout(() => buttons.size || help.stop?.abort(), 1000);
  };
}
