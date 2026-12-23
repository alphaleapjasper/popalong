import { defineConfig, devices } from '@playwright/test';

const PORT = 5199;
/** Set WEBKIT_PATH to test with a Safari engine that is already on this machine. */
const safari = process.env.WEBKIT_PATH ? { launchOptions: { executablePath: process.env.WEBKIT_PATH } } : {};
const chip = process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
/** Set CHROMIUM_PATH to use a Chromium that is already on this machine. */
const gpu = { launchOptions: { args: [...chip, '--ignore-gpu-blocklist'], ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}) } };

export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  workers: 4,
  timeout: 40_000,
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
