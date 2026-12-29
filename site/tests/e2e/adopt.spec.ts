/**
 * "Adopt an asteroid". Nobody may look at the photos of the queue before the visitors, and a failed test takes a picture of the screen.
 * So these tests never load them: every asteroid of the queue shows the known example, and the server is a pretend one.
 */
import { expect, test, type Page } from '@playwright/test';

interface Piece { id: string; name: string; weights: number[]; days: string[] }
interface Queue { looked: boolean; first: number; example: Piece; pieces: Piece[]; later: Piece[] }
type Sent = { piece: string; seen: boolean };

/**
 * The page with the example in the place of every asteroid. `full` is what the server says is complete.
 * `far` makes all of them travel a long way, or none. `looks` is how many people have looked at each one. Without it, the server is the first version, which does not say.
 */
async function visit(page: Page, { full = () => [] as string[], on = (): boolean => true, path = 'adopt/', far = undefined as boolean | undefined, looks = undefined as ((q: Queue) => Record<string, number>) | undefined } = {}) {
  const sent: Sent[] = [], asked: string[] = [], errors: string[] = [];
  let queue!: Queue, came!: () => void;
  const arrived = new Promise<void>((done) => (came = done)); // the page asks for the queue and for the server at the same time
  page.on('request', (r) => asked.push(`${r.url()} ${r.postData() ?? ''}`));
  page.on('pageerror', (e) => errors.push(e.message));
  await page.route('**/data/adopt/queue.json', async (route) => {
    queue = (await (await route.fetch()).json()) as Queue;
    came();
    const hide = (p: Piece) => ({ ...p, weights: queue.example.weights, days: queue.example.days, ...(far === undefined ? {} : { far }) });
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
    if (looks) await arrived;
    if (route.request().url().endsWith('/done')) return route.fulfill({ headers, json: { done: full(), ...(looks ? { looks: looks(queue) } : {}) } });
    const got = route.request().postDataJSON() as Sent;
    sent.push(got);
    return route.fulfill({ headers, json: { kept: true, ...(looks ? { look: (looks(queue)[got.piece] ?? 0) + 1 } : {}) } });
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
  await step(page, 'map');
  await press(page, 'go');
  await expect(page.locator('[data-do="yes"]').first()).toBeAttached({ timeout: 30_000 });
}

test('adopt opens with three rocks and one name of the site', async ({ page }) => {
  const { errors, asked } = await visit(page);
  await step(page, 'choose');
  await expect(page.locator('.rock')).toHaveCount(3);
  await expect(page.locator('.brand')).toHaveCount(1);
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

test('adopt: the map says that it only starts there when the asteroid travels far', async ({ page }) => {
  for (const [far, words] of [[true, 'Vamos começar por aqui, na constelação'], [false, 'Vamos olhar aqui, na constelação']] as const) {
    await page.unrouteAll({ behavior: 'ignoreErrors' });
    await visit(page, { far, path: 'adopt/?lang=pt' });
    await page.locator('.rock').first().click();
    if (far) await press(page, 'go'); // the example, which shows up only once
    await step(page, 'map');
    await expect(page.locator('h1')).toContainText(words, { useInnerText: true });
  }
});

test('adopt: the whole way, at its own pace, and the name never leaves the device', async ({ page }) => {
  const { sent, asked, errors } = await visit(page);
  await step(page, 'choose');
  await page.locator('.rock').first().click();
  await expect(page.locator('.sample h1').first()).toContainText(/Example|Exemplo/);
  await press(page, 'go');
  await step(page, 'map');
  await expect(page.locator('h1')).toContainText(/in the constellation of|na constelação/);
  await expect(page.locator('.say p')).toContainText(/35 (old photos, from 15 August to 4 September 2018|fotos antigas, de 15 de agosto a 4 de setembro de 2018)/);
  await press(page, 'go');
  await expect(page.locator('[data-do="yes"]').first()).toBeAttached({ timeout: 40_000 });
  await press(page, 'yes');
  await step(page, 'paper');
  await expect(page.locator('.places')).toContainText(/looked at 1 place in the sky|olhou 1 lugar do céu/);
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
    // The server has it. The page takes it off the list when the reply arrives, a moment later
    await expect.poll(() => page.evaluate(() => localStorage.getItem('old-light-adopt-waiting'))).toBe('[]');
    await page.reload();
    await step(page, 'choose');
    expect(sent).toHaveLength(1);
    expect(errors).toEqual([]);
  });

  for (const blocked of [false, true])
    test(`adopt: the example comes only once, also after a reload${blocked ? ' and when the device keeps nothing' : ''}`, async ({ page }) => {
      if (blocked) await page.addInitScript(() => Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } }));
      const { errors } = await visit(page);
      await step(page, 'choose');
      await page.locator('.rock').first().click();
      await expect(page.locator('.sample')).toBeAttached();
      await page.reload();
      await step(page, 'choose');
      await look(page, false);
      await expect(page.locator('.sample')).toHaveCount(0);
      expect(errors).toEqual([]);
    });

  test('adopt: counts the places of this device, and the map has a point on each', async ({ page }) => {
    const { queue } = await visit(page, { path: 'adopt/?lang=pt' });
    await step(page, 'choose');
    // The same one twice, and one that has left the list, are not places
    await page.evaluate((ids) => localStorage.setItem('old-light-adopt-mine', JSON.stringify(ids)), [...[3, 9].flatMap((k) => [queue().pieces[k]!.id, queue().pieces[k]!.id]), 'gone']);
    await page.reload();
    await step(page, 'choose');
    await look(page);
    await press(page, 'yes');
    await expect(page.locator('.places')).toContainText('Você já olhou 3 lugares do céu', { useInnerText: true });
    await page.setViewportSize({ width: 320, height: 568 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
    expect(await page.locator('.places canvas').evaluate((c: HTMLCanvasElement) => c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.some((v) => v > 0))).toBe(true);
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

  const HOW_MANY = /ha(ve|s) already looked|Nobody has looked|You are the first person|You are number|já olh|Ninguém olhou|Você é a/;
  test('adopt: says who is the first to look, when the server confirms', async ({ page }) => {
    await visit(page, { path: 'adopt/?lang=en', looks: () => ({}) });
    await step(page, 'choose');
    await expect(page.locator('.rock small')).toHaveText(Array(3).fill('Nobody has looked yet'), { useInnerText: true });
    await look(page);
    await expect(page.locator('.note')).toHaveText('You are the first person to look', { useInnerText: true });
    await press(page, 'no');
    await expect(page.locator('h1')).toHaveText('You are the first person to look here', { useInnerText: true });
  });

  test('adopt: says how many have looked, and the number of this visitor', async ({ page }) => {
    await visit(page, { path: 'adopt/?lang=pt', looks: (q) => Object.fromEntries(q.pieces.map((p) => [p.id, 2])) });
    await step(page, 'choose');
    await expect(page.locator('.rock small')).toHaveText(Array(3).fill('2 de 5 já olharam'), { useInnerText: true });
    await look(page);
    await expect(page.locator('.note')).toHaveText('2 de 5 já olharam', { useInnerText: true });
    await press(page, 'yes');
    await expect(page.locator('h1')).toHaveText('Você é a 3ª das cinco pessoas que olham aqui', { useInnerText: true });
  });

  for (const [when, on] of [['is off', () => false], ['does not say', () => true]] as const)
    test(`adopt: not a word about how many have looked when the server ${when}`, async ({ page }) => {
      await visit(page, { on });
      await step(page, 'choose');
      expect(await page.locator('main').innerText()).not.toMatch(HOW_MANY);
      await look(page);
      expect(await page.locator('main').innerText()).not.toMatch(HOW_MANY);
      await press(page, 'no');
      await step(page, 'paper');
      await page.waitForTimeout(500);
      await expect(page.locator('h1')).toContainText(/among the first people|entre as primeiras pessoas/);
      expect(await page.locator('main').innerText()).not.toMatch(HOW_MANY);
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
