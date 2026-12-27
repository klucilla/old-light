import { expect, test, type Page } from '@playwright/test';

const PAGES = ['', 'planets/', 'witness/', 'stars/', 'asteroids/', 'worlds/'];
const SCENE = '.hero[data-ready="true"], .solo[data-ready="true"]';

const position = (page: Page) => page.locator('.grip').first().getAttribute('aria-valuenow').then(Number);
/** A cheap fingerprint of what the first canvas shows. */
const picture = (page: Page) =>
  page.locator('.stage canvas').first().evaluate((c: HTMLCanvasElement) => {
    const small = document.createElement('canvas');
    small.width = 64;
    small.height = 40;
    const g = small.getContext('2d')!;
    g.drawImage(c, 0, 0, 64, 40);
    return [...g.getImageData(0, 0, 64, 40).data];
  });
const difference = (a: number[], b: number[]) => a.reduce((sum, v, i) => sum + Math.abs(v - b[i]!), 0) / a.length;

for (const path of PAGES) {
  const name = path || 'home';

  test(`${name} opens in 3 seconds and moves by itself`, async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
    const begin = Date.now();
    await page.goto(path);
    await page.waitForSelector(SCENE);
    expect(Date.now() - begin).toBeLessThan(process.env.CI ? 8000 : 3000); // CI has no graphics card
    const before = await picture(page);
    expect(Math.max(...before) - Math.min(...before)).toBeGreaterThan(60); // not a blank canvas
    await expect.poll(async () => difference(before, await picture(page)), { timeout: 8000 }).toBeGreaterThan(0.5);
    expect(errors).toEqual([]);
  });

  test(`${name} answers the keyboard and the finger`, async ({ page }) => {
    await page.goto(path);
    await page.waitForSelector(SCENE);
    const grip = page.locator('.grip').first();
    await grip.focus();
    await page.keyboard.press('End');
    expect(await position(page)).toBe(98);
    await page.keyboard.press('Home');
    expect(await position(page)).toBe(2);
    const box = (await page.locator('.stage').first().boundingBox())!;
    const y = box.y + box.height * 0.6;
    await page.mouse.move(box.x + box.width * 0.3, y);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.7, y, { steps: 4 });
    expect(await position(page)).toBeCloseTo(70, -1);
    await page.mouse.up();
  });

  test(`${name} stays still when motion is reduced`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto(path);
    await page.waitForSelector(SCENE);
    const before = await picture(page);
    await page.waitForTimeout(700);
    expect(difference(before, await picture(page))).toBe(0);
    await page.locator('.grip').first().focus();
    await page.keyboard.press('Home');
    expect(difference(before, await picture(page))).toBeGreaterThan(0.5);
  });

  test(`${name} fits the screen and speaks both languages`, async ({ page }) => {
    await page.goto(path);
    await page.waitForSelector(SCENE);
    // Not `innerWidth`: on phones it grows with the page, so a wide table would pass.
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
    const english = await page.locator('h1').first().innerText();
    await page.locator('[data-action="lang"]').click();
    await expect(page.locator('html')).toHaveAttribute('lang', 'pt-BR');
    if (path) expect(await page.locator('h1').first().innerText()).not.toBe(english);
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('lang', 'pt-BR');
  });
}

test('every scene on the home page starts when it comes near', async ({ page }) => {
  await page.goto('');
  for (const section of await page.locator('.m').all()) {
    await section.scrollIntoViewIfNeeded();
    await expect(section).toHaveAttribute('data-ready', 'true');
  }
});

test('every internal link leads somewhere', async ({ page, request }) => {
  for (const path of PAGES) {
    await page.goto(path);
    const links = await page.locator('a[href^="/"]').evaluateAll((all) => [...new Set(all.map((a) => (a as HTMLAnchorElement).href))]);
    for (const link of links) expect((await request.get(link)).status(), link).toBe(200);
    for (const id of await page.locator('a[href^="#"]').evaluateAll((all) => [...new Set(all.map((a) => a.getAttribute('href')!))]))
      await expect(page.locator(id)).toHaveCount(1);
  }
});

for (const [width, height] of [[1440, 900], [1366, 650], [1280, 600], [1024, 768], [390, 664], [320, 568]] as const)
  test(`home labels stay clear of the title at ${width}x${height}`, async ({ page }, info) => {
    test.skip(info.project.name === 'phone', 'the sizes are set here');
    await page.setViewportSize({ width, height });
    await page.goto('');
    await page.waitForSelector(SCENE);
    const covered = await page.evaluate(() => {
      const text = (el: Element) => {
        const range = document.createRange();
        range.selectNodeContents(el);
        return [...range.getClientRects()].filter((r) => r.width > 0);
      };
      return [...document.querySelectorAll('.hero .layer')].flatMap((layer) => {
        // The box of a font starts well above its tallest letter
        const title = [...layer.querySelectorAll('h1 span')].flatMap(text).map((r) => ({ left: r.left, right: r.right, bottom: r.bottom, top: r.top + r.height * 0.2 }));
        return [...layer.querySelectorAll('.star')]
          .filter((star) => text(star).some((a) => title.some((b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom)))
          .map((star) => star.textContent);
      });
    });
    expect(covered).toEqual([]);
  });

for (const gpu of ['webgl', 'none'])
  test(`the planet shows up with ?gpu=${gpu}`, async ({ page }, info) => {
    test.skip(info.project.name === 'phone', 'same code on both');
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(`planets/?gpu=${gpu}`);
    await page.waitForSelector(SCENE);
    await page.locator('.grip').first().press('Home'); // all new
    const [r, g, b] = await page.locator('.stage canvas').first().evaluate((c: HTMLCanvasElement) => {
      const box = c.getBoundingClientRect(), k = c.width / box.width;
      const dot = document.createElement('canvas');
      dot.width = dot.height = 1;
      const g = dot.getContext('2d')!;
      // The lit side of the planet, averaged into one pixel
      g.drawImage(c, (box.width * 0.7 + 30) * k, box.height * 0.36 * k, 60 * k, 60 * k, 0, 0, 1, 1);
      return [...g.getImageData(0, 0, 1, 1).data];
    });
    expect(r!).toBeGreaterThan(110);
    expect(r!).toBeGreaterThan(b! + 30); // warm, not the empty sky
    expect(g!).toBeGreaterThan(40);
    expect(errors).toEqual([]);
  });
