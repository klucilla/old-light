import { expect, test, type Page } from '@playwright/test';

const PAGES = ['', 'planets/', 'witness/', 'stars/', 'asteroids/', 'worlds/'];
const SCENE = '.hero[data-ready="true"], .ex[data-ready="true"]';

const open = async (page: Page, path: string) => {
  await page.goto(path);
  await page.waitForSelector(SCENE);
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
    await open(page, path);
    expect(Date.now() - begin).toBeLessThan(process.env.CI ? 8000 : 3000); // CI has no graphics card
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
    const y = box.y + box.height * 0.25; // clear of the buttons under the sentence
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
    expect(await page.locator('h1').first().innerText()).not.toBe(english);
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

test('the home page goes in order: what this is, the news, the projects, how to help', async ({ page }) => {
  await page.goto('');
  const tops = await page.evaluate(() => ['.hero', '#today', '#found', '#projects', '#help', '.real', '.trio'].map((s) => document.querySelector(s)!.getBoundingClientRect().top));
  expect(tops).toEqual([...tops].sort((a, b) => a - b));
  await expect(page.locator('.open-night')).toHaveCount(0); // it lives on the page of its day
  const cards = page.locator('.card');
  await expect(cards).toHaveCount(6);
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

/** Everything a person can press or read in the bar, from left to right. */
const bar = (page: Page) => page.locator('.top').evaluate((nav) => [...nav.children].map((e) => e.getBoundingClientRect()).filter((r) => r.width).map((r) => ({ left: r.left, right: r.right, top: r.top, height: r.height })));

const EVERY = [...PAGES, 'today/', 'findings/', 'adopt/', 'sky/', '404.html'];
for (const path of EVERY)
  test(`${path || 'home'} has the bar, and it fits the narrowest phone`, async ({ page }, info) => {
    const phone = info.project.name === 'phone';
    if (phone) await page.setViewportSize({ width: 320, height: 568 });
    const words = { en: ['Today', 'Findings', 'Projects', 'Help'], pt: ['Hoje', 'Achados', 'Projetos', 'Ajudar'] };
    for (const lang of ['en', 'pt'] as const) {
      await page.goto(`${path}?lang=${lang}`);
      await expect(page.locator('.top')).toHaveCount(1);
      await expect(page.locator('.top>:not(button):visible')).toHaveText(['Old Light', ...words[lang].filter((_, i) => !phone || i !== 2)], { useInnerText: true });
      const all = await bar(page);
      all.forEach((x, i) => {
        expect(x.height).toBeGreaterThanOrEqual(36);
        if (i) expect(x.left - all[i - 1]!.right).toBeGreaterThanOrEqual(8); // two words, and not one phrase
      });
      expect(all.at(-1)!.right).toBeLessThanOrEqual(await page.evaluate(() => document.documentElement.clientWidth));
      expect(new Set(all.map((x) => Math.round(x.top + x.height / 2))).size).toBe(1); // one line
    }
  });

test('the language of the address goes along to the next page', async ({ page }) => {
  await page.goto('?lang=pt');
  await page.locator('.top a').last().click();
  await page.goto('worlds/');
  await expect(page.locator('html')).toHaveAttribute('lang', 'pt-BR');
  await page.goto('worlds/?lang=en');
  await page.locator('.top a').first().click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
});

test('the bar leads to its places, from any page', async ({ page }, info) => {
  /** The place is right under the bar, and not behind it. */
  const arrived = (id: string) => expect.poll(() => page.locator(id).evaluate((e) => Math.abs(e.getBoundingClientRect().top - document.querySelector('.top')!.getBoundingClientRect().bottom))).toBeLessThan(1);
  for (const from of ['worlds/', '']) {
    await page.goto(from);
    await page.locator('.top a').nth(2).click();
    await expect(page).toHaveURL(/\/findings\/$/);
    await page.goto(from);
    if (info.project.name !== 'phone') { // there the projects are on the home page only
      await page.locator('.top a').nth(3).click();
      await expect(page).toHaveURL(/\/#projects$/);
      await arrived('#projects');
      await page.goto(from);
    }
    await page.locator('.top a').last().click();
    await expect(page).toHaveURL(/\/#help$/);
    await arrived('#help');
  }
  await page.locator('.top a').nth(1).click();
  await arrived('#today');
  await page.goto('worlds/');
  await page.locator('.top a').nth(1).click();
  await expect(page).toHaveURL(/\/today\/$/);
});

/** Which screen of the parade fills the window. */
const onScreen = (page: Page) =>
  page.evaluate(() => {
    const { top } = document.querySelector('.parade')!.getBoundingClientRect(); // the bar is above it
    return [...document.querySelectorAll('.parade>section')].find((s) => Math.abs(s.getBoundingClientRect().top - top) < 2)?.id ?? 'between';
  });

for (const path of PAGES.slice(1)) {
  test(`${path} is a parade: down brings the next example, up brings it back`, async ({ page }) => {
    await page.goto(path);
    await page.waitForSelector(SCENE);
    const ids = await page.locator('.parade>section').evaluateAll((all) => all.map((s) => s.id));
    const p = await position(page);
    for (const id of ids.slice(1)) {
      await page.keyboard.press(id === 'end' ? 'Space' : 'ArrowDown');
      await expect.poll(() => onScreen(page)).toBe(id);
      if (id !== 'end') await expect(page.locator(`#${id}`)).toHaveAttribute('data-ready', 'true');
      await expect(page).toHaveURL(new RegExp(`/${path}${id === 'end' ? '' : `${id}/`}$`));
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
  // More than half a screen: on a slow machine a short pull is too slow to count as a flick, and the page goes back
  for (let y = 560; y >= 80; y -= 40) await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: finger(y) });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  const second = await page.locator('.parade>section').nth(1).getAttribute('id');
  await expect.poll(() => onScreen(page)).toBe(second);
  expect(await position(page)).toBe(before);
});

test('"just watch" hides the controls and stops when asked', async ({ page }) => {
  await page.goto('planets/');
  await page.waitForSelector(SCENE);
  const button = page.locator('[data-action="watch"]');
  await button.click();
  await expect(button).toHaveText('Stop', { useInnerText: true });
  await expect(page.locator('.top')).toBeHidden();
  await expect(button).toBeInViewport();
  const filled = () => page.evaluate(() => document.querySelector('.parade')!.clientHeight / innerHeight);
  expect(await filled()).toBeCloseTo(1, 2); // the picture takes the whole screen
  await button.click();
  await expect(button).toHaveText('Just watch', { useInnerText: true });
  await expect(page.locator('.lang')).toBeVisible();
  expect(await filled()).toBeLessThan(1);
  await expect.poll(() => onScreen(page)).not.toBe('between');
});

test('every internal link leads somewhere', async ({ page, request }) => {
  for (const path of EVERY) {
    await page.goto(path);
    const links = await page.locator('a[href^="/"]').evaluateAll((all) => [...new Set(all.map((a) => (a as HTMLAnchorElement).href))]);
    for (const link of links) expect((await request.get(link)).status(), link).toBe(200);
    for (const id of await page.locator('a[href^="#"]').evaluateAll((all) => [...new Set(all.map((a) => a.getAttribute('href')!))]))
      await expect(page.locator(id)).toHaveCount(1);
  }
});

for (const [width, height] of [[1920, 1080], [1440, 900], [1366, 650], [1280, 600], [1024, 768], [768, 1024], [412, 760], [390, 664], [360, 640], [320, 568]] as const)
  test(`the first screen says what this is and what to do at ${width}x${height}`, async ({ page }, info) => {
    test.skip(info.project.name === 'phone', 'the sizes are set here');
    await page.setViewportSize({ width, height });
    for (const lang of ['en', 'pt']) {
      await page.goto(`?lang=${lang}`);
      await page.waitForSelector(SCENE);
      const boxes = await page.evaluate(() => {
        const box = (el: Element) => {
          const range = document.createRange();
          range.selectNodeContents(el);
          const all = [...range.getClientRects()].filter((r) => r.width > 0);
          return { what: el.textContent!.trim(), left: Math.min(...all.map((r) => r.left)), right: Math.max(...all.map((r) => r.right)), top: Math.min(...all.map((r) => r.top)), bottom: Math.max(...all.map((r) => r.bottom)) };
        };
        const share = [...document.querySelectorAll<HTMLElement>('.hero>.share>*')].filter((e) => e.offsetWidth).map((e) => ({ ...box(e), ...e.getBoundingClientRect().toJSON(), what: 'share' }));
        return [...[...document.querySelectorAll('.layer.old :is(.name,h1,.say>p:not(.do),.do a)')].map(box), ...share];
      });
      expect(boxes).toHaveLength(7);
      for (const [i, a] of boxes.entries()) {
        expect(a.left, a.what).toBeGreaterThanOrEqual(0);
        expect(a.right, a.what).toBeLessThanOrEqual(width);
        expect(a.bottom, a.what).toBeLessThanOrEqual(height);
        for (const b of boxes.slice(i + 1)) expect(a.left < b.right && b.left < a.right && a.top + 1 < b.bottom && b.top + 1 < a.bottom, `${a.what} / ${b.what}`).toBe(false);
      }
    }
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
