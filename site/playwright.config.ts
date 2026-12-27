import { defineConfig, devices } from '@playwright/test';

const port = Number(process.env.PORT ?? 5170);
const ci = !!process.env.CI;

export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  workers: ci ? 4 : 2, // each session has 4 cores here: with 4 browsers the 3-second test measures the queue, not the page
  retries: ci ? 1 : 0,
  reporter: ci ? [['list'], ['html', { open: 'never' }]] : 'list',
  timeout: 45_000,
  use: {
    baseURL: `http://localhost:${port}/old-light/`,
    // Locally the tests use the Chrome that is already installed.
    channel: ci ? undefined : 'chrome',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'computer', use: { ...devices['Desktop Chrome'], channel: ci ? undefined : 'chrome' } },
    { name: 'phone', use: { ...devices['Pixel 7'], channel: ci ? undefined : 'chrome' } },
  ],
  webServer: { command: `npm run preview -- --port ${port}`, port, reuseExistingServer: !ci },
});
