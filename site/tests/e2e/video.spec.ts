import { readFile } from 'node:fs/promises';
import { expect, test } from '@playwright/test';
import { MODULES, readContent } from '../../pages.ts';

test.skip(({ isMobile }) => isMobile, 'the video is the same on every screen');

for (const id of MODULES) {
  const example = readContent(id).examples[0]!;
  test(`${id} saves a video that plays`, async ({ page }) => {
    test.setTimeout(120_000);
    await page.goto(`${id}/`);
    await page.waitForSelector(`#${example}[data-ready="true"]`);
    const saved = page.waitForEvent('download', { timeout: 110_000 });
    await page.locator(`#${example} [data-action="clip"]`).dispatchEvent('click');
    const download = await saved;
    expect(download.suggestedFilename()).toMatch(new RegExp(`^old-light-${example}\\.(mp4|webm)$`));
    const file = await readFile((await download.path())!);
    expect(file.length).toBeGreaterThan(100_000);
    expect(file.length).toBeLessThan(16_000_000); // small enough for chat apps
    const type = download.suggestedFilename().endsWith('mp4') ? 'video/mp4' : 'video/webm';
    const video = await page.evaluate(
      async ([data, mime]) => {
        const v = document.createElement('video');
        v.muted = true;
        v.src = `data:${mime};base64,${data}`;
        await new Promise((ok, no) => {
          v.onloadeddata = ok;
          v.onerror = () => no(new Error(v.error?.message));
        });
        return { w: v.videoWidth, h: v.videoHeight, seconds: v.duration };
      },
      [file.toString('base64'), type] as const,
    );
    expect(video).toMatchObject({ w: 1080, h: 1350 });
    expect(video.seconds).toBeGreaterThan(4);
  });
}
