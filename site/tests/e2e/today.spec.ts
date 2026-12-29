/** The daily stories, read from the made-up days of tests/daily. Build with them first: `npm run build:sample`. */
import { expect, test, type Page } from '@playwright/test';

const DAY = '2026-12-29';
/** The browser believes that it is this moment. */
const at = (page: Page, time: string) => page.clock.setFixedTime(new Date(time));

const NAMES = ['worlds', 'stars', 'planets', 'witness', 'asteroids'];

test('the home page tells one story of the day in full, and leads to the others', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await at(page, `${DAY}T15:00:00Z`);
  await page.goto('?lang=pt');
  await expect(page.locator('#today h2').first()).toHaveText('Hoje, 29 de dezembro', { useInnerText: true });
  await expect(page.locator('.more-today h3')).toHaveText('Também hoje', { useInnerText: true });
  await expect(page.locator('.hero .do a:last-child').first()).toHaveText('Ver a novidade de hoje', { useInnerText: true });
  await expect(page.locator('#today .collected')).toHaveText(/^Atualizado há 29 minutos, às /, { useInnerText: true });
  const story = page.locator('.day-story');
  await expect(story).toHaveCount(1);
  await expect(story.locator('figure img')).toHaveCount(3);
  await expect(story.locator('time b')).toHaveText(['1953', '2021', '2026']);
  await expect(story.locator('h2').first()).toHaveText(/\?$/, { useInnerText: true });
  // the others are small: news first, the archive last, and what is old or not checked says so
  const others = page.locator('.more-today li');
  expect(await others.locator('a').evaluateAll((all) => all.map((a) => (a as HTMLAnchorElement).hash))).toEqual([`#${DAY}/stars`, `#${DAY}/planets`, '#2026-12-28/witness', '#2026-12-28/asteroids', '#2026-12-28/night']);
  await expect(others.nth(0).locator('.tag')).toHaveText('pista automática, ainda não conferida', { useInnerText: true });
  await expect(others.nth(1).locator('.tag')).toHaveText('possível erro', { useInnerText: true });
  await expect(others.nth(1).locator('.note')).toHaveText('Desenho', { useInnerText: true });
  await expect(others.nth(2).locator('.tag')).toHaveText('história de 28 de dezembro', { useInnerText: true });
  await expect(others.nth(3).locator('.tag').first()).toHaveText('do acervo', { useInnerText: true });
  await expect(others.nth(4).locator('.of')).toHaveText('A noite que se abriu em 28 de dezembro', { useInnerText: true });
  expect(errors).toEqual([]);
});

test('each small story opens at its own place', async ({ page }) => {
  for (const [i, place] of [[0, 'today-stars'], [2, 'today-witness'], [4, 'today-night']] as const) {
    await page.goto('?lang=en');
    await page.locator('.more-today a').nth(i).click();
    await expect(page).toHaveURL(/\/today\/#/);
    // right under the bar, unless the page ends before
    await expect.poll(() => page.locator(`#${place}`).evaluate((e) => {
      const left = e.getBoundingClientRect().top - document.querySelector('.top')!.getBoundingClientRect().bottom;
      return Math.abs(left) < 2 || Math.abs(scrollY + innerHeight - document.documentElement.scrollHeight) < 2;
    })).toBe(true);
    await expect(page.locator(`#${place}`)).toBeInViewport();
  }
});

test('the page of the day has its stories, and one story fits one screen', async ({ page }) => {
  await at(page, `${DAY}T15:00:00Z`);
  await page.goto('today/?lang=pt');
  await expect(page.locator('h1')).toHaveText('Hoje, 29 de dezembro', { useInnerText: true });
  expect(await page.locator('.day-story').evaluateAll((all) => all.map((s) => s.id))).toEqual(NAMES.slice(0, 3).map((n) => `today-${n}`));
  const [bottom, height] = await page.locator('.day-story .ask .pill').first().evaluate((b) => [b.getBoundingClientRect().bottom, innerHeight]);
  expect(bottom).toBeLessThanOrEqual(height!);
  await page.goto('today/?lang=pt#2026-12-28');
  await expect(page.locator('#today-asteroids .tag').first()).toHaveText('do acervo', { useInnerText: true });
});

test('no page calls an old day today, and both say when the robot stopped', async ({ page }) => {
  for (const [path, title] of [['', '#today h2'], ['today/', 'h1']] as const) {
    await at(page, '2026-12-30T15:00:00Z');
    await page.goto(`${path}?lang=en`);
    await expect(page.locator(title).first()).toHaveText('December 29', { useInnerText: true });
    await expect(page.locator('.collected')).toHaveText(/^Updated \d+ hours ago, at /, { useInnerText: true });
    if (!path)
      for (const lang of ['en', 'pt']) {
        await page.goto(`?lang=${lang}`);
        await page.waitForSelector('.hero[data-ready="true"]');
        const said = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('.hero,.today>.intro,.more-today')].map((e) => e.innerText).join('\n'));
        expect(said).toContain(lang === 'en' ? 'More stories' : 'Mais histórias');
        expect(said).not.toMatch(/today|hoje/i);
      }
    await page.goto(`${path}?lang=en`);
    await at(page, '2026-12-31T03:00:00Z');
    await page.reload();
    await expect(page.locator('.collected.late')).toHaveText(/^The robot has brought nothing since/, { useInnerText: true });
  }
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
  await page.goto('today/?lang=en');
  await page.locator('#today-planets [data-action="how"]').click();
  await expect(page.locator('#today-planets .how')).toContainText('Made for the tests');
  await expect(page.locator('#today-planets .how a[href$="claims/planets-digits.yaml"]')).toBeVisible();
});

test('the night opens its windows, in both languages', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await at(page, `${DAY}T15:00:00Z`);
  await page.emulateMedia({ reducedMotion: 'reduce' }); // the whole night at once
  await page.goto('today/?lang=en#2026-12-28');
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
  await page.goto('today/?lang=en');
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
