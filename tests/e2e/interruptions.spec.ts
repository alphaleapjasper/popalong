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

  test('a book whose pictures never arrive can still be put back', async ({ page }) => {
    await page.route('**/ground-sun.webp', () => undefined);
    await visit(page);
    await page.getByRole('button', { name: SUN }).click();
    await page.waitForTimeout(1500);
    await page.getByRole('button', { name: 'Back to the books' }).click();
    await shelfIsReady(page);
  });

  test('a lost page can be tried again', async ({ page }) => {
    await openBook(page, SUN);
    await page.route('**/scene-sun-4-back.webp', (route) => route.abort());
    for (const number of [2, 3]) {
      await page.keyboard.press('ArrowRight');
      await pageIsOpen(page, number);
    }
    await page.keyboard.press('ArrowRight');
    const again = page.getByRole('button', { name: 'Try again' });
    await again.waitFor({ timeout: 15_000 });
    await page.unroute('**/scene-sun-4-back.webp');
    await again.click();
    await expect(again).toBeHidden({ timeout: 12_000 });
    await expect.poll(() => page.evaluate(() => (window as never as { popalong: { ready: boolean } }).popalong.ready)).toBe(true);
  });

  test('a page that arrives after the book was put back leaves nothing behind', async ({ page }) => {
    let release = (): void => undefined;
    const held = new Promise<void>((resolve) => (release = resolve));
    await page.route('**/scene-sun-2-back.webp', async (route) => {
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
    const spreads = await page.evaluate(() => (window as never as { popalong: { spreadsInBook: number } }).popalong.spreadsInBook);
    expect(spreads).toBeLessThanOrEqual(2);
    await isNotStuck(page);
  });
});

test('putting books back gives their pictures back to the device', async ({ page }) => {
  await visit(page);
  // Otherwise pictures still arriving for the bookcase would be counted against the book.
  await picturesHaveArrived(page);
  const inUse = (): Promise<number> => page.evaluate(() => (window as never as { popalong: { textures: number } }).popalong.textures);
  const readOnce = async (): Promise<number> => {
    await page.getByRole('button', { name: SUN }).click();
    await pageIsOpen(page, 1);
    await page.keyboard.press('ArrowRight');
    await pageIsOpen(page, 2);
    await page.getByRole('button', { name: 'Back to the books' }).click();
    await shelfIsReady(page);
    await picturesHaveArrived(page);
    await page.waitForTimeout(400);
    return inUse();
  };
  const first = await readOnce();
  expect(await readOnce()).toBeLessThanOrEqual(first);
  expect(await snapshot(page)).toMatchObject({ scene: 'shelf' });
});
