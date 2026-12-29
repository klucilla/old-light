/** When the robot last looked at its sources, in hours, and the news that arrive while the page is open. */
import { dayInBrasilia } from '../today/deck';
import type { Text } from './types';

const MINUTE = 60_000, HOUR = 60 * MINUTE;
/** How long the robot may be silent before the page says so. */
const PATIENCE = 36 * HOUR;
/** How often an open page asks. */
const EVERY = 10 * MINUTE;
/** What the site was built with. It says what can be read here now. */
const HERE = `${import.meta.env.BASE_URL}daily/index.json`;
/** What the robot wrote last, a few hours ahead of the site when it found nothing new. Only the real site asks for it. */
const ROBOT = location.hostname === 'oldlight.refute.science' ? 'https://raw.githubusercontent.com/klucilla/old-light/daily/index.json' : null;

/** Worked out in the page, and not when the site is built: if the robot stops, nobody builds the site again. */
export function collectedWords(last: string, now: Date): { late: boolean; text: Text } {
  const then = new Date(last), gone = Math.max(0, now.getTime() - then.getTime());
  if (gone > PATIENCE) {
    const say = (locale: string) => new Intl.DateTimeFormat(locale, { day: 'numeric', month: 'long', hour: 'numeric', minute: '2-digit' }).format(then);
    return { late: true, text: { en: `The robot has brought nothing since ${say('en-US')}.`, pt: `O robô não traz nada desde ${say('pt-BR')}.` } };
  }
  const minutes = Math.floor(gone / MINUTE), hours = Math.floor(gone / HOUR);
  const at = (locale: string) => new Intl.DateTimeFormat(locale, { hour: 'numeric', minute: '2-digit' }).format(then);
  const [n, en, pt] = hours ? [hours, 'hour', 'hora'] : [minutes, 'minute', 'minuto'];
  const s = n === 1 ? '' : 's';
  return {
    late: false,
    text: minutes < 1
      ? { en: 'Updated just now.', pt: 'Atualizado agora mesmo.' }
      : { en: `Updated ${n} ${en}${s} ago, at ${at('en-US')}.`, pt: `Atualizado há ${n} ${pt}${s}, às ${at('pt-BR')}.` },
  };
}

/** The last time that anybody told this page about. */
let latest = '';
/** Writes the time in the page. Call it again after the page writes another title. */
export function tellTime(): void {
  for (const p of document.querySelectorAll<HTMLElement>('.collected')) {
    const last = [p.dataset.last ?? '', latest].sort().at(-1);
    if (!last) continue;
    const { late, text } = collectedWords(last, new Date());
    p.classList.toggle('late', late);
    for (const l of ['en', 'pt'] as const) p.querySelector(`[data-l="${l}"]`)!.textContent = text[l];
  }
}

interface Index {
  last: string | null;
  days?: string[];
  /** The last day with news in each project. */
  news?: Record<string, string>;
}
const ask = async (url: string): Promise<Index | null> => {
  try {
    const answer = await fetch(url, { cache: 'no-cache' });
    return answer.ok ? ((await answer.json()) as Index) : null;
  } catch {
    return null; // without a connection the page goes on with what it has
  }
};

/** What would be new for who has this page open. Everything in the pages of the day, and one project in its own page. */
export const newsOf = (index: Index, project?: string): string =>
  project ? (index.news?.[project] ?? '') : JSON.stringify([index.days?.[0] ?? '', Object.entries(index.news ?? {}).sort()]);

function announce(text: Text, label: Text, go: () => void): void {
  document.querySelector('.fresh')?.remove();
  const box = document.createElement('div');
  box.className = 'fresh';
  box.role = 'status';
  const two = (t: Text) => `<span data-l="en">${t.en}</span><span data-l="pt" lang="pt-BR">${t.pt}</span>`;
  box.innerHTML = `<p>${two(text)}</p><button class="pill main" type="button">${two(label)}</button><button class="x" type="button"><span class="vh">${two({ en: 'Close', pt: 'Fechar' })}</span><span aria-hidden="true">×</span></button>`;
  const [yes, no] = box.querySelectorAll('button');
  yes!.addEventListener('click', go);
  no!.addEventListener('click', () => box.remove());
  document.body.append(box);
}

/** Keeps the time under the title right, and says when something new has arrived. `project` is the page of a project. */
export function initFresh(project?: string): void {
  tellTime();
  setInterval(tellTime, MINUTE);
  let day = dayInBrasilia(new Date()), known: string | undefined, asked = 0;
  const look = async () => {
    if (document.hidden || Date.now() - asked < EVERY / 2) return;
    asked = Date.now();
    const [here, robot] = await Promise.all([ask(HERE), ROBOT ? ask(ROBOT) : null]);
    latest = [latest, here?.last ?? '', robot?.last ?? ''].sort().at(-1)!;
    tellTime();
    if (!here) return;
    const now = newsOf(here, project);
    const path = project ? `${import.meta.env.BASE_URL}${project}/` : location.pathname;
    const open = (hash: string) => {
      history.replaceState(null, '', path + hash);
      location.reload();
    };
    const turned = dayInBrasilia(new Date()) !== day;
    if (known !== undefined && now !== known)
      announce({ en: 'Something new has just arrived.', pt: 'Acabou de chegar uma novidade.' }, { en: 'See it', pt: 'Ver' }, () => open(project ? `#${now}` : ''));
    else if (project && turned)
      announce({ en: 'A new day, a new story.', pt: 'Virou o dia: tem história nova.' }, { en: 'See it', pt: 'Ver' }, () => open(''));
    known = now;
    day = dayInBrasilia(new Date()); // said once: who closes the notice is not asked again
  };
  // After the first screen: this is never in a hurry
  setTimeout(() => void look(), 3000);
  setInterval(() => void look(), EVERY);
  document.addEventListener('visibilitychange', () => void look());
}
