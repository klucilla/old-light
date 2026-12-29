/** What a person tells us with one tap. It waits on this device until the server hears it, and it goes without a name. */
const API = import.meta.env.VITE_ADOPT_API as string | undefined;
const SAID = 'old-light-said', WAITING = 'old-light-say-waiting';

interface Word { about: string; say: string; link?: string }
const read = <T,>(key: string, none: T): T => {
  try {
    return JSON.parse(localStorage.getItem(key) ?? 'null') as T ?? none;
  } catch {
    return none;
  }
};
const write = (key: string, value: unknown) => {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch { /* a private window forgets */ }
};

/** What this device has already said about it. */
export const said = (about: string): string | undefined => read<Record<string, string>>(SAID, {})[about];

/** Keeps it and sends it. The same word about the same thing goes only once. */
export function say(about: string, what: string, link = ''): void {
  if (said(about) === what && !link) return;
  write(SAID, { ...read<Record<string, string>>(SAID, {}), [about]: what });
  write(WAITING, [...read<Word[]>(WAITING, []), { about, say: what, ...(link ? { link } : {}) }].slice(-40));
  void flushWords();
}

let sending: Promise<void> | undefined;
export const flushWords = (): Promise<void> => (sending ??= send().finally(() => (sending = undefined)));
async function send(): Promise<void> {
  if (!API) return;
  try {
    for (let next = read<Word[]>(WAITING, [])[0]; next; next = read<Word[]>(WAITING, [])[0]) {
      const r = await fetch(`${API}/say`, {
        method: 'POST', headers: { 'content-type': 'application/json' }, credentials: 'omit', referrerPolicy: 'no-referrer',
        body: JSON.stringify(next), signal: AbortSignal.timeout(6000),
      });
      if (!r.ok && r.status !== 400) break; // the server is busy or old: it goes on the next visit
      write(WAITING, read<Word[]>(WAITING, []).slice(1));
    }
  } catch { /* the server is off */ }
}
