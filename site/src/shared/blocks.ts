/** Pieces of HTML that every page uses. Written at build time and also in the browser, so nothing here touches the page. */
import type { Text } from './types';

export const SITE = 'https://oldlight.refute.science';
export const REPO = 'https://github.com/klucilla/old-light';

export const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
export const both = (t: Text) => `<span data-l="en">${esc(t.en)}</span><span data-l="pt" lang="pt-BR">${esc(t.pt)}</span>`;

/** What goes out when somebody shares: one sentence, the address and the picture. */
export interface Link {
  /** From the root of the site: `/stars/mira/`. */
  path: string;
  /** Ends in a way that the address can follow. */
  say: Text;
  /** The picture, with `*` in the place of the language. */
  image?: string | null;
}
const ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V4m0 0L7.5 8.5M12 4l4.5 4.5M5 13v6h14v-6"/></svg>';
/** The sign of WhatsApp, from Simple Icons (CC0). */
const WHATSAPP = '<svg class="wa-sign" viewBox="0 0 24 24" aria-hidden="true"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>';

/** "Share", which opens the menu of the phone, and WhatsApp with the message already written. The second works without any script. */
export function shareHtml({ path, say, image }: Link): string {
  const whatsapp = (l: 'en' | 'pt', words: string) =>
    `<a class="wa" data-l="${l}"${l === 'pt' ? ' lang="pt-BR"' : ''} href="https://wa.me/?text=${encodeURIComponent(`${say[l]} ${SITE}${path}`)}" target="_blank" rel="noopener">${WHATSAPP}<span class="vh">${words} </span><span class="word">WhatsApp</span></a>`;
  return `<div class="share" data-url="${SITE}${esc(path)}" data-en="${esc(say.en)}" data-pt="${esc(say.pt)}"${image ? ` data-image="${esc(image)}"` : ''}><button class="pill" type="button" data-action="share">${ARROW}<span class="what">${both({ en: 'Share', pt: 'Compartilhar' })}</span></button>${whatsapp('en', 'Send on')}${whatsapp('pt', 'Mandar no')}</div>`;
}

/** The way out of a page: one sentence and one button, so that no page is a dead end. */
export const onwardHtml = (text: Text, label: Text, url: string): string =>
  `<nav class="onward"><p>${both(text)}</p><a class="pill main" href="${esc(url)}">${both(label)}</a></nav>`;

const icon = (path: string) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>`;
/** The foot of every page: three icons, each with one word. `link` is what goes out from here. */
export function footHtml({ path, say, image }: Link): string {
  const words = (word: Text, more: Text) => `${both(word)}<span class="vh">${both(more)}</span>`;
  return `<footer class="trio">
  <div class="share" data-url="${SITE}${esc(path)}" data-en="${esc(say.en)}" data-pt="${esc(say.pt)}"${image ? ` data-image="${esc(image)}"` : ''}><button type="button" data-action="share">${ARROW}<span class="what">${both({ en: 'Share', pt: 'Compartilhar' })}</span></button></div>
  <a href="${REPO}">${icon('M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5M13.6 4.5l-3.2 15')}<span>${words({ en: 'Code', pt: 'Código' }, { en: ', on GitHub', pt: ', no GitHub' })}</span></a>
  <a href="${REPO}">${icon('M12 3.2l2.7 5.7 6.2.8-4.6 4.3 1.2 6.2L12 17.1l-5.5 3.1 1.2-6.2L3.1 9.7l6.2-.8z')}<span>${words({ en: 'Star it', pt: 'Dar estrela' }, { en: ' on GitHub. It asks for a free account', pt: ' no GitHub. Pede uma conta gratuita' })}</span></a>
</footer>`;
}
