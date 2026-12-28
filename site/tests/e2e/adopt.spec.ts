/**
 * "Adopt an asteroid". Nobody may look at the photos of the queue before the visitors, and a failed test takes a picture of the screen.
 * So these tests never load them: every asteroid of the queue shows the known example, and the server is a pretend one.
 */
import { expect, test, type Page } from '@playwright/test';

interface Piece { id: string; name: string; weights: number[]; days: string[] }
interface Queue { looked: boolean; first: number; example: Piece; pieces: Piece[]; later: Piece[] }
type Sent = { piece: string; seen: boolean };

/** The page with the example in the place of every asteroid. `full` is what the server says is complete. */
async function visit(page: Page, { full = () => [] as string[], on = (): boolean => true, path = 'adopt/' } = {}) {
  const sent: Sent[] = [], asked: string[] = [], errors: string[] = [];
  let queue!: Queue;
  page.on('request', (r) => asked.push(`${r.url()} ${r.postData() ?? ''}`));
  page.on('pageerror', (e) => errors.push(e.message));
  await page.route('**/data/adopt/queue.json', async (route) => {
    queue = (await (await route.fetch()).json()) as Queue;
    const hide = (p: Piece) => ({ ...p, weights: queue.example.weights, days: queue.example.days });
    await route.fulfill({ json: { ...queue, pieces: queue.pieces.map(hide), later: (queue.later ?? []).map(hide) } });
  });
  await page.route('**/data/adopt/*.bin', async (route) => {
    const url = route.request().url();
    await route.fulfill({ response: await route.fetch({ url: url.replace(/[^/]+\.bin/, `${queue.example.id}.bin`) }) });
  });
  await page.route('https://*.workers.dev/**', async (route) => {
    if (!on()) return route.abort();
    const headers = { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type' };
    if (route.request().method() === 'OPTIONS') return route.fulfill({ status: 204, headers });
    if (route.request().url().endsWith('/done')) return route.fulfill({ headers, json: { done: full() } });
    sent.push(route.request().postDataJSON() as Sent);
    return route.fulfill({ headers, json: { kept: true } });
  });
  await page.goto(path);
  return { sent, asked, errors, queue: () => queue };
}
const step = (page: Page, name: string) => expect(page.locator(`main[data-step="${name}"]`)).toBeAttached({ timeout: 30_000 });
/** The text is on the page twice, once for each side of the light. Only the copy under the pointer takes the click. */
const press = async (page: Page, does: string) => {
  const all = page.locator(`[data-do="${does}"]`);
  await expect(all.first()).toBeAttached({ timeout: 30_000 });
  await all.first().focus();
  await page.keyboard.press('Enter');
};
/** From the choice to the question. */
async function look(page: Page, first = true) {
  await page.locator('.rock').first().click();
  if (first) await press(page, 'go');
  await expect(page.locator('[data-do="yes"]').first()).toBeAttached({ timeout: 30_000 });
}

test('adopt opens with three rocks and one name of the site', async ({ page }) => {
  const { errors, asked } = await visit(page);
  await step(page, 'choose');
  await expect(page.locator('.rock')).toHaveCount(3);
  await expect(page.locator('.bar a, .brand').filter({ hasText: 'Old Light' })).toHaveCount(1);
  const drawn = await page.locator('.rock canvas').evaluateAll((all) => all.map((c) => {
    const { width, height } = c as HTMLCanvasElement;
    return (c as HTMLCanvasElement).getContext('2d')!.getImageData(0, 0, width, height).data.some((v) => v > 0);
  }));
  expect(drawn).toEqual([true, true, true]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
  const others = asked.map((a) => new URL(a.split(' ')[0]!)).filter((u) => u.protocol.startsWith('http') && u.origin !== new URL(page.url()).origin);
  expect(others.every((u) => u.hostname === 'old-light-adopt.old-light.workers.dev')).toBe(true);
  expect(errors).toEqual([]);
});

test('adopt: the whole way, at its own pace, and the name never leaves the device', async ({ page }) => {
  const { sent, asked, errors } = await visit(page);
  await step(page, 'choose');
  await page.locator('.rock').first().click();
  await expect(page.locator('.note')).toContainText(/Example, already known|Exemplo, já conhecido/);
  await expect(page.locator('[data-do="yes"]').first()).toBeAttached({ timeout: 40_000 });
  await press(page, 'yes');
  await step(page, 'paper');
  await expect.poll(() => sent.length).toBe(1);
  expect(Object.keys(sent[0]!).sort()).toEqual(['piece', 'seen']);
  expect(sent[0]!.seen).toBe(true);
  await page.locator('#who').fill('Maria Teste');
  const file = page.waitForEvent('download');
  await press(page, 'picture');
  expect((await file).suggestedFilename()).toBe(`old-light-${sent[0]!.piece}.png`);
  expect(asked.filter((a) => /Maria|Teste/.test(a))).toEqual([]);
  expect(errors).toEqual([]);
});

test.describe('without movement', () => {
  test.use({ contextOptions: { reducedMotion: 'reduce' } });

  test('adopt: with the server off the answer waits, and goes on the next visit', async ({ page }) => {
    let on = false;
    const { sent, errors } = await visit(page, { on: () => on });
    await step(page, 'choose');
    await look(page);
    await press(page, 'no');
    await step(page, 'paper');
    await press(page, 'more');
    await step(page, 'choose');
    expect(sent).toEqual([]);
    on = true;
    await page.reload();
    await expect.poll(() => sent.length).toBe(1);
    expect(sent[0]!.seen).toBe(false);
    await page.reload();
    await step(page, 'choose');
    expect(sent).toHaveLength(1);
    expect(errors).toEqual([]);
  });

  test('adopt: the front of the queue comes first, and the last group only when all the others are done', async ({ page }) => {
    let full: string[] = [];
    const { queue } = await visit(page, { full: () => full });
    await step(page, 'choose');
    const { pieces, later, first } = queue(), ids = pieces.map((p) => p.id), last = (later ?? []).map((p) => p.id);
    /** What the page offers is seen in the file it asks for. */
    const offered = async () => {
      const file = page.waitForRequest(/data\/adopt\/.*\.bin/);
      await page.locator('.rock').first().click();
      return (await file).url().match(/([^/]+)\.bin/)![1]!;
    };
    await page.evaluate(() => localStorage.setItem('old-light-adopt-taught', 'true'));
    const again = async () => {
      await page.reload();
      await step(page, 'choose');
    };
    await again();
    expect(ids.slice(0, first || ids.length)).toContain(await offered());
    full = ids.slice(0, first);
    await again();
    expect(ids.slice(first)).toContain(await offered());
    full = ids.slice(0, -1);
    await again();
    await expect(page.locator('.rock')).toHaveCount(1);
    expect(await offered()).toBe(ids.at(-1));
    full = ids;
    await page.reload();
    if (last.length) {
      await step(page, 'choose');
      expect(last).toContain(await offered());
    }
    full = [...ids, ...last];
    await page.reload();
    await expect(page.locator('h1')).toContainText(/That is all for today|Por hoje acabou/);
  });

  test('adopt speaks both languages, and explains itself', async ({ page }) => {
    await visit(page, { path: 'adopt/?lang=en' });
    await expect(page.locator('h1')).toHaveText(/^Which one will you look for\?/, { useInnerText: true });
    await page.locator('.lang').click();
    await expect(page.locator('h1')).toHaveText(/^Qual deles você vai procurar\?/, { useInnerText: true });
    await press(page, 'how');
    await expect(page.locator('dialog.how')).toBeVisible();
    await expect(page.locator('dialog.how h2')).toHaveText('Como sabemos?', { useInnerText: true });
    await page.keyboard.press('Escape');
    await expect(page.locator('dialog.how')).toBeHidden();
  });
});
