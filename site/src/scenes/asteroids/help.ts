/** The "help" button: only its click wakes the graphics card, and the same button stops it. */
import type { Lang } from '../../shared/types';
import { restOfNight, type Night } from './night';
import { NoCard, searchNight, type Progress, type Track } from './search';

const WORDS = {
  en: { idle: 'Help search', again: 'Search again', card: 'uses your graphics card', stop: 'Stop', none: 'No graphics card', instead: 'the page works without it', failed: 'It stopped', retry: 'tap to try again' },
  pt: { idle: 'Ajudar a procurar', again: 'Procurar de novo', card: 'usa a placa de vídeo', stop: 'Parar', none: 'Sem placa de vídeo', instead: 'a página funciona sem ela', failed: 'A busca parou', retry: 'toque para tentar de novo' },
} as const;

/** Kept when the page changes size or language, so a search goes on. */
export const help: { phase: 'idle' | 'busy' | 'done' | 'none' | 'failed'; progress?: Progress; tracks?: Track[]; stop?: AbortController } = { phase: 'idle' };
let refresh = () => {};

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

/** `right` and `top` place its corner, `changed` runs when a search begins, ends or stops. */
export function helpButton(o: { n: Night; lang: Lang; left?: number; right?: number; top: number; changed: () => void }): HTMLElement {
  const el = document.createElement('button'), words = WORDS[o.lang], big = document.createElement('span'), small = document.createElement('span');
  el.type = 'button';
  el.className = 'help';
  el.style.cssText = `position:absolute;z-index:1;top:${o.top}px;${o.left === undefined ? `right:${o.right}px` : `left:${o.left}px`};min-width:146px;height:44px;padding:0 14px;border:1px solid #1f2a55;border-radius:22px;background:#fff6e6;color:#17171c;font:600 14px/1.15 var(--modern);text-align:center;cursor:pointer`;
  small.style.cssText = 'display:block;font-size:11px;font-weight:400';
  el.append(big, small);
  let shown = '';
  const show = () => {
    const { phase, progress } = help, part = progress ? progress.done / progress.speeds.length : 0;
    big.textContent = { idle: words.idle, busy: words.stop, done: words.again, none: words.none, failed: words.failed }[phase];
    small.textContent = { idle: words.card, busy: `${Math.round(part * 100)}%`, done: words.card, none: words.instead, failed: words.retry }[phase];
    el.setAttribute('aria-disabled', String(phase === 'none'));
    if (phase !== shown) o.changed();
    shown = phase;
  };
  // The light band listens on the whole stage
  el.addEventListener('pointerdown', (e) => e.stopPropagation());
  el.addEventListener('click', () => {
    if (help.phase === 'busy') help.stop?.abort();
    else if (help.phase !== 'none') void run(o.n);
  });
  shown = help.phase;
  refresh = show;
  show();
  document.querySelector('.solo .stage')?.append(el);
  return el;
}
