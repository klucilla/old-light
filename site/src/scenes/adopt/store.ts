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
export const taught = () => read(TAUGHT, false);
export const teach = () => write(TAUGHT, true);

/** Pieces that five people have already answered. Empty when the server does not answer in time. */
export async function done(): Promise<string[]> {
  if (!API) return [];
  try {
    const r = await fetch(`${API}/done`, { signal: AbortSignal.timeout(2500), credentials: 'omit' });
    return r.ok ? ((await r.json()) as { done: string[] }).done : [];
  } catch {
    return [];
  }
}

let sending = false;
/** Sends what is waiting, one at a time. What the server refuses for good is dropped, and the rest waits for the next visit. */
export async function flush(): Promise<void> {
  if (!API || sending) return;
  sending = true;
  try {
    for (let next = read<Answer[]>(WAITING, [])[0]; next; next = read<Answer[]>(WAITING, [])[0]) {
      const r = await fetch(`${API}/answer`, {
        method: 'POST', headers: { 'content-type': 'application/json' }, credentials: 'omit', referrerPolicy: 'no-referrer',
        body: JSON.stringify({ piece: next.piece, seen: next.seen }), signal: AbortSignal.timeout(6000),
      });
      if (!r.ok && r.status !== 400) break;
      write(WAITING, read<Answer[]>(WAITING, []).slice(1));
    }
  } catch { /* the server is off */ } finally {
    sending = false;
  }
}
export function answer(piece: string, seen: boolean): void {
  write(MINE, [...mine(), piece]);
  if (API) write(WAITING, [...read<Answer[]>(WAITING, []), { piece, seen }]);
  void flush();
}
