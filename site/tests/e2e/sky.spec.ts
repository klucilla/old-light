/**
 * "What sky is this?". The page promises that the photo is not sent and that the saved picture hides nothing. Here is the proof:
 * a photo with a place, a date, a name of a phone and a name of a file goes in, and everything that leaves is read.
 */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { expect, test, type Page, type Request } from '@playwright/test';
import { withExif } from '../../../modules/sky/tests/exif';

const PHOTOS = resolve(import.meta.dirname, '../../../modules/sky/tests/photos');
/** A free photo of the repository as a JPEG, turned if asked. The author and the licence are in modules/sky/tests/photos.json. */
async function jpeg(page: Page, name: string, turned = false): Promise<Uint8Array> {
  const out = await page.evaluate(async ([data, turn]) => {
    const image = await createImageBitmap(await (await fetch(`data:image/webp;base64,${data as string}`)).blob()), c = document.createElement('canvas'), { width: w, height: h } = image;
    [c.width, c.height] = turn ? [h, w] : [w, h];
    const g = c.getContext('2d')!;
    // On its side to the left, so that EXIF 6, a quarter turn to the right, puts it back
    if (turn) { g.translate(0, w); g.rotate(-Math.PI / 2); }
    g.drawImage(image, 0, 0);
    return c.toDataURL('image/jpeg', 0.92).split(',')[1]!;
  }, [readFileSync(resolve(PHOTOS, `${name}.webp`)).toString('base64'), turned] as const);
  return new Uint8Array(Buffer.from(out, 'base64'));
}
/** The photo is made in a page of its own: the one under test does not let anything be fetched from outside. */
async function photo(page: Page, name = 'sky-03', exif: Parameters<typeof withExif>[1] = {}) {
  const other = await page.context().newPage(), bytes = await jpeg(other, name, exif.turn === 6);
  await other.close();
  return { name: 'secret-name-of-my-file.jpg', mimeType: 'image/jpeg', buffer: Buffer.from(withExif(bytes, exif)) };
}
const step = (page: Page) => page.locator('main.sky');
async function visit(page: Page, lang = 'pt') {
  await page.goto(`sky/?lang=${lang}`);
  await expect(page.locator('main.sky section')).toHaveAttribute('data-ready', 'true');
}
const chosen = (page: Page, file: { name: string; mimeType: string; buffer: Buffer }) => page.setInputFiles('[data-photo]', file);

/** What a photo can hide. All of it is in the photo that goes in, and nothing of it may be in the one that comes out. */
const HIDDEN = ['Exif', 'ns.adobe', 'SECRETPHONE', 'SECRETPLACE', 'SECRETCOMMENT', '2021:04:21', '23:10:05'];
/** The parts of a JPEG that hold words: EXIF, XMP, IPTC and comments. E0 is the plain JFIF and E2 the colour profile. */
const talking = (jpeg: Buffer) => {
  const marks: number[] = [];
  for (let o = 2; jpeg[o] === 0xff && jpeg[o + 1] !== 0xda; o += 2 + jpeg[o + 2]! * 256 + jpeg[o + 3]!) marks.push(jpeg[o + 1]!);
  expect(marks.length).toBeGreaterThan(3); // it was read to the picture
  return marks.filter((m) => m === 0xfe || (m > 0xe0 && m <= 0xef && m !== 0xe2));
};

test('the photo, its date and its place never leave the device', async ({ page, context, baseURL }) => {
  const file = await photo(page, 'sky-03', { date: '2021:04:21 23:10:05', zone: '-03:00', place: true });
  // The photo does carry everything that is looked for below
  expect(talking(file.buffer)).toEqual([0xe1, 0xe1, 0xfe]);
  for (const word of HIDDEN) expect(file.buffer.toString('latin1')).toContain(word);
  await visit(page);
  const asked: Request[] = [], sockets: string[] = [];
  context.on('request', (r) => asked.push(r));
  page.on('websocket', (s) => sockets.push(s.url()));
  await chosen(page, file);
  await expect(step(page)).toHaveAttribute('data-step', 'result');
  await expect(page.locator('h1')).toContainText('Órion');
  await expect(page.locator('#when')).toHaveValue('2021-04-21T23:10');
  await page.locator('.night button').click();
  await expect(page.locator('.night strong')).toContainText('21 de abril de 2021');
  await expect(page.locator('[data-save]')).toHaveAttribute('href', /^blob:/);
  await page.waitForTimeout(700); // the picture is made again after the date
  const [download] = await Promise.all([page.waitForEvent('download'), page.locator('[data-save]').click()]), saved = readFileSync(await download.path());
  await page.waitForTimeout(500); // something could still leave after the button

  // Everything that left, from the choice to after the button: plain requests for files of the site
  const origin = new URL(baseURL!).origin, out = asked.filter((r) => !/^(blob|data):/.test(r.url()));
  expect(out.length).toBeGreaterThan(3); // the program and the lists did come after the photo
  for (const r of out) {
    const u = new URL(r.url());
    expect(r.method(), r.url()).toBe('GET');
    expect(r.postData(), r.url()).toBeNull();
    expect(u.origin, r.url()).toBe(origin);
    expect(u.search + u.hash, r.url()).toBe('');
    expect(u.pathname).toMatch(/^\/(assets\/[\w.-]+|data\/(sky|adopt)\/[\w.-]+)$/);
  }
  expect(sockets).toEqual([]);
  // A socket opened by the worker may not be told above, so the program itself is read: it has no other way to send
  const programs = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('script[src],link[rel=modulepreload]')].map((e) => (e as HTMLScriptElement).src || (e as HTMLLinkElement).href));
  const all = [...new Set([...programs, ...out.map((r) => r.url()).filter((u) => u.endsWith('.js'))])];
  expect(all.some((u) => u.includes('worker'))).toBe(true);
  for (const u of all) expect(await (await page.request.get(u)).text(), u).not.toMatch(/WebSocket|WebTransport|EventSource|RTCPeerConnection|sendBeacon|XMLHttpRequest|importScripts/);
  // Nothing stays behind in the browser either
  expect(await page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }, document.cookie]))).not.toMatch(/2021|secret|data:|90/i);

  // The saved picture: a new JPEG, and nothing in it that could hide a word
  expect(saved.length).toBeGreaterThan(50_000);
  expect(talking(saved)).toEqual([]);
  for (const word of [...HIDDEN, 'GPS', 'secret-name']) expect(saved.toString('latin1')).not.toContain(word);
  expect(download.suggestedFilename()).toBe('que-ceu-e-este.jpg');
});

test('the program and the stars come only after a photo is chosen', async ({ page }) => {
  const asked: string[] = [];
  page.on('request', (r) => asked.push(r.url()));
  await visit(page);
  await page.waitForTimeout(500);
  expect(asked.filter((u) => /stars\.bin|things|worker|photo/.test(u))).toEqual([]);
});

test('a photo that the phone turned is read the right way up', async ({ page }) => {
  const file = await photo(page, 'sky-03', { turn: 6 });
  await visit(page, 'en');
  await chosen(page, file);
  await expect(page.locator('h1')).toContainText('Orion');
  const box = (await page.locator('.photo canvas').boundingBox())!;
  expect(box.width).toBeGreaterThan(box.height);
  await expect(page.locator('.tell')).not.toContainText('mirrored');
});

test('what cannot be read gets a kind answer, and never a guess', async ({ page }) => {
  await visit(page);
  const heic = Buffer.concat([Buffer.from([0, 0, 0, 24]), Buffer.from('ftypheic0000mif1heic')]);
  await chosen(page, { name: 'IMG_1.HEIC', mimeType: 'image/heic', buffer: heic });
  await expect(page.locator('h1')).toHaveText(/não abre este tipo de foto/);
  await chosen(page, { name: 'a.jpg', mimeType: 'image/jpeg', buffer: Buffer.from('not a photo') });
  await expect(page.locator('h1')).toHaveText(/Não conseguimos abrir/);
  const blank = await page.evaluate(() => { const c = document.createElement('canvas'); c.width = 900; c.height = 600; c.getContext('2d')!.fillRect(0, 0, 900, 600); return c.toDataURL('image/png').split(',')[1]!; });
  await chosen(page, { name: 'dark.png', mimeType: 'image/png', buffer: Buffer.from(blank, 'base64') });
  await expect(page.locator('h1')).toHaveText(/Quase não vimos estrelas/);
  await expect(page.locator('main')).not.toContainText(/Este é o céu de/);
  await expect(page.locator('main [data-do=choose]')).toBeVisible();
});

test('when the time is over, it says so with a tip', async ({ page }) => {
  const file = await photo(page);
  await page.route('**/assets/worker*', (r) => r.fulfill({ contentType: 'text/javascript', body: `addEventListener('message',()=>postMessage({did:'look',why:'time',ms:30000,search:30000}))` }));
  await visit(page);
  await chosen(page, file);
  await expect(page.locator('h1')).toContainText('Não reconhecemos este céu');
  await expect(page.locator('main')).toContainText('Tente uma foto com mais céu');
});

test('without the internet, it says that the list did not arrive', async ({ page }) => {
  const file = await photo(page);
  await page.route('**/stars.bin', (r) => r.abort());
  await visit(page);
  await chosen(page, file);
  await expect(page.locator('h1')).toContainText('A lista de estrelas não chegou');
});

test('it works with the keyboard, in the two languages, and promises nothing', async ({ page }) => {
  await visit(page);
  const chooser = page.waitForEvent('filechooser');
  await page.locator('.layer.old [data-do=choose]').focus();
  await page.keyboard.press('Enter');
  await chooser;
  await page.locator('.layer.old [data-do=example]').focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('h1')).toBeFocused();
  for (const never of [/descoberta|candidato/i, /discover|candidate/i]) {
    await expect(page.locator('main')).toContainText(/nova/i);
    expect(await page.locator('main').innerText()).not.toMatch(never);
    await page.locator('.lang').click();
  }
  await page.locator('[data-do=how]').click();
  await expect(page.locator('dialog.how')).toBeVisible();
  expect(await page.locator('dialog.how').innerText()).not.toMatch(/descoberta|candidat|discover/i);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('it only speaks for the lists that cover the date', async ({ page }) => {
  const file = await photo(page);
  await visit(page);
  await chosen(page, file);
  await expect(step(page)).toHaveAttribute('data-step', 'result');
  const said = { both: ['No nova or supernova of our lists', 'Nenhuma nova ou supernova das nossas listas'], novae: ['No nova of our list was', 'Nenhuma nova da nossa lista'], supernovae: ['No supernova of our list was', 'Nenhuma supernova da nossa lista'] };
  // The supernovae end in December 2020, and the novae begin in March 2008
  for (const [day, which] of [['2015-02-22', 'both'], ['2021-02-22', 'novae'], ['2008-02-01', 'supernovae']] as const) {
    await page.locator('#when').fill(`${day}T21:00`);
    await page.locator('.night button').click();
    await expect(page.locator('.night strong')).toContainText(day.slice(0, 4));
    for (const [k, l] of (['en', 'pt'] as const).entries()) {
      const words = (await page.locator(`.night .there [data-l=${l}]`).allTextContents()).join(' ');
      for (const [name, one] of Object.entries(said)) expect(words.includes(one[k]!), `${day} ${l} ${name}: ${words}`).toBe(name === which);
    }
  }
});

test('the light crosses the photo once and rests with the names on the screen', async ({ page }) => {
  await visit(page);
  await page.locator('[data-do=example]:visible').first().click();
  const light = page.locator('.photo .grip'), at = async () => Number(await light.getAttribute('aria-valuenow'));
  await expect(page.locator('.photo')).toHaveAttribute('data-ready', 'true');
  await expect.poll(at, { timeout: 8000 }).toBeLessThanOrEqual(2);
  await page.waitForTimeout(1500);
  expect(await at()).toBeLessThanOrEqual(2);
  // Who goes down to read and comes back still finds the names
  await page.locator('footer').scrollIntoViewIfNeeded();
  await page.evaluate(() => scrollTo({ top: document.body.scrollHeight, behavior: 'instant' }));
  await page.waitForTimeout(400);
  await page.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await page.waitForTimeout(300);
  expect(await at()).toBeLessThanOrEqual(2);
});

test('with reduced motion nothing moves, and the names are there', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await visit(page);
  await page.locator('[data-do=example]:visible').first().click();
  await expect(page.locator('.photo')).toHaveAttribute('data-ready', 'true');
  const look = () => page.locator('.photo canvas').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const first = await look();
  await page.waitForTimeout(400);
  expect(await look()).toBe(first);
});

// One visit for each language: Chrome does not wait to show a picture that it already has in memory
for (const [lang, sentence, stays] of [['pt', 'Sua foto do céu, com o nome das estrelas.', 'A foto não sai do seu aparelho.'], ['en', 'Your photo of the sky, with the names of the stars.', 'The photo never leaves your device.']] as const)
  test(`the home page invites, with one picture that is asked for only when it is near, ${lang}`, async ({ page }) => {
    const asked: string[] = [];
    page.on('request', (r) => { if (/data\/sky\//.test(r.url())) asked.push(r.url().split('/').pop()!); });
    // A slow phone: there Chrome asks early for pictures that are far away
    const wire = await page.context().newCDPSession(page), slow = { offline: false, latency: 400, downloadThroughput: 180_000, uploadThroughput: 180_000 };
    await wire.send('Network.enable');
    await wire.send('Network.emulateNetworkConditions', { ...slow, connectionType: 'cellular3g' });
    await page.goto(`?lang=${lang}`);
    await page.waitForSelector('.hero[data-ready="true"]');
    expect(asked, 'the first screen does not wait for it').toEqual([]);
    const box = page.locator('#your-sky'), size = page.viewportSize()!;
    expect((await box.boundingBox())!.y, 'below the first screen').toBeGreaterThan(size.height);
    await box.scrollIntoViewIfNeeded();
    const picture = box.locator('img:visible');
    await expect(picture).toHaveCount(1);
    await expect.poll(() => picture.evaluate((e: HTMLImageElement) => e.complete && e.naturalWidth)).toBe(900);
    expect(asked, 'and only in one language').toEqual([`invite.${lang}.webp`]);
    await expect(box.locator('h2')).toHaveText(sentence, { useInnerText: true });
    await expect(box.locator('p')).toHaveText(stays, { useInnerText: true });
    const tops = await page.evaluate(() => ['.hero', '#today', '#your-sky', '#projects', '#help'].map((s) => document.querySelector(s)!.getBoundingClientRect().top));
    expect(tops).toEqual([...tops].sort((a, b) => a - b));
    await page.locator('#your-sky .pill').click();
    await expect(page).toHaveURL(/\/sky\/$/);
  });

test('a link to the page shows its own picture, title and words', async ({ request }, info) => {
  test.skip(info.project.name === 'phone', 'same file on both');
  const html = await (await request.get('sky/')).text(), tag = (name: string) => [...html.matchAll(new RegExp(`<meta (?:property|name)="${name}" content="([^"]*)"`, 'g'))].map((m) => m[1]);
  expect(tag('og:title')).toEqual(['Que céu é este?']);
  expect(tag('og:description')[0]).toContain('A foto não sai do seu aparelho.');
  expect(tag('og:image')).toEqual(['https://oldlight.refute.science/data/sky/link.pt.jpg']);
  expect(tag('twitter:image')).toEqual(tag('og:image'));
  for (const lang of ['pt', 'en']) {
    const file = await (await request.get(`data/sky/link.${lang}.jpg`)).body();
    expect(file.length, 'WhatsApp shows no heavy picture').toBeLessThan(300_000);
    const at = file.indexOf(Buffer.from([0xff, 0xc2])); // the size stands in the frame of a progressive JPEG
    expect([file.readUInt16BE(at + 7), file.readUInt16BE(at + 5)]).toEqual([1200, 630]);
  }
});
