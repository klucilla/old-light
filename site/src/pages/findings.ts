/** The findings: the filters of the list, and the two photos of one finding that take turns. */
import { getLang, initLang, onLang, pick } from '../shared/i18n';
import { flushWords, say, said } from '../shared/say';
import { initShare } from '../shared/share';
import { reduced } from '../shared/stage';

/** What screen readers hear about a photo cannot be written twice in the page. */
function speak(): void {
  for (const img of document.querySelectorAll<HTMLImageElement>('img[data-pt]')) {
    img.dataset.en ??= img.alt;
    img.alt = (getLang() === 'pt' ? img.dataset.pt : img.dataset.en)!;
  }
}

/* The list */
const chips = [...document.querySelectorAll<HTMLButtonElement>('[data-show]')];
const box = document.querySelector<HTMLElement>('.founds');
function filter(show: string): void {
  for (const b of chips) b.setAttribute('aria-pressed', String(b.dataset.show === show));
  for (const x of box!.querySelectorAll<HTMLElement>('.found')) x.hidden = show !== 'all' && x.dataset.state !== show && x.dataset.state !== 'both';
  box!.classList.toggle('few', show !== 'all');
}
for (const b of chips) b.addEventListener('click', () => filter(b.dataset.show!));

/* One finding: before and after, in the same place, and the light goes over them */
const STAY = 2600;
const turn = document.querySelector<HTMLElement>('.turn');
if (turn) {
  const frame = turn.querySelector<HTMLElement>('.frame')!, buttons = [...turn.querySelectorAll<HTMLButtonElement>('[data-turn]')];
  let timer: ReturnType<typeof setInterval> | undefined, resting: ReturnType<typeof setTimeout> | undefined;
  const show = (which: string) => {
    if (turn.dataset.on === which) return;
    turn.dataset.on = which;
    for (const b of buttons) b.setAttribute('aria-pressed', String(b.dataset.turn === which));
    turn.classList.add('moving');
    clearTimeout(resting);
    resting = setTimeout(() => turn.classList.remove('moving'), 900);
  };
  const other = () => show(turn.dataset.on === 'after' ? 'before' : 'after');
  const stop = () => clearInterval(timer);
  for (const b of buttons) b.addEventListener('click', () => (stop(), show(b.dataset.turn!)));
  frame.addEventListener('click', () => (stop(), other()));
  const ready = Promise.all([...frame.querySelectorAll('img')].map((img) => img.decode().catch(() => {})));
  void ready.then(() => {
    turn.dataset.ready = 'true';
    if (reduced.matches) return;
    // Only while it is on the screen, and never again after a hand has touched it
    new IntersectionObserver((all, eye) => {
      stop();
      if (all.at(-1)!.isIntersecting) timer = setInterval(other, STAY);
      buttons.forEach((b) => b.addEventListener('click', () => eye.disconnect(), { once: true }));
      frame.addEventListener('click', () => eye.disconnect(), { once: true });
    }, { threshold: 0.3 }).observe(frame);
  });
}

/* "Do you think it is wrong?" */
const doubt = document.querySelector<HTMLElement>('.doubt');
void flushWords(); // what waited on this device since the last visit
if (doubt) {
  const about = doubt.dataset.about!, form = doubt.querySelector<HTMLFormElement>('.where')!, thanks = doubt.querySelector<HTMLElement>('.thanks')!;
  const reasons = [...doubt.querySelectorAll<HTMLButtonElement>('[data-say]')];
  const mark = (what: string) => reasons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.say === what)));
  const thank = () => {
    thanks.hidden = false;
    thanks.textContent = pick({ en: 'Thank you. We are going to look at it again.', pt: 'Obrigado. Vamos olhar de novo.' });
  };
  const before = said(about);
  if (before) mark(before), thank();
  for (const b of reasons) b.addEventListener('click', () => {
    const what = b.dataset.say!;
    mark(what);
    form.hidden = what !== 'published';
    if (what === 'published') return form.querySelector('input')!.focus();
    say(about, what);
    thank();
  });
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    say(about, 'published', form.querySelector('input')!.value.trim());
    form.hidden = true;
    thank();
  });
  onLang(() => !thanks.hidden && thank());
}

/** "Yesterday" is a matter of who reads, and when: the page only knows the date. */
function nameTheDay(): void {
  const when = document.querySelector<HTMLElement>('.robot [data-day]');
  if (!when) return;
  const ago = (days: number) => { const d = new Date(); d.setDate(d.getDate() - days); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
  if (when.dataset.day === ago(1)) when.textContent = pick({ en: 'Yesterday', pt: 'Ontem' });
  else if (when.dataset.day === ago(0)) when.textContent = pick({ en: 'Today', pt: 'Hoje' });
}
speak();
onLang(speak);
nameTheDay();
onLang(nameTheDay);
initLang();
initShare();
