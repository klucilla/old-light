/** The daily stories, read from the made-up days of tests/daily. Build with them first: `npm run build:sample`. */
import { expect, test, type Page } from '@playwright/test';

const DAY = '2026-12-29';
/** The browser believes that it is this moment. */
const at = (page: Page, time: string) => page.clock.setFixedTime(new Date(time));

test('today is the first thing on the site: three dated photos, three phrases and a question', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await at(page, `${DAY}T15:00:00Z`);
  await page.goto('?lang=pt');
  const story = page.locator('.day-story').first();
  await expect(page.locator('h1')).toHaveText('Hoje, 29 de dezembro', { useInnerText: true });
  await expect(story).toBeInViewport();
  await expect(story.locator('figure img')).toHaveCount(3);
  await expect(story.locator('time b')).toHaveText(['1953', '2021', '2026']);
  await expect(story.locator('h2').first()).toHaveText(/\?$/, { useInnerText: true });
  // one story of each project, news first, the archive last and with its label
  expect(await page.locator('.day-story').evaluateAll((all) => all.map((s) => s.id))).toEqual(['today-worlds', 'today-stars', 'today-planets', 'today-witness', 'today-asteroids']);
  await expect(page.locator('#today-asteroids .tag').first()).toHaveText('do acervo', { useInnerText: true });
  await expect(page.locator('#today-stars .tag')).toHaveText('pista automática, ainda não conferida', { useInnerText: true });
  await expect(page.locator('#today-planets .tag')).toHaveText('possível erro', { useInnerText: true });
  await expect(page.locator('#today-witness .tag')).toHaveText('história de 28 de dezembro', { useInnerText: true });
  await expect(page.locator('#today-planets .note')).toHaveText('Desenho', { useInnerText: true });
  expect(errors).toEqual([]);
});

test('one story fits one screen, on a computer and on a phone', async ({ page }) => {
  await page.goto('?lang=pt');
  const [bottom, height] = await page.locator('.day-story .ask .pill').first().evaluate((b) => [b.getBoundingClientRect().bottom, innerHeight]);
  expect(bottom).toBeLessThanOrEqual(height!);
  const [title, button] = [(await page.locator('.day-head h1').boundingBox())!, (await page.locator('.bar').boundingBox())!];
  expect(title.y >= button.y + button.height || title.x + title.width <= button.x).toBe(true);
});

test('the page never calls an old day today, and says when the robot stopped', async ({ page }) => {
  await at(page, '2026-12-30T15:00:00Z');
  await page.goto('?lang=en');
  await expect(page.locator('h1')).toHaveText('December 29', { useInnerText: true });
  await expect(page.locator('.collected')).toHaveText(/^Last collected/, { useInnerText: true });
  await at(page, '2026-12-31T03:00:00Z');
  await page.reload();
  await expect(page.locator('.collected.late')).toHaveText(/^The robot has brought nothing since/, { useInnerText: true });
});

test('a photo opens in the whole screen, and the arrows go through the three', async ({ page }) => {
  await page.goto('?lang=en');
  await page.locator('#today-worlds .shot').nth(1).click();
  const look = page.locator('.look');
  await expect(look.locator('b')).toHaveText('2021');
  await page.keyboard.press('ArrowRight');
  await expect(look.locator('b')).toHaveText('2026');
  await page.keyboard.press('ArrowRight');
  await expect(look.locator('b')).toHaveText('1953');
  await page.keyboard.press('Escape');
  await expect(look).toBeHidden();
  await page.locator('#today-planets [data-action="how"]').click();
  await expect(page.locator('#today-planets .how')).toContainText('Made for the tests');
  await expect(page.locator('#today-planets .how a[href$="claims/planets-digits.yaml"]')).toBeVisible();
});

test('the night opens its windows, in both languages', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await at(page, `${DAY}T15:00:00Z`);
  await page.emulateMedia({ reducedMotion: 'reduce' }); // the whole night at once
  await page.goto('?lang=en');
  const night = page.locator('.open-night');
  await night.scrollIntoViewIfNeeded();
  await expect(night.locator('h2').first()).toHaveText('The night that opened on December 28', { useInnerText: true });
  await expect(night.locator('.clock')).toHaveText('4:40 AM in California', { useInnerText: true });
  const [glass, window] = await night.locator('canvas').evaluate((c: HTMLCanvasElement) => {
    const bright = (x: number, y: number) => c.getContext('2d')!.getImageData(((x + 1) / 2) * c.width - 3, ((y + 1) / 2) * c.height - 3, 7, 7).data.reduce((s, v, i) => s + (i % 4 < 3 ? v : 0), 0) / 147;
    return [bright(0.3, 0.5), bright(-0.38, -0.67)];
  });
  expect(glass! - window!).toBeGreaterThan(60); // a dark window in clear glass
  await page.locator('[data-action="lang"]').click();
  await expect(night.locator('canvas')).toHaveAttribute('aria-label', /^O céu redondo/);
  await night.locator('[data-action="how"]').click();
  await expect(night.locator('.names li')).toHaveCount(2);
  expect(errors).toEqual([]);
});

test('the days before stay, each at its own address', async ({ page }) => {
  await page.goto('?lang=en');
  await page.locator('.days a').first().click();
  await expect(page).toHaveURL(/\/today\/#2026-12-28$/);
  await expect(page.locator('h1')).toContainText('December 28');
  await expect(page.locator('.day-story')).toHaveCount(3);
  await expect(page.locator('.gone')).toHaveCount(1); // its photo left the shelf, and the link stays
  await expect(page.locator('.open-night')).toHaveCount(1);
  await page.locator('.days a').first().click();
  await expect(page).toHaveURL(new RegExp(`#${DAY}$`));
  await expect(page.locator('h1')).toContainText('December 29');
  await expect(page.locator('.open-night')).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
});
