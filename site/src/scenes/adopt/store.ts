/** What this device remembers, and the answers it sends. With no server, or with the server off, everything else goes on. */
const API = import.meta.env.VITE_ADOPT_API as string | undefined;
const MINE = 'old-light-adopt-mine', WAITING = 'old-light-adopt-waiting', TAUGHT = 'old-light-adopt-taught';

interface Answer { piece: string; seen: boolean }
// Private windows may refuse storage: then the page remembers only while it is open
const spare = new Map<string, unknown>();
const read = <T,>(key: string, none: T): T => {
  try {
    const text = localStorage.getItem(key);
    if (text) return JSON.parse(text) as T;
  } catch { /* falls to the copy in memory */ }
  return (spare.get(key) as T | undefined) ?? none;
};
const write = (key: string, value: unknown) => {
  spare.set(key, value);
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch { /* the copy in memory is enough */ }
};

export const mine = () => read<string[]>(MINE, []);
/** The example shows up once. Where storage is refused, the tab itself remembers, so that a reload does not bring it back. */
export const taught = () => read(TAUGHT, false) || (history.state as Record<string, unknown> | null)?.[TAUGHT] === true;
export function teach(): void {
  write(TAUGHT, true);
  history.replaceState({ ...(history.state as object | null), [TAUGHT]: true }, '');
}

/** The pieces that five people have already answered, and how many people answered each one. No `looks`, no word about it on the page. */
export interface Said { done: string[]; looks?: Record<string, number> }
/** What the server says. Empty when it does not answer in time. */
export async function said(): Promise<Said> {
  if (!API) return { done: [] };
  try {
    const r = await fetch(`${API}/done`, { signal: AbortSignal.timeout(2500), credentials: 'omit' });
    return r.ok ? ((await r.json()) as Said) : { done: [] };
  } catch {
    return { done: [] };
  }
}

/** Which answer mine was, for each piece: 1 is the first. Only the server knows. */
const number = new Map<string, number>();
let sending: Promise<void> | undefined;
/** Sends what is waiting, one at a time. What the server refuses for good is dropped, and the rest waits for the next visit. */
export const flush = (): Promise<void> => (sending ??= send().finally(() => (sending = undefined)));
async function send(): Promise<void> {
  if (!API) return;
  try {
    for (let next = read<Answer[]>(WAITING, [])[0]; next; next = read<Answer[]>(WAITING, [])[0]) {
      const r = await fetch(`${API}/answer`, {
        method: 'POST', headers: { 'content-type': 'application/json' }, credentials: 'omit', referrerPolicy: 'no-referrer',
        body: JSON.stringify({ piece: next.piece, seen: next.seen }), signal: AbortSignal.timeout(6000),
      });
      if (!r.ok && r.status !== 400) break;
      write(WAITING, read<Answer[]>(WAITING, []).slice(1));
      const { look } = (await r.json()) as { look?: number };
      if (look) number.set(next.piece, look);
    }
  } catch { /* the server is off */ }
}
/** Keeps the answer and sends it. Gives which answer it was, or nothing when the server did not say. */
export async function answer(piece: string, seen: boolean): Promise<number | undefined> {
  write(MINE, [...mine(), piece]);
  if (API) write(WAITING, [...read<Answer[]>(WAITING, []), { piece, seen }]);
  await flush();
  return number.get(piece);
}
