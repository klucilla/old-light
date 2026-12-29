/** "Adopt an asteroid": choose, watch, answer one question, take a certificate. */
import { shareHtml } from '../../shared/blocks';
import { getLang, initLang, onLang } from '../../shared/i18n';
import { context } from '../../shared/paint';
import { givePicture, initShare } from '../../shared/share';
import { mountStage, reduced, twinText, type Mounted } from '../../shared/stage';
import { fontsReady } from '../../shared/theme';
import type { Example, Text } from '../../shared/types';
import './adopt.css';
import { GLASS, paper, toFile } from './paper';
import { load, loadQueue, lot, open, type Loaded, type Piece, type Queue } from './piece';
import { compare, inWords } from './size';
import { constellation, fly, keepsake, loadSky, span, type Sky } from './sky';
import { answer, flush, mine, said, taught, teach, type Said } from './store';
import { SAMPLE, watch } from './watch';
import words from './words.json';

const main = document.querySelector<HTMLElement>('main.adopt')!;
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const both = (en: string, pt: string) => `<span data-l="en">${esc(en)}</span><span data-l="pt" lang="pt-BR">${esc(pt)}</span>`;
const of = (t: Text) => both(t.en, t.pt);
const button = (does: string, text: string, more = '') => `<button class="pill ${more}" type="button" data-do="${does}">${text}</button>`;
const TEST = both('Test: we have already looked at these', 'Teste: estes nós já olhamos');
const HOW = both('How do we know?', 'Como sabemos?');

let queue: Queue;
let taken: string[] = [];
let looks: Said['looks'];
const hear = (s: Said) => {
  taken = [...new Set([...taken, ...s.done])];
  looks = s.looks ?? looks;
};
/** How many people have already looked. Nothing, when the server did not say. */
const people = (p: Piece, first: string) => {
  if (!looks || queue.looked) return '';
  const n = looks[p.id] ?? 0;
  return n ? both(`${n} of 5 ${n === 1 ? 'has' : 'have'} already looked`, `${n} de 5 já ${n === 1 ? 'olhou' : 'olharam'}`) : first;
};
let stage: Mounted | undefined;
let leave: (() => void) | undefined;
/** Every step has a number, so that what arrives late from an older step is dropped. */
let step = 0;

/** Clears the last step and puts the next one on the page. */
function show(name: string, html: string): HTMLElement {
  step++;
  leave?.();
  leave = undefined;
  stage?.sleep();
  stage = undefined;
  main.dataset.step = name;
  main.innerHTML = html;
  scrollTo({ top: 0, behavior: 'instant' });
  const heading = main.querySelector<HTMLElement>('h1');
  if (heading && step > 1) {
    heading.tabIndex = -1;
    heading.focus({ preventScroll: true });
  }
  return main;
}
const on = (name: string, act: (b: HTMLButtonElement) => void) => {
  for (const b of main.querySelectorAll<HTMLButtonElement>(`[data-do="${name}"]`)) b.addEventListener('click', () => act(b));
};

/* How do we know? One sheet for the whole page */
const sheet = document.createElement('dialog');
sheet.className = 'how';
sheet.setAttribute('aria-labelledby', 'how-adopt');
const lines = (all: Text[]) => all.map((t) => `<p>${of(t)}</p>`).join('');
sheet.innerHTML = `<div class="sheet"><button class="pill close" type="button">${both('Close', 'Fechar')}</button>
<h2 id="how-adopt">${HOW}</h2>${lines(words.story)}
<h3>${both('What happens to your answer', 'O que acontece com a sua resposta')}</h3>${lines(words.after)}
<h3>${both('What we keep', 'O que guardamos')}</h3>${lines(words.kept)}
<h3>${both('What is real here', 'O que é real aqui')}</h3><p>${of(words.real)}</p>
<h3>${both('How this could be wrong', 'Como isto pode estar errado')}</h3><ul>${words.limits.map((t) => `<li>${of(t)}</li>`).join('')}</ul>
<h3>${both('Sources', 'Fontes')}</h3><ul>${words.sources.map((s) => `<li><a href="${esc(s.url)}">${of(s.label)}</a>${'credit' in s && s.credit ? `<p class="credit" lang="en">${esc(s.credit)}</p>` : ''}</li>`).join('')}</ul></div>`;
document.body.append(sheet);
sheet.addEventListener('click', (e) => {
  if (e.target === sheet || (e.target as Element).closest('.close')) sheet.close();
});

/* 1. Choose */
function choose(): void {
  const left = open(queue, taken, mine()), three = lot(left, 3);
  if (!three.length) return finished();
  const month = (p: Piece, lang: string) => new Date(`${p.found}T12:00:00Z`).toLocaleDateString(lang, { month: 'long', year: 'numeric', timeZone: 'UTC' });
  show('choose', `<header><h1>${both('Which one will you look for?', 'Qual deles você vai procurar?')}</h1></header>
<div class="rocks">${three.map((p, i) => `<button class="rock" type="button" data-i="${i}"><canvas aria-hidden="true"></canvas>
<strong>${of(inWords(p.H))}</strong><span>${both(`Known since ${month(p, 'en-GB')}`, `Conhecido desde ${month(p, 'pt-BR')}`)}<small>${people(p, both('Nobody has looked yet', 'Ninguém olhou ainda'))}</small></span></button>`).join('')}</div>
<footer class="foot"><p>${both('Drawings. None of them is on the risk lists of NASA or ESA.', 'Desenhos. Nenhum deles está nas listas de risco da NASA ou da ESA.')}${queue.looked ? ` ${TEST}.` : ''}</p>
<div>${left.length > 3 ? button('others', both('Show others', 'Mostrar outros')) : ''}${button('how', HOW)}</div></footer>`);
  const rocks = [...main.querySelectorAll<HTMLButtonElement>('.rock')];
  rocks.forEach((b, i) => b.addEventListener('click', () => void adopt(three[i]!)));
  on('others', choose);
  on('how', () => sheet.showModal());

  const paint = (t: number) => rocks.forEach((b, i) => {
    const c = b.querySelector('canvas')!, w = c.clientWidth, h = c.clientHeight, k = Math.min(devicePixelRatio || 1, 2);
    if (!w || !h) return;
    if (c.width !== Math.round(w * k)) c.width = Math.round(w * k);
    if (c.height !== Math.round(h * k)) c.height = Math.round(h * k);
    const g = context(c);
    g.setTransform(k, 0, 0, k, 0, 0);
    g.clearRect(0, 0, w, h);
    compare(g, w, h, three[i]!.H, i + three[i]!.H, t);
  });
  paint(0);
  const again = () => paint(0);
  addEventListener('resize', again);
  let next = 0, frame = 0;
  const turn = (now: number) => {
    // One rock at a time, twelve times a second, is enough for something that turns this slowly
    if (now > next && !document.hidden) {
      next = now + 80;
      paint(now / 1000);
    }
    frame = requestAnimationFrame(turn);
  };
  if (!reduced.matches) frame = requestAnimationFrame(turn);
  leave = () => {
    cancelAnimationFrame(frame);
    removeEventListener('resize', again);
  };
}

/* 2. Watch, and 3. answer */
const screen = (heading: string, note: string, example: boolean) => `<section class="s ex${example ? ' sample' : ''}" style="--glass:${example ? SAMPLE : GLASS}">
<div class="layer old"><div class="txt"><h1>${heading}</h1><div class="go"></div></div></div>
<div class="stage"><canvas aria-hidden="true"></canvas>${note ? `<p class="note">${note}</p>` : ''}</div></section>`;

function play(l: Loaded, seconds: number, heading: string, note: string, ended: () => void, example = false): void {
  show('watch', screen(heading, note, example));
  const mineStep = step, section = main.querySelector<HTMLElement>('section')!;
  twinText(section);
  // The scene is made again when the screen turns or the language changes, and the question comes only once
  let asked = false;
  stage = mountStage({ section, where: 'page', example: l.piece.id, load: async () => watch(l, seconds, () => {
    if (asked || mineStep !== step) return;
    asked = true;
    queueMicrotask(ended);
  }, example) });
  void stage.wake();
}

function broken(again: () => void): void {
  show('wait', `<header><h1>${both('The photos did not arrive', 'As fotos não chegaram')}</h1><p>${button('again', both('Try again', 'Tentar de novo'))}</p></header>`);
  on('again', again);
}

/** The example comes first, and only once on a device. It must never look like the real photos. */
async function adopt(piece: Piece): Promise<void> {
  if (taught()) return map(piece);
  show('wait', `<header><h1>${both('First, a quick example', 'Primeiro, um exemplo rápido')}</h1></header>`);
  const now = step;
  try {
    const example = await load(queue, queue.example);
    if (now !== step) return;
    teach();
    play(example, 4, `<span class="unseen">${both('Example.', 'Exemplo.')} </span>${both('Like this. The dot is an asteroid we already know', 'É assim. O ponto é um asteroide que já conhecemos')}`, '', () => {
      for (const box of main.querySelectorAll('.go')) box.innerHTML = button('go', both('Now mine', 'Agora o meu'));
      for (const b of main.querySelectorAll<HTMLElement>('.layer.new button')) b.tabIndex = -1;
      on('go', () => map(piece));
    }, true);
  } catch (error) {
    if (now !== step) return;
    console.error(error);
    broken(() => void adopt(piece));
  }
}

/** Before the photos: where in the sky they are, how many and from when. They arrive while the map moves. */
let stars: Sky | undefined;
function map(piece: Piece): void {
  const n = piece.days.length, { en, pt } = constellation(piece.con);
  show('map', `<canvas role="img"></canvas>
<div class="say"><h1>${piece.far ? both(`We will start here, in the constellation of ${en}`, `Vamos começar por aqui, na constelação ${pt}`) : both(`We will look here, in the constellation of ${en}`, `Vamos olhar aqui, na constelação ${pt}`)}</h1>
<p>${both(`${n} old photos, ${span(piece.days, 'en')}`, `${n} fotos antigas, ${span(piece.days, 'pt')}`)}</p>
<div class="go">${button('go', both('See the photos', 'Ver as fotos'), 'big')}</div></div>`);
  const now = step, c = main.querySelector('canvas')!, photos = load(queue, piece);
  const name = () => c.setAttribute('aria-label', getLang() === 'pt' ? `Mapa do céu, com um círculo na constelação ${pt}` : `Map of the sky, with a circle in the constellation of ${en}`);
  photos.catch(() => {}); // said below, when somebody asks for them
  name();
  // Without the stars the words still say where it is, and the photos go on
  void Promise.all([stars ?? loadSky(), fontsReady()]).then(([s]) => {
    stars = s;
    if (now !== step) return;
    const flight = fly(c, s, piece, reduced.matches, getLang);
    c.addEventListener('pointerdown', () => flight.skip());
    redraw = () => (name(), flight.again());
    leave = () => {
      flight.stop();
      redraw = undefined;
    };
  }).catch((error: unknown) => console.error(error));
  on('go', async (b) => {
    if (b.getAttribute('aria-disabled') === 'true') return;
    b.setAttribute('aria-disabled', 'true');
    const slow = setTimeout(() => (b.innerHTML = both('Bringing the photos', 'Buscando as fotos')), 250);
    try {
      const own = await photos;
      if (now === step) search(own);
    } catch (error) {
      if (now !== step) return;
      console.error(error);
      broken(() => map(piece));
    } finally {
      clearTimeout(slow);
    }
  });
}

function search(l: Loaded): void {
  play(l, 9, both('The old photos are adding up', 'As fotos antigas estão se somando'), queue.looked ? TEST : people(l.piece, both('You are the first person to look', 'Você é a primeira pessoa a olhar')), () => {
    for (const h of main.querySelectorAll('h1')) h.innerHTML = both('Do you see a dot in the circle?', 'Você vê um ponto no círculo?');
    for (const box of main.querySelectorAll('.go')) box.innerHTML = button('yes', both('Yes', 'Sim'), 'big') + button('no', both('No', 'Não'), 'big');
    for (const b of main.querySelectorAll<HTMLElement>('.layer.new button')) b.tabIndex = -1;
    const say = (seen: boolean) => {
      const which = answer(l.piece.id, seen);
      // The list may have changed since the page opened
      void which.then(said).then(hear);
      certificate(l, seen, which);
    };
    on('yes', () => say(true));
    on('no', () => say(false));
    main.querySelector<HTMLElement>('.layer.old h1')?.focus({ preventScroll: true });
  });
}

/* 4. The certificate */
let who = '';
function certificate(l: Loaded, seen: boolean, which: Promise<number | undefined>): void {
  const heading = queue.looked ? both('This was a test. We had already looked here', 'Isto foi um teste. Nós já tínhamos olhado aqui')
    : both('You are among the first people to look here', 'Você está entre as primeiras pessoas a procurar aqui');
  // What this device keeps, and nothing else. An asteroid that has left the list has no place to show
  const every = new Map([...queue.pieces, ...queue.later].map((p) => [p.id, p]));
  const places = [...new Set(mine())].flatMap((id) => every.get(id) ?? []), looked = places.length;
  show('paper', `<div class="sheetlike"><canvas role="img"></canvas></div>
<div class="side"><h1>${heading}</h1>
<figure class="places"><canvas aria-hidden="true"></canvas><figcaption>${looked === 1 ? both('You have looked at 1 place in the sky', 'Você já olhou 1 lugar do céu') : both(`You have looked at ${looked} places in the sky`, `Você já olhou ${looked} lugares do céu`)}</figcaption></figure>
<label for="who">${both('Your first name or a nickname, for the certificate. It leaves this device only if you share it', 'Seu primeiro nome ou um apelido, para a certidão. Ele só sai deste aparelho se você compartilhar')}</label>
<input id="who" type="text" maxlength="40" autocomplete="off" spellcheck="false" value="${esc(who)}">
${shareHtml({ path: '/adopt/', say: { en: 'I looked for a lost asteroid in old photos of the sky. Look for one too:', pt: 'Eu procurei um asteroide perdido em fotos antigas do céu. Procure um também:' } })}
<div class="go">${button('picture', both('Save certificate', 'Salvar certidão'))}${button('video', both('Save video', 'Salvar vídeo'))}${button('more', both('Look for another', 'Procurar outro'))}</div>
<p>${seen ? both('You saw a dot. Now we test it before we say anything.', 'Você viu um ponto. Agora nós testamos antes de dizer qualquer coisa.')
    : both('Seeing nothing is an answer too. If all five people see nothing, this asteroid goes into our list as looked for and not seen, and nobody has to look here again.', 'Não ver nada também é resposta. Se as cinco pessoas não virem nada, este asteroide entra na nossa lista como procurado e não visto, e ninguém precisa procurar aqui de novo.')}</p>
${queue.looked ? '' : `<p>${both('As far as we know, nobody had said if this asteroid was in these photos. A dot is a clue, not a discovery.', 'Até onde sabemos, ninguém tinha dito se este asteroide estava nestas fotos. Um ponto é uma pista, não uma descoberta.')}</p>`}</div>`);
  const now = step, shown = main.querySelector<HTMLCanvasElement>('.sheetlike canvas')!, input = main.querySelector('input')!;
  const box = main.querySelector<HTMLElement>('.side .share')!;
  let made = paper(l, seen, queue.looked, who, getLang());
  /** The certificate goes with the message. It is made before the finger comes: the menu of the phone does not wait. */
  let soon: ReturnType<typeof setTimeout> | undefined;
  const draw = () => {
    if (now !== step) return;
    made = paper(l, seen, queue.looked, who, getLang());
    shown.width = made.width;
    shown.height = made.height;
    context(shown).drawImage(made, 0, 0);
    shown.setAttribute('aria-label', getLang() === 'pt' ? `Certidão de ${who || 'alguém curioso'}, asteroide ${l.piece.name}` : `Certificate of ${who || 'someone curious'}, asteroid ${l.piece.name}`);
    clearTimeout(soon);
    soon = setTimeout(async () => givePicture(box, new File([await toFile(made)], 'old-light.png', { type: 'image/png' })), 250);
  };
  draw();
  void fontsReady(4000).then(draw);
  redraw = draw;
  const dots = () => stars && now === step && keepsake(main.querySelector<HTMLCanvasElement>('.places canvas')!, stars, places);
  void (stars ? Promise.resolve(stars) : loadSky()).then((s) => {
    stars = s;
    dots();
  }).catch((error: unknown) => {
    console.error(error);
    if (now === step) main.querySelector('.places canvas')?.remove();
  });
  addEventListener('resize', dots);
  leave = () => {
    redraw = undefined;
    removeEventListener('resize', dots);
  };
  void which.then((n) => {
    if (n && now === step && !queue.looked) main.querySelector('h1')!.innerHTML = n === 1 ? both('You are the first person to look here', 'Você é a primeira pessoa a olhar aqui')
      : both(`You are number ${n} of the five people who look here`, `Você é a ${n}ª das cinco pessoas que olham aqui`);
  });
  let wait: ReturnType<typeof setTimeout> | undefined;
  input.addEventListener('input', () => {
    who = input.value;
    clearTimeout(wait);
    wait = setTimeout(draw, 120);
  });
  const save = (blob: Blob, kind: string) => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `old-light-${l.piece.id}.${kind}`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 60_000);
  };
  on('picture', async () => {
    clearTimeout(wait);
    draw();
    save(await toFile(made), 'png');
  });
  on('video', async (b) => {
    if (b.getAttribute('aria-disabled') === 'true') return;
    b.setAttribute('aria-disabled', 'true');
    const idle = b.innerHTML;
    try {
      const { makeClip } = await import('../../shared/clip');
      const n = l.photos.length, content = {
        phrase: { en: `${n} old photos, added up. Is asteroid ${l.piece.name} there?`, pt: `${n} fotos antigas somadas. O asteroide ${l.piece.name} está aí?` },
        glass: GLASS, clipSeconds: 13, ...(queue.looked ? { note: { en: 'Test', pt: 'Teste' } } : {}),
      } as unknown as Example;
      const { blob, extension } = await makeClip(watch(l, 9, () => {}), l.piece.id, content, getLang(), (k) => {
        b.innerHTML = both(`Making the video, ${Math.round(k * 100)}%`, `Fazendo o vídeo, ${Math.round(k * 100)}%`);
      });
      save(blob, extension);
      b.innerHTML = idle;
    } catch (error) {
      console.error(error);
      b.innerHTML = both('This browser can\'t make videos', 'Este navegador não faz vídeos');
    }
    b.removeAttribute('aria-disabled');
  });
  on('more', choose);
}
let redraw: (() => void) | undefined;
onLang(() => redraw?.());

function finished(): void {
  show('wait', `<header><h1>${both('That is all for today', 'Por hoje acabou')}</h1><p>${both('There is nothing new for you to look at here. Thank you for looking.', 'Não há mais nada novo para você olhar aqui. Obrigado por procurar.')}</p>
<p><a class="pill main" href="${import.meta.env.BASE_URL}findings/">${both('See what we have found', 'Ver o que já achamos')}</a></p></header>`);
}

async function begin(): Promise<void> {
  try {
    const [q, s] = await Promise.all([loadQueue(), said()]);
    queue = q;
    hear(s);
    choose();
  } catch (error) {
    console.error(error);
    show('wait', `<header><h1>${both('The photos did not arrive', 'As fotos não chegaram')}</h1><p>${button('again', both('Try again', 'Tentar de novo'))}</p></header>`);
    on('again', () => void begin());
  }
}
initLang();
initShare();
void flush();
void begin();
