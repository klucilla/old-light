/** What this device has already shown. It is kept here, by project, and never leaves. */
const KEY = 'old-light-seen';

function kept(): Record<string, string[]> {
  try {
    const all: unknown = JSON.parse(localStorage.getItem(KEY) ?? '{}');
    return all && typeof all === 'object' && !Array.isArray(all) ? (all as Record<string, string[]>) : {};
  } catch {
    return {}; // private windows may refuse storage: every visit is then the first one
  }
}
export function seenIn(project: string): Set<string> {
  const mine = kept()[project];
  return new Set(Array.isArray(mine) ? mine : []);
}
export function markSeen(project: string, key: string): void {
  const all = kept(), mine = seenIn(project);
  if (mine.has(key)) return;
  all[project] = [...mine, key];
  try {
    localStorage.setItem(KEY, JSON.stringify(all));
  } catch {
    // The page goes on without remembering.
  }
}
