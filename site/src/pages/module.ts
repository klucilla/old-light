import { initClipButton } from '../shared/clip-button';
import { initFresh } from '../shared/fresh';
import { initLang } from '../shared/i18n';
import { isModule, loadScene, type ModuleId } from '../shared/modules';
import { initParade, type Slide } from '../shared/parade';
import { markSeen, seenIn } from '../shared/seen';
import { initShare } from '../shared/share';
import { mountStage, twinText } from '../shared/stage';
import { askedIn, dayInBrasilia, deal, idOf, type Dealt, type Deck } from '../today/deck';
import { both, dayName, type Day } from '../today/story';
import { mountTale, TALE_SECONDS, taleHtml } from '../today/tale';

const factoryOf = (id: ModuleId) => async () => (await loadScene[id]()).default;
const sceneOf = (el: HTMLElement) => {
  const { scene, example } = el.dataset;
  if (!isModule(scene) || !example) throw new Error(`Unknown scene: ${scene} ${example}`);
  return { id: scene, example, load: factoryOf(scene) };
};
const parade = document.querySelector<HTMLElement>('.parade')!;
const end = document.querySelector<HTMLElement>('.end')!;
const project = parade.dataset.project!;
/** The story in the address. Somebody may have sent it. */
const asked = askedIn(location);

/** When the page stops waiting for the deck, counted from its beginning. The style sheet shows the page at 3 seconds in any case. */
const PATIENCE = 2800;

/** News leave the deck after a month, but their address goes on. */
async function findOld(deck: Deck): Promise<void> {
  if (!/^\d{4}-\d\d-\d\d$/.test(asked) || deck.order.some((name) => idOf(name) === asked)) return;
  const answer = await fetch(`${import.meta.env.BASE_URL}daily/${asked}.json`);
  const story = answer.ok && ((await answer.json()) as Day).stories.find((s) => s.project === project);
  if (!story) return;
  deck.stories[`day/${asked}`] = { ...story, key: `day-${asked}` };
  deck.order.push(`day/${asked}`);
}

/** Puts the stories in the page and in order, and takes out the examples that this device has already seen. Without the deck, the examples stay as they are. */
async function arrange(): Promise<{ deck: Deck; dealt: Dealt } | null> {
  if (!parade.dataset.deck) return null;
  try {
    const answer = await fetch(parade.dataset.deck, { signal: AbortSignal.timeout(Math.max(500, PATIENCE - performance.now())) });
    if (!answer.ok) throw new Error(`${answer.status}`);
    const deck = (await answer.json()) as Deck;
    const day = dayInBrasilia(new Date());
    await findOld(deck).catch(() => {}); // the rest of the page does not depend on it
    const dealt = deal(deck, seenIn(project), day, asked);
    const examples = new Map([...parade.querySelectorAll<HTMLElement>('.ex')].map((x) => [x.id, x]));
    for (const x of examples.values()) x.remove();
    for (const name of dealt.names) {
      const story = deck.stories[name]!;
      if ('photos' in story) end.insertAdjacentHTML('beforebegin', taleHtml(story, idOf(name), `${import.meta.env.BASE_URL}daily/`));
      else {
        const x = examples.get(idOf(name));
        if (x) end.before(x);
      }
      if (name === dealt.opener) {
        const label = `<p class="of-day">${both({ en: 'Story of the day', pt: 'História do dia' })} <span>${both(dayName(day))}</span></p>`;
        end.previousElementSibling?.querySelector('.txt')?.insertAdjacentHTML('afterbegin', label);
      }
    }
    end.classList.toggle('no-more', !dealt.more);
    return { deck, dealt };
  } catch (error) {
    console.warn('The stories did not come, so the page shows its examples', error);
    return null;
  }
}

const told = await arrange();
// The first screen has the title of the page, whichever it is today
[...parade.querySelectorAll('.ex :is(h1,h2)')].filter((h) => h.closest('.txt')).forEach((h, i) => {
  const tag = i ? 'h2' : 'h1';
  if (h.localName === tag) return;
  const other = document.createElement(tag);
  other.id = h.id;
  other.append(...h.childNodes);
  h.replaceWith(other);
});
const keyOf = (section: HTMLElement) => {
  const name = told?.dealt.names.find((x) => idOf(x) === section.id);
  return name && told!.deck.stories[name]!.key;
};
const slides = [...parade.querySelectorAll<HTMLElement>('.ex')].map((section): Slide => {
  const how = section.querySelector<HTMLDialogElement>('dialog.how')!;
  const key = keyOf(section), seen = () => key && markSeen(project, key);
  const wireHow = () => {
    for (const b of section.querySelectorAll('[data-action="how"]')) b.addEventListener('click', () => how.showModal());
    how.addEventListener('click', (e) => {
      if (e.target === how || (e.target as Element).closest('[data-action="close"]')) how.close(); // the backdrop counts as the dialog itself
    });
  };
  if (section.classList.contains('tale')) {
    wireHow();
    return { section, seconds: TALE_SECONDS, scene: mountTale(section, () => go.next()), seen };
  }
  const { id, example, load } = sceneOf(section);
  twinText(section);
  initClipButton(section, id, example, load);
  wireHow();
  return { section, seconds: Number(section.dataset.seconds), scene: mountStage({ section, where: 'page', example, load }), seen };
});

const next = end.querySelector<HTMLElement>('.card')!;
const invitation = mountStage({ section: next, where: 'home', ...sceneOf(next) });
slides.push({ section: end, seconds: 10, near: () => void invitation.wake() });

parade.classList.remove('wait');
const go = initParade(parade, slides, { base: `${import.meta.env.BASE_URL}${project}/`, asked });
initLang();
initShare();
initFresh(project);
