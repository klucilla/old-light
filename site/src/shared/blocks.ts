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

/** The foot of every page. `stars` is what GitHub said when the site was built, or null when it did not answer. */
export function footHtml(stars: number | null): string {
  const n = (l: 'en-US' | 'pt-BR') => (stars ?? 0).toLocaleString(l);
  const many: Text | null = stars === null ? null : { en: `${n('en-US')} ${stars === 1 ? 'star' : 'stars'} so far.`, pt: `${n('pt-BR')} ${stars === 1 ? 'estrela' : 'estrelas'} até agora.` };
  return `<footer class="foot">
  <p class="by">${both({ en: 'An open project by', pt: 'Projeto aberto de' })} <a href="https://github.com/klucilla">Klauber Lucilla</a></p>
  <p class="code"><a href="${REPO}">${both({ en: 'See the code', pt: 'Ver o código' })}</a></p>
  <div class="give"><a class="pill" href="${REPO}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.8l2.8 6 6.6.8-4.9 4.5 1.3 6.5-5.8-3.3-5.8 3.3 1.3-6.5L2.6 9.6l6.6-.8z"/></svg>${both({ en: 'Give it a star on GitHub', pt: 'Dar uma estrela no GitHub' })}</a>
  <p>${many ? `${both(many)} ` : ''}${both({ en: 'It asks for a free GitHub account.', pt: 'Pede uma conta gratuita no GitHub.' })}</p></div>
</footer>`;
}
