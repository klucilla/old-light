/** "The sky of your city tonight", on the Today page. The page promises that it does not guess and that the city does not leave the device. */
import { expect, test, type Page } from '@playwright/test';

const at = (page: Page, time: string) => page.clock.setFixedTime(new Date(time));
const card = (page: Page) => page.locator('.city-sky');
const choose = async (page: Page, name: string) => {
  await page.locator('#city').selectOption(name);
  await card(page).locator('canvas').scrollIntoViewIfNeeded();
  await expect(card(page).locator('canvas')).toHaveAttribute('data-ready', 'true', { timeout: 15_000 });
};
const said = (page: Page) => card(page).locator('.q');

test.describe('with the clock of somebody in Tokyo', () => {
  test.use({ timezoneId: 'Asia/Tokyo', locale: 'ja-JP' });
  test('it does not guess, it uses the hour of the city, and it remembers', async ({ page }) => {
    await at(page, '2027-01-01T05:00:00Z');
    await page.goto('today/?lang=pt');
    await expect(page.locator('#city')).toHaveValue('');
    await expect(card(page).locator('.there')).toBeHidden();
    await choose(page, 'São Paulo');
    await expect(said(page)).toHaveText('Agora, olhe para o nordeste: o ponto mais brilhante é Júpiter.', { useInnerText: true });
    await expect(card(page).locator('.drawn')).toHaveText('Desenho, 2h em São Paulo', { useInnerText: true });
    await page.reload();
    await expect(page.locator('#city')).toHaveValue('São Paulo');
    await expect(said(page)).toHaveText(/Júpiter/, { useInnerText: true });
    await page.locator('[data-action="lang"]').click();
    await expect(said(page)).toHaveText('Now, look northeast: the brightest point is Jupiter.', { useInnerText: true });
    await expect(page.locator('#city option:checked')).toHaveText('São Paulo');
    await expect(page.locator('#city optgroup').first()).toHaveAttribute('label', 'Brazil');
  });
});

test('the city does not leave the device', async ({ page }) => {
  const asked: string[] = [];
  await page.goto('today/?lang=pt');
  await expect(card(page)).toBeVisible();
  await page.waitForLoadState('networkidle');
  const before = page.url();
  page.on('request', (r) => asked.push(`${r.url()} ${r.postData() ?? ''} ${JSON.stringify(r.headers())}`));
  await choose(page, 'Reykjavík');
  await card(page).locator('[data-face="180"]').click();
  await page.waitForTimeout(1200);
  // The page asks for its own news now and then, with or without a city
  expect(asked.filter((a) => !/^\S+\/daily\/index\.json /.test(a))).toEqual([]);
  expect(decodeURIComponent(asked.join('\n'))).not.toMatch(/Reykjav|64\.1|21\.9/);
  expect(page.url()).toBe(before);
  expect(await page.context().cookies()).toEqual([]);
  expect(decodeURIComponent((await page.locator('a[href]').evaluateAll((all) => all.map((a) => (a as HTMLAnchorElement).href))).join('\n'))).not.toContain('Reykjav');
});

test('the words say what the drawing shows, and it works with the keyboard', async ({ page }) => {
  await at(page, '2026-12-31T23:30:00Z');
  await page.goto('today/?lang=pt');
  await page.locator('#city').focus();
  await choose(page, 'Lisbon');
  await expect(card(page).locator('tbody th')).toHaveText(['Lua minguante', 'Júpiter', 'Marte', 'Vênus'], { useInnerText: true });
  await expect(card(page).locator('.hidden-now')).toHaveText('Hoje não dá para ver: Mercúrio. Já se foi: Saturno.', { useInnerText: true });
  await expect(card(page).locator('.clouds')).toContainText('Nuvem não entra na conta.');
  await expect(card(page).locator('.drawn')).toContainText('Desenho');
  const south = card(page).locator('[data-face="180"]');
  await south.focus();
  await page.keyboard.press('Enter');
  await expect(south).toHaveAttribute('aria-pressed', 'true');
  await expect(card(page).locator('canvas')).toHaveAttribute('aria-label', /olhando para o sul/);
  await card(page).locator('[data-city="how"]').click();
  await expect(card(page).locator('.how')).toContainText('É um desenho.');
  await expect(card(page).locator('.how')).toContainText('Redistribution and use');
  await page.keyboard.press('Escape');
  await expect(card(page).locator('.how')).toBeHidden();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});

test('a night that does not get dark says so, and with reduced motion nothing moves', async ({ page }) => {
  await at(page, '2027-06-21T11:00:00Z');
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('today/?lang=en');
  await choose(page, 'Tromsø');
  await expect(said(page)).toHaveText('Tonight the sky does not get dark.', { useInnerText: true });
  await expect(card(page).locator('.help')).toHaveText('The Sun does not set.', { useInnerText: true });
  await expect(card(page).locator('tbody tr')).toHaveCount(0);
  await choose(page, 'Lisbon');
  const shot = () => card(page).locator('canvas').evaluate((c: HTMLCanvasElement) => c.toDataURL().length + c.toDataURL().slice(-400));
  const first = await shot();
  await page.waitForTimeout(700);
  expect(await shot()).toBe(first);
});

test('the sky stays while the stories change, and it is there without them', async ({ page }) => {
  await page.goto('today/?lang=pt');
  await choose(page, 'Recife');
  await page.locator('.days a').first().click();
  await expect(page).toHaveURL(/#/);
  await expect(page.locator('#city')).toHaveValue('Recife');
  await expect(card(page)).toHaveCount(1);
  await page.route('**/daily/index.json', (r) => r.abort());
  await page.goto('today/?lang=pt&again');
  await expect(page.locator('h1')).toContainText('Ainda não há histórias aqui');
  await expect(card(page).locator('.there')).toBeVisible();
});
