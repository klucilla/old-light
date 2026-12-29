/** The findings, with their four steps. The numbers and the steps come from `claims/` and from the messages in `modules/<name>/drafts/`: nobody types them. See docs/findings.md. */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { parse } from 'yaml';
import { both, esc, onwardHtml, REPO, shareHtml, type Link } from './src/shared/blocks.ts';
import type { Text } from './src/shared/types';
import { dayFull } from './src/today/story.ts';

const repo = resolve(import.meta.dirname, '..');
const MODULES = ['planets', 'witness', 'stars', 'asteroids', 'worlds'] as const;

export interface Claim {
  id: string;
  module: string;
  status: 'candidate' | 'possible-error' | 'withdrawn';
  date: string | Date;
  claim: string;
  checks?: unknown[];
  /** Who confirmed it, outside this project, with a link. When a catalog corrected its numbers after our notice: how many rows, of how many in the claim, and which. */
  confirmed_by?: { who: string; url: string; date?: string | Date; rows?: number; of?: number; which?: string }[];
  /** When it fell, and why, in words that anybody understands. */
  withdrawn?: { date: string | Date; why: Text };
  /** Something speaks against it, and it is not settled: another measurement did not confirm it, or an older record turned up. The home page shows the next one. */
  not_on_home?: { date: string | Date; why: string };
}
export const readClaims = (): Claim[] =>
  readdirSync(resolve(repo, 'claims'))
    .filter((f) => f.endsWith('.yaml') && !f.startsWith('_'))
    .map((f) => parse(readFileSync(resolve(repo, 'claims', f), 'utf8')) as Claim);

/** The first lines of a message in `drafts/`. All of them together are the outbox. */
export interface Message {
  file: string;
  to: string;
  state: 'checking' | 'ready' | 'sent' | 'answered' | 'corrected';
  sent?: string | Date;
  claims: string[];
  /** Why it has not gone out, for the page: the end of the sentence "We have not told the list yet: ...". */
  waits?: Text;
}
export function readOutbox(): Message[] {
  return MODULES.flatMap((id) => {
    const folder = resolve(repo, 'modules', id, 'drafts');
    if (!existsSync(folder)) return [];
    return readdirSync(folder).filter((f) => f.endsWith('.md')).flatMap((f) => {
      const [, head] = /^---\r?\n([\s\S]*?)\r?\n---\r?\n/.exec(readFileSync(resolve(folder, f), 'utf8')) ?? [];
      return head ? [{ file: `modules/${id}/drafts/${f}`, ...(parse(head) as Omit<Message, 'file'>) }] : [];
    });
  });
}
const GONE_OUT = new Set<Message['state']>(['sent', 'answered', 'corrected']);

export interface Shot { file: string; date?: string; label?: Text; alt: Text }
/** What a session writes about one finding, or about a few of the same kind. */
export interface Card {
  claims: string[];
  order: number;
  question: Text;
  sentence: Text;
  before: Shot;
  after: Shot;
  mark?: [number, number];
  drawn?: true;
  see: Text[];
  wrong: Text[];
  credit: string;
  source: string;
}
export type Step = 'found' | 'checked' | 'told' | 'confirmed';
export interface Finding extends Card {
  name: string;
  module: (typeof MODULES)[number];
  /** How many of the findings of this card have taken each step. */
  steps: Record<Step, number>;
  weak: boolean;
  fallen: boolean;
  /** Something speaks against it: see `not_on_home`. */
  held: boolean;
  /** "Where it stands", one sentence for each step. */
  stands: Text[];
}

const day = (d: string | Date) => (d instanceof Date ? d.toISOString() : String(d)).slice(0, 10);
const list = (all: string[], and: string) => (all.length > 1 ? `${all.slice(0, -1).join(', ')} ${and} ${all.at(-1)}` : (all[0] ?? ''));
/** Who should hear about a finding, when nobody has been told. */
const WHO: Record<Finding['module'], Text> = {
  planets: { en: 'the list that has the number', pt: 'a lista que tem o número' },
  witness: { en: 'the world register of supernovas', pt: 'o registro mundial de supernovas' },
  stars: { en: 'the world register of supernovas', pt: 'o registro mundial de supernovas' },
  asteroids: { en: 'the world center of asteroids', pt: 'o centro mundial de asteroides' },
  worlds: { en: 'the team of the camera', pt: 'a equipe da câmera' },
};

/** The owner's rule: no notice goes out before something else confirms it. */
const isWeak = (c: Claim) => /^weak candidate/i.test(c.claim.trim());

/** The names of the catalogs inside a sentence: "the NASA Exoplanet Archive", but "Exoplanet.eu", which is an address. */
const called = (who: string): Text => ({ en: /\.\w+$/.test(who) ? who : `the ${who}`, pt: `o ${who}` });
const begin = (s: string) => s[0]!.toUpperCase() + s.slice(1);

export function standing(module: Finding['module'], claims: Claim[], outbox: Message[]): { steps: Finding['steps']; stands: Text[] } {
  const about = (c: Claim) => outbox.filter((m) => GONE_OUT.has(m.state) && m.claims.includes(c.id));
  const n = claims.length;
  const steps = { found: n, checked: claims.filter((c) => c.checks?.length).length, told: claims.filter((c) => about(c).length).length, confirmed: claims.filter((c) => c.confirmed_by?.length).length };
  const part = (k: number): Text => (k === n ? { en: '', pt: '' } : { en: ` ${k} of ${n}`, pt: ` ${k} de ${n}` });
  const first = dayFull(claims.map((c) => day(c.date)).sort()[0]!);
  const stands: Text[] = [{ en: `Found on ${first.en}.`, pt: `Achamos em ${first.pt}.` }];

  const numbers = module === 'planets';
  if (!steps.checked) stands.push({ en: 'We have not checked it a second time yet.', pt: 'Ainda não conferimos uma segunda vez.' });
  else stands.push(numbers
    ? { en: `We checked${part(steps.checked).en || ' the numbers'} twice.`, pt: `Conferimos${part(steps.checked).pt || ' os números'} duas vezes.` }
    : { en: `We measured the photos twice.`, pt: `Medimos as fotos duas vezes.` });

  const letters = [...new Map(claims.flatMap(about).map((m) => [m.file, m])).values()].sort((a, b) => day(a.sent!).localeCompare(day(b.sent!)));
  if (!letters.length && claims.every(isWeak)) stands.push({ en: 'We have told nobody, because the proof is still weak.', pt: 'Não avisamos ninguém, porque a prova ainda é fraca.' });
  else if (!letters.length) {
    // The reason is the one of the outbox, so that the page never asks for a notice that has to wait
    const why = [...new Map(outbox.filter((m) => m.state === 'checking' && m.waits && claims.some((c) => m.claims.includes(c.id))).map((m) => [m.waits!.en, m.waits!])).values()];
    const end = (lang: 'en' | 'pt') => (why.length ? `: ${list(why.map((w) => w[lang]), lang === 'en' ? 'and' : 'e')}.` : '.');
    stands.push({ en: `We have not told ${WHO[module].en} yet${end('en')}`, pt: `Ainda não avisamos ${WHO[module].pt}${end('pt')}` });
  }
  else {
    const to = [...new Set(letters.map((m) => m.to))], on = dayFull(day(letters[0]!.sent!)), some = part(steps.told);
    stands.push({ en: `We told ${list(to.map((x) => called(x).en), 'and')} on ${on.en}${some.en && `, about${some.en}`}.`, pt: `Avisamos ${list(to.map((x) => called(x).pt), 'e')} em ${on.pt}${some.pt && `, sobre${some.pt}`}.` });
  }

  // One sentence for each one who confirmed, and not one for each page of a catalog
  const by = [...new Map(claims.flatMap((c) => c.confirmed_by ?? []).map((x) => [`${x.who}${x.rows ? 'rows' : ''}`, x])).values()];
  if (!by.length) stands.push({ en: 'Nobody outside this project has checked it yet.', pt: 'Ninguém de fora conferiu ainda.' });
  for (const x of by) {
    const rows = claims.flatMap((c) => c.confirmed_by ?? []).filter((y) => y.who === x.who && y.rows), sum = (k: 'rows' | 'of') => rows.reduce((t, y) => t + (y[k] ?? 0), 0);
    const who: Text = called(x.who), Who: Text = { en: begin(who.en), pt: begin(who.pt) };
    if (x.rows) stands.push({ en: `${Who.en} corrected ${sum('rows')} of ${sum('of')} after our notice.`, pt: `${Who.pt} corrigiu ${sum('rows')} de ${sum('of')} depois do nosso aviso.` });
    else if (letters.some((m) => m.to === x.who)) stands.push({ en: `After our notice, ${who.en} published a note with the same explanation.`, pt: `Depois do nosso aviso, ${who.pt} publicou uma nota com a mesma explicação.` });
    else stands.push({ en: `${Who.en} checked it and agrees.`, pt: `${Who.pt} conferiu e concorda.` });
  }
  return { steps, stands };
}

/** Every card, the easiest to see first and the weak ones last. */
export function readFindings(claims = readClaims(), outbox = readOutbox()): Finding[] {
  const known = new Map(claims.map((c) => [c.id, c]));
  return MODULES.flatMap((module) => {
    const folder = resolve(import.meta.dirname, 'src/scenes', module, 'findings');
    if (!existsSync(folder)) return [];
    return readdirSync(folder).filter((f) => f.endsWith('.json')).map((f): Finding => {
      const card = JSON.parse(readFileSync(resolve(folder, f), 'utf8')) as Card;
      const own = card.claims.map((id) => known.get(id) ?? (() => { throw new Error(`${f}: there is no claims/${id}.yaml`); })());
      return { ...card, name: f.slice(0, -5), module, weak: own.some(isWeak), fallen: own.every((c) => c.status === 'withdrawn'), held: own.some((c) => !!c.not_on_home), ...standing(module, own, outbox) };
    });
  }).sort((a, b) => Number(a.fallen) - Number(b.fallen) || Number(a.weak) - Number(b.weak) || a.order - b.order || Number(!!a.drawn) - Number(!!b.drawn) || a.name.localeCompare(b.name));
}

export interface Count { all: number; confirmed: number; waiting: number }
export function count(claims = readClaims()): Count {
  const standing = claims.filter((c) => c.status !== 'withdrawn'), confirmed = standing.filter((c) => c.confirmed_by?.length).length;
  return { all: standing.length, confirmed, waiting: standing.length - confirmed };
}

/* What the pages say */

const NAMES: Record<Step, Text> = {
  found: { en: 'Found', pt: 'Achamos' },
  checked: { en: 'Checked', pt: 'Conferimos' },
  told: { en: 'Told', pt: 'Avisamos' },
  confirmed: { en: 'Confirmed', pt: 'Confirmado' },
};
const TICK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12.5l4 4 8-9"/></svg>';
function stepsHtml(f: Finding): string {
  const n = f.claims.length;
  return `<ol class="steps">${(Object.keys(NAMES) as Step[]).map((step) => {
    const k = f.steps[step], state = !k ? 'no' : k < n ? 'some' : 'yes';
    const said: Text = !k ? { en: ': not yet', pt: ': ainda não' } : k < n ? { en: `, ${k} of ${n}`, pt: `, ${k} de ${n}` } : { en: ': done', pt: ': feito' };
    return `<li class="${state}"><i>${k === n ? TICK : ''}</i><span>${both(NAMES[step])}${state === 'some' ? `<small>${both({ en: `${k} of ${n}`, pt: `${k} de ${n}` })}</small>` : `<span class="vh">${both(said)}</span>`}</span></li>`;
  }).join('')}</ol>`;
}

/** "Nov 2019" and "nov de 2019". */
const when = (shot: Shot): Text => shot.label ?? shortDate(shot.date!);
/** On the picture, so that nobody takes a drawing for a photo. */
const drawnHtml = (f: Finding) => (f.drawn ? `<span class="is-drawn">${both({ en: 'Drawing', pt: 'Desenho' })}</span>` : '');
function shortDate(date: string): Text {
  if (date.length === 4) return { en: date, pt: date };
  const d = new Date(`${date}${'-01-01'.slice(0, 10 - date.length)}T12:00:00Z`);
  const say = (locale: string) => new Intl.DateTimeFormat(locale, { ...(date.length === 10 ? { day: 'numeric' } : {}), month: 'short', year: 'numeric', timeZone: 'UTC' }).format(d).replaceAll('.', '');
  return { en: say('en-US'), pt: say('pt-BR') };
}

const picture = (f: Finding, which: 'before' | 'after', base: string, lazy: boolean) =>
  `<img src="${base}data/findings/${f.name}/${f[which].file}" width="640" height="640" alt="${esc(f[which].alt.en)}" data-pt="${esc(f[which].alt.pt)}"${lazy ? ' loading="lazy"' : ''} decoding="async">`;
const cross = (f: Finding) => (f.mark ? `<span class="cross" style="left:${f.mark[0]}%;top:${f.mark[1]}%" aria-hidden="true"></span>` : '');
/** Before and after, side by side: the difference shows with no gesture. */
export const pairHtml = (f: Finding, base = '/', lazy = true): string =>
  `<div class="plates">${(['before', 'after'] as const).map((w) => `<figure>${picture(f, w, base, lazy)}${cross(f)}<figcaption>${both(when(f[w]))}</figcaption></figure>`).join('')}${drawnHtml(f)}</div>`;

const WEAK: Text = { en: 'weak candidate', pt: 'candidata fraca' };
export const pathOf = (f: Finding) => `/findings/${f.name}/`;
export const linkOf = (f: Finding, image?: string | null): Link => ({
  path: pathOf(f),
  say: { en: `${f.question.en} See the proof:`, pt: `${f.question.pt} Veja a prova:` },
  image,
});

function cardHtml(f: Finding, i: number, image: (name: string) => string | null): string {
  const many = f.claims.length;
  return `<article class="found" id="${f.name}" data-state="${f.fallen ? 'fallen' : f.steps.confirmed === many ? 'confirmed' : f.steps.confirmed ? 'both' : 'waiting'}">
  <a class="look-at" href="${pathOf(f)}" tabindex="-1" aria-hidden="true">${pairHtml(f, '/', i > 1)}</a>
  <div class="about"><h2>${both(f.question)}</h2>
  <p>${both(f.sentence)}</p>
  ${f.weak || many > 1 ? `<p class="tags">${f.weak ? `<span class="tag">${both(WEAK)}</span>` : ''}${many > 1 ? `<span class="tag">${both({ en: `${many} findings of the same kind`, pt: `${many} achados do mesmo tipo` })}</span>` : ''}</p>` : ''}
  ${stepsHtml(f)}
  <div class="do"><a class="pill main" href="${pathOf(f)}">${both({ en: 'See the proof', pt: 'Ver a prova' })}<span class="vh">: ${both(f.question)}</span></a>${shareHtml(linkOf(f, image(`finding-${f.name}`)))}</div></div>
</article>`;
}

/** What the robot searched in one day: `searches.json`, which the robot leaves for the site. See docs/daily-search.md. */
export interface Searched { day: string; by: { project: string; looked: number; of: Text; leads: number; known?: number }[] }
/** The last whole day with something looked at: today the robot may still be searching. Without a search there is no line. */
export function lastSearch(today = new Date().toISOString().slice(0, 10), file = resolve(import.meta.dirname, 'public/daily/searches.json')): Searched | null {
  if (!existsSync(file)) return null;
  const all = (JSON.parse(readFileSync(file, 'utf8')) as Searched[]).filter((s) => s.by.some((x) => x.looked));
  return all.find((s) => s.day < today) ?? all[0] ?? null;
}
/** Real numbers, and the zero too. The page itself turns the date into "yesterday": it is built hours before somebody reads it. */
export function robotHtml(s: Searched | null): string {
  if (!s) return '';
  const looked = s.by.reduce((t, x) => t + x.looked, 0), leads = s.by.reduce((t, x) => t + x.leads, 0), known = s.by.reduce((t, x) => t + (x.known ?? 0), 0), date = dayFull(s.day);
  const n = (k: number, locale: string) => k.toLocaleString(locale);
  return `<div class="robot"><p><span data-day="${s.day}">${both({ en: `On ${date.en},`, pt: `Em ${date.pt},` })}</span>${both({
    en: ` the robot looked at ${n(looked, 'en-US')} place${looked === 1 ? '' : 's'} and found ${leads} lead${leads === 1 ? '' : 's'}.${known ? ` It also saw ${known === 1 ? 'a known asteroid in an older photo' : `${known} known asteroids in older photos`}.` : ''}`,
    pt: ` o robô olhou ${n(looked, 'pt-BR')} lugar${looked === 1 ? '' : 'es'} e achou ${leads} pista${leads === 1 ? '' : 's'}.${known ? ` Também viu ${known === 1 ? 'um asteroide conhecido em uma foto mais antiga' : `${known} asteroides conhecidos em fotos mais antigas`}.` : ''}`,
  })}</p>
<details class="small"><summary>${both({ en: 'What is a lead?', pt: 'O que é uma pista?' })}</summary><p>${both({
    en: 'Something that the program noticed by itself. A lead only becomes a finding after it is checked.',
    pt: 'É algo que o programa notou sozinho. Uma pista só vira achado depois de conferida.',
  })}</p><ul>${s.by.map((x) => `<li>${both({ en: `${begin(x.of.en)}: ${n(x.looked, 'en-US')}`, pt: `${begin(x.of.pt)}: ${n(x.looked, 'pt-BR')}` })}</li>`).join('')}</ul></details></div>`;
}

const HEAD: Text = { en: 'What we have found', pt: 'O que já achamos' };
export function listHtml(all: Finding[], n: Count, claims: Claim[], image: (name: string) => string | null, searched: Searched | null = null): string {
  const fallen = claims.filter((c) => c.status === 'withdrawn');
  const chip = (name: string, words: Text, on = false) => `<button class="pill" type="button" data-show="${name}" aria-pressed="${on}">${both(words)}</button>`;
  return `<main class="findings">
<header class="intro"><h1>${both(HEAD)}</h1>
<p>${both({
    en: `${n.all} findings. Other people have already confirmed ${n.confirmed}. The other ${n.waiting} wait for somebody to check them.`,
    pt: `São ${n.all} achados. ${n.confirmed} já foram confirmados por outras pessoas. Os outros ${n.waiting} esperam alguém conferir.`,
  })}</p>
${robotHtml(searched)}<div class="chips" role="group">${chip('all', { en: 'All', pt: 'Todos' }, true)}${chip('waiting', { en: 'Waiting', pt: 'Esperando' })}${chip('confirmed', { en: 'Confirmed', pt: 'Confirmados' })}</div></header>
<div class="founds">
${all.filter((f) => !f.fallen).map((f, i) => cardHtml(f, i, image)).join('\n')}
</div>
<section class="fallen" id="fallen"><h2>${both({ en: 'Knocked down', pt: 'Derrubados' })}</h2>
${fallen.length
    ? `<ul>${fallen.map((c) => `<li><b>${both(dayFull(day(c.withdrawn!.date)))}</b><p>${both(c.withdrawn!.why)}</p></li>`).join('')}</ul>`
    : `<p>${both({ en: 'When a finding turns out to be wrong, it comes here, with the reason. None so far.', pt: 'Quando um achado se mostra errado, ele vem para cá, com o motivo. Até agora, nenhum.' })}</p>`}</section>
</main>
${onwardHtml({ en: 'The next one can be yours.', pt: 'O próximo pode ser seu.' }, { en: 'Look for an asteroid', pt: 'Procurar um asteroide' }, '/adopt/')}`;
}

/** The three reasons, and what the server hears. */
export const DOUBTS: Record<string, Text> = {
  flaw: { en: "It's a flaw in the photo", pt: 'É defeito da foto' },
  other: { en: "It's something else in that place", pt: 'É outra coisa no lugar' },
  published: { en: 'Somebody had already published it', pt: 'Alguém já tinha publicado' },
};
/** Where the finding is a number in a list, there is no photo with a flaw and no place in the sky. */
const OF_NUMBERS: Record<string, Text> = { other: { en: 'The number in the list is right', pt: 'O número da lista está certo' }, published: DOUBTS.published! };
const doubtHtml = (f: Finding) => `<section class="doubt" data-about="findings/${f.name}"><h2>${both({ en: 'Do you think it is wrong?', pt: 'Acha que está errado?' })}</h2>
<p>${both({ en: 'Tap the reason. No account needed.', pt: 'Toque no motivo. Não precisa de cadastro.' })}</p>
<div class="reasons">${Object.entries(f.drawn ? OF_NUMBERS : DOUBTS).map(([say, words]) => `<button class="pill" type="button" data-say="${say}">${both(words)}</button>`).join('')}</div>
<form class="where" hidden><label for="where">${both({ en: 'Where was it published? Paste the link, if you have it.', pt: 'Onde foi publicado? Cole o link, se tiver.' })}</label><input id="where" type="url" inputmode="url" maxlength="300" placeholder="https://" autocomplete="off"><button class="pill main" type="submit">${both({ en: 'Send', pt: 'Enviar' })}</button></form>
<p class="thanks" role="status" hidden></p></section>`;

export function findingHtml(f: Finding, next: Finding, image: (name: string) => string | null): string {
  const items = (all: Text[]) => `<ul>${all.map((x) => `<li>${both(x)}</li>`).join('')}</ul>`;
  const claim = (id: string) => `${REPO}/blob/main/claims/${id}.yaml`;
  const FOR: Text = { en: 'For astronomers: measurements, method and data', pt: 'Para astrônomos: medidas, método e dados' };
  return `<main class="finding" data-finding="${f.name}">
<div class="turn" data-on="after"><div class="frame">${picture(f, 'before', '/', false)}${picture(f, 'after', '/', false)}${cross(f)}<span class="light" aria-hidden="true"></span>${drawnHtml(f)}</div>
<div class="two" role="group">${(['before', 'after'] as const).map((w) => `<button type="button" data-turn="${w}" aria-pressed="${w === 'after'}">${both(when(f[w]))}</button>`).join('')}</div></div>
<div class="tell"><h1>${both(f.question)}</h1>
<p class="lead">${both(f.sentence)}</p>${f.weak ? `<p class="tags"><span class="tag">${both(WEAK)}</span></p>` : ''}
<h2>${both({ en: 'What we see', pt: 'O que vemos' })}</h2>${f.see.map((x) => `<p>${both(x)}</p>`).join('')}
<h2>${both({ en: 'Why it could be wrong', pt: 'Por que pode estar errado' })}</h2>${items(f.wrong)}
<h2>${both({ en: 'Where it stands', pt: 'Em que pé está' })}</h2>${stepsHtml(f)}<p>${f.stands.map(both).join(' ')}</p>
<div class="do">${shareHtml(linkOf(f, image(`finding-${f.name}`)))}<a class="pill" href="${pathOf(next)}">${both({ en: 'Next finding', pt: 'Próximo achado' })}</a></div>
${doubtHtml(f)}
${f.claims.length === 1 ? `<p class="small"><a href="${claim(f.claims[0]!)}">${both(FOR)}</a></p>` : `<details class="small"><summary>${both(FOR)}</summary><ul>${f.claims.map((id) => `<li><a href="${claim(id)}">${esc(id)}</a></li>`).join('')}</ul></details>`}
<details class="small"><summary>${both(f.drawn ? { en: 'Where the numbers come from', pt: 'De onde vêm os números' } : { en: 'Who took the photos', pt: 'Quem tirou as fotos' })}</summary><p lang="en"><a href="${esc(f.source)}">${esc(f.credit)}</a></p></details></div>
</main>`;
}

/** The owner's rule for the home page: the first of the list, but never a weak candidate, one that fell, or one with something against it. */
export const bestOf = (all: Finding[]): Finding | undefined => all.find((f) => !f.weak && !f.fallen && !f.held);
const NOT_YET: Text = { en: 'Nobody outside the project has confirmed it yet.', pt: 'Ainda falta alguém de fora confirmar.' };

/** On the home page: one finding, whether somebody else confirmed it, and one button. */
export const bestHtml = (f: Finding, n: Count): string => `<section class="best" id="found">
  <a href="${pathOf(f)}">${pairHtml(f)}<span class="vh">${both({ en: 'See the proof', pt: 'Ver a prova' })}</span></a>
  <div><p>${both({ en: `We have ${n.all} findings so far. This is one of them:`, pt: `Já temos ${n.all} achados. Este é um deles:` })}</p><h2>${both(f.question)}</h2>${f.steps.confirmed ? '' : `<p class="yet">${both(NOT_YET)}</p>`}<a class="pill main" href="/findings/">${both({ en: 'See what we have found', pt: 'Ver o que já achamos' })}</a></div>
</section>
`;
