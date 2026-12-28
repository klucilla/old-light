/** What moves on the daily stories: the light that sweeps the three photos, the big photo, the notes, and the clock of the robot. */
import { getLang, onLang } from '../shared/i18n';
import type { Text } from '../shared/types';
import { initNight } from './night';

const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const HOURS = 3_600_000;
/** How long the robot may be silent before the page says so. */
const PATIENCE = 36 * HOURS;

/** The words under the title. Worked out here, and not when the site is built: if the robot stops, nobody builds the site again. */
export function collectedWords(last: string, now: Date): { late: boolean; text: Text } {
  const then = new Date(last);
  const late = now.getTime() - then.getTime() > PATIENCE;
  const say = (locale: string) => new Intl.DateTimeFormat(locale, { day: 'numeric', month: 'long', hour: 'numeric', minute: '2-digit' }).format(then);
  return {
    late,
    text: late
      ? { en: `The robot has brought nothing since ${say('en-US')}.`, pt: `O robô não traz nada desde ${say('pt-BR')}.` }
      : { en: `Last collected on ${say('en-US')}.`, pt: `Última coleta: ${say('pt-BR')}.` },
  };
}
/** "Today" only when it is that day where the visitor is, or in the robot's own clock. */
export function isToday(day: string, now: Date): boolean {
  const two = (n: number) => String(n).padStart(2, '0');
  return day === now.toISOString().slice(0, 10) || day === `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

function clock(root: ParentNode): void {
  const now = new Date();
  for (const h of root.querySelectorAll<HTMLElement>('[data-day]')) h.classList.toggle('is-now', isToday(h.dataset.day!, now));
  for (const p of root.querySelectorAll<HTMLElement>('.collected')) {
    if (!p.dataset.last) continue;
    const { late, text } = collectedWords(p.dataset.last, now);
    p.classList.toggle('late', late);
    for (const l of ['en', 'pt'] as const) p.querySelector(`[data-l="${l}"]`)!.textContent = text[l];
  }
}

/** The words that screen readers hear cannot be written twice in the page, so they follow the language here. */
function speak(root: ParentNode): void {
  for (const img of root.querySelectorAll<HTMLImageElement>('img[data-pt]')) {
    img.dataset.en ??= img.alt;
    img.alt = (getLang() === 'pt' ? img.dataset.pt : img.dataset.en)!;
  }
  for (const c of root.querySelectorAll<HTMLElement>('canvas[data-pt]')) c.ariaLabel = (getLang() === 'pt' ? c.dataset.pt : c.dataset.en)!;
}

let big: HTMLDialogElement | undefined;
/** One photo in the whole screen, with its date. Left and right go through the three. */
function look(story: HTMLElement, i: number): void {
  if (!big) {
    big = document.createElement('dialog');
    big.className = 'look';
    big.innerHTML = `<div class="big"></div><button class="pill close" type="button" data-action="close"><span data-l="en">Close</span><span data-l="pt" lang="pt-BR">Fechar</span></button>`;
    document.body.append(big);
    big.addEventListener('click', (e) => {
      if ((e.target as Element).closest('[data-action="close"]')) return big!.close();
      const { left, width } = big!.getBoundingClientRect();
      big!.dispatchEvent(new CustomEvent('go', { detail: e.clientX < left + width / 3 ? -1 : 1 }));
    });
    big.addEventListener('keydown', (e) => {
      const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (step) big!.dispatchEvent(new CustomEvent('go', { detail: step }));
    });
  }
  const figures = [...story.querySelectorAll('figure')].filter((f) => f.querySelector('img'));
  let at = figures.findIndex((f) => f.querySelector<HTMLElement>('.shot')?.dataset.i === String(i));
  const show = () => {
    const f = figures[at]!, img = f.querySelector('img')!.cloneNode() as HTMLImageElement;
    img.loading = 'eager';
    big!.querySelector('.big')!.replaceChildren(img, f.querySelector('figcaption')!.cloneNode(true));
  };
  const go = (e: Event) => {
    at = (at + (e as CustomEvent<number>).detail + figures.length) % figures.length;
    show();
  };
  show();
  big.addEventListener('go', go);
  big.addEventListener('close', () => big!.removeEventListener('go', go), { once: true });
  big.showModal();
}

/** Wires the stories inside `root`. Safe to call again after the page writes other stories. */
export function initStories(root: HTMLElement): void {
  clock(root);
  speak(root);
  const eye = new IntersectionObserver(
    (all) => {
      for (const { isIntersecting, target } of all) if (isIntersecting) target.classList.add('lit'), eye.unobserve(target);
    },
    { threshold: 0.3 },
  );
  for (const story of root.querySelectorAll<HTMLElement>('.day-story')) {
    if (!reduced.matches) story.classList.add('dark');
    eye.observe(story);
  }
  // the map of the night is the last thing to load: without it, the words still tell the story
  for (const night of root.querySelectorAll<HTMLElement>('.open-night')) void initNight(night, reduced.matches).catch(() => night.classList.add('no-map'));
}
export function initToday(root: HTMLElement): void {
  initStories(root);
  onLang(() => speak(root));
  setInterval(() => clock(root), 60_000);
  root.addEventListener('click', (e) => {
    const target = e.target as Element, story = target.closest<HTMLElement>('.day-story, .open-night');
    if (!story) return;
    const how = story.querySelector<HTMLDialogElement>('dialog.how')!;
    const what = target.closest<HTMLElement>('[data-action]')?.dataset;
    if (what?.action === 'how') how.showModal();
    else if (what?.action === 'look') look(story, Number(what.i));
    else if (what?.action === 'close' || target === how) how.close();
  });
}
