import { expect, test, type Page } from '@playwright/test';

const PAGES = ['', 'planets/', 'witness/', 'stars/', 'asteroids/', 'worlds/'];
const SCENE = '.hero[data-ready="true"], .ex[data-ready="true"]';

/** The daily stories come first on the home page. What these tests look at is the sky, below them. */
const open = async (page: Page, path: string) => {
  await page.goto(path);
  await page.waitForSelector(SCENE);
  if (!path) await page.locator('.hero').evaluate((e) => e.scrollIntoView({ behavior: 'instant' }));
};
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
    await page.waitForSelector(path ? SCENE : '.day-story'); // what a visitor sees first
    expect(Date.now() - begin).toBeLessThan(process.env.CI ? 8000 : 3000); // CI has no graphics card
    if (!path) await open(page, path);
    const before = await picture(page);
    expect(Math.max(...before) - Math.min(...before)).toBeGreaterThan(60); // not a blank canvas
    await expect.poll(async () => difference(before, await picture(page)), { timeout: 8000 }).toBeGreaterThan(0.5);
    expect(errors).toEqual([]);
  });

  test(`${name} answers the keyboard and the finger`, async ({ page }) => {
    await open(page, path);
    const grip = page.locator('.grip').first();
    await grip.focus();
    await page.keyboard.press('End');
    expect(await position(page)).toBe(98);
    await page.keyboard.press('Home');
    expect(await position(page)).toBe(2);
    const box = (await page.locator('.stage').first().boundingBox())!;
    const y = box.y + box.height * (path ? 0.25 : 0.6); // clear of the buttons under the sentence, and of the stars of the home page
    await page.mouse.move(box.x + box.width * 0.3, y);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.7, y, { steps: 4 });
    await expect.poll(() => position(page)).toBeCloseTo(70, -1); // the next frame says where the band is
    await page.mouse.up();
  });

  test(`${name} stays still when motion is reduced`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await open(page, path);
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

test('the site opens in the language of the device, and the button wins', async ({ browser, baseURL }, info) => {
  const opens = async (locale: string, path = '') => {
    const context = await browser.newContext({ ...info.project.use, locale });
    const page = await context.newPage();
    await page.goto(new URL(path, baseURL).href);
    return page;
  };
  for (const [locale, lang] of [['pt-BR', 'pt-BR'], ['pt-PT', 'pt-BR'], ['en-US', 'en'], ['es-ES', 'en']] as const) {
    const page = await opens(locale);
    await expect(page.locator('html')).toHaveAttribute('lang', lang);
    await expect(page).toHaveTitle(lang === 'en' ? /New discoveries/ : /descobertas novas/);
    await page.context().close();
  }
  const page = await opens('pt-BR', '?lang=pt');
  await page.locator('[data-action="lang"]').click();
  await page.reload(); // even with a language written in the address
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await page.goto(new URL('stars/', baseURL).href);
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await page.context().close();
});

test('six cards on the home page: one screen on a computer, under two and a half on a phone', async ({ page }, info) => {
  await page.goto('');
  const cards = page.locator('.card');
  await expect(cards).toHaveCount(6);
  const { screens, narrow } = await page.locator('.cards').evaluate((e) => ({ screens: e.clientHeight / innerHeight, narrow: e.scrollWidth - e.clientWidth }));
  expect(screens).toBeLessThanOrEqual(info.project.name === 'phone' ? 2.41 : 1.01);
  expect(narrow).toBe(0);
  for (const card of await cards.all()) {
    await card.scrollIntoViewIfNeeded();
    await expect(card).toHaveAttribute('data-ready', 'true');
    await expect(card.locator('.grip')).toHaveCount(0);
  }
  await cards.nth(2).locator('canvas').click(); // anywhere on the card
  await expect(page).toHaveURL(/\/stars\/$/);
  await page.goto('');
  await page.locator('#adopt canvas').click();
  await expect(page).toHaveURL(/\/adopt\/$/);
});

test('the name and the buttons share the top of the narrowest phone', async ({ page }, info) => {
  test.skip(info.project.name !== 'phone', 'same page on both');
  await page.setViewportSize({ width: 320, height: 568 });
  for (const lang of ['en', 'pt']) {
    await page.goto(`planets/?lang=${lang}`);
    await page.waitForSelector(SCENE);
    const name = (await page.locator('.ex .old .brand').first().boundingBox())!, bar = (await page.locator('.bar').boundingBox())!;
    expect(name.x + name.width).toBeLessThanOrEqual(bar.x);
  }
});

/** Which screen of the parade fills the window. */
const onScreen = (page: Page) =>
  page.evaluate(() => [...document.querySelectorAll('.parade>*')].find((s) => Math.abs(s.getBoundingClientRect().top) < 2)?.id ?? 'between');

for (const path of PAGES.slice(1)) {
  test(`${path} is a parade: down brings the next example, up brings it back`, async ({ page }) => {
    await page.goto(path);
    await page.waitForSelector(SCENE);
    const ids = await page.locator('.parade>*').evaluateAll((all) => all.map((s) => s.id));
    const p = await position(page);
    for (const id of ids.slice(1)) {
      await page.keyboard.press(id === 'end' ? 'Space' : 'ArrowDown');
      await expect.poll(() => onScreen(page)).toBe(id);
      if (id !== 'end') await expect(page.locator(`#${id}`)).toHaveAttribute('data-ready', 'true');
      expect(page.url()).toContain(`#${id}`);
    }
    await expect(page.locator('.end .card')).toHaveAttribute('data-ready', 'true');
    await expect(page.locator('.score')).toContainText(/We searched [\d,]+ .*(Candidates|Possible errors):\s\d+.*Confirmed by other people:\s\d+/s);
    await page.keyboard.press('ArrowUp');
    await expect.poll(() => onScreen(page)).toBe(ids.at(-2));
    expect(p).toBeGreaterThan(0);
  });

  test(`${path} answers "How do we know?" with numbers, limits and sources`, async ({ page }) => {
    await page.goto(path);
    await page.waitForSelector(SCENE);
    await page.locator('.ex').first().locator('.layer.old [data-action="how"]').click();
    const how = page.locator('dialog[open]');
    await expect(how).toBeVisible();
    for (const title of ['What is real here', 'How this could be wrong', 'Sources']) await expect(how.getByRole('heading', { name: title })).toHaveCount(1);
    expect(await how.evaluate((d) => d.scrollWidth - d.clientWidth)).toBeLessThanOrEqual(0);
    await page.keyboard.press('ArrowDown'); // scrolls the sheet, not the parade
    expect(await onScreen(page)).not.toBe('end');
    await how.locator('[data-action="close"]').click();
    await expect(how).toHaveCount(0);
  });
}

test('one turn of the wheel brings one example', async ({ page }, info) => {
  test.skip(info.project.name === 'phone', 'phones have no wheel');
  await page.goto('planets/');
  await page.waitForSelector(SCENE);
  await page.mouse.move(300, 300);
  await page.mouse.wheel(0, 100);
  await expect.poll(() => onScreen(page)).not.toBe(await page.locator('.ex').first().getAttribute('id'));
  await expect.poll(() => onScreen(page)).not.toBe('between');
  await page.mouse.wheel(0, -100);
  await expect.poll(() => onScreen(page)).toBe(await page.locator('.ex').first().getAttribute('id'));
});

test('a finger going up brings the next example and leaves the light alone', async ({ page }, info) => {
  test.skip(info.project.name !== 'phone', 'needs a touch screen');
  await page.emulateMedia({ reducedMotion: 'reduce' }); // so that only the finger can move the light
  await page.goto('planets/');
  await page.waitForSelector(SCENE);
  const cdp = await page.context().newCDPSession(page);
  const before = await position(page);
  const finger = (y: number) => [{ x: 90, y }];
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: finger(600) });
  for (let y = 580; y >= 440; y -= 20) await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: finger(y) });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  const second = await page.locator('.parade>*').nth(1).getAttribute('id');
  await expect.poll(() => onScreen(page)).toBe(second);
  expect(await position(page)).toBe(before);
});

test('"just watch" hides the controls and stops when asked', async ({ page }) => {
  await page.goto('planets/');
  await page.waitForSelector(SCENE);
  const button = page.locator('[data-action="watch"]');
  await button.click();
  await expect(button).toHaveText('Stop', { useInnerText: true });
  await expect(page.locator('.lang')).toBeHidden();
  await expect(button).toBeInViewport();
  await button.click();
  await expect(button).toHaveText('Just watch', { useInnerText: true });
  await expect(page.locator('.lang')).toBeVisible();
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
    await open(page, '');
    const covered = await page.evaluate(() => {
      const text = (el: Element) => {
        const range = document.createRange();
        range.selectNodeContents(el);
        return [...range.getClientRects()].filter((r) => r.width > 0);
      };
      return [...document.querySelectorAll('.hero .layer')].flatMap((layer) => {
        // The box of a font starts well above its tallest letter
        const title = [...layer.querySelectorAll('.name span')].flatMap(text).map((r) => ({ left: r.left, right: r.right, bottom: r.bottom, top: r.top + r.height * 0.2 }));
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
    // The page opens with a light planet: wait for the other one to take its place
    if (gpu === 'webgl') await page.waitForSelector('html[data-gpu="webgl2"]', { timeout: 20_000 }).then(() => page.waitForTimeout(1000));
    else await expect(page.locator('html[data-gpu]')).toHaveCount(0);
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
