/** The page of the findings, what goes out when somebody shares, and that no page is a dead end. */
import { expect, test, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { count, pathOf, readFindings } from '../../findings';
import { linkOf, type Day } from '../../src/today/story';

const all = readFindings().filter((f) => !f.fallen), n = count();
const SITE = 'https://oldlight.refute.science';
const wide = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

test('the list says how many, and the filters choose', async ({ page }) => {
  await page.goto('findings/?lang=pt');
  await expect(page.locator('.intro>p')).toHaveText(`São ${n.all} achados. ${n.confirmed} já foram confirmados por outras pessoas. Os outros ${n.waiting} esperam alguém conferir.`, { useInnerText: true });
  const shown = page.locator('.found:visible');
  await expect(shown).toHaveCount(all.length);
  expect(await shown.evaluateAll((x) => x.map((e) => e.id))).toEqual(all.map((f) => f.name));
  for (const [chip, more] of [['Esperando', (f: (typeof all)[number]) => f.steps.confirmed < f.claims.length], ['Confirmados', (f: (typeof all)[number]) => f.steps.confirmed > 0], ['Todos', () => true]] as const) {
    await page.getByRole('button', { name: chip }).click();
    await expect(shown).toHaveCount(all.filter(more).length);
    await expect(page.locator('[aria-pressed="true"]')).toHaveText(chip, { useInnerText: true });
  }
  await expect(page.locator('#fallen')).toContainText('Derrubados');
});

for (const [width, height] of [[1920, 1080], [1366, 650], [390, 664], [320, 568]] as const)
  test(`the findings fit ${width}x${height}, and the words do not run into each other`, async ({ page }, info) => {
    test.skip(info.project.name === 'phone', 'the sizes are set here');
    await page.setViewportSize({ width, height });
    for (const path of ['/findings/', pathOf(all[0]!)])
      for (const lang of ['en', 'pt']) {
        await page.goto(`${path}?lang=${lang}`);
        expect(await wide(page)).toBeLessThanOrEqual(0);
        const steps = await page.locator('.steps').first().evaluate((ol) => [...ol.querySelectorAll(`li>span>[data-l]`)].map((e) => e.getBoundingClientRect()).filter((r) => r.width).map((r) => [r.left, r.right]));
        expect(steps).toHaveLength(4);
        steps.slice(1).forEach(([left], i) => expect(left! - steps[i]![1]!).toBeGreaterThan(3));
      }
  });

test('one finding: the two photos take turns until a hand stops them', async ({ page }) => {
  await page.goto(`${pathOf(all[0]!)}?lang=pt`);
  const turn = page.locator('.turn');
  await expect(page.locator('h1')).toHaveText(all[0]!.question.pt, { useInnerText: true });
  await expect(turn).toHaveAttribute('data-on', 'after');
  await expect(turn).toHaveAttribute('data-on', 'before', { timeout: 8000 });
  await turn.locator('[data-turn="after"]').click();
  await page.waitForTimeout(3200);
  await expect(turn).toHaveAttribute('data-on', 'after');
  await turn.locator('.frame').click({ position: { x: 40, y: 40 } });
  await expect(turn).toHaveAttribute('data-on', 'before');
  for (const title of ['O que vemos', 'Por que pode estar errado', 'Em que pé está']) await expect(page.getByRole('heading', { name: title })).toHaveCount(1);
  for (const img of await turn.locator('img').all()) expect(await img.getAttribute('alt')).toBe(await img.getAttribute('data-pt'));
  await page.getByRole('link', { name: 'Próximo achado' }).click();
  await expect(page).toHaveURL(new RegExp(`${pathOf(all[1 % all.length]!)}$`));
});

test('one finding stays still when motion is reduced', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto(pathOf(all[0]!));
  await page.waitForSelector('.turn[data-ready="true"]');
  await page.waitForTimeout(3200);
  await expect(page.locator('.turn')).toHaveAttribute('data-on', 'after');
});

test('three reasons, one tap, and only the link of a publication is asked', async ({ page }) => {
  const heard: unknown[] = [];
  let on = false; // never the real server. While it is off, the word waits on the device
  await page.route('https://*.workers.dev/**', async (route) => {
    if (!on) return route.fulfill({ status: 503 });
    if (route.request().method() === 'POST') heard.push(route.request().postDataJSON());
    await route.fulfill({ json: { heard: true }, headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type' } });
  });
  const card = all.find((f) => !f.drawn)!;
  await page.goto(`${pathOf(card)}?lang=pt`);
  const doubt = page.locator('.doubt');
  await expect(doubt.locator('.reasons button')).toHaveText(['É defeito da foto', 'É outra coisa no lugar', 'Alguém já tinha publicado'], { useInnerText: true });
  await expect(doubt.locator('.where')).toBeHidden();
  await doubt.locator('[data-say="other"]').click();
  await expect(doubt.locator('.thanks')).toHaveText('Obrigado. Vamos olhar de novo.');
  await doubt.locator('[data-say="published"]').click();
  await doubt.locator('input').fill('https://doi.org/10.1000/1');
  await doubt.locator('[type="submit"]').click();
  await expect(doubt.locator('.where')).toBeHidden();
  const kept = await page.evaluate(() => JSON.parse(localStorage.getItem('old-light-say-waiting')!));
  expect(kept).toEqual([{ about: `findings/${card.name}`, say: 'other' }, { about: `findings/${card.name}`, say: 'published', link: 'https://doi.org/10.1000/1' }]);
  on = true; // what waited goes on the next visit, once
  await page.reload();
  await expect(doubt.locator('[data-say="published"]')).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(() => page.evaluate(() => localStorage.getItem('old-light-say-waiting'))).toBe('[]');
  expect(heard).toEqual(kept);
});

test('where the browser has no menu of its own, share offers WhatsApp and the link', async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(Navigator.prototype, 'share', { value: undefined, configurable: true }));
  await page.goto('?lang=pt');
  await page.locator('.hero [data-action="share"]').click();
  const menu = page.locator('.sending');
  await expect(menu).toBeInViewport({ ratio: 1 });
  expect(new URL((await menu.locator('a').getAttribute('href'))!).searchParams.get('text')).toContain(`${SITE}/`);
  await page.keyboard.press('Escape');
  await expect(menu).toBeHidden();
});

test('the menu of the phone gets the sentence, the address and the picture', async ({ page }) => {
  await page.addInitScript(() => {
    const got = ((window as unknown as { got: unknown[] }).got = []);
    Object.assign(Navigator.prototype, { canShare: () => true });
    Object.defineProperty(Navigator.prototype, 'share', { configurable: true, value: async (x: ShareData) => void (got as unknown[]).push({ text: x.text, files: x.files?.map((f) => [f.type, f.size > 5000]) }) });
  });
  await page.goto('?lang=pt');
  await page.waitForResponse('**/og.pt.jpg');
  await page.waitForTimeout(300);
  await page.locator('.hero [data-action="share"]').click();
  await expect.poll(() => page.evaluate(() => (window as unknown as { got: { text: string; files: unknown[] }[] }).got)).toEqual([{ text: expect.stringContaining(`${SITE}/`), files: [['image/jpeg', true]] }]);
});

test('no page is a dead end, and the foot has three icons and no name', async ({ page }) => {
  for (const [path, next] of [['', 'a.pill'], ['stars/', '.end .card a, .end a.card'], ['today/', '.onward a'], ['findings/', '.onward a'], [pathOf(all[0]!).slice(1), '.do>a.pill'], ['404.html', '.onward a']] as const) {
    await page.goto(`${path}?lang=pt`);
    expect(await page.locator(next).count(), path).toBeGreaterThan(0);
    await expect(page.locator('.trio')).toHaveCount(1);
    await expect(page.locator('.trio :is(a,button)')).toHaveCount(3);
    for (const [i, word] of ['Compartilhar', 'Código', 'Dar estrela'].entries()) await expect(page.locator('.trio :is(a,button)').nth(i)).toContainText(word);
    for (const x of await page.locator('.trio a').all()) await expect(x).toHaveAttribute('href', 'https://github.com/klucilla/old-light');
    expect(await page.locator('body').innerText(), path).not.toMatch(/klauber|lucilla(?!\/old-light)/i);
  }
});

test('each story, example and finding has a page whose link says what it is, in Portuguese', async ({ page, request }) => {
  const paths = ['/', '/today/', '/adopt/', '/findings/', ...all.map(pathOf)];
  for (const id of ['planets', 'witness', 'stars', 'asteroids', 'worlds']) {
    await page.goto(`${id}/`);
    paths.push(`/${id}/`, ...(await page.locator('.ex').evaluateAll((x) => x.map((e) => e.id))).map((name) => `/${id}/${name}/`));
  }
  for (const day of ['2026-12-28', '2026-12-29'])
    for (const story of (JSON.parse(readFileSync(`public/daily/${day}.json`, 'utf8')) as Day).stories) paths.push(linkOf(story).path);
  const titles = new Set<string>();
  for (const path of paths) {
    const answer = await request.get(path);
    expect(answer.status(), path).toBe(200);
    const html = await answer.text(), tag = (name: string) => [...html.matchAll(new RegExp(`<meta property="${name}" content="([^"]*)"`, 'g'))].map((m) => m[1]!);
    for (const name of ['og:title', 'og:description', 'og:image', 'og:url']) expect(tag(name), `${path} ${name}`).toHaveLength(1);
    expect(tag('og:url')).toEqual([SITE + path]);
    expect(tag('og:locale')).toEqual(['pt_BR']);
    const image = await request.get(tag('og:image')[0]!.replace(SITE, ''));
    expect(image.headers()['content-type'], path).toBe('image/jpeg');
    titles.add(tag('og:title')[0]!);
  }
  expect(titles.size).toBeGreaterThan(paths.length * 0.8); // a story of the day can be the one of the first screen
});
