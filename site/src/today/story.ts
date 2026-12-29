/** The daily stories as HTML. The same words on the home page, written at build time, and on the page of past days, written by the browser. */
import { both, esc, shareHtml, type Link } from '../shared/blocks.ts';
import type { Seal, Text } from '../shared/types';
import type { Night } from './night';

export interface Photo {
  when: 'before' | 'after' | 'now';
  /** When the photo was taken: a year, a month or a day. */
  date: string;
  file: string;
  w: number;
  h: number;
  phrase: Text;
  alt: Text;
  source: { name: string; url: string; credit: string };
  /** Black stars on white glass. The page lays it on its own glass, so that it does not dazzle. */
  plate?: true;
  /** Drawn or simulated. */
  drawn?: true;
  /** It left the shelf to make room. The words and the link stay. */
  gone?: true;
}
export interface Story {
  day: string;
  project: Project;
  /** The folder of a story of the archive. */
  name?: string;
  /** The picture that goes with the link, drawn by the robot: `daily/share/<this>.pt.jpg`. */
  share?: string | null;
  /** `archive`: nothing new that day, and the page says so. */
  kind: 'new' | 'archive';
  /** `lead`: a machine saw something and nobody has checked it. */
  /** The photo that opens the page and goes with the link. Without it, the one of the middle. */
  cover?: Photo['when'];
  label: 'story' | 'lead';
  /** The file in `claims/`, when the story tells one of our findings, and its seal. */
  claim?: string;
  seal?: Exclude<Seal, 'known'> | 'corrected';
  photos: [Photo, Photo, Photo];
  question: Text;
  how: Text[];
}
export interface Day {
  day: string;
  stories: Story[];
  /** The night whose photos opened on that day. */
  night?: Night | null;
}
export interface DailyIndex {
  /** The last time the robot read a source, in UTC. */
  last: string | null;
  /** Newest first. */
  days: string[];
}

export const PROJECT = {
  planets: { en: 'Planets', pt: 'Planetas' },
  witness: { en: 'Witness', pt: 'Testemunha' },
  stars: { en: 'Stars', pt: 'Estrelas' },
  asteroids: { en: 'Asteroids', pt: 'Asteroides' },
  worlds: { en: 'Worlds', pt: 'Mundos' },
} as const satisfies Record<string, Text>;
export type Project = keyof typeof PROJECT;
export const PROJECTS = Object.keys(PROJECT) as Project[];

export { both, esc };
/** The picture of a link, for the page that has the folder of the robot at `base`. */
export const pictureOf = (share: string | null | undefined, base = '/daily/') => (share ? `${base}share/${share}.*.jpg` : null);
/** The address of a story, its own, so that the link shows its photo: `/stars/horse-in-the-sky/`, or `/stars/2026-12-28/` for the news of a day. */
export const linkOf = (s: Story, base?: string): Link => ({
  path: `/${s.project}/${s.kind === 'archive' && s.name ? s.name : s.day}/`,
  say: { en: `${s.question.en} See the answer:`, pt: `${s.question.pt} Veja a resposta:` },
  image: pictureOf(s.share, base),
});
/** Words that hold only on the day itself, and the ones for later. The element around them carries the day in `data-day`. */
export const dated = (today: Text, later: Text) => `<span class="is-today">${both(today)}</span><span class="not-today">${both(later)}</span>`;

const LOCALE = { en: 'en-US', pt: 'pt-BR' } as const;
const say = (date: string, how: Intl.DateTimeFormatOptions): Text => {
  const d = new Date(`${date}${'-01-01'.slice(0, 10 - date.length)}T12:00:00Z`);
  const one = (l: 'en' | 'pt') => new Intl.DateTimeFormat(LOCALE[l], { ...how, timeZone: 'UTC' }).format(d).replace('.', '');
  return { en: one('en'), pt: one('pt') };
};
/** "December 29" and "29 de dezembro". */
export const dayName = (day: string): Text => say(day, { day: 'numeric', month: 'long' });
export const dayFull = (day: string): Text => say(day, { day: 'numeric', month: 'long', year: 'numeric' });
/** What stands beside the year: nothing, a month, or a day and a month. */
const rest = (date: string): Text | null => (date.length === 4 ? null : say(date, date.length === 7 ? { month: 'long' } : { day: 'numeric', month: 'short' }));

const SEAL: Record<'archive' | 'lead' | 'corrected' | 'candidate' | 'possible-error', Text> = {
  archive: { en: 'from the archive', pt: 'do acervo' },
  lead: { en: 'automatic lead, not checked yet', pt: 'pista automática, ainda não conferida' },
  corrected: { en: 'corrected by the catalog after our notice', pt: 'corrigido pelo catálogo depois do nosso aviso' },
  candidate: { en: 'candidate', pt: 'candidato' },
  'possible-error': { en: 'possible error', pt: 'possível erro' },
};

const DRAWN: Text = { en: 'A drawing', pt: 'Desenho' };

export interface Options {
  /** Where the files are: `/daily/`. */
  base: string;
  /** The day of the page. A story of another day says its own. */
  day: string;
  /** Only the first story of a page asks for its photos at once. */
  first?: boolean;
}

/** The year, and beside it the month or the day. */
export function photoDate(p: Photo): string {
  const beside = rest(p.date);
  return `<time datetime="${p.date}"><b>${p.date.slice(0, 4)}</b>${beside ? ` <span>${both(beside)}</span>` : ''}</time>`;
}

function photo(p: Photo, i: number, { base, first }: Options): string {
  const picture = p.gone
    ? `<a class="gone" href="${esc(p.source.url)}">${both({ en: 'This photo is no longer kept here. See it at the source.', pt: 'Esta foto não fica mais guardada aqui. Veja na fonte.' })}</a>`
    : `<button class="shot" type="button" data-action="look" data-i="${i}"><img src="${base}photos/${p.file}" width="${p.w}" height="${p.h}" alt="${esc(p.alt.en)}" data-pt="${esc(p.alt.pt)}"${first ? (i ? '' : ' fetchpriority="high"') : ' loading="lazy"'} decoding="async"></button>`;
  return `<figure class="${p.when}${p.plate ? ' plate' : ''}">
      <div class="frame">${picture}${p.drawn ? `<p class="note">${both(DRAWN)}</p>` : ''}</div>
      <figcaption>${photoDate(p)}<p>${both(p.phrase)}</p></figcaption>
    </figure>`;
}

/** What nobody checked yet, and which finding of ours the story tells. */
export const sealsOf = (s: Story): Text[] => [s.label === 'lead' && SEAL.lead, s.seal && SEAL[s.seal]].filter((x): x is Text => !!x);

/** What a story has to say about itself in the page of a day. */
function tags(s: Story, day: string): string {
  const seals = [...(s.kind === 'archive' ? [SEAL.archive] : []), ...sealsOf(s)];
  const other = s.day !== day && dayName(s.day);
  if (other) seals.push({ en: `story of ${other.en}`, pt: `história de ${other.pt}` });
  return seals.map((x) => `<span class="tag">${both(x)}</span>`).join('');
}

/** A story as one small link: one photo and the question. It opens the page of its day, at the story. */
export function storyLink(s: Story, base: string, day: string): string {
  const cover = s.photos.find((x) => x.when === (s.cover ?? 'after'));
  const p = [cover, ...s.photos].find((x) => x && !x.gone);
  const picture = p && `<img src="${base}photos/${p.file}" alt="" width="112" height="112" loading="lazy" decoding="async">${p.drawn ? `<span class="note">${both(DRAWN)}</span>` : ''}`;
  return `<li><a href="/today/#${s.day}/${s.project}"><span class="thumb">${picture || ''}</span><span class="of">${both(PROJECT[s.project])}</span><b>${both(s.question)}</b>${tags(s, day)}</a></li>`;
}

/** Everything behind "How do we know?". `old` is what it says of a story that is not news. */
export const sheetHtml = (s: Story, id: string, old: Text): string => `<dialog class="how" aria-labelledby="${id}-how"><div class="sheet">
      <button class="pill close" type="button" data-action="close">${both({ en: 'Close', pt: 'Fechar' })}</button>
      <h2 id="${id}-how">${both({ en: 'How do we know?', pt: 'Como sabemos?' })}</h2>
      ${s.how.map((x) => `<p>${both(x)}</p>`).join('')}
      <p>${both(s.kind === 'new'
    ? { en: 'A program chose this story and checked the photos. No person looked at it first.', pt: 'Um programa escolheu esta história e conferiu as fotos. Nenhuma pessoa olhou antes.' }
    : old)}</p>
      <h3>${both({ en: 'The photos', pt: 'As fotos' })}</h3>
      <ul>${s.photos.map((p) => `<li><a href="${esc(p.source.url)}">${both({ en: `${p.date}: ${p.source.name}`, pt: `${p.date}: ${p.source.name}` })}</a><p class="credit" lang="en">${esc(p.source.credit)}</p></li>`).join('')}</ul>
      ${s.claim ? `<h3>${both({ en: 'Our finding', pt: 'Nosso achado' })}</h3><p><a href="https://github.com/klucilla/old-light/blob/main/claims/${esc(s.claim)}.yaml">${both({ en: 'The numbers, and how it could be wrong', pt: 'Os números, e como isto pode estar errado' })}</a></p>` : ''}
    </div></dialog>`;

export function storyHtml(s: Story, o: Options): string {
  const id = `today-${s.project}`;
  return `<article class="day-story" id="${id}" aria-labelledby="${id}-q">
    <div class="strip">${s.photos.map((p, i) => photo(p, i, o)).join('\n    ')}</div>
    <div class="ask">
      <h2 id="${id}-q">${both(s.question)}</h2>
      <p class="tags"><a href="/${s.project}/">${both(PROJECT[s.project])}</a>${tags(s, o.day)}<button class="pill" type="button" data-action="how">${both({ en: 'How do we know?', pt: 'Como sabemos?' })}</button></p>
      ${shareHtml(linkOf(s, o.base))}
    </div>
    ${sheetHtml(s, id, { en: 'Nothing new came for this project on this day. This story is from our archive.', pt: 'Nada de novo chegou para este projeto neste dia. Esta história é do nosso acervo.' })}
  </article>`;
}

/** News first, the archive last. Between equals, the pictures that need no words come first. */
export function inOrder(stories: Story[]): Story[] {
  const order: Project[] = ['worlds', 'witness', 'asteroids', 'stars', 'planets'];
  return [...stories].sort((a, b) => Number(a.kind !== 'new') - Number(b.kind !== 'new') || b.day.localeCompare(a.day) || order.indexOf(a.project) - order.indexOf(b.project));
}

/** The way to the other days. Nothing on the first day, when there are none. */
export const daysHtml = (days: { day: string; file?: string }[], base: string, title: Text): string => !days.length ? '' : `<nav class="days"><h2>${both(title)}</h2>
  <ul>${days.map(({ day, file }) => `<li><a href="/today/#${day}">${file ? `<img src="${base}photos/${file}" alt="" width="300" height="225" loading="lazy" decoding="async">` : ''}${both(dayName(day))}</a></li>`).join('')}</ul></nav>`;

/** When the robot last worked. The browser says it in the clock of the visitor, and warns when the robot stops. */
export const collectedHtml = (last: string | null): string =>
  `<p class="collected" data-last="${last ?? ''}">${last ? both({ en: `Updated on ${last.slice(0, 10)}, ${last.slice(11, 16)} UTC`, pt: `Atualizado em ${last.slice(0, 10)}, ${last.slice(11, 16)} UTC` }) : ''}</p>`;

/** The line above the stories of a day. The browser adds "Today" when it is true. */
export const headHtml = (day: string, last: string | null): string => `<header class="day-head">
    <h1 data-day="${day}"><span class="is-today">${both({ en: 'Today, ', pt: 'Hoje, ' })}</span>${both(dayName(day))}</h1>
    ${collectedHtml(last)}
  </header>`;
