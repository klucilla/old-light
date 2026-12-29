/** One screen after another: up, wheel, arrows and space bring the next example. "Just watch" does it alone. */
import { keyMeaning } from './band';
import { reduced } from './stage';

/** What a screen can do. A scene with its band, or a story of three photos. */
export interface Playing {
  /** Left and right. False when the key means nothing here. */
  readonly band: { press(key: string): boolean };
  /** Loads and draws. Done when it is on the screen, or when it could not start. */
  wake(): Promise<void>;
  sleep(): void;
  /** "Just watch" is on or off. A scene that moves by itself has no need of it. */
  play?(yes: boolean): void;
}

export interface Slide {
  readonly section: HTMLElement;
  /** Missing on the last screen, which only invites to the next page. */
  readonly scene?: Playing;
  /** How long "just watch" stays here, in seconds. */
  readonly seconds: number;
  /** Runs the first time the slide is close. */
  readonly near?: () => void;
  /** Runs when the visitor has stayed a moment. */
  readonly seen?: () => void;
}

/** How long a screen has to stay to count as seen. */
const A_MOMENT = 1200;

/** `base` is the address of the page, and each screen adds its own name: `/stars/` and `/stars/mira/`. `asked` is the name in the address. */
export function initParade(scroller: HTMLElement, slides: Slide[], { base, asked }: { base: string; asked: string }): { next(): void } {
  const root = document.documentElement;
  let here = -1;
  let heading = 0;
  let staying: ReturnType<typeof setTimeout> | undefined;

  const go = (to: number, quietly = false) => {
    // After the last screen there is only the foot of the page
    if (to >= slides.length) return scroller.scrollTo({ top: scroller.scrollHeight, behavior: reduced.matches ? 'instant' : 'smooth' });
    heading = Math.max(0, to);
    // The keyboard follows: a light band that is out of sight must not keep the focus
    const focused = document.activeElement, section = slides[heading]!.section;
    if (focused?.classList.contains('grip') && !section.contains(focused)) section.querySelector<HTMLElement>('.grip')?.focus({ preventScroll: true });
    scroller.scrollTo({ top: section.offsetTop, behavior: quietly || reduced.matches ? 'instant' : 'smooth' });
  };

  /** Only what is on the screen and its neighbours stay awake, and the neighbours wait for it to be ready. */
  const arrive = async (i: number) => {
    if (i === here) return;
    here = heading = i;
    root.classList.toggle('at-end', !slides[i]!.scene);
    // The first screen needs no name, unless the address asked for it by name
    const name = slides[i]!.section.id;
    history.replaceState(null, '', (slides[i]!.scene && (i || name === asked) ? `${base}${name}/` : base) + location.search);
    clearTimeout(staying);
    staying = setTimeout(() => slides[i]!.seen?.(), A_MOMENT);
    watchFrom(i);
    slides.forEach((s, k) => Math.abs(k - i) > 1 && s.scene?.sleep());
    await slides[i]!.scene?.wake();
    if (i !== here) return;
    slides[i]!.near?.();
    for (const k of [i + 1, i - 1]) {
      if (i !== here) return;
      slides[k]?.near?.();
      await slides[k]?.scene?.wake();
    }
  };
  const look = new IntersectionObserver(
    (all) => {
      for (const e of all) if (e.isIntersecting) void arrive(slides.findIndex((s) => s.section === e.target));
    },
    { root: scroller, threshold: 0.6 },
  );
  for (const s of slides) look.observe(s.section);

  const atFoot = () => heading === slides.length - 1 && scroller.scrollTop > slides[heading]!.section.offsetTop + 8;

  addEventListener('keydown', (e) => {
    const target = e.target as Element;
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]')) return;
    if (e.key === 'Escape') return watch(false);
    if (target.closest('input,textarea,select') || (e.key === ' ' && target.closest('button'))) return;
    const meaning = keyMeaning(e);
    if (!meaning) return;
    if (meaning === 'next') go(heading + 1);
    else if (meaning === 'previous') go(atFoot() ? heading : heading - 1);
    else {
      const band = slides[here]?.scene?.band;
      if (!band) return;
      band.press(e.key);
    }
    e.preventDefault();
  });
  for (const b of document.querySelectorAll('[data-action="next"]')) b.addEventListener('click', () => go(heading + 1));

  /* Just watch */
  let watching = false;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let awake: WakeLockSentinel | undefined;
  const watchFrom = (i: number) => {
    clearTimeout(timer);
    slides.forEach((s, k) => s.scene?.play?.(watching && k === i));
    if (!watching) return;
    // Nothing is shown twice: on the last screen, which says that this was all, it stops
    timer = setTimeout(() => (i + 1 < slides.length ? go(i + 1) : watch(false)), slides[i]!.seconds * 1000);
  };
  const watch = (on: boolean) => {
    if (on === watching) return;
    watching = on;
    root.classList.toggle('watching', on);
    for (const b of document.querySelectorAll('[data-action="watch"]')) b.setAttribute('aria-pressed', String(on));
    if (on) {
      if (!slides[here]?.scene) go(0, true);
      // Neither is allowed everywhere, and the parade works without them
      void root.requestFullscreen?.().catch(() => {});
      void navigator.wakeLock?.request('screen').then((lock) => (watching ? (awake = lock) : void lock.release()), () => {});
    } else {
      if (document.fullscreenElement) void document.exitFullscreen().catch(() => {});
      void awake?.release();
      awake = undefined;
    }
    go(here, true); // the bar left or came back, and every screen has another height
    watchFrom(here);
  };
  for (const b of document.querySelectorAll('[data-action="watch"]')) b.addEventListener('click', () => watch(!watching));
  document.addEventListener('fullscreenchange', () => {
    // A resize moves the screens, so the parade finds its place again
    go(here, true);
    if (!document.fullscreenElement) watch(false);
  });

  const first = slides.findIndex((s) => s.section.id && s.section.id === asked);
  // Also when it is the first one: the browser may hold on to an example that has changed places
  go(Math.max(first, 0), true);
  return { next: () => go(heading + 1) };
}
