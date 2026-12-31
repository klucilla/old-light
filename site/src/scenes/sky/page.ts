/** "What sky is this?": choose a photo, wait, see the names. The photo is read here and never sent: see worker.ts and tests/e2e/sky.spec.ts. */
import { shareHtml } from '../../shared/blocks';
import { getLang, initLang, onLang } from '../../shared/i18n';
import { context, hexToRgb } from '../../shared/paint';
import { givePicture, initShare } from '../../shared/share';
import { mountStage, reduced, twinText, type Mounted } from '../../shared/stage';
import type { Ctx, Lang, Stage, Text } from '../../shared/types';
import { drawNames, type Box } from './draw';
import type { Mark, Night } from './names';
import type { Photo } from './photo';
import type { Ask, Reply, Seen } from './worker';
import { moment } from './when';
import words from './words.json';
import './sky.css';

const main = document.querySelector<HTMLElement>('main.sky')!, BASE = import.meta.env.BASE_URL, GLASS = '#cfd2cc';
const LIMIT = 30_000; // milliseconds of search
const TIMED = import.meta.env.VITE_SKY_TIME === '1'; // off on the site, until a real phone is measured
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const both = (en: string, pt: string) => `<span data-l="en">${esc(en)}</span><span data-l="pt" lang="pt-BR">${esc(pt)}</span>`;
const of = (t: Text) => both(t.en, t.pt);
const button = (does: string, text: string, more = '') => `<button class="pill ${more}" type="button" data-do="${does}">${text}</button>`;
const CHOOSE = both('Choose a photo', 'Escolher uma foto'), HOW = both('How do we know?', 'Como sabemos?');
const list = (all: string[], and: string) => (all.length > 1 ? `${all.slice(0, -1).join(', ')} ${and} ${all.at(-1)}` : (all[0] ?? ''));

type Example = Seen & { day: string; night: Night };
/** What is on the result screen. */
type Shown = { picture: HTMLCanvasElement | ImageBitmap; w: number; h: number; seen: Seen; night: Night | null; when: { local: string; zone: string | null } | null; example?: Example };

let stage: Mounted | undefined, worker: Worker | undefined, step = 0, leave: (() => void) | undefined;

function show(name: string, html: string): void {
  step++;
  leave?.();
  leave = undefined;
  stage?.sleep();
  stage = undefined;
  main.dataset.step = name;
  main.innerHTML = html;
  scrollTo({ top: 0, behavior: 'instant' });
  const heading = main.querySelector<HTMLElement>('h1');
  if (heading && step > 1) { heading.tabIndex = -1; heading.focus({ preventScroll: true }); }
  on('choose', () => picker.click());
  on('how', () => sheet.showModal());
}
const on = (name: string, act: (b: HTMLButtonElement) => void) => { for (const b of main.querySelectorAll<HTMLButtonElement>(`[data-do="${name}"]`)) b.addEventListener('click', () => act(b)); };

/* The way in. No `capture`, so that the phone offers the photos it already has */
const picker = Object.assign(document.createElement('input'), { type: 'file', accept: 'image/*', hidden: true });
picker.dataset.photo = '';
document.body.append(picker);
picker.addEventListener('change', () => { const f = picker.files?.[0]; picker.value = ''; if (f) void look(f); });

/* How do we know? */
const sheet = document.createElement('dialog'), lines = (all: Text[]) => all.map((t) => `<p>${of(t)}</p>`).join('');
sheet.className = 'how';
sheet.setAttribute('aria-labelledby', 'how-sky');
sheet.innerHTML = `<div class="sheet"><button class="pill close" type="button">${both('Close', 'Fechar')}</button>
<h2 id="how-sky">${HOW}</h2>${lines(words.story)}
<h3>${both('Your photo stays with you', 'Sua foto fica com você')}</h3>${lines(words.private)}
<h3>${both('How often the page gets it right', 'Quanto a página acerta')}</h3>${lines(words.test)}
<h3>${both('The example', 'O exemplo')}</h3>${lines(words.example)}
<h3>${both('How this could be wrong', 'Como isto pode estar errado')}</h3><ul>${words.limits.map((t) => `<li>${of(t)}</li>`).join('')}</ul>
<h3>${both('Sources', 'Fontes')}</h3><ul>${words.sources.map((s) => `<li><a href="${esc(s.url)}">${of(s.label)}</a></li>`).join('')}</ul>${TIMED ? '<p class="took"></p>' : ''}</div>`;
document.body.append(sheet);
sheet.addEventListener('click', (e) => { if (e.target === sheet || (e.target as Element).closest('.close')) sheet.close(); });

/* 1. The way in, with the example moving behind */
const example = Promise.all([
  fetch(`${BASE}data/sky/example.webp`).then((r) => r.blob()).then((b) => createImageBitmap(b)),
  fetch(`${BASE}data/sky/example.json`).then((r) => r.json() as Promise<Example>),
]);
example.catch(() => {});

function start(): void {
  show('start', `<section class="s ex" style="--glass:${GLASS}"><div class="layer old"><div class="txt"><h1>${both('What sky is this? Choose a photo and see the names', 'Que céu é este? Escolha uma foto e veja os nomes')}</h1>
<div class="go">${button('choose', CHOOSE, 'main')}${button('example', both('See the example', 'Ver o exemplo'))}</div><p class="stays">${both('The photo never leaves your device.', 'A foto não sai do seu aparelho.')}</p></div></div>
<div class="stage"><canvas aria-hidden="true"></canvas><p class="note">${both('Example: 7 photos of a phone, added up', 'Exemplo: 7 fotos de um celular, somadas')}</p></div></section>`);
  on('example', () => void showExample());
  const section = main.querySelector<HTMLElement>('section')!, twin = twinText(section); // the copy has no listeners
  twin.querySelectorAll<HTMLButtonElement>('button').forEach((b) => b.addEventListener('click', () => (b.dataset.do === 'choose' ? picker.click() : void showExample())));
  stage = mountStage({ section, where: 'page', example: 'start', load: async () => {
    const [picture, e] = await example;
    return (s) => {
      const k = Math.max(s.w / picture.width, s.h / picture.height), w = picture.width * k, h = picture.height * k, x = (s.w - w) * (s.wide ? 0.4 : 0.8), y = (s.h - h) / 2;
      const plate = layer(s, (g) => { g.drawImage(picture, x, y, w, h); negative(g); }), sky = layer(s, (g) => { g.drawImage(picture, x, y, w, h); g.translate(x, y); drawNames(g, w, h, e.lines ?? [], (e.marks ?? []).filter((m) => m.rank < 40 && inside(m, x, y, w, h, s)), s.lang, s.wide ? 17 : 14); });
      return { drawOld: (g) => g.drawImage(plate, 0, 0, s.w, s.h), drawNew: (g) => g.drawImage(sky, 0, 0, s.w, s.h), rest: s.wide ? 0.5 : 0.35, path: (t) => (s.wide ? 0.55 : 0.34) + (s.wide ? 0.13 : 0.24) * Math.sin(t * 0.55 + 1.6), dispose: () => { plate.width = sky.width = 1; } };
    };
  } });
  void stage.wake();
}
/** The middle of the name is on the screen, and on a wide one it is clear of the words. */
const inside = (m: Mark, x: number, y: number, w: number, h: number, s: Stage) => { const a = x + m.x * w, b = y + m.y * h; return a > (s.wide ? s.w * 0.44 : 30) && a < s.w - 30 && b > (s.wide ? 60 : 50) && b < s.h - 16; };

function layer(s: Stage, draw: (g: Ctx) => void): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = Math.round(s.w * s.dpr);
  c.height = Math.round(s.h * s.dpr);
  const g = context(c);
  g.scale(s.dpr, s.dpr);
  g.imageSmoothingQuality = 'high';
  draw(g);
  return c;
}
/** The same photo as an old glass plate: clear, with black stars. */
function negative(g: Ctx): void {
  const d = g.getImageData(0, 0, g.canvas.width, g.canvas.height), p = d.data, [r, u, b] = hexToRgb(GLASS);
  for (let i = 0; i < p.length; i += 4) {
    const dark = Math.min(1, ((p[i]! * 0.3 + p[i + 1]! * 0.59 + p[i + 2]! * 0.11) / 235) ** 1.25);
    p[i] = r - (r - 26) * dark; p[i + 1] = u - (u - 26) * dark; p[i + 2] = b - (b - 30) * dark;
  }
  g.putImageData(d, 0, 0);
}

async function showExample(): Promise<void> {
  try {
    const [picture, e] = await example;
    result({ picture, w: picture.width, h: picture.height, seen: e, night: e.night, when: null, example: e });
  } catch { sorry('lost'); }
}

/* 2. Look at the photo */
async function look(file: File): Promise<void> {
  show('wait', `<div class="doing"><div class="frame"></div><h1 role="status">${both('Opening your photo', 'Abrindo sua foto')}</h1><p>${both('The photo stays on your device.', 'A foto fica no seu aparelho.')}</p><p>${button('stop', both('Stop', 'Parar'))}</p></div>`);
  const mine = step, status = main.querySelector('h1')!;
  on('stop', () => { stop(); start(); });
  let photo: Photo;
  try {
    // Everything heavy comes only now, after a photo was chosen
    const open = await import('./photo');
    try { photo = await open.openPhoto(file); } catch (error) { if (mine === step) sorry(error instanceof open.Refused ? error.why : 'not-photo'); return; }
  } catch { if (mine === step) sorry('lost'); return; }
  if (mine !== step) return;
  photo.picture.setAttribute('aria-hidden', 'true');
  main.querySelector('.frame')!.append(photo.picture);
  stop();
  worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
  worker.addEventListener('error', () => { if (mine === step) sorry('lost'); });
  worker.addEventListener('message', (e: MessageEvent<Reply>) => {
    const r = e.data;
    if (mine !== step) return;
    if (r.did === 'step') status.innerHTML = r.step === 'stars' ? both('Looking for the stars', 'Procurando as estrelas') : both('Comparing with the sky', 'Comparando com o céu');
    else if (r.did === 'lost') sorry('lost');
    else if (r.did === 'look') {
      if (TIMED) took(r);
      if (r.why) sorry(r.why === 'few points' ? 'few' : r.why === 'time' ? 'time' : 'fit');
      else result({ picture: photo.picture, w: photo.w, h: photo.h, seen: r, night: null, when: photo.when });
    }
  });
  const { w, h, gray } = photo, ask: Ask = { do: 'look', w, h, gray, base: new URL(BASE, location.href).href, limit: LIMIT };
  worker.postMessage(ask, [gray.buffer]);
}
const stop = () => { worker?.terminate(); worker = undefined; };
/** How long it took on this device. Only the file for the test on a phone says it: see modules/sky/onefile.mjs. */
const took = (r: Seen) => { const s = (v: number, l: string) => (v / 1000).toLocaleString(l, { maximumFractionDigits: 1 }); sheet.querySelector('.took')!.innerHTML = both(`Your last photo took ${s(r.ms, 'en')} s on this device, ${s(r.search, 'en')} s of them searching.`, `Sua última foto levou ${s(r.ms, 'pt-BR')} s neste aparelho, ${s(r.search, 'pt-BR')} s deles na busca.`); };

function sorry(why: keyof typeof words.sorry): void {
  stop();
  const { title, tip } = words.sorry[why];
  show('sorry', `<div class="doing"><h1>${of(title)}</h1><p>${of(tip)}</p><p class="go">${button('choose', both('Choose another photo', 'Escolher outra foto'), 'main')}${button('example', both('See the example', 'Ver o exemplo'))}${button('how', HOW)}</p></div>`);
  on('example', () => void showExample());
}

/* 3. The names */
const depth = ({ limit, seen = 0, inside: all = 0 }: Seen): string => {
  if (limit === null || limit === undefined) return seen > all / 2 ? both('The photo goes deeper than the eye can see in the darkest place.', 'A foto vai mais fundo do que o olho alcança no lugar mais escuro.') : '';
  if (limit >= 5.8) return both('The photo shows stars as faint as the eye can see in a very dark place.', 'A foto mostra estrelas tão fracas quanto o olho vê em um lugar bem escuro.');
  if (limit >= 4.2) return both('The photo shows stars as faint as the eye can see in a small town.', 'A foto mostra estrelas tão fracas quanto o olho vê em uma cidade pequena.');
  return both('The photo shows only the brightest ones, as the eye sees in a big city.', 'A foto mostra só as mais brilhantes, como o olho vê em uma cidade grande.');
};
const many = (r: Seen): string => {
  const n = r.seen ?? 0;
  return `${n > 1 ? both(`At least ${n.toLocaleString('en')} known stars show in this photo.`, `Pelo menos ${n.toLocaleString('pt-BR')} estrelas conhecidas aparecem nesta foto.`) : ''} ${depth(r)}`;
};

function result(x: Shown): void {
  const { seen, example: ready } = x, f = seen.figures ?? [], mine = step + 1;
  const title = f.length ? both(`This is the sky of ${list(f.map((t) => t.en), 'and')}`, `Este é o céu de ${list(f.map((t) => t.pt), 'e')}`) : both('We know this sky', 'Reconhecemos este céu');
  show('result', `<section class="s photo" style="--glass:#130e16;--ratio:${x.w / x.h}"><div class="stage"><canvas aria-hidden="true"></canvas></div></section>
<div class="tell"><h1>${title}</h1><p>${many(seen)}</p>${seen.mirrored ? `<p>${both('The photo is mirrored, as the front camera makes them.', 'A foto está espelhada, como faz a câmera da frente.')}</p>` : ''}<p class="unknown" hidden></p>
<div class="go save">${ready ? '' : `<a class="pill main" data-save download>${both('Save the picture', 'Salvar a imagem')}</a>`}${shareHtml({ path: '/sky/', say: { en: 'The names of the stars in this photo. Try with yours:', pt: 'O nome das estrelas desta foto. Tente com a sua:' } })}${button('choose', ready ? CHOOSE : both('Another photo', 'Outra foto'), ready ? 'main' : '')}</div>
<h2>${both('What was going on there that night', 'O que acontecia ali naquela noite')}</h2><div class="night" aria-live="polite"></div>
<p class="go">${button('how', HOW)}</p></div>`);
  const section = main.querySelector<HTMLElement>('section')!, marks = (): Mark[] => (ready ? (seen.marks ?? []) : [...(seen.marks ?? []).filter((m) => !x.night || m.kind !== 'unknown'), ...(x.night?.marks ?? [])]);
  const paintNames = (g: Ctx, w: number, h: number, lang: Lang, size: number, kept?: Box[]) => { g.drawImage(x.picture, 0, 0, w, h); drawNames(g, w, h, seen.lines ?? [], marks(), lang, size, kept); };
  /** On the screen, the light rests at the left, with its round handle near the bottom. */
  const onScreen = (s: Stage) => (g: Ctx) => paintNames(g, s.w, s.h, s.lang, s.wide ? 16 : 13, [[0, 0, s.w * 0.02 + 9, s.h], [0, s.h - 80, s.w * 0.02 + 30, s.h]]);
  let again = () => {}, crossed = false;
  stage = mountStage({ section, where: 'page', example: 'photo', load: async () => (s) => {
    let named = layer(s, onScreen(s));
    again = () => { named = layer(s, onScreen(s)); s.repaint(); };
    // The light crosses the photo once, and the names stay, also for who goes down to read and comes back
    return { drawOld: (g) => g.drawImage(x.picture, 0, 0, s.w, s.h), drawNew: (g) => g.drawImage(named, 0, 0, s.w, s.h), rest: 0.02, path: (t) => { crossed ||= t > 2.9; return crossed ? 0.02 : 0.02 + 0.96 * (1 - Math.min(1, Math.max(0, (t - 0.5) / 2.4))) ** 2; }, dispose: () => { named.width = 1; } };
  } });
  void stage.wake();

  /** The picture that goes out: drawn again, so nothing hidden in the photo can go along. */
  let address = '';
  const make = () => {
    const c = document.createElement('canvas'), foot = Math.round(Math.max(x.picture.width, x.picture.height) * 0.028), lang = getLang();
    c.width = x.picture.width;
    c.height = x.picture.height + foot;
    const g = context(c);
    paintNames(g, x.picture.width, x.picture.height, lang, Math.max(x.picture.width, x.picture.height) / 62);
    g.fillStyle = '#130e16';
    g.fillRect(0, x.picture.height, c.width, foot);
    g.fillStyle = '#fff6e6';
    g.font = `600 ${foot * 0.55}px "Schibsted Grotesk Variable",system-ui,sans-serif`;
    g.textBaseline = 'middle';
    g.fillText('oldlight.refute.science/sky', foot * 0.5, x.picture.height + foot / 2);
    c.toBlob((b) => {
      c.width = 1;
      if (!b || step !== mine) return;
      const file = new File([b], lang === 'pt' ? 'que-ceu-e-este.jpg' : 'what-sky-is-this.jpg', { type: 'image/jpeg' }), a = main.querySelector<HTMLAnchorElement>('[data-save]');
      URL.revokeObjectURL(address);
      address = URL.createObjectURL(file);
      if (a) { a.href = address; a.download = file.name; }
      givePicture(main.querySelector('.share')!, file);
    }, 'image/jpeg', 0.9);
  };
  let wait = setTimeout(make, 400);
  const redo = () => { clearTimeout(wait); wait = setTimeout(make, 400); };
  tongue = redo;
  leave = () => { clearTimeout(wait); URL.revokeObjectURL(address); tongue = undefined; };
  initShare(main);

  const strange = () => {
    const p = main.querySelector<HTMLElement>('.unknown')!, n = marks().filter((m) => m.kind === 'unknown').length;
    p.hidden = !n;
    p.innerHTML = n ? both(`${n === 1 ? 'The green ring marks a point that is' : 'The green rings mark points that are'} not on our lists. We do not know yet. Most often it is a plane, a satellite, a lamp, a flaw of the photo${x.night ? '' : ' or a planet, which we can tell with the date'}.`, `${n === 1 ? 'O círculo verde marca um ponto que não está' : 'Os círculos verdes marcam pontos que não estão'} nas nossas listas. Não sabemos ainda. Quase sempre é um avião, um satélite, uma lâmpada, um defeito da foto${x.night ? '' : ' ou um planeta, que dá para saber com a data'}.`) : '';
  };
  strange();

  const box = main.querySelector<HTMLElement>('.night')!;
  if (ready) { box.innerHTML = nightHtml(ready.night, ready.day); return; }
  const w = x.when;
  box.innerHTML = `<form><label for="when">${w ? both('The photo says it was taken at this time. Is it right?', 'A foto diz que foi tirada nesta hora. Está certo?') : both('The photo does not say when it was taken. Do you remember?', 'A foto não diz quando foi tirada. Você lembra?')}</label>
<input id="when" type="datetime-local" required min="1900-01-01T00:00" max="2049-12-31T23:59" value="${w?.local ?? ''}"><button class="pill main" type="submit">${w ? both('Yes, show it', 'Sim, mostrar') : both('Show it', 'Mostrar')}</button></form>
<div class="there"><p>${both('Without the date we cannot tell which planets were there, or if a star had just exploded.', 'Sem a data, não dá para saber que planetas estavam ali, nem se uma estrela tinha acabado de explodir.')}</p></div>`;
  box.querySelector('form')!.addEventListener('submit', (e) => {
    e.preventDefault();
    const local = box.querySelector('input')!.value, when = moment(local, w?.zone ?? null);
    if (!Number.isFinite(when) || !worker) return;
    worker.addEventListener('message', (m: MessageEvent<Reply>) => {
      if (m.data.did !== 'night' || step !== mine) return;
      x.night = m.data;
      box.querySelector('.there')!.innerHTML = nightHtml(m.data, local.slice(0, 10));
      again();
      strange();
      redo();
    }, { once: true });
    worker.postMessage({ do: 'night', when } satisfies Ask);
  });
}

const day = (d: string, l: string) => new Date(`${d}T12:00:00Z`).toLocaleDateString(l, { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const short = (d: string, l: string) => new Date(`${d}T12:00:00Z`).toLocaleDateString(l, { day: 'numeric', month: 'long', timeZone: 'UTC' });
function nightHtml(n: Night, when: string): string {
  const out: string[] = [], seen = n.planets.filter((p) => p.seen).map((p) => p.name), missed = n.planets.filter((p) => !p.seen).map((p) => p.name), names = (all: Text[], l: Lang) => list(all.map((t) => t[l]), l === 'pt' ? 'e' : 'and');
  if (seen.length) out.push(both(`${names(seen, 'en')} ${seen.length > 1 ? 'were' : 'was'} there. Look for the yellow name in the photo.`, `${names(seen, 'pt')} ${seen.length > 1 ? 'estavam' : 'estava'} ali. Procure o nome em amarelo na foto.`));
  if (missed.length) out.push(both(`${names(missed, 'en')} should be in this piece of sky, but we do not see a point in the place.`, `${names(missed, 'pt')} ${missed.length > 1 ? 'deveriam' : 'deveria'} estar neste pedaço de céu, mas não vemos um ponto no lugar.`));
  if (n.moon) out.push(both('The Moon was more or less in the wide ring.', 'A Lua estava mais ou menos no círculo largo.'));
  if (!n.planets.length && !n.moon) out.push(both('No planet was in this piece of sky, and neither was the Moon.', 'Nenhum planeta estava neste pedaço de céu, nem a Lua.'));
  // Those that share the same answer go in one sentence
  for (const what of ['nova', 'supernova'] as const) for (const bright of [true, null, false]) {
    const some = n.bursts.filter((b) => b.what === what && b.bright === bright).slice(0, 3), one = some.length === 1;
    if (!some.length) continue;
    const who = (l: Lang) => list(some.map((b) => (l === 'pt' ? `${b.name}, achada em ${short(b.day, 'pt-BR')}` : `${b.name}, found on ${short(b.day, 'en-GB')}`)), l === 'pt' ? 'e' : 'and');
    const start: Text = what === 'nova'
      ? { en: one ? 'A star had a great outburst there, called a nova' : 'Some stars had great outbursts there, called novae', pt: one ? 'Uma estrela teve ali uma grande explosão na superfície, chamada nova' : 'Algumas estrelas tiveram ali grandes explosões na superfície, chamadas novas' }
      : { en: one ? 'In a galaxy far behind, a star exploded, a supernova' : 'In galaxies far behind, stars exploded, called supernovae', pt: one ? 'Em uma galáxia muito atrás, uma estrela explodiu, uma supernova' : 'Em galáxias muito atrás, estrelas explodiram, chamadas supernovas' };
    const could: Text = bright ? { en: `At ${one ? 'its' : 'their'} brightest, ${one ? 'it' : 'they'} could show in a photo like this. We do not know the brightness on that night.`, pt: `No auge, ${one ? 'ela podia' : 'elas podiam'} aparecer em uma foto como esta. Não sabemos o brilho naquela noite.` }
      : bright === false ? { en: `Even at ${one ? 'its' : 'their'} brightest, ${one ? 'it was' : 'they were'} too faint for this photo.`, pt: `Mesmo no auge, ${one ? 'ela era fraca' : 'elas eram fracas'} demais para esta foto.` }
        : { en: `We cannot tell if ${one ? 'it was' : 'they were'} bright enough for this photo.`, pt: `Não dá para saber se ${one ? 'ela era brilhante' : 'elas eram brilhantes'} o bastante para esta foto.` };
    out.push(both(`${start.en}: ${who('en')}. ${could.en}`, `${start.pt}: ${who('pt')}. ${could.pt}`));
  }
  // Only the lists that cover the date were looked at, so only they are named
  const none: Text | null = n.lists.novae && n.lists.supernovae ? { en: 'No nova or supernova of our lists', pt: 'Nenhuma nova ou supernova das nossas listas' }
    : n.lists.novae ? { en: 'No nova of our list', pt: 'Nenhuma nova da nossa lista' }
      : n.lists.supernovae ? { en: 'No supernova of our list', pt: 'Nenhuma supernova da nossa lista' } : null;
  if (!n.bursts.length && none) out.push(both(`${none.en} was there around that date.`, `${none.pt} estava ali perto dessa data.`));
  if (!n.lists.novae) out.push(both('Our list of novae does not cover this date.', 'Nossa lista de novas não cobre esta data.'));
  if (!n.lists.supernovae) out.push(when > '2020' ? both('Our list of supernovae ends in 2020, before this date.', 'Nossa lista de supernovas termina em 2020, antes desta data.') : both('Our list of supernovae does not cover this date.', 'Nossa lista de supernovas não cobre esta data.'));
  return `<p><strong>${both(day(when, 'en-GB'), day(when, 'pt-BR'))}</strong></p>${out.map((t) => `<p>${t}</p>`).join('')}`;
}

let tongue: (() => void) | undefined;
onLang(() => tongue?.());
initLang();
initShare();
if (reduced.matches) main.classList.add('still');
start();
