import { expect, test as base, type Page } from '@playwright/test';

export interface Snapshot {
  scene: string;
  page: number;
  open: number;
  settled: boolean;
  arriving: boolean;
  saying: string | null;
  ready: boolean;
  spreadsInBook: number;
  textures: number;
  shapes: number;
  resting: boolean;
  pictures: number;
}

export const snapshot = (page: Page): Promise<Snapshot> =>
  page.evaluate(() => (window as never as { popalong: Snapshot }).popalong);

/** Exercise the software renderer branch even on development machines with a GPU. */
export const softwareRenderer = (page: Page): Promise<unknown> => page.addInitScript(() => {
  const get = WebGL2RenderingContext.prototype.getParameter;
  WebGL2RenderingContext.prototype.getParameter = function (key: number) {
    return key === 0x9246 /* UNMASKED_RENDERER_WEBGL */ ? 'Software' : get.call(this, key);
  };
});

export const pageIsOpen = async (page: Page, number: number): Promise<void> => {
  await expect
    .poll(async () => {
      const s = await snapshot(page);
      return s.scene === 'reading' && s.page === number && s.open > 0.99;
    }, { timeout: 12_000 })
    .toBe(true);
};

/** Everybody on the page is up, so there is somebody to tap. */
export const everybodyIsHere = async (page: Page): Promise<void> => {
  await expect.poll(async () => (await snapshot(page)).ready, { timeout: 12_000 }).toBe(true);
};

export const shelfIsReady = async (page: Page): Promise<void> => {
  await expect.poll(async () => (await snapshot(page)).scene, { timeout: 12_000 }).toBe('shelf');
  await expect(page.locator('.book:visible').first()).toBeVisible();
};

/** The bookcase opens before its last pictures arrive, and without a graphics chip they can take half a minute. */
export const picturesHaveArrived = async (page: Page): Promise<void> => {
  await expect.poll(async () => (await snapshot(page)).arriving, { timeout: 60_000 }).toBe(false);
};

export const visit = async (page: Page): Promise<void> => {
  await page.goto('./');
  await page.locator('html.ready').waitFor();
};

export const openBook = async (page: Page, title: string): Promise<void> => {
  await visit(page);
  await page.getByRole('button', { name: title }).click();
  await pageIsOpen(page, 1);
};

/** Wherever the child ends up, there must be something to press next. */
export const isNotStuck = async (page: Page): Promise<void> => {
  await expect
    .poll(async () => {
      const { scene, settled } = await snapshot(page);
      return settled && (scene === 'shelf' || scene === 'reading') ? scene : 'busy';
    }, { timeout: 12_000 })
    .not.toBe('busy');
  const { scene } = await snapshot(page);
  if (scene === 'shelf') await expect(page.locator('.book:visible').first()).toBeVisible();
  else await expect(page.locator('.next')).toBeVisible();
};

/** WebKit words a download cut short by a reload as if it were a security error. */
const CUT_SHORT = 'due to access control checks';

/** A test that fails on any uncaught error, unless the test expects the network to break. */
export const test = base.extend<{ expectNetworkErrors: boolean; watch: void }>({
  expectNetworkErrors: [false, { option: true }],
  watch: [
    async ({ page, expectNetworkErrors }, use) => {
      const problems: string[] = [];
      page.on('pageerror', (error) => !error.message.includes(CUT_SHORT) && problems.push(error.message));
      page.on('console', (m) => m.type() === 'error' && !expectNetworkErrors && !m.text().includes(CUT_SHORT) && problems.push(m.text()));
      await use();
      expect(problems).toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };
