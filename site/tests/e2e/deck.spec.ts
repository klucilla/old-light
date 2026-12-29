import { expect, test, type Page } from '@playwright/test';

/** The invented days have no deck, so these tests put one in the page: two stories of three photos and one of the examples. */
const DECK = '**/daily/deck/stars.json';
const TWO = (en: string, pt = en) => ({ en, pt });
const photo = (when: string, file: string, date: string) => ({ when, date, phrase: TWO(`The ${when} one`, `A foto ${when}`), alt: TWO(when), file, w: 300, h: 225, source: { name: 'NASA', url: 'https://example.org/', credit: 'NASA' } });
const story = (key: string, question: string, more = {}) => ({
  key, kind: 'archive', project: 'stars', name: key, day: '2027-01-05', question: TWO(question, `${question} (pt)`), cover: 'now', how: [TWO('Because.')],
  photos: [photo('before', 'stars-before-0.webp', '1901'), photo('after', 'stars-after-0.webp', '1955-06'), photo('now', 'stars-now-29.webp', '2026-12-29')], ...more,
});
const deck = (example: string) => ({
  opens: { '2027-01-05': 'archive/one', '2027-01-06': 'archive/two' }, hold: 1,
  order: ['day/2027-01-04', 'archive/one', 'archive/two', `example/${example}`],
  stories: { 'archive/one': story('one', 'Who is one?'), 'archive/two': story('two', 'Who is two?'), 'day/2027-01-04': story('three', 'Who is three?', { kind: 'new', day: '2027-01-04', label: 'lead' }), [`example/${example}`]: { key: 'ex' } },
});

let example = '';
/** The page, with or without the name of a story in its address. The invented stories have no page of their own in the build. */
const PAGE = /\/stars\/([\w-]+\/)?(#.*)?$/;
const whole = (url: string) => new URL('/stars/', url).href;
async function open(page: Page, day = '2027-01-05', place = '') {
  await page.clock.setFixedTime(new Date(`${day}T15:00:00Z`));
  await page.route(PAGE, async (route) => {
    const answer = await route.fetch({ url: whole(route.request().url()) });
    const html = await answer.text();
    example = [...html.matchAll(/data-example="([^"]+)"/g)].at(1)![1]!;
    await route.fulfill({ response: answer, body: html.replace('data-project="stars"', 'data-project="stars" data-deck="/daily/deck/stars.json"') });
  });
  await page.route(DECK, (route) => route.fulfill({ json: deck(example) }));
  await page.goto(`stars/${place}`);
  await page.waitForSelector('.ex[data-ready="true"]');
}
const ids = (page: Page) => page.locator('.parade>section').evaluateAll((all) => all.map((x) => x.id));
const onScreen = (page: Page) =>
  page.evaluate(() => {
    const { top } = document.querySelector('.parade')!.getBoundingClientRect();
    return [...document.querySelectorAll('.parade>section')].find((s) => Math.abs(s.getBoundingClientRect().top - top) < 2)?.id ?? 'between';
  });
const seen = (page: Page) => page.evaluate(() => (JSON.parse(localStorage.getItem('old-light-seen') ?? '{}').stars ?? []) as string[]);

test('the page opens with the story of the day, and one button tells it to the end', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await open(page);
  expect(await ids(page)).toEqual(['one', '2027-01-04', example, 'end']);
  expect(await onScreen(page)).toBe('one');
  await expect(page.locator('h1')).toHaveCount(1);
  await expect(page.locator('h1')).toHaveText('Who is one?', { useInnerText: true });
  await expect(page.locator('#one .of-day')).toHaveText(/Story of the day\s*January 5/, { useInnerText: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  const button = page.locator('#one [data-action="on"]'), shown = page.locator('#one .caps p.on');
  await expect(shown).toHaveCount(0);
  await expect(button).toHaveText('See the answer', { useInnerText: true });
  for (const [year, label] of [['1901', 'Go on'], ['1955', 'Go on'], ['2026', 'Next story']] as const) {
    await button.click();
    await expect(shown).toContainText(year);
    await expect(button).toHaveText(label, { useInnerText: true });
    await expect(page.locator('#one .shot-of.on')).toHaveCount(1);
  }
  await button.click();
  await expect.poll(() => onScreen(page)).toBe('2027-01-04');
  await expect(page.locator('#\\32 027-01-04 .tag').first()).toHaveText('news of January 4', { useInnerText: true });
  expect(errors).toEqual([]);
});

test('the arrows and a tap on the sides go through the photos', async ({ page }) => {
  await open(page);
  const tale = page.locator('#one');
  await page.keyboard.press('ArrowRight');
  await expect(tale).toHaveAttribute('data-step', '1');
  await page.keyboard.press('ArrowLeft');
  await expect(tale).toHaveAttribute('data-step', '0');
  const box = (await tale.locator('.stage').boundingBox())!;
  await page.mouse.click(box.x + box.width * 0.6, box.y + box.height * 0.4);
  await expect(tale).toHaveAttribute('data-step', '1');
  await page.mouse.click(box.x + box.width * 0.1, box.y + box.height * 0.4);
  await expect(tale).toHaveAttribute('data-step', '0');
  await tale.locator('[data-action="how"]').click();
  await expect(page.locator('dialog[open]')).toContainText('This story is from our archive.');
  await page.locator('dialog[open] [data-action="close"]').click();
  await expect(page.locator('dialog[open]')).toHaveCount(0);
});

test('what was seen does not come back, and the end says so', async ({ page }) => {
  await open(page);
  for (const id of ['2027-01-04', example, 'end']) {
    await expect.poll(() => seen(page).then((all) => all.length)).toBeGreaterThan(['2027-01-04', example, 'end'].indexOf(id));
    await page.keyboard.press('ArrowDown');
    await expect.poll(() => onScreen(page)).toBe(id);
  }
  expect(await seen(page)).toEqual(['one', 'three', 'ex']);
  await expect(page.locator('.score h2')).toHaveText('You have seen it all. There is more tomorrow.', { useInnerText: true });
  await open(page); // the same day: only the story of the day
  expect(await ids(page)).toEqual(['one', 'end']);
  await open(page, '2027-01-06'); // the next day: only the new one, and nothing is planned after it
  expect(await ids(page)).toEqual(['two', 'end']);
  await page.keyboard.press('ArrowDown');
  await expect(page.locator('.score h2')).toHaveText('You have seen it all.', { useInnerText: true });
});

for (const place of ['2027-01-04/', '#2027-01-04']) // the second is how the first links were
  test(`a story that somebody sent comes first, also when it was seen (${place})`, async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('old-light-seen', '{"stars":["three"]}'));
    await open(page, '2027-01-05', place);
    expect((await ids(page)).slice(0, 2)).toEqual(['2027-01-04', 'one']);
    expect(await onScreen(page)).toBe('2027-01-04');
    await expect(page).toHaveURL(/\/stars\/2027-01-04\/$/);
  });

test('each story goes to WhatsApp with its own address', async ({ page }) => {
  await open(page);
  await page.locator('[data-action="lang"]').click();
  const sent = await page.locator('#one .share .wa:visible').getAttribute('href');
  expect(new URL(sent!).searchParams.get('text')).toBe('Who is one? (pt) Veja a resposta: https://oldlight.refute.science/stars/one/');
  await page.keyboard.press('ArrowDown');
  await expect(page).toHaveURL(/\/stars\/2027-01-04\/$/);
  expect(await page.locator('#\\32 027-01-04 .share').getAttribute('data-url')).toBe('https://oldlight.refute.science/stars/2027-01-04/');
});

test('without the deck the page shows its examples', async ({ page }) => {
  await open(page);
  await page.unroute(DECK);
  await page.route(DECK, (route) => route.abort());
  await page.goto('today/');
  await page.goto('stars/');
  await page.waitForSelector('.ex[data-ready="true"]');
  await expect(page.locator('.tale')).toHaveCount(0);
  expect((await ids(page)).length).toBeGreaterThan(2);
});

test('a deck that never arrives does not hold the page', async ({ page }) => {
  await open(page);
  await page.unroute(DECK);
  await page.route(DECK, () => {}); // no answer, as in a very bad connection
  await page.goto('today/');
  await page.goto('stars/');
  await page.waitForSelector('.ex[data-ready="true"]', { timeout: 8000 });
  await expect(page.locator('.tale')).toHaveCount(0);
  await page.locator('.ex').first().locator('[data-action="how"]').first().click();
  await expect(page.locator('dialog.how[open]')).toHaveCount(1);
});

test('a finger going sideways turns the photo, and going up brings the next story', async ({ page }, info) => {
  test.skip(info.project.name !== 'phone', 'needs a touch screen');
  await open(page);
  const cdp = await page.context().newCDPSession(page);
  const swipe = async (from: [number, number], to: [number, number]) => {
    const at = (i: number) => [{ x: from[0] + ((to[0] - from[0]) * i) / 8, y: from[1] + ((to[1] - from[1]) * i) / 8 }];
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: at(0) });
    for (let i = 1; i <= 8; i++) await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: at(i) });
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  };
  const shown = page.locator('#one .caps p.on');
  await swipe([300, 300], [120, 310]);
  await expect(shown).toContainText('1901');
  await swipe([300, 300], [120, 310]);
  await expect(shown).toContainText('1955');
  await swipe([120, 300], [300, 310]);
  await expect(shown).toContainText('1901');
  // More than half a screen: on a slow machine a short pull is too slow to count as a flick, and the page goes back
  await swipe([200, 640], [205, 120]);
  await expect.poll(() => onScreen(page)).toBe('2027-01-04');
  await expect(shown).toContainText('1901');
});

test('an open page says that news arrived, and shows them first', async ({ page }) => {
  await page.clock.install({ time: new Date('2027-01-05T15:00:00Z') });
  let news = '2027-01-03';
  await page.route('**/daily/index.json', (route) => route.fulfill({ json: { last: '2027-01-05T14:00Z', projects: {}, days: [news], news: { stars: news } } }));
  await page.route(PAGE, async (route) => {
    const answer = await route.fetch({ url: whole(route.request().url()) });
    const html = await answer.text();
    example = [...html.matchAll(/data-example="([^"]+)"/g)].at(1)![1]!;
    await route.fulfill({ response: answer, body: html.replace('data-project="stars"', 'data-project="stars" data-deck="/daily/deck/stars.json"') });
  });
  await page.route(DECK, (route) => route.fulfill({ json: deck(example) }));
  const asked = page.waitForResponse('**/daily/index.json');
  await page.goto('stars/');
  await page.waitForSelector('.ex[data-ready="true"]');
  await page.clock.runFor(4000);
  await asked;
  await expect(page.locator('.score .collected')).toHaveText(/^Updated 1 hour ago, at /, { useInnerText: true });
  await page.clock.runFor(11 * 60_000);
  await expect(page.locator('.fresh')).toHaveCount(0); // nothing new
  await page.clock.runFor(12 * 3_600_000); // the day turns, and it is said once
  await expect(page.locator('.fresh p')).toHaveText('A new day, a new story.', { useInnerText: true });
  await page.locator('.fresh .x').click();
  await page.clock.runFor(21 * 60_000);
  await expect(page.locator('.fresh')).toHaveCount(0);
  news = '2027-01-04';
  await page.clock.runFor(11 * 60_000);
  await expect(page.locator('.fresh p')).toHaveText('Something new has just arrived.', { useInnerText: true });
  await page.locator('.fresh .pill').click();
  await expect.poll(() => page.locator('.ex').first().getAttribute('id')).toBe('2027-01-04');
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});
