import { defineConfig, devices } from '@playwright/test';

const PORT = 5199;
/** Set WEBKIT_PATH to test with a Safari engine that is already on this machine. */
const safari = process.env.WEBKIT_PATH ? { launchOptions: { executablePath: process.env.WEBKIT_PATH } } : {};
/** Set CHROMIUM_PATH to test with a Chromium that is already on this machine. */
const chromium = process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {};
/** Linux test machines have no graphics chip, so the processor draws instead. */
const drawnByProcessor = process.platform === 'linux';
const graphics: Partial<Record<NodeJS.Platform, string[]>> = {
  darwin: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'],
  linux: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
};
const gpu = {
  launchOptions: { ...chromium, args: graphics[process.platform] ?? [] },
  // Drawing every pixel would take it down to about 5 frames a second. A blurry picture has the same layout and keeps up.
  ...(drawnByProcessor ? { deviceScaleFactor: 0.25 } : {}),
};

export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  workers: process.env.CI ? 1 : 4,
  forbidOnly: !!process.env.CI,
  timeout: drawnByProcessor ? 150_000 : 40_000,
  expect: { timeout: 8_000 },
  reporter: [['list']],
  use: { baseURL: `http://localhost:${PORT}/` },
  webServer: { command: `npx vite --port ${PORT} --strictPort`, port: PORT, reuseExistingServer: true },
  projects: [
    { name: 'laptop', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 }, ...gpu } },
    { name: 'android-phone', use: { ...devices['Pixel 7'], ...gpu } },
    { name: 'ipad', use: { ...devices['iPad (gen 7) landscape'], ...safari } },
    { name: 'iphone', use: { ...devices['iPhone 14'], ...safari } },
  ],
});
