import type { Lang, Text } from './types';

const KEY = 'old-light-lang';
const listeners = new Set<() => void>();

export const getLang = (): Lang => (document.documentElement.lang.startsWith('pt') ? 'pt' : 'en');
export const pick = (text: Text, lang: Lang = getLang()): string => text[lang];

export function setLang(lang: Lang): void {
  const root = document.documentElement;
  root.lang = lang === 'pt' ? 'pt-BR' : 'en';
  document.title = root.dataset[lang === 'pt' ? 'titlePt' : 'titleEn'] ?? document.title;
  try {
    localStorage.setItem(KEY, lang);
  } catch {
    // Private windows may refuse storage. The page still changes language.
  }
  // The button wins over a language written in the address, also after the page is loaded again
  const url = new URL(location.href);
  if (url.searchParams.has('lang')) {
    url.searchParams.delete('lang');
    history.replaceState(history.state, '', url);
  }
  for (const tell of listeners) tell();
}

export const onLang = (tell: () => void) => void listeners.add(tell);

/** Wires the language button. The markup carries both languages, so nothing needs to be fetched. */
export function initLang(): void {
  if (getLang() === 'pt') document.title = document.documentElement.dataset.titlePt ?? document.title;
  for (const b of document.querySelectorAll('[data-action="lang"]'))
    b.addEventListener('click', () => setLang(getLang() === 'pt' ? 'en' : 'pt'));
}
