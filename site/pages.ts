/** Writes the words into the HTML at build time, so every page reads before any script runs. */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, dirname, resolve } from 'node:path';
import type { Plugin } from 'vite';
import { bestHtml, bestOf, count, findingHtml, linkOf as linkOfFinding, lastSearch, listHtml, pathOf, readClaims, readFindings, type Claim, type Finding } from './findings.ts';
import { footHtml, onwardHtml, REPO, shareHtml, SITE as ROOT, type Link } from './src/shared/blocks.ts';
import type { Example, ModuleContent, Seal, Text } from './src/shared/types';
import { nightLink, type Night } from './src/today/night.ts';
import type { Deck } from './src/today/deck.ts';
import { both, collectedHtml, dated, dayName, esc, inOrder, linkOf, pictureOf, PROJECT, sealsOf, storyHtml, storyLink, type DailyIndex, type Day, type Story } from './src/today/story.ts';

export const MODULES = ['planets', 'witness', 'stars', 'asteroids', 'worlds'] as const;
type Id = (typeof MODULES)[number];
const root = import.meta.dirname;
export { readClaims, type Claim };

const read = (path: string) => readFileSync(resolve(root, path), 'utf8');
export const readContent = (id: Id) => JSON.parse(read(`src/scenes/${id}/content.json`)) as ModuleContent;
export const readExample = (id: Id, name: string) => JSON.parse(read(`src/scenes/${id}/examples/${name}.json`)) as Example;

export interface Score {
  searched: number;
  candidates: number;
  confirmed: number;
  /** Rows, not findings: a catalog may correct a part. */
  corrected: number;
}
/** The numbers of a page. Only the first one is typed by hand: the others are counted from `claims/`. */
export function score(id: Id, claims = readClaims()): Score {
  const ours = claims.filter((c) => c.module === id && c.status !== 'withdrawn');
  return {
    searched: readContent(id).hunt.searched,
    candidates: ours.length,
    confirmed: ours.filter((c) => c.confirmed_by?.length).length,
    corrected: ours.flatMap((c) => c.confirmed_by ?? []).reduce((n, x) => n + (x.rows ?? 0), 0),
  };
}

const DAILY = 'public/daily';
/** The stories of a project, when the robot has brought them. */
const deckOf = (id: Id) => (existsSync(resolve(root, DAILY, `deck/${id}.json`)) ? `/daily/deck/${id}.json` : null);
const deckRead = (id: Id): Deck | null => (deckOf(id) ? (JSON.parse(read(`${DAILY}/deck/${id}.json`)) as Deck) : null);
/** The picture that the robot drew for a link, or the one of the site when it drew none. `*` stands for the language. */
const OG = '/og.*.jpg';
const drawn = (name: string) => (existsSync(resolve(root, DAILY, `share/${name}.pt.jpg`)) ? pictureOf(name) : null);
const linkImage = (name: string) => drawn(name) ?? OG;

/** The latest story of each project. Null when the robot has brought nothing: then the home page goes from the first screen to the projects. */
const lastRead = () => (existsSync(resolve(root, DAILY, 'index.json')) ? (JSON.parse(read(`${DAILY}/index.json`)) as DailyIndex).last : null);
export function readToday(): { day: string; last: string | null; stories: Story[]; night: Night | null } | null {
  if (!existsSync(resolve(root, DAILY, 'index.json'))) return null;
  const { days, last } = JSON.parse(read(`${DAILY}/index.json`)) as DailyIndex;
  const all = days.slice(0, 13).map((day) => JSON.parse(read(`${DAILY}/${day}.json`)) as Day);
  if (!all.length) return null;
  const stories = MODULES.flatMap((id) => all.flatMap((d) => d.stories).find((s) => s.project === id) ?? []);
  return { day: days[0]!, last, night: all.find((d) => d.night)?.night ?? null, stories: inOrder(stories) };
}

/** The bar of every page: where things are, and the way to help always in sight. The home page has all three, so there the words only move the page. */
const topBar = (home = false, today = '/today/') => `<nav class="top"><a class="brand" href="/">Old Light</a>
  <a href="${today}">${both({ en: 'Today', pt: 'Hoje' })}</a><a href="/findings/">${both({ en: 'Findings', pt: 'Achados' })}</a><a class="wide" href="${home ? '' : '/'}#projects">${both({ en: 'Projects', pt: 'Projetos' })}</a><a class="join" href="${home ? '' : '/'}#help">${both({ en: 'Help', pt: 'Ajudar' })}</a>
  <button class="lang" type="button" data-action="lang"><span data-l="en" lang="pt-BR">PT<span class="vh"> Português</span></span><span data-l="pt" lang="en">EN<span class="vh"> English</span></span></button></nav>`;

/** The way into "What sky is this?", between the news and what we have found. The two pictures come from modules/sky/pictures.mjs, and only the one in the language of the reader is asked for, when the page gets near it (home.ts). */
const SKY_LINK = '/data/sky/link.*.jpg';
const skyPicture = (lang: 'en' | 'pt', tag: string, alt: string) => `<span data-l="${lang}" lang="${tag}"><img data-src="/data/sky/invite.${lang}.webp" width="900" height="600" alt="${alt}" loading="lazy" decoding="async"></span>`;
const skyHtml = (): string => `<section class="your-sky" id="your-sky">
  <a class="named" href="/sky/">${skyPicture('en', 'en', 'A photo of the sky with the names of the stars: Antares, Shaula, Scorpius')}${skyPicture('pt', 'pt-BR', 'Uma foto do céu com o nome das estrelas: Antares, Shaula, Escorpião')}</a>
  <div><h2>${both({ en: 'Your photo of the sky, with the names of the stars.', pt: 'Sua foto do céu, com o nome das estrelas.' })}</h2><p>${both({ en: 'The photo never leaves your device.', pt: 'A foto não sai do seu aparelho.' })}</p><a class="pill main" href="/sky/">${both({ en: 'Try it with a photo', pt: 'Experimentar com uma foto' })}</a>
  <a class="tonight" href="/today/#today-sky">${both({ en: 'No photo? See the sky of your city tonight', pt: 'Sem foto? Veja o céu da sua cidade nesta noite' })}</a></div>
</section>
`;

/** What a page says about itself: to a search engine, and to the app that shows a link. The people who send links here speak Portuguese. */
export interface About {
  title: Text;
  description: Text;
  /** From the root: `/stars/mira/`. */
  path: string;
  /** `*` stands for the language. */
  image?: string | null;
  /** On the link, when it is not the title. */
  question?: Text;
}
const MARKS = ['<!--about-->', '<!--/about-->'] as const;
export const aboutHtml = ({ title, description, path, image, question }: About): string => `${MARKS[0]}<title>${esc(title.en)}</title>
<meta name="description" content="${esc(description.en)}">
<meta property="og:site_name" content="Old Light">
<meta property="og:locale" content="pt_BR">
<meta property="og:title" content="${esc((question ?? title).pt)}">
<meta property="og:description" content="${esc(description.pt)}">
<meta property="og:type" content="website">
<meta property="og:url" content="${ROOT}${path}">
<meta property="og:image" content="${ROOT}${(image ?? OG).replace('*', 'pt')}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="${ROOT}${(image ?? OG).replace('*', 'pt')}">
<link rel="canonical" href="${ROOT}${path}">
<script>(function(d){d.titleEn=${JSON.stringify(title.en).replaceAll('<', '\\u003c')};d.titlePt=${JSON.stringify(title.pt).replaceAll('<', '\\u003c')}})(document.documentElement.dataset)</script>${MARKS[1]}`;

function head(about: About): string {
  const path = about.path.slice(1), module = MODULES.find((id) => path === `${id}/`);
  const css = (file: string) => `\n<link rel="stylesheet" href="/src/${file}.css">`;
  return `<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
${aboutHtml(about)}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#130e16">
<script>(function(d){var q=new URLSearchParams(location.search).get("lang"),k="old-light-lang";try{q?localStorage.setItem(k,/^pt/i.test(q)?"pt":"en"):q=localStorage.getItem(k)}catch(e){}if(/^pt/i.test(q||navigator.language||""))d.lang="pt-BR"})(document.documentElement)</script>
<link rel="stylesheet" href="/src/shared/site.css">${path && path !== 'today/' ? '' : css('today/today')}${module ? css('today/tale') : ''}${path.startsWith('findings/') || !path ? css('pages/findings') : ''}${module && deckOf(module) ? `\n<link rel="preload" as="fetch" href="${deckOf(module)}" crossorigin>` : ''}${path ? '' : css('pages/home')}`;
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

const canvas = '<canvas aria-hidden="true"></canvas>';
const SEALS: Record<Seal, Text> = {
  known: { en: 'already known', pt: 'já conhecido' },
  candidate: { en: 'candidate', pt: 'candidato' },
  'possible-error': { en: 'possible error', pt: 'possível erro' },
};

/** What each project does, in one sentence that needs no astronomy. */
const DOES: Record<Id, Text> = {
  planets: { en: 'We read the lists of known planets, and point to numbers that cannot be right.', pt: 'Lemos as listas de planetas conhecidos e apontamos números que não podem estar certos.' },
  witness: { en: 'We look for stars that were already exploding in a photo before anybody noticed.', pt: 'Procuramos estrelas que já explodiam em uma foto antes de alguém notar.' },
  stars: { en: 'We follow stars for 130 years, from glass plates to the photos of today.', pt: 'Seguimos estrelas por 130 anos, das chapas de vidro às fotos de hoje.' },
  asteroids: { en: 'We add up old photos until a rock too faint for one photo shows up.', pt: 'Somamos fotos antigas até surgir uma pedra apagada demais para uma foto só.' },
  worlds: { en: 'We compare photos of the same place on the Moon, years apart, and mark what changed.', pt: 'Comparamos fotos do mesmo lugar da Lua, com anos de distância, e marcamos o que mudou.' },
};
/** One project: the picture that moves, and its words. The whole card is one link. */
function card(id: Id, words: string): string {
  const example = readContent(id).examples[0]!;
  return `<a class="s card" id="${id}" href="/${id}/" data-scene="${id}" data-example="${example}" style="--glass:${readExample(id, example).glass}">
  <div class="stage">${canvas}</div>
  ${words}
</a>`;
}
/** On the home page: the name of the project, what it does and how far it got. */
function project(id: Id, n: Score): string {
  const { what } = readContent(id).hunt, found = foundIn(id);
  const far: Text = {
    en: `Looked at ${number(n.searched).en} ${what.en} so far. ${found.en}:\u00a0${n.candidates}`,
    pt: `Já olhamos ${number(n.searched).pt} ${what.pt}. ${found.pt}:\u00a0${n.candidates}`,
  };
  return card(id, `<div class="txt"><h3>${both(PROJECT[id])}</h3><p>${both(DOES[id])}</p><p class="far">${both(far)}</p></div>`);
}

const TRY = `${REPO}/issues/new?template=`;
/** Every way to help that exists today, and what each one asks from the person. */
const ways = (confirmed: number): { what: Text; how: Text; url: string }[] => [
  { what: { en: 'Suggest an old photo', pt: 'Sugira uma foto antiga' }, how: { en: 'Is there a place, a night or a photo that we should look at?', pt: 'Tem um lugar, uma noite ou uma foto que devemos olhar?' }, url: `${TRY}idea.yml` },
  { what: { en: 'Try to knock a finding down', pt: 'Tente derrubar um achado' }, how: { en: `For people who know some astronomy.${confirmed ? '' : ' Nobody outside has checked them yet.'}`, pt: `Para quem entende um pouco de astronomia.${confirmed ? '' : ' Ninguém de fora conferiu ainda.'}` }, url: `${TRY}check-a-finding.yml` },
  { what: { en: 'Tell us what is wrong or hard to follow', pt: 'Avise o que está errado ou confuso' }, how: { en: 'A picture that says nothing to you also counts.', pt: 'Imagem que não diz nada para você também conta.' }, url: `${TRY}something-wrong.yml` },
  { what: { en: 'Work on the code', pt: 'Mexa no código' }, how: { en: 'Everything is open, with a guide for the first step.', pt: 'Tudo é aberto, com um guia para o primeiro passo.' }, url: `${REPO}/blob/main/.github/CONTRIBUTING.md` },
];
const helpHtml = (confirmed: number) => `<section class="help" id="help">
  <div class="intro"><h2>${both({ en: 'Help us search', pt: 'Ajude a procurar' })}</h2><p>${both({ en: 'The easiest way takes less than a minute and asks for no account.', pt: 'O jeito mais fácil leva menos de um minuto e não pede cadastro.' })}</p></div>
  <a class="s card" id="adopt" href="/adopt/" data-scene="adopt" style="--glass:#d3d5cf">
    <div class="stage">${canvas}</div>
    <div class="txt"><h3>${both({ en: 'Look for an asteroid', pt: 'Procure um asteroide' })}</h3><p>${both({ en: 'Watch old photos add up and say if you see a dot. As far as we know, nobody has looked there before.', pt: 'Veja fotos antigas se somando e diga se aparece um ponto. Até onde sabemos, ninguém olhou ali antes.' })}</p><span class="pill big-go">${both({ en: 'Start', pt: 'Começar' })}</span></div>
  </a>
  <div class="ways"><h3>${both({ en: 'Other ways, on GitHub', pt: 'Outros jeitos, pelo GitHub' })}</h3><p>${both({ en: 'These ask for a free GitHub account.', pt: 'Estes pedem uma conta gratuita no GitHub.' })}</p>
  <ul>${ways(confirmed).map((x) => `<li><a href="${esc(x.url)}"><b>${both(x.what)}</b><span>${both(x.how)}</span></a></li>`).join('')}</ul></div>
</section>`;

const number = (n: number): Text => ({ en: n.toLocaleString('en-US'), pt: n.toLocaleString('pt-BR') });
const ERRORS: Text = { en: 'Possible errors', pt: 'Possíveis erros' };
const CANDIDATES: Text = { en: 'Candidates', pt: 'Candidatos' };
/** In Planets, "candidate" already means a planet nobody confirmed. */
const foundIn = (id: Id) => (id === 'planets' ? ERRORS : CANDIDATES);
const scoreboard = (n: Score, what: Text, found: Text): Text[] => [
  { en: `We searched ${number(n.searched).en} ${what.en}.`, pt: `Procuramos em ${number(n.searched).pt} ${what.pt}.` },
  { en: `${found.en}:\u00a0${number(n.candidates).en}.`, pt: `${found.pt}:\u00a0${number(n.candidates).pt}.` },
  { en: `Confirmed by other people:\u00a0${number(n.confirmed).en}.`, pt: `Confirmados por outras pessoas:\u00a0${number(n.confirmed).pt}.` },
  ...(n.corrected ? [{
    en: `Corrected by the catalog after our notice: ${number(n.corrected).en}\u00a0${n.corrected === 1 ? 'row' : 'rows'}.`,
    pt: `Corrigido pelo catálogo depois do nosso aviso: ${number(n.corrected).pt}\u00a0${n.corrected === 1 ? 'linha' : 'linhas'}.`,
  }] : []),
];

const link = (label: Text, url: string, credit?: string) =>
  `<li><a href="${esc(url)}">${both(label)}</a>${credit ? `<p class="credit" lang="en">${esc(credit)}</p>` : ''}</li>`;

/** What goes out from the pages that are not a story. */
const HOME: Link = { path: '/', say: { en: 'Old photos of space still have news. See them:', pt: 'As fotos antigas do espaço ainda têm novidade. Veja:' }, image: OG };
const pageLink = (path: string, name: string, say: Text): Link => ({ path, say, image: linkImage(`page-${name}`) });

function home(): string {
  const claims = readClaims(), scores = Object.fromEntries(MODULES.map((id) => [id, score(id, claims)])) as Record<Id, Score>;
  const sum = Object.values(scores).reduce((x, y) => ({
    searched: x.searched + y.searched, candidates: x.candidates + y.candidates, confirmed: x.confirmed + y.confirmed, corrected: x.corrected + y.corrected,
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
  const best = bestOf(readFindings(claims));
  const today = readToday();
  const [first, ...others] = today?.stories ?? [];
  const also = !today ? [] : [...others.map((x) => storyLink(x, '/daily/', today.day)), ...(today.night ? [nightLink(today.night)] : [])];
  const stories = !today || !first ? '' : `<section class="today" id="today">
  <header class="intro"><h2 data-day="${today.day}"><span class="is-today">${both({ en: 'Today, ', pt: 'Hoje, ' })}</span>${both(dayName(today.day))}</h2>
  <p>${both({ en: 'Every day a robot looks for news in the archives of the telescopes, and tells it in three photos: before, after and now.', pt: 'Todo dia, um robô procura novidade nos arquivos dos telescópios e conta em três fotos: antes, depois e agora.' })}</p>
  ${collectedHtml(today.last)}</header>
  ${storyHtml(first, { base: '/daily/', day: today.day })}
  ${also.length ? `<div class="more-today"><h3 data-day="${today.day}">${dated({ en: 'Also today', pt: 'Também hoje' }, { en: 'More stories', pt: 'Mais histórias' })}</h3><ul>${also.join('')}</ul></div>` : ''}
</section>
`;
  const news = stories ? '#today' : '/today/';
  return `${topBar(true, news)}<header class="s hero" id="top" data-scene="home">
  <div class="layer old">
    <p class="pair name"><span>Old</span> <span>Light</span></p>
    <div class="say"><h1>${both({ en: 'We look for new things in old photos of space.', pt: 'Procuramos coisas novas em fotos antigas do espaço.' })}</h1>
    <p>${both({ en: 'Telescopes have taken millions of photos, and nobody has looked for everything in them. You can help.', pt: 'Os telescópios já tiraram milhões de fotos, e ninguém procurou tudo o que há nelas. Você pode ajudar.' })}</p>
    <p class="do"><a class="pill main" href="/adopt/">${both({ en: 'Look for an asteroid', pt: 'Procurar um asteroide' })}</a><a class="pill" href="${news}" data-day="${today?.day ?? ''}">${dated({ en: 'See what is new today', pt: 'Ver a novidade de hoje' }, { en: 'See the latest news', pt: 'Ver as novidades' })}</a></p></div>
    <p class="drawn">${both({ en: 'The Southern Cross, in a drawing', pt: 'O Cruzeiro do Sul, em desenho' })}</p>
  </div>
  <div class="stage">${canvas}</div>
  ${shareHtml(HOME)}
</header>
<main>
${stories}${skyHtml()}${best ? bestHtml(best, count(claims)) : ''}<section class="projects" id="projects">
<div class="intro"><h2>${both({ en: 'What we are looking for', pt: 'O que estamos procurando' })}</h2><p>${both({ en: 'Five projects, one idea: the photo already exists, and somebody has to look at it again. Open one to see it move.', pt: 'Cinco projetos, uma ideia: a foto já existe, e alguém precisa olhar de novo. Abra um para ver as fotos se mexendo.' })}</p></div>
<div class="cards">
${MODULES.map((id) => project(id, scores[id])).join('\n')}
</div>
<p class="total">${total.map(both).join(' ')} <a data-l="en" href="${REPO}#what-we-have-found-so-far">See all of them</a><a data-l="pt" lang="pt-BR" href="${REPO}/blob/main/README.pt-BR.md#o-que-já-achamos">Ver todos</a></p>
</section>
${helpHtml(sum.confirmed)}
</main>
<section class="real">
  <div>
    <h2>${both({ en: 'What is real on this page', pt: 'O que é real nesta página' })}</h2>
    <p>${both(about)}</p>
    <p>${both({ en: 'What we find is a candidate or a possible error, until other people confirm it.', pt: 'O que achamos é um candidato ou um possível erro, até que outras pessoas confirmem.' })}</p>
  </div>
  <ul>
    ${link({ en: 'Where the photos and data come from', pt: 'De onde vêm as fotos e os dados' }, `${REPO}/blob/main/DATA.md`)}
    ${link({ en: 'The stories of other days', pt: 'As histórias de outros dias' }, '/today/')}
  </ul>
</section>
${footHtml(HOME)}`;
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

const exampleLink = (id: Id, name: string, x: Example): Link => {
  const told = deckRead(id)?.stories[`example/${name}`];
  return { path: `/${id}/${name}/`, say: { en: `${x.phrase.en} See the answer:`, pt: `${x.phrase.pt} Veja a resposta:` }, image: pictureOf(told?.share) ?? OG };
};

function example(id: Id, name: string, i: number): string {
  const x = readExample(id, name), h = i ? 'h2' : 'h1';
  return `<section class="s ex" id="${name}" data-scene="${id}" data-example="${name}" data-seconds="${x.clipSeconds}" style="--glass:${x.glass}">
  <div class="layer old"><div class="txt">
    <${h}>${both(x.phrase)}</${h}>
    <div class="go"><span class="seal ${x.seal}">${both(SEALS[x.seal])}</span><button class="pill" type="button" data-action="how">${both(HOW)}</button></div>
    ${NEXT}
  </div></div>
  ${shareHtml(exampleLink(id, name, x))}
  <div class="stage">${canvas}${x.note ? `<p class="note">${both(x.note)}</p>` : ''}</div>
  ${how(name, x)}
</section>`;
}

function modulePage(id: Id): string {
  const c = readContent(id), next = MODULES[(MODULES.indexOf(id) + 1) % MODULES.length]!;
  const deck = deckOf(id);
  return `${topBar()}
<div class="bar">
  <button class="pill watch" type="button" data-action="watch" aria-pressed="false"><span class="off">${both({ en: 'Just watch', pt: 'Contemplar' })}</span><span class="on">${both({ en: 'Stop', pt: 'Parar' })}</span></button>
</div>
<nav class="dots">${NEXT}</nav>
<main class="parade${deck ? ' wait' : ''}" data-project="${id}"${deck ? ` data-deck="${deck}"` : ''}>
${c.examples.map((name, i) => example(id, name, i)).join('\n')}
<section class="end" id="end">
  <div class="score">
    <h2>${both({ en: 'You have seen it all.', pt: 'Você já viu tudo.' })} <span class="tomorrow">${both({ en: 'There is more tomorrow.', pt: 'Amanhã tem mais.' })}</span></h2>
    ${collectedHtml(lastRead())}
    ${scoreboard(score(id), c.hunt.what, foundIn(id)).map((t) => `<p>${both(t)}</p>`).join('\n    ')}
    <p class="more"><a href="${REPO}/blob/main/${c.hunt.record}">${both({ en: 'Everything we searched', pt: 'Tudo o que procuramos' })}</a></p>
  </div>
  ${card(next, `<h2 class="txt">${both(readContent(next).question)}</h2>`)}
</section>
${footHtml(pageLink(`/${id}/`, id, { en: `${c.question.en} See it here:`, pt: `${c.question.pt} Veja aqui:` }))}
</main>`;
}

/** The days before. The browser writes the stories, from the files that the robot left. */
const daysPage = () => `${topBar()}
<main class="today" id="day"></main>
${onwardHtml({ en: 'And what have we found by looking again?', pt: 'E o que já achamos olhando de novo?' }, { en: 'See what we have found', pt: 'Ver o que já achamos' }, '/findings/')}
${footHtml(pageLink('/today/', 'today', { en: 'What is new in the sky today? See it here:', pt: 'O que há de novo no céu hoje? Veja aqui:' }))}`;

/** "What sky is this?". Not a module either. Its own program fills `main`. The invitation on the home page links to it. */
const skyPage = () => `${topBar()}
<main class="sky"></main>
${footHtml({ path: '/sky/', say: { en: 'What sky is this? Choose a photo and see the names of the stars:', pt: 'Que céu é este? Escolha uma foto e veja o nome das estrelas:' }, image: SKY_LINK })}`;
/** "Adopt an asteroid". Not a module: no parade, no examples and no scoreboard. Its own program fills `main`. */
const adoptPage = () => `${topBar()}
<main class="adopt"></main>
${footHtml(pageLink('/adopt/', 'adopt', { en: 'Do you see a dot in the circle? Help to find an asteroid:', pt: 'Você vê um ponto no círculo? Ajude a achar um asteroide:' }))}`;

/* What we have found: the list, and one page for each finding */
const FOUND: Link = pageLink('/findings/', 'findings', { en: 'What we have found in old photos of space:', pt: 'O que já achamos em fotos antigas do espaço:' });
const foundPage = () => {
  const claims = readClaims();
  return `${topBar()}\n${listHtml(readFindings(claims), count(claims), claims, linkImage, lastSearch())}\n${footHtml(FOUND)}`;
};
const aboutFindings = (): About => {
  const n = count();
  return {
    title: { en: 'What we have found | Old Light', pt: 'O que já achamos | Old Light' }, question: { en: 'What have we found in old photos of space?', pt: 'O que já achamos em fotos antigas do espaço?' }, path: '/findings/', image: FOUND.image,
    description: { en: `${n.all} findings, ${n.confirmed} of them confirmed by other people. See the proof of each one, and why it could be wrong.`, pt: `${n.all} achados, ${n.confirmed} deles confirmados por outras pessoas. Veja a prova de cada um, e por que pode estar errado.` },
  };
};
const aboutFinding = (f: Finding): About => ({ title: { en: `${f.question.en} | Old Light`, pt: `${f.question.pt} | Old Light` }, question: f.question, description: { en: `${f.sentence.en} ${f.stands.at(-1)!.en}`, pt: `${f.sentence.pt} ${f.stands.at(-1)!.pt}` }, path: pathOf(f), image: linkImage(`finding-${f.name}`) });
function findingPage(f: Finding): string {
  const all = readFindings().filter((x) => !x.fallen), next = all[(all.indexOf(all.find((x) => x.name === f.name)!) + 1) % all.length]!;
  return `${topBar()}\n${findingHtml(f, next, linkImage)}\n${footHtml(linkOfFinding(f, linkImage(`finding-${f.name}`)))}`;
}

/** Every story of a project that has an address of its own: the ones of the deck, the examples and the news of every day that is still kept. */
export function storiesOf(id: Id): About[] {
  const out = new Map<string, About>();
  const add = (path: string, question: Text, description: Text, image: string | null, seals: Text[] = []) => {
    if (out.has(path)) return;
    const more = seals.length ? { en: ` (${seals.map((x) => x.en).join(', ')})`, pt: ` (${seals.map((x) => x.pt).join(', ')})` } : { en: '', pt: '' };
    out.set(path, { title: { en: `${question.en} | Old Light`, pt: `${question.pt} | Old Light` }, question, description: { en: description.en + more.en, pt: description.pt + more.pt }, path, image: image && existsSync(resolve(root, `public${image.replace('*', 'pt')}`)) ? image : null });
  };
  const tell = (s: Story) => {
    const { path, image } = linkOf(s), before = s.photos[0].phrase;
    add(path, s.question, { en: `${before.en} See what came later.`, pt: `${before.pt} Veja o que veio depois.` }, image ?? null, sealsOf(s));
  };
  const deck = deckRead(id);
  for (const name of deck?.order ?? []) {
    const s = deck!.stories[name];
    if (s && 'photos' in s) tell(s);
  }
  for (const name of readContent(id).examples) {
    const x = readExample(id, name);
    add(`/${id}/${name}/`, x.phrase, x.story[0]!, exampleLink(id, name, x).image ?? null, x.seal === 'known' ? [] : [SEALS[x.seal]]);
  }
  if (existsSync(resolve(root, DAILY, 'index.json')))
    for (const day of (JSON.parse(read(`${DAILY}/index.json`)) as DailyIndex).days)
      for (const s of (JSON.parse(read(`${DAILY}/${day}.json`)) as Day).stories) if (s.project === id) tell(s);
  return [...out.values()];
}
const between = (html: string, [from, to]: readonly [string, string], put: string) => {
  const a = html.indexOf(from), b = html.indexOf(to);
  if (a < 0 || b < 0) throw new Error(`There is no ${from} in the page`);
  return html.slice(0, a) + put + html.slice(b + to.length);
};
const BODY = ['<!--page-->', '<!--/page-->'] as const;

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
      // On the site each story is a file. Here they all open the page that has it
      server.middlewares.use((req, _res, go) => {
        req.url = req.url?.replace(new RegExp(`^/(${[...MODULES, 'findings'].join('|')})/[\\w-]+/(?=$|\\?)`), '/$1/');
        go();
      });
    },
    transformIndexHtml: {
      order: 'pre',
      handler(html, { filename, originalUrl }) {
        const place = (about: About, body: string) =>
          html.replace('<!--head-->', () => head(about)).replace('<!--body-->', () => BODY[0] + body.replace(/href="\/(?!\/)/g, `href="${base}`) + BODY[1]);
        const dir = basename(dirname(filename));
        if (dir === 'sky') {
          const words = JSON.parse(read('src/scenes/sky/words.json')) as { title: Text; description: Text };
          return place({ ...words, question: { en: 'What sky is this?', pt: 'Que céu é este?' }, path: '/sky/', image: SKY_LINK }, skyPage());
        }
        if (dir === 'adopt') {
          const words = JSON.parse(read('src/scenes/adopt/words.json')) as { title: Text; description: Text };
          return place({ ...words, path: '/adopt/', image: linkImage('page-adopt') }, adoptPage());
        }
        if (dir === 'today')
          return place({
            title: { en: 'Before, after, now | Old Light', pt: 'Antes, depois, agora | Old Light' }, question: { en: 'What is new in the sky today?', pt: 'O que há de novo no céu hoje?' },
            description: { en: 'The stories of each day in three photos: before, after, now.', pt: 'As histórias de cada dia em três fotos: antes, depois e agora.' }, path: '/today/', image: linkImage('page-today'),
          }, daysPage());
        if (dir === 'findings') {
          const one = readFindings().find((f) => originalUrl?.startsWith(pathOf(f)));
          return one ? place(aboutFinding(one), findingPage(one)) : place(aboutFindings(), foundPage());
        }
        if (basename(filename) === '404.html')
          return place({ title: { en: 'Nothing here | Old Light', pt: 'Nada aqui | Old Light' }, path: '/404.html', description: { en: 'This address has no story.', pt: 'Este endereço não tem história.' } },
            `${topBar()}\n<main class="lost"><h1>${both({ en: 'There is no story at this address.', pt: 'Não há história neste endereço.' })}</h1></main>\n${onwardHtml({ en: 'The one of today is ready.', pt: 'A de hoje está pronta.' }, { en: 'See the story of today', pt: 'Ver a história de hoje' }, '/today/')}\n${footHtml(HOME)}`);
        const id = MODULES.find((x) => x === dir);
        if (!id) return place({
          title: { en: 'Old Light. New discoveries.', pt: 'Old Light. Luz antiga, descobertas novas.' }, path: '/', image: OG,
          question: { en: 'New things in old photos of space', pt: 'Coisas novas em fotos antigas do espaço' },
          description: { en: 'We look for new things in old photos of space. Telescopes have taken millions of photos, and nobody has looked for everything in them. You can help.', pt: 'Os telescópios já tiraram milhões de fotos, e ninguém procurou tudo o que há nelas. Você pode ajudar.' },
        }, home());
        const c = readContent(id), told = readExample(id, c.examples[0]!).story[0]!;
        return place({ title: { en: `${c.question.en} | Old Light`, pt: `${c.question.pt} | Old Light` }, question: c.question, description: told, path: `/${id}/`, image: linkImage(`page-${id}`) }, modulePage(id));
      },
    },
    /** WhatsApp reads neither the program of a page nor what comes after `#`. So each story and each finding is a page of its own, with its own words and picture. */
    writeBundle({ dir }) {
      const at = (path: string) => resolve(dir!, `.${path}`, 'index.html');
      const write = (path: string, html: string) => {
        mkdirSync(dirname(at(path)), { recursive: true });
        writeFileSync(at(path), html);
      };
      for (const id of MODULES) {
        const page = readFileSync(at(`/${id}/`), 'utf8');
        for (const about of storiesOf(id)) write(about.path, between(page, MARKS, aboutHtml(about)));
      }
      const page = readFileSync(at('/findings/'), 'utf8');
      for (const f of readFindings()) write(pathOf(f), between(between(page, MARKS, aboutHtml(aboutFinding(f))), BODY, BODY[0] + findingPage(f).replace(/href="\/(?!\/)/g, `href="${base}`) + BODY[1]));
    },
  };
}
