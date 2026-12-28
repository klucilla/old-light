/** Writes the words into the HTML at build time, so every page reads before any script runs. */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { basename, dirname, resolve } from 'node:path';
import type { Plugin } from 'vite';
import { parse } from 'yaml';
import type { Example, ModuleContent, Seal, Text } from './src/shared/types';
import { nightHtml, type Night } from './src/today/night.ts';
import { both, daysHtml, esc, headHtml, inOrder, storyHtml, type DailyIndex, type Day, type Story } from './src/today/story.ts';

export const MODULES = ['planets', 'witness', 'stars', 'asteroids', 'worlds'] as const;
type Id = (typeof MODULES)[number];
const root = import.meta.dirname;
const SITE = 'https://oldlight.refute.science/';
const REPO = 'https://github.com/klucilla/old-light';

const read = (path: string) => readFileSync(resolve(root, path), 'utf8');
export const readContent = (id: Id) => JSON.parse(read(`src/scenes/${id}/content.json`)) as ModuleContent;
export const readExample = (id: Id, name: string) => JSON.parse(read(`src/scenes/${id}/examples/${name}.json`)) as Example;

export interface Claim {
  id: string;
  module: string;
  status: 'candidate' | 'possible-error' | 'withdrawn';
  /** Who confirmed it, outside this project, with a link. */
  confirmed_by?: { who: string; url: string }[];
}
export const readClaims = (): Claim[] =>
  readdirSync(resolve(root, '../claims'))
    .filter((f) => f.endsWith('.yaml') && !f.startsWith('_'))
    .map((f) => parse(read(`../claims/${f}`)) as Claim);

export interface Score {
  searched: number;
  candidates: number;
  confirmed: number;
}
/** The three numbers of a page. Only the first one is typed by hand: the other two are counted from `claims/`. */
export function score(id: Id, claims = readClaims()): Score {
  const ours = claims.filter((c) => c.module === id && c.status !== 'withdrawn');
  return { searched: readContent(id).hunt.searched, candidates: ours.length, confirmed: ours.filter((c) => c.confirmed_by?.length).length };
}

const DAILY = 'public/daily';
/** The latest story of each project. Null when the robot has brought nothing: then the home page opens with the sky, as before. */
export function readToday(): { day: string; last: string | null; stories: Story[]; night: Night | null; before: { day: string; file?: string }[] } | null {
  if (!existsSync(resolve(root, DAILY, 'index.json'))) return null;
  const { days, last } = JSON.parse(read(`${DAILY}/index.json`)) as DailyIndex;
  const all = days.slice(0, 13).map((day) => JSON.parse(read(`${DAILY}/${day}.json`)) as Day);
  if (!all.length) return null;
  const stories = MODULES.flatMap((id) => all.flatMap((d) => d.stories).find((s) => s.project === id) ?? []);
  const thumb = (d: Day) => d.stories.map((s) => s.photos[2]).find((p) => !p.gone)?.file;
  const night = existsSync(resolve(root, DAILY, 'night.json')) ? (JSON.parse(read(`${DAILY}/night.json`)) as Night) : null;
  return { day: days[0]!, last, night, stories: inOrder(stories), before: all.slice(1).map((d) => ({ day: d.day, file: thumb(d) })) };
}

const LANG = `<button class="pill lang" type="button" data-action="lang"><span data-l="en" lang="pt-BR">Português</span><span data-l="pt" lang="en">English</span></button>`;

function head(title: Text, description: string, path: string): string {
  return `<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${esc(title.en)}</title>
<meta name="description" content="${esc(description)}">
<meta property="og:title" content="${esc(title.en)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="${SITE}${path}">
<meta property="og:image" content="${SITE}og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="${SITE}${path}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#130e16">
<script>(function(d){d.dataset.titleEn=${JSON.stringify(title.en)};d.dataset.titlePt=${JSON.stringify(title.pt)};var q;try{q=new URLSearchParams(location.search).get("lang")||localStorage.getItem("old-light-lang")}catch(e){}if(/^pt/i.test(q||navigator.language||""))d.lang="pt-BR"})(document.documentElement)</script>
<link rel="stylesheet" href="/src/shared/site.css">${path && path !== 'today/' ? '' : '\n<link rel="stylesheet" href="/src/today/today.css">'}`;
}

/** What each page counts, for the sum on the home page. */
const MANY: Record<Id, Text> = {
  planets: { en: 'planets', pt: 'planetas' },
  witness: { en: 'explosions', pt: 'explosões' },
  stars: { en: 'stars', pt: 'estrelas' },
  asteroids: { en: 'pieces of sky', pt: 'pedaços de céu' },
  worlds: { en: 'strips of the Moon', pt: 'faixas da Lua' },
};
const list = (all: string[], and: string) => (all.length > 1 ? `${all.slice(0, -1).join(', ')} ${and} ${all.at(-1)}` : (all[0] ?? ''));

/** Star labels in the hero: which star of the Southern Cross opens which module. */
const STARS: { id: Id; left?: true; text: Text }[] = [
  { id: 'stars', left: true, text: { en: '130-year star', pt: 'Estrela de 130 anos' } },
  { id: 'witness', left: true, text: { en: 'The witness', pt: 'Testemunha' } },
  { id: 'planets', text: { en: 'Planet in doubt', pt: 'Planeta em dúvida' } },
  { id: 'asteroids', text: { en: 'Hidden asteroid', pt: 'Asteroide escondido' } },
  { id: 'worlds', text: { en: 'New crater', pt: 'Cratera nova' } },
];

const BRAND = '<a class="brand" href="/">Old Light</a>';
const canvas = '<canvas aria-hidden="true"></canvas>';
const SEALS: Record<Seal, Text> = {
  known: { en: 'already known', pt: 'já conhecido' },
  candidate: { en: 'candidate', pt: 'candidato' },
  'possible-error': { en: 'possible error', pt: 'possível erro' },
};

/** A card is one big link: the picture that moves, and the question. */
function card(id: Id): string {
  const c = readContent(id), example = c.examples[0]!;
  return `<a class="s card" id="${id}" href="/${id}/" data-scene="${id}" data-example="${example}" style="--glass:${readExample(id, example).glass}">
  <div class="stage">${canvas}</div>
  <h2 class="txt">${both(c.question)}</h2>
</a>`;
}

/** The door to "Adopt an asteroid". It is not a module, so it has no example of its own: the card shows the known one. */
const adoptCard = () => `<a class="s card" id="adopt" href="/adopt/" data-scene="adopt" style="--glass:#d3d5cf">
  <div class="stage">${canvas}</div>
  <h2 class="txt">${both({ en: 'Want to look for an asteroid with us?', pt: 'Quer procurar um asteroide com a gente?' })}</h2>
</a>`;

const number = (n: number): Text => ({ en: n.toLocaleString('en-US'), pt: n.toLocaleString('pt-BR') });
const ERRORS: Text = { en: 'Possible errors', pt: 'Possíveis erros' };
const CANDIDATES: Text = { en: 'Candidates', pt: 'Candidatos' };
const scoreboard = (n: Score, what: Text, found: Text): Text[] => [
  { en: `We searched ${number(n.searched).en} ${what.en}.`, pt: `Procuramos em ${number(n.searched).pt} ${what.pt}.` },
  { en: `${found.en}:\u00a0${number(n.candidates).en}.`, pt: `${found.pt}:\u00a0${number(n.candidates).pt}.` },
  { en: `Confirmed by other people:\u00a0${number(n.confirmed).en}.`, pt: `Confirmados por outras pessoas:\u00a0${number(n.confirmed).pt}.` },
];

const link = (label: Text, url: string, credit?: string) =>
  `<li><a href="${esc(url)}">${both(label)}</a>${credit ? `<p class="credit" lang="en">${esc(credit)}</p>` : ''}</li>`;

function home(): string {
  const claims = readClaims();
  const sum = MODULES.map((id) => score(id, claims)).reduce((x, y) => ({
    searched: x.searched + y.searched, candidates: x.candidates + y.candidates, confirmed: x.confirmed + y.confirmed,
  }));
  // Only what has been searched so far
  const searched = MODULES.filter((id) => readContent(id).hunt.searched).map((id) => MANY[id]);
  const total = scoreboard(
    sum,
    { en: list(searched.map((x) => x.en), 'and'), pt: list(searched.map((x) => x.pt), 'e') },
    { en: 'Candidates and possible errors', pt: 'Candidatos e possíveis erros' },
  );
  const about: Text = {
    en: 'Every scene uses original photos or measurements. When part of it is drawn, a note on the picture says so. The button "How do we know?" tells where the data comes from and how it could be wrong.',
    pt: 'Todas as cenas usam fotos ou medidas originais. Quando uma parte é desenho, um aviso na imagem diz isso. O botão "Como sabemos?" conta de onde vêm os dados e como eles podem estar errados.',
  };
  const today = readToday();
  const name = today ? 'h2' : 'h1';
  const stories = !today ? '' : `<section class="today">
  ${headHtml(today.day, today.last)}
  <div class="bar">${LANG}</div>
  ${today.stories.map((s, i) => storyHtml(s, { base: '/daily/', day: today.day, first: !i })).join('\n  ')}
  ${today.night ? nightHtml(today.night) : ''}
</section>
${today.before.length ? daysHtml(today.before.slice(0, 6), '/daily/', { en: 'The days before', pt: 'Os dias anteriores' }) : ''}
`;
  return `${stories}<header class="s hero" id="top" data-scene="home">
  <div class="layer old">
    <p class="where">${both({ en: 'Southern Cross. A drawing, with the real star positions', pt: 'Cruzeiro do Sul. Desenho, com as posições reais das estrelas' })}</p>
    ${STARS.map((s, i) => `<a class="star${s.left ? ' l' : ''}" data-i="${i}" href="/${s.id}/">${both(s.text)}</a>`).join('\n    ')}
    <${name} class="pair name"><span>Old</span> <span>Light</span></${name}>
    <p class="pair line"><span>${both({ en: 'The light is old.', pt: 'A luz é antiga.' })}</span> <span>${both({ en: 'The discovery is new.', pt: 'A descoberta é nova.' })}</span></p>
    <p class="pair hint"><span>${both({ en: 'Drag', pt: 'Arraste' })}</span> <span>${both({ en: 'the light', pt: 'a luz' })}</span></p>
  </div>
  <div class="stage">${canvas}</div>
  ${today ? '' : `<div class="bar">${LANG}</div>`}
</header>
<main>
<div class="cards">
${MODULES.map(card).join('\n')}
${adoptCard()}
</div>
<p class="total">${total.map(both).join(' ')}</p>
</main>
<footer>
  <div>
    <h2>${both({ en: 'What is real on this page', pt: 'O que é real nesta página' })}</h2>
    <p>${both(about)}</p>
    <p>${both({ en: 'What we find is a candidate or a possible error, until other people confirm it.', pt: 'O que achamos é um candidato ou um possível erro, até que outras pessoas confirmem.' })}</p>
  </div>
  <ul>
    ${link({ en: 'Code and data on GitHub', pt: 'Código e dados no GitHub' }, REPO)}
  </ul>
</footer>`;
}

/** Everything behind "How do we know?". */
function how(name: string, x: Example): string {
  const table = (t: NonNullable<Example['details']>[number]['table']) =>
    t ? `<table><thead><tr>${t.head.map((c) => `<th scope="col">${both(c)}</th>`).join('')}</tr></thead><tbody>${t.rows.map((r) => `<tr>${r.map((c) => `<td>${both(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>` : '';
  const items = (all: Text[]) => `<ul>${all.map((c) => `<li>${both(c)}</li>`).join('')}</ul>`;
  return `<dialog class="how" aria-labelledby="how-${name}">
    <div class="sheet">
      <button class="pill close" type="button" data-action="close">${both({ en: 'Close', pt: 'Fechar' })}</button>
      <h2 id="how-${name}">${both(HOW)}</h2>
      ${x.story.map((c) => `<p>${both(c)}</p>`).join('')}
      <div class="tools"><button class="pill" type="button" data-action="clip">${both({ en: 'Save video', pt: 'Salvar vídeo' })}</button></div>
      ${(x.details ?? []).map((d) => `<h3>${both(d.title)}</h3>${d.text.map((c) => `<p>${both(c)}</p>`).join('')}${table(d.table)}`).join('\n      ')}
      <h3>${both({ en: 'What is real here', pt: 'O que é real aqui' })}</h3><p>${both(x.real)}</p>
      <h3>${both({ en: 'How this could be wrong', pt: 'Como isto pode estar errado' })}</h3>${items(x.limits)}
      <h3>${both({ en: 'Sources', pt: 'Fontes' })}</h3><ul>${x.sources.map((c) => link(c.label, c.url, c.credit)).join('')}</ul>
    </div>
  </dialog>`;
}
const NEXT = `<button class="next" type="button" data-action="next"><span class="vh">${both({ en: 'Next example', pt: 'Próximo exemplo' })}</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>`;
const HOW: Text = { en: 'How do we know?', pt: 'Como sabemos?' };

function example(id: Id, name: string, i: number): string {
  const x = readExample(id, name), h = i ? 'h2' : 'h1';
  return `<section class="s ex" id="${name}" data-scene="${id}" data-example="${name}" data-seconds="${x.clipSeconds}" style="--glass:${x.glass}">
  <div class="layer old">${BRAND}<div class="txt">
    <${h}>${both(x.phrase)}</${h}>
    <div class="go"><span class="seal ${x.seal}">${both(SEALS[x.seal])}</span><button class="pill" type="button" data-action="how">${both(HOW)}</button></div>
    ${NEXT}
  </div></div>
  <div class="stage">${canvas}${x.note ? `<p class="note">${both(x.note)}</p>` : ''}</div>
  ${how(name, x)}
</section>`;
}

function modulePage(id: Id): string {
  const c = readContent(id), next = MODULES[(MODULES.indexOf(id) + 1) % MODULES.length]!;
  const found = id === 'planets' ? ERRORS : CANDIDATES; // there, "candidate" already means a planet nobody confirmed
  const nth = (i: number): Text => ({ en: `Example ${i + 1}`, pt: `Exemplo ${i + 1}` });
  return `<div class="bar">
  <button class="pill watch" type="button" data-action="watch" aria-pressed="false"><span class="off">${both({ en: 'Just watch', pt: 'Contemplar' })}</span><span class="on">${both({ en: 'Stop', pt: 'Parar' })}</span></button>
  ${LANG}
</div>
<nav class="dots">
  ${[...c.examples.map((name, i) => [name, nth(i)] as const), ['end', { en: 'Scoreboard', pt: 'Placar' }] as const].map(([name, t]) => `<a href="#${name}"><span class="vh">${both(t)}</span></a>`).join('')}
  ${NEXT}
</nav>
<main class="parade">
${c.examples.map((name, i) => example(id, name, i)).join('\n')}
<section class="end" id="end">
  ${BRAND}
  <div class="score">
    ${scoreboard(score(id), c.hunt.what, found).map((t) => `<p>${both(t)}</p>`).join('\n    ')}
    <p class="more"><a href="${REPO}/blob/main/${c.hunt.record}">${both({ en: 'Everything we searched', pt: 'Tudo o que procuramos' })}</a> <a href="${REPO}">${both({ en: 'Code and data', pt: 'Código e dados' })}</a></p>
  </div>
  ${card(next)}
</section>
</main>`;
}

/** The days before. The browser writes the stories, from the files that the robot left. */
const daysPage = () => `<div class="bar">${LANG}</div>
<main class="today" id="day"></main>`;

/** "Adopt an asteroid". Not a module: no parade, no examples and no scoreboard. Its own program fills `main`. */
const adoptPage = () => `<div class="bar">${LANG}</div>
${BRAND}
<main class="adopt"></main>`;

export function pages(): Plugin {
  let base = '/';
  return {
    name: 'old-light-pages',
    configResolved(config) {
      base = config.base;
    },
    configureServer(server) {
      server.watcher.on('change', (file) => {
        if (/scenes.*\.json$|claims.*\.yaml$/.test(file)) server.ws.send({ type: 'full-reload' });
      });
    },
    transformIndexHtml: {
      order: 'pre',
      handler(html, { filename }) {
        const dir = basename(dirname(filename)) as Id;
        const place = (path: string, title: Text, description: string, body: string) =>
          html.replace('<!--head-->', () => head(title, description, path)).replace('<!--body-->', () => body.replace(/href="\/(?!\/)/g, `href="${base}`));
        if (basename(dirname(filename)) === 'adopt') {
          const words = JSON.parse(read('src/scenes/adopt/words.json')) as { title: Text; description: Text };
          return place('adopt/', words.title, words.description.en, adoptPage());
        }
        if (basename(dirname(filename)) === 'today') {
          return place('today/', { en: 'Before, after, now | Old Light', pt: 'Antes, depois, agora | Old Light' }, 'Every day, five new stories in three photos: before, after, now.', daysPage());
        }
        const id = MODULES.includes(dir) ? dir : null;
        const c = id && readContent(id);
        const title: Text = c
          ? { en: `${c.question.en} | Old Light`, pt: `${c.question.pt} | Old Light` }
          : { en: 'Old Light. New discoveries.', pt: 'Old Light. Luz antiga, descobertas novas.' };
        const description = c ? readExample(id, c.examples[0]!).story[0]!.en : 'Five scenes that look for new things in photos and data that already exist. Drag the light: old on the left, new on the right.';
        return place(id ? `${id}/` : '', title, description, id ? modulePage(id) : home());
      },
    },
  };
}
