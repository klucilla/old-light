/** The stories of one day: `/today/#2026-12-28`, or one of them, `/today/#2026-12-28/stars`. The newest day when the address says none. */
import { initLang } from '../shared/i18n';
import { initShare } from '../shared/share';
import { nightHtml } from './night';
import { daysHtml, headHtml, inOrder, storyHtml, type DailyIndex, type Day } from './story';
import { initStories, initToday } from './today';

const main = document.querySelector<HTMLElement>('#day')!;
const base = `${import.meta.env.BASE_URL}daily/`;
const get = async <T>(file: string): Promise<T> => {
  const answer = await fetch(base + file);
  if (!answer.ok) throw new Error(`${file}: ${answer.status}`);
  return (await answer.json()) as T;
};

/** The sky of the city is one piece that stays while the stories change. It comes after them, and they do not wait for it. */
let sky: HTMLElement | undefined;
const place = () => {
  if (sky && !sky.isConnected) main.insertBefore(sky, main.querySelector('.days'));
};
/** The home page sends people straight to it: `/today/#today-sky`. */
const wanted = () => (location.hash === '#today-sky' ? sky : undefined);

async function show(index: DailyIndex): Promise<void> {
  const [asked = '', what] = location.hash.slice(1).split('/');
  const day = index.days.includes(asked) ? asked : index.days[0]!;
  const { stories, night } = await get<Day>(`${day}.json`);
  main.innerHTML = headHtml(day, index.last)
    + inOrder(stories).map((s, i) => storyHtml(s, { base, day, first: !i })).join('')
    + (night ? nightHtml(night) : '')
    + daysHtml(index.days.filter((d) => d !== day).map((d) => ({ day: d })), base, { en: 'Other days', pt: 'Outros dias' });
  place();
  initStories(main);
  initShare(main);
  const to = what ? document.getElementById(`today-${what}`) : wanted();
  if (to) to.scrollIntoView({ behavior: 'instant' });
  else scrollTo({ top: 0, behavior: 'instant' });
}

initToday(main);
initLang();
initShare();
try {
  const index = await get<DailyIndex>('index.json');
  await show(index);
  addEventListener('hashchange', () => void show(index));
} catch {
  main.innerHTML = `<header class="day-head"><h1><span data-l="en">No stories here yet</span><span data-l="pt" lang="pt-BR">Ainda não há histórias aqui</span></h1>
  <p><a href="/"><span data-l="en">See the five projects</span><span data-l="pt" lang="pt-BR">Veja os cinco projetos</span></a></p></header>`;
}
try {
  sky = (await import('./city')).initCity();
  place();
  wanted()?.scrollIntoView({ behavior: 'instant' });
} catch {
  // Without it, the stories are still here
}
