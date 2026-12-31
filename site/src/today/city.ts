/**
 * "The sky of your city tonight". The person chooses a city in a list, and the device does the rest: no address is asked,
 * no request goes out, and the city stays here. Without a choice the page does not guess.
 */
import type { Lang, Text } from '../shared/types';
import { both, esc, REPO } from '../shared/blocks';
import { getLang, onLang } from '../shared/i18n';
import cities from './cities.json';
import { Drawing } from './city-draw';
import './city.css';
import { tonight, type Here, type Star, type Tonight } from './heaven';
import sky from './stars.json';
import { clockIn, say, side, time, type City, type Figure } from './tonight';

const KEY = 'old-light-city', TURN = 700, FALL = 2600;
const stars = sky.stars as Star[], figures = sky.figures as Figure[];
const reduced = matchMedia('(prefers-reduced-motion: reduce)');

const PARTS: [Text, (zone: string) => boolean][] = [
  [{ en: 'Americas', pt: 'Américas' }, (z) => z.startsWith('America/')],
  [{ en: 'Europe', pt: 'Europa' }, (z) => /^(Europe|Arctic)\/|Reykjavik/.test(z)],
  [{ en: 'Africa', pt: 'África' }, (z) => /^(Africa|Indian)\/|Cape_Verde/.test(z)],
  [{ en: 'Asia', pt: 'Ásia' }, (z) => z.startsWith('Asia/')],
  [{ en: 'Oceania', pt: 'Oceania' }, (z) => /^(Australia|Pacific)\//.test(z)],
];
/** Old phones do not know the newest time zones. A city with an hour that we cannot tell is not offered. */
const known = (zone: string) => {
  try {
    clockIn(zone);
    return true;
  } catch {
    return false;
  }
};
const nameOf = (c: City, l: Lang) => (l === 'pt' ? c[4] : c[3]);

function options(l: Lang, now: string): string {
  const all = (cities as City[]).filter((c) => known(c[0])), brazil = all.slice(0, all.findIndex((c) => c[3] === 'Lisbon')), rest = all.slice(brazil.length);
  const group = (name: string, some: City[]) => `<optgroup label="${name}">${some.sort((a, b) => nameOf(a, l).localeCompare(nameOf(b, l), l)).map((c) => `<option value="${esc(c[3])}"${c[3] === now ? ' selected' : ''}>${esc(nameOf(c, l))}</option>`).join('')}</optgroup>`;
  return `<option value=""${now ? '' : ' selected'} disabled>${l === 'pt' ? 'Escolha a cidade' : 'Choose a city'}</option>${group(l === 'pt' ? 'Brasil' : 'Brazil', brazil)}${PARTS.map(([name, is]) => group(name[l], rest.filter((c) => is(c[0])))).join('')}`;
}

const link = (url: string, label: Text, credit = '') => `<li><a href="${url}">${both(label)}</a>${credit ? `<p class="credit" lang="en">${esc(credit)}</p>` : ''}</li>`;
const HOW = `<dialog class="how" aria-labelledby="city-how"><div class="sheet">
  <button class="pill close" type="button" data-city="close">${both({ en: 'Close', pt: 'Fechar' })}</button>
  <h2 id="city-how">${both({ en: 'How do we know?', pt: 'Como sabemos?' })}</h2>
  <p>${both({ en: 'Where the Sun, the Moon and the planets are is known many years ahead. Your device counts it for the city and the hour, without asking anybody. The city that you choose stays in this browser.', pt: 'Sabemos com muitos anos de antecedência onde estarão o Sol, a Lua e os planetas. O seu aparelho faz a conta para a cidade e a hora, sem perguntar a ninguém. A cidade que você escolhe fica neste navegador.' })}</p>
  <p>${both({ en: 'We compared this calculation with the one of NASA/JPL in 12 cities and 8 moments, from 2026 to 2030. Planets were off by at most 0.1 degrees, and the Moon by 0.3. The Moon is half a degree wide.', pt: 'Comparamos esta conta com a da NASA/JPL em 12 cidades e 8 momentos, de 2026 a 2030. Os planetas erraram no máximo 0,1 grau, e a Lua, 0,3. A Lua tem meio grau de largura.' })}</p>
  <h3>${both({ en: 'What is real here', pt: 'O que é real aqui' })}</h3>
  <p>${both({ en: 'It is a drawing. The places of the stars, planets and Moon are real, and so are the phase of the Moon and the side it is turned to. The houses are invented. The Moon and the planets are drawn bigger than they look.', pt: 'É um desenho. Os lugares das estrelas, dos planetas e da Lua são reais, e a fase da Lua e o lado para onde ela está virada também. As casas são inventadas. A Lua e os planetas aparecem maiores do que são no céu.' })}</p>
  <h3>${both({ en: 'How this could be wrong', pt: 'Como isto pode estar errado' })}</h3>
  <ul><li>${both({ en: 'Clouds, city lights, hills and buildings do not enter.', pt: 'Nuvens, luzes da cidade, morros e prédios não entram na conta.' })}</li>
  <li>${both({ en: 'We only say that a planet can be seen when it is 10 degrees above the horizon, about a fist at the end of your arm, and the sky is already dark. With a free horizon you may see it a little before.', pt: 'Só dizemos que dá para ver um planeta quando ele está 10 graus acima do horizonte, mais ou menos um punho fechado com o braço esticado, e o céu já está escuro. Com o horizonte livre, talvez você o veja um pouco antes.' })}</li>
  <li>${both({ en: 'The hours are the ones of the city, by the time zone rules that your device knows. A country can change them.', pt: 'As horas são as da cidade, pelas regras de fuso que o seu aparelho conhece. Um país pode mudar essas regras.' })}</li></ul>
  <h3>${both({ en: 'Sources', pt: 'Fontes' })}</h3>
  <ul>${link('https://ssd.jpl.nasa.gov/planets/approx_pos.html', { en: 'Planets: approximate positions, by NASA/JPL', pt: 'Planetas: posições aproximadas, da NASA/JPL' })}
  ${link('https://ssd.jpl.nasa.gov/horizons/', { en: 'The comparison: JPL Horizons', pt: 'A comparação: JPL Horizons' })}
  ${link('https://heasarc.gsfc.nasa.gov/W3Browse/star-catalog/sao.html', { en: "Stars: SAO Star Catalog, Smithsonian, by NASA's HEASARC", pt: 'Estrelas: SAO Star Catalog, Smithsonian, pelo HEASARC da NASA' })}
  ${link('https://heasarc.gsfc.nasa.gov/W3Browse/star-catalog/bsc5p.html', { en: 'Brightness of the stars with a name: Yale Bright Star Catalog, by HEASARC', pt: 'Brilho das estrelas com nome: Yale Bright Star Catalog, pelo HEASARC' })}
  ${link('https://exopla.net/star-names/modern-iau-star-names/', { en: 'Names of the stars: IAU Catalog of Star Names', pt: 'Nomes das estrelas: catálogo da União Astronômica Internacional' })}
  ${link('https://github.com/ofrohn/d3-celestial', { en: 'Figures of the constellations: d3-celestial, by Olaf Frohn', pt: 'Figuras das constelações: d3-celestial, de Olaf Frohn' }, sky.licence)}
  ${link('https://www.naturalearthdata.com/', { en: 'Cities: Natural Earth', pt: 'Cidades: Natural Earth' }, 'Made with Natural Earth.')}
  ${link(`${REPO}/blob/main/modules/sky/city/RULE.md`, { en: 'What we count as right, written before the comparison', pt: 'O que contamos como certo, escrito antes da comparação' })}</ul>
</div></dialog>`;

const FACES: [number, Text][] = [[0, side(0)], [90, side(90)], [180, side(180)], [270, side(270)]];
const around = (d: number) => ((d + 540) % 360) - 180;

export function initCity(): HTMLElement {
  const root = document.createElement('section');
  root.className = 'city-sky';
  root.id = 'today-sky';
  root.setAttribute('aria-labelledby', 'city-title');
  root.innerHTML = `<div class="pick">
    <h2 id="city-title">${both({ en: 'The sky of your city tonight', pt: 'O céu da sua cidade nesta noite' })}</h2>
    <p class="which"><label class="vh" for="city">${both({ en: 'City', pt: 'Cidade' })}</label><select id="city" autocomplete="off"></select></p>
    <p class="keep">${both({ en: 'The city stays on your device.', pt: 'A cidade fica no seu aparelho.' })}</p>
  </div>
  <div class="there" hidden>
    <div class="words" aria-live="polite"><p class="q"></p><p class="help"></p></div>
    <div class="view"><canvas role="img"></canvas>
      <p class="drawn"></p>
      <div class="turn" role="group">${FACES.map(([az, name]) => `<button type="button" data-face="${az}" aria-pressed="false">${both(name)}</button>`).join('')}</div></div>
    <div class="more"><table><thead class="vh"><tr><th scope="col">${both({ en: 'What', pt: 'O quê' })}</th><th scope="col">${both({ en: 'When', pt: 'Quando' })}</th><th scope="col">${both({ en: 'Where', pt: 'Onde' })}</th></tr></thead><tbody></tbody></table>
      <p class="hidden-now"></p><div class="figures"></div>
      <p class="clouds">${both({ en: 'Clouds do not enter in the calculation.', pt: 'Nuvem não entra na conta.' })} <button class="pill" type="button" data-city="how">${both({ en: 'How do we know?', pt: 'Como sabemos?' })}</button></p></div>
  </div>${HOW}`;
  const $ = <E extends Element = HTMLElement>(s: string) => root.querySelector<E>(s)!;
  const pick = $<HTMLSelectElement>('select'), canvas = $<HTMLCanvasElement>('canvas'), there = $('.there'), how = $<HTMLDialogElement>('dialog'), drawing = new Drawing(canvas);

  let city: City | undefined, night: Tonight | undefined, minute = -1, face = 0;
  let turn: { from: number; by: number; since: number } | null = null, fell = 0, seen = false, frame = 0, dirty = true;

  const read = () => {
    try {
      return localStorage.getItem(KEY) ?? '';
    } catch {
      return ''; // Private windows may refuse storage. The page works, and forgets
    }
  };
  const here = (): Here => ({ lat: city![1], lon: city![2] });

  function words(): void {
    if (!city || !night) return;
    const now = Date.now(), w = say(night, now, city, figures), clock = clockIn(city[0]), at = clock(night.when);
    const put = (s: string, html: string) => {
      const e = $(s);
      if (e.innerHTML !== html) e.innerHTML = html; // read aloud only when it changes
    };
    put('.q', both(w.look));
    put('.help', both({ en: w.help.map((h) => h.en).join(' '), pt: w.help.map((h) => h.pt).join(' ') }));
    put('tbody', w.rows.map((r) => `<tr><th scope="row">${both(r.name)}</th><td>${both(r.when)}</td><td>${both(r.where)}</td></tr>`).join(''));
    put('.hidden-now', w.hidden ? both(w.hidden) : '');
    put('.figures', w.figures.length ? `<h3>${both({ en: `Constellations ${night.live ? 'now' : `at ${time(at, 'en')}`}`, pt: `Constelações ${night.live ? 'agora' : `à${at.hour > 1 && at.hour !== 12 ? 's' : ''} ${time(at, 'pt')}`}` })}</h3><ul>${w.figures.map((f) => `<li>${both(f)}</li>`).join('')}</ul>` : '');
    put('.drawn', both({ en: `A drawing, ${time(at, 'en')} in ${city[3]}`, pt: `Desenho, ${time(at, 'pt')} em ${city[4]}` }));
    const l = getLang(), s = side(face);
    canvas.ariaLabel = l === 'pt' ? `Desenho do céu, olhando para o ${s.pt}. As palavras em volta dizem a mesma coisa.` : `Drawing of the sky, looking ${s.en}. The words around it say the same.`;
    $('.turn').ariaLabel = l === 'pt' ? 'Olhar para' : 'Look to';
    for (const b of root.querySelectorAll<HTMLElement>('[data-face]')) b.setAttribute('aria-pressed', String(Math.abs(around(Number(b.dataset.face) - face)) <= 45));
  }

  function count(): void {
    if (!city) return;
    const now = Date.now(), clock = clockIn(city[0]);
    minute = Math.floor(now / 60_000);
    night = tonight(now, here(), stars, (w) => clock(w).minute);
    dirty = true;
    words();
  }

  function choose(name: string, fall: boolean): void {
    city = (cities as City[]).find((c) => c[3] === name && known(c[0]));
    if (!city) return;
    there.hidden = false;
    root.classList.add('chosen');
    count();
    face = night!.target?.az ?? night!.sunAt.az;
    turn = null;
    fell = fall && !reduced.matches ? performance.now() : 0;
    words();
    wake();
  }

  const wake = () => {
    if (!frame && seen && city) frame = requestAnimationFrame(draw);
  };
  function draw(now: number): void {
    frame = 0;
    if (!night || !city) return;
    if (drawing.size()) dirty = true;
    if (turn) {
      const p = Math.min(1, (now - turn.since) / TURN);
      face = (turn.from + turn.by * (1 - (1 - p) ** 3) + 360) % 360;
      if (p === 1) turn = null, words();
      dirty = true;
    }
    if (dirty) drawing.paint({ sky: night, here: here(), stars, figures }, face, getLang()), (dirty = false);
    const out = fell ? Math.min(1, Math.max(0, (now - fell) / FALL)) : 1, still = reduced.matches;
    drawing.frame(now / 1000, out, still);
    canvas.dataset.ready = String(out === 1 && !turn);
    if (!still || turn) wake();
  }
  function look(to: number): void {
    const by = around(to - face);
    if (reduced.matches) (face = to), (dirty = true), words();
    else turn = { from: face, by, since: performance.now() };
    wake();
  }

  pick.addEventListener('change', () => {
    try {
      localStorage.setItem(KEY, pick.value);
    } catch {
      // It works for this visit
    }
    choose(pick.value, true);
  });
  root.addEventListener('click', (e) => {
    const b = (e.target as Element).closest<HTMLElement>('[data-face],[data-city]');
    if (b?.dataset.face) look(Number(b.dataset.face));
    else if (b?.dataset.city === 'how') how.showModal();
    else if (b?.dataset.city === 'close' || e.target === how) how.close();
  });
  let hold: number | null = null;
  canvas.addEventListener('pointerdown', (e) => {
    hold = e.clientX;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (hold === null || !city) return;
    face = (face - (e.clientX - hold) * drawing.degrees + 360) % 360;
    hold = e.clientX;
    turn = null;
    dirty = true;
    wake();
  });
  for (const end of ['pointerup', 'pointercancel']) canvas.addEventListener(end, () => ((hold = null), words()));

  onLang(() => {
    pick.innerHTML = options(getLang(), city?.[3] ?? '');
    dirty = true;
    words();
    wake();
  });
  new IntersectionObserver(([e]) => {
    seen = e!.isIntersecting;
    wake();
  }).observe(root);
  addEventListener('resize', () => ((dirty = true), wake()));
  // The minutes go by, and the night of the page goes with them
  setInterval(() => {
    if (city && Math.floor(Date.now() / 60_000) !== minute) count(), wake();
  }, 5000);
  void document.fonts?.ready.then(() => ((dirty = true), wake()));

  const last = read();
  choose(last, false);
  pick.innerHTML = options(getLang(), city?.[3] ?? '');
  return root;
}
