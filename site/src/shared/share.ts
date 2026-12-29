/** What the button "Share" does. The picture is brought before the finger comes: the menu of the phone does not open for a page that is still downloading. */
import { getLang, pick } from './i18n';
import type { Text } from './types';

const ready = new Map<string, File>();
const given = new WeakMap<Element, File>();
/** A picture made on this device, such as the certificate. */
export const givePicture = (box: Element, file: File): void => void given.set(box, file);

const imageOf = (box: HTMLElement) => box.dataset.image?.replace('*', getLang()) ?? '';
/** Can this browser send a picture to another app? Many on a computer cannot, and then nothing is downloaded. */
const sends = () => typeof navigator.canShare === 'function' && !(navigator as { connection?: { saveData?: boolean } }).connection?.saveData;

async function bring(box: HTMLElement): Promise<void> {
  const url = imageOf(box);
  if (!url || ready.has(url) || given.has(box) || !sends()) return;
  try {
    const r = await fetch(url);
    if (r.ok) ready.set(url, new File([await r.blob()], 'old-light.jpg', { type: 'image/jpeg' }));
  } catch {
    // Without the picture, the sentence and the link go
  }
}

const COPIED: Text = { en: 'Link copied', pt: 'Link copiado' };
async function send(box: HTMLElement): Promise<void> {
  const url = box.dataset.url!, text = box.dataset[getLang()]!;
  const picture = given.get(box) ?? ready.get(imageOf(box));
  // The address goes inside the sentence: some apps take the picture and the words, and drop the address
  const whole: ShareData = { text: `${text} ${url}`, ...(picture ? { files: [picture] } : {}) };
  if (navigator.share) {
    try {
      return await navigator.share(picture && navigator.canShare?.(whole) ? whole : { text, url });
    } catch (error) {
      if ((error as Error).name === 'AbortError') return; // the person changed their mind
    }
  }
  const word = box.querySelector<HTMLElement>('.what')!, before = word.innerHTML;
  try {
    await navigator.clipboard.writeText(`${text} ${url}`);
    word.textContent = pick(COPIED);
    word.role = 'status';
    setTimeout(() => (word.innerHTML = before, word.removeAttribute('role')), 2500);
  } catch {
    // The last way that always works: the address on the screen, to copy by hand
    prompt(text, url);
  }
}

/** How long a story has to stay on the screen before its picture is worth bringing. */
const A_MOMENT = 1200;
let eye: IntersectionObserver | undefined;
/** Wires every share box inside `root`, also the ones that come later if you call it again. */
export function initShare(root: ParentNode = document): void {
  if (!eye) {
    document.addEventListener('click', (e) => {
      const box = (e.target as Element).closest?.('[data-action="share"]')?.closest<HTMLElement>('.share');
      if (box) void send(box);
    });
    const waiting = new Map<Element, ReturnType<typeof setTimeout>>();
    eye = new IntersectionObserver((all) => {
      for (const { target, isIntersecting } of all) {
        clearTimeout(waiting.get(target));
        if (isIntersecting) waiting.set(target, setTimeout(() => void bring(target as HTMLElement), A_MOMENT));
      }
    });
  }
  for (const box of root.querySelectorAll('.share')) eye.observe(box);
}
