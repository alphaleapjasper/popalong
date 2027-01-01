import { expect, isNotStuck, openBook, pageIsOpen, picturesHaveArrived, shelfIsReady, snapshot, test, visit } from './helpers';

const SUN = 'Wake Up, Sun!';

const turnRound = async (page: import('@playwright/test').Page): Promise<void> => {
  const { width, height } = page.viewportSize()!;
  await page.setViewportSize({ width: height, height: width });
};

test('turning the tablet while a book is opening still opens it', async ({ page }) => {
  await visit(page);
  await page.getByRole('button', { name: SUN }).click();
  await page.waitForTimeout(350);
  await turnRound(page);
  await pageIsOpen(page, 1);
  await page.getByRole('button', { name: 'Back to the books' }).click();
  await shelfIsReady(page);
});

test('turning the tablet back and forth keeps the page', async ({ page }) => {
  await openBook(page, SUN);
  await page.getByRole('button', { name: 'Next page' }).click();
  await pageIsOpen(page, 2);
  for (const pause of [200, 90, 260]) {
    await turnRound(page);
    await page.waitForTimeout(pause);
  }
  await page.waitForTimeout(300);
  await pageIsOpen(page, 2);
});

test('turning the tablet while a book is closing does not open it again', async ({ page }) => {
  await openBook(page, SUN);
  await page.getByRole('button', { name: 'Back to the books' }).click();
  await page.waitForTimeout(150);
  await turnRound(page);
  await page.waitForTimeout(400);
  await shelfIsReady(page);
});

test('the back button works while a book is still opening', async ({ page }) => {
  await visit(page);
  await page.getByRole('button', { name: SUN }).click();
  await page.waitForTimeout(300);
  await page.goBack();
  await shelfIsReady(page);
  expect(new URL(page.url()).hash).toBe('');
});

test('opening and closing books does not pile up in the browser history', async ({ page }) => {
  await visit(page);
  const before = await page.evaluate(() => history.length);
  for (let i = 0; i < 2; i += 1) {
    await page.getByRole('button', { name: SUN }).click();
    await pageIsOpen(page, 1);
    await page.getByRole('button', { name: 'Back to the books' }).click();
    await shelfIsReady(page);
  }
  expect(await page.evaluate(() => history.length)).toBeLessThanOrEqual(before + 1);
});

test('double-tapping next on page four does not skip the ending', async ({ page }) => {
  await openBook(page, SUN);
  for (const number of [2, 3, 4]) {
    await page.keyboard.press('ArrowRight');
    await pageIsOpen(page, number);
  }
  await page.locator('.next').dblclick();
  await pageIsOpen(page, 5);
});

test.describe('with a poor connection', () => {
  test.use({ expectNetworkErrors: true });

  test('a book whose scenery never arrives can still be put back', async ({ page }) => {
    await page.route(/\/(silo\.glb|films\/sun-1\/\w+\/plate\.webp)/, () => undefined);
    await visit(page);
    await page.getByRole('button', { name: SUN }).click();
    await page.waitForTimeout(1500);
    await page.getByRole('button', { name: 'Back to the books' }).click();
    await shelfIsReady(page);
  });

  test('a lost page can be tried again', async ({ page }) => {
    await openBook(page, SUN);
    const missing = /\/(pig\.glb|films\/sun-4\/\w+\/plate\.webp)/;
    await page.route(missing, (route) => route.abort());
    for (const number of [2, 3]) {
      await page.keyboard.press('ArrowRight');
      await pageIsOpen(page, number);
    }
    await page.keyboard.press('ArrowRight');
    const again = page.getByRole('button', { name: 'Try again' });
    await again.waitFor({ timeout: 15_000 });
    await page.unroute(missing);
    await again.click();
    await expect(again).toBeHidden({ timeout: 12_000 });
    await expect.poll(() => page.evaluate(() => (window as never as { popalong: { ready: boolean } }).popalong.ready)).toBe(true);
  });

  test('a page that arrives after the book was put back leaves nothing behind', async ({ page }) => {
    let release = (): void => undefined;
    const held = new Promise<void>((resolve) => (release = resolve));
    await page.route(/\/(coop\.glb|films\/sun-2\/\w+\/plate\.webp)/, async (route) => {
      await held;
      await route.continue();
    });
    await openBook(page, SUN);
    await page.getByRole('button', { name: 'Back to the books' }).click();
    await shelfIsReady(page);
    await page.getByRole('button', { name: SUN }).click();
    await pageIsOpen(page, 1);
    release();
    await page.waitForTimeout(1200);
    await expect.poll(async () => (await snapshot(page)).spreadsInBook, { timeout: 8000 }).toBeLessThanOrEqual(2);
    await isNotStuck(page);
  });
});

test('putting books back gives their memory back to the device', async ({ page }) => {
  test.setTimeout(120_000);
  // Now and then somebody peeks over a book, and needs a little memory of their own. Not when things are kept calm.
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await visit(page);
  // Otherwise pictures still arriving for the bookcase would be counted against the book.
  await picturesHaveArrived(page);
  interface Held {
    readonly textures: number;
    readonly shapes: number;
  }
  /** What the device is holding, once nothing more is arriving on the bookcase. */
  const inUse = async (): Promise<Held> => {
    let before = '';
    let held: Held = { textures: 0, shapes: 0 };
    await expect(async () => {
      const { textures, shapes } = await snapshot(page);
      held = { textures, shapes };
      const now = JSON.stringify(held);
      const isSteady = now === before;
      before = now;
      expect(isSteady).toBe(true);
    }).toPass({ intervals: [1500], timeout: 20_000 });
    return held;
  };
  const readOnce = async (): Promise<Held> => {
    await page.getByRole('button', { name: SUN }).click();
    await pageIsOpen(page, 1);
    await page.keyboard.press('ArrowRight');
    await pageIsOpen(page, 2);
    await page.getByRole('button', { name: 'Back to the books' }).click();
    await shelfIsReady(page);
    await picturesHaveArrived(page);
    return inUse();
  };
  await inUse();
  // Some pictures of the bookcase reach the device only when they are drawn, now on the first visit and now on the third.
  // So it may grow once. A book that is not given back makes it grow every time.
  let last = await readOnce();
  await expect(async () => {
    const before = last;
    last = await readOnce();
    expect(last.textures).toBeLessThanOrEqual(before.textures);
    expect(last.shapes).toBeLessThanOrEqual(before.shapes);
  }).toPass({ intervals: [0], timeout: 60_000 });
  expect(await snapshot(page)).toMatchObject({ scene: 'shelf' });
});
