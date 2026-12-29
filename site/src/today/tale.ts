/**
 * A story of three photos in the whole screen. It opens with one photo and one question. One button goes on: before, after, now, and then
 * the next story. A finger to the side and the arrows do the same, and the light goes over the photo each time.
 */
import { onLang, pick } from '../shared/i18n';
import type { Playing } from '../shared/parade';
import { reduced } from '../shared/stage';
import { shareHtml } from '../shared/blocks';
import { both, dayName, esc, linkOf, photoDate, sealsOf, sheetHtml, type Photo, type Story } from './story';

/** How long "just watch" stays on each photo. */
const PAUSE = 4500;
export const TALE_SECONDS = (4 * PAUSE) / 1000;

const caption = (p: Photo) => `<p data-when="${p.when}">${photoDate(p)} <span class="said">${both(p.phrase)}</span></p>`;
const NEXT = `<button class="next" type="button" data-action="next"><span class="vh">${both({ en: 'Next story', pt: 'Próxima história' })}</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>`;

export function taleHtml(s: Story, id: string, base: string): string {
  const cover = s.cover ?? 'after';
  const seals = [...(s.kind === 'new' ? [{ en: `news of ${dayName(s.day).en}`, pt: `novidade de ${dayName(s.day).pt}` }] : []), ...sealsOf(s)];
  return `<section class="s ex tale" id="${esc(id)}" data-cover="${cover}" data-step="0" style="--p:100" aria-labelledby="${esc(id)}-q">
  <div class="layer old"><div class="txt">
    <h2 id="${esc(id)}-q">${both(s.question)}</h2>
    <div class="go"><button class="pill main" type="button" data-action="on"><span class="ask-it">${both({ en: 'See the answer', pt: 'Ver a resposta' })}</span><span class="go-on">${both({ en: 'Go on', pt: 'Continuar' })}</span><span class="done">${both({ en: 'Next story', pt: 'Próxima história' })}</span></button><button class="pill" type="button" data-action="how">${both({ en: 'How do we know?', pt: 'Como sabemos?' })}</button></div>
    ${seals.length ? `<p class="tags">${seals.map((x) => `<span class="tag">${both(x)}</span>`).join('')}</p>` : ''}
    ${NEXT}
  </div></div>
  ${shareHtml(linkOf(s, base))}
  <div class="stage">
    ${s.photos.map((p) => `<div class="shot-of${p.plate ? ' plate' : ''}" data-when="${p.when}"><img data-src="${base}photos/${p.file}" width="${p.w}" height="${p.h}" alt="${esc(p.alt.en)}" data-en="${esc(p.alt.en)}" data-pt="${esc(p.alt.pt)}" decoding="async" draggable="false">${p.drawn ? `<p class="note">${both({ en: 'A drawing', pt: 'Desenho' })}</p>` : ''}</div>`).join('\n    ')}
    <div class="light" aria-hidden="true"></div>
    <div class="ticks" aria-hidden="true"><i></i><i></i><i></i></div>
    <div class="caps" aria-live="polite">${s.photos.map(caption).join('')}</div>
  </div>
  ${sheetHtml(s, id, { en: 'This story is from our archive. The sources are below.', pt: 'Esta história é do nosso acervo. As fontes estão abaixo.' })}
</section>`;
}

const WHEN = ['before', 'after', 'now'] as const;

export function mountTale(section: HTMLElement, onward: () => void): Playing {
  const stage = section.querySelector<HTMLElement>('.stage')!;
  const shots = Object.fromEntries([...stage.querySelectorAll<HTMLElement>('.shot-of')].map((x) => [x.dataset.when, x])) as Record<Photo['when'], HTMLElement>;
  const cover = section.dataset.cover as Photo['when'];
  const at = (step: number) => (step ? WHEN[step - 1]! : cover);
  const image = (when: Photo['when']) => shots[when].querySelector('img')!;
  let step = 0, turn = 0;
  let playing: ReturnType<typeof setInterval> | undefined;

  const words = () => {
    for (const when of WHEN) image(when).alt = pick({ en: image(when).dataset.en!, pt: image(when).dataset.pt! });
  };
  onLang(words);
  words();

  /** Asks for a photo once. Done when it can be shown, or when it will not come. */
  const fetchPhoto = async (when: Photo['when']) => {
    const img = image(when);
    img.src ||= img.dataset.src!;
    await img.decode().catch(() => {});
  };
  const settle = () => {
    for (const when of WHEN) shots[when].classList.toggle('on', when === at(step)), shots[when].classList.remove('in');
    stage.classList.remove('sweep', 'back');
  };
  const show = async (to: number) => {
    const mine = ++turn, back = to < step, from = at(step);
    settle();
    step = to;
    section.dataset.step = String(to);
    for (const p of stage.querySelectorAll<HTMLElement>('.caps p')) p.classList.toggle('on', to > 0 && p.dataset.when === at(to));
    if (at(to) === from) return settle();
    await fetchPhoto(at(to));
    if (mine !== turn) return;
    if (reduced.matches) return settle();
    shots[at(to)].classList.add('in');
    stage.classList.toggle('back', back);
    stage.classList.add('sweep');
  };
  stage.addEventListener('animationend', (e) => {
    if ((e.target as Element).classList.contains('in')) settle();
  });

  const on = () => (step < 3 ? void show(step + 1) : onward());
  const back = () => void (step && show(step - 1));
  section.querySelector('[data-action="on"]')!.addEventListener('click', on);

  let down: PointerEvent | undefined;
  stage.addEventListener('pointerdown', (e) => (down = e.button ? undefined : e));
  stage.addEventListener('pointercancel', () => (down = undefined));
  stage.addEventListener('pointerup', (e) => {
    if (!down) return;
    const x = e.clientX - down.clientX, y = e.clientY - down.clientY;
    down = undefined;
    if (Math.abs(x) > 40 && Math.abs(x) > Math.abs(y)) return x < 0 ? on() : back();
    if (Math.hypot(x, y) > 10) return;
    const box = stage.getBoundingClientRect();
    if (e.clientX < box.left + box.width * 0.3) back();
    else on();
  });

  return {
    band: {
      press(key: string) {
        if (key === 'ArrowRight') on();
        else if (key === 'ArrowLeft') back();
        else return false;
        return true;
      },
    },
    async wake() {
      await fetchPhoto(cover);
      if (section.dataset.ready !== 'true') settle();
      section.dataset.ready = 'true';
      for (const when of WHEN) void fetchPhoto(when);
    },
    sleep() {
      this.play!(false);
      if (step) void show(0);
    },
    play(yes: boolean) {
      clearInterval(playing);
      if (yes) playing = setInterval(() => (step < 3 ? void show(step + 1) : clearInterval(playing)), PAUSE);
    },
  };
}
