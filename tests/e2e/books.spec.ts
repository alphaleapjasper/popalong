import { type Page } from '@playwright/test';
import { everybodyIsHere, expect, isNotStuck, openBook, pageIsOpen, picturesHaveArrived, shelfIsReady, snapshot, test, visit } from './helpers';

/** Presses the picture itself, the way a finger would. */
const touch = async (page: Page, puppet: string, height = 0.6): Promise<void> => {
  await everybodyIsHere(page);
  const box = await page.locator(`[data-puppet="${puppet}"]`).boundingBox();
  if (!box) throw new Error(`${puppet} is not on the page`);
  await page.mouse.click(box.x + box.width / 2, box.y + box.height * height);
};

test('shows big books, with more peeping in from below', async ({ page }) => {
  await visit(page);
  const size = page.viewportSize()!;
  const boxes = await Promise.all((await page.locator('.book').all()).map(async (book) => (await book.boundingBox())!));
  for (const box of boxes) {
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(size.width + 1);
    expect(Math.min(box.width, box.height)).toBeGreaterThan(90);
  }
  expect(boxes[0]!.y + boxes[0]!.height).toBeLessThan(size.height);
  expect(boxes.filter((box) => box.y < size.height && box.y + box.height > size.height).length).toBeGreaterThan(0);
  expect(await page.evaluate(() => document.querySelector('.shelf')!.scrollWidth <= window.innerWidth)).toBe(true);
});

test('scrolls down past all fifteen books', async ({ page }) => {
  await visit(page);
  await expect(page.locator('.book')).toHaveCount(15);
  const last = page.getByRole('button', { name: 'How Do You Feel?' });
  await expect(last).not.toBeInViewport({ ratio: 0.5 });
  await page.keyboard.press('End');
  await expect(last).toBeInViewport({ ratio: 0.9 });
  // The paper books have to move with the buttons, or a tap would open the wrong one.
  await last.click();
  await pageIsOpen(page, 1);
  expect(new URL(page.url()).hash).toBe('#feel');
});

test('comes back to the same place on the bookcase', async ({ page }) => {
  await visit(page);
  const book = page.getByRole('button', { name: 'Zoom to the Moon!' });
  await book.scrollIntoViewIfNeeded();
  const before = (await book.boundingBox())!;
  await book.click();
  await pageIsOpen(page, 1);
  await page.getByRole('button', { name: 'Back to the books' }).click();
  await shelfIsReady(page);
  expect((await book.boundingBox())!.y).toBeCloseTo(before.y, 0);
});

test('shows the right part of the bookcase after a visit from a link', async ({ page }) => {
  await page.goto('./#seed');
  await pageIsOpen(page, 1);
  await page.getByRole('button', { name: 'Back to the books' }).click();
  await shelfIsReady(page);
  await expect(page.getByRole('button', { name: 'The Little Seed' })).toBeInViewport({ ratio: 0.9 });
});

test('has friends around the bookcase who answer a tap', async ({ page }) => {
  await visit(page);
  await picturesHaveArrived(page);
  const { width } = page.viewportSize()!;
  const { height } = (await page.locator('.masthead').boundingBox())!;
  // The sun hangs beside the title or just below it, depending on the screen.
  const spots = width < 600 ? [[0.1, 1.24]] : [[0.13, 0.52], [0.12, 0.86]];
  await expect(async () => {
    for (const [across = 0, down = 0] of spots) {
      await page.mouse.click(width * across, height * down);
      if (await page.locator('.burst').count()) return;
    }
    throw new Error('Nobody answered.');
  }).toPass({ timeout: 20_000 });
  expect((await snapshot(page)).scene).toBe('shelf');
});

test('says the whole title before it starts reading', async ({ page }) => {
  await visit(page);
  await page.evaluate(() => {
    const log: { name: string | null; at: number }[] = [];
    Object.assign(window, { speechLog: log });
    const look = (): void => {
      const { saying } = (window as never as { popalong: { saying: string | null } }).popalong;
      if (log.at(-1)?.name !== saying) log.push({ name: saying, at: performance.now() });
      requestAnimationFrame(look);
    };
    look();
  });
  await page.getByRole('button', { name: 'The Boy Who Cried Wolf' }).click();
  const heard = (): Promise<{ name: string | null; at: number }[]> =>
    page.evaluate(() => (window as never as { speechLog: { name: string | null; at: number }[] }).speechLog);
  await expect.poll(async () => (await heard()).some((h) => h.name === 'wolf-1'), { timeout: 12_000 }).toBe(true);

  const log = await heard();
  const spoken = log.findIndex((h) => h.name === 'title-wolf');
  expect(spoken).toBeGreaterThanOrEqual(0);
  const seconds = await page.evaluate(async () => {
    const data = await (await fetch('./audio/title-wolf.mp3')).arrayBuffer();
    return (await new OfflineAudioContext(1, 1, 44100).decodeAudioData(data)).duration;
  });
  expect((log[spoken + 1]!.at - log[spoken]!.at) / 1000).toBeGreaterThan(seconds * 0.95);
});

test('counts down to lift-off', async ({ page }) => {
  await page.goto('./#space');
  await pageIsOpen(page, 1);
  await page.getByRole('button', { name: 'Next page' }).click();
  await pageIsOpen(page, 2);
  for (const [id, number] of [['light-1', '5'], ['light-4', '4'], ['light-2', '3']] as const) {
    // The caption can cover the foot of a countdown tube on a wide screen.
    await touch(page, id, 0.36);
    await expect(page.getByRole('status')).toHaveText(`Countdown light: ${number}`);
  }
});

test('reads a whole book from cover to cover and goes back to the shelf', async ({ page }) => {
  await openBook(page, 'Wake Up, Sun!');
  await expect(page.locator('.caption')).toContainText('The farm is dark.');
  for (let number = 2; number <= 5; number += 1) {
    await page.getByRole('button', { name: 'Next page' }).click();
    await pageIsOpen(page, number);
  }
  await expect(page.locator('.caption')).toContainText('Good morning, sun!');
  await page.getByRole('button', { name: 'The end. Back to the books' }).click();
  await expect(page.getByRole('button', { name: 'Wake Up, Sun!' })).toBeVisible({ timeout: 12_000 });
  expect((await snapshot(page)).scene).toBe('shelf');
});

test('answers a tap with a word, and celebrates when everything is found', async ({ page }) => {
  await openBook(page, 'Wake Up, Sun!');
  await touch(page, 'cat');
  await expect(page.locator('.burst')).toContainText('Meow!');
  await expect(page.locator('.next')).not.toHaveClass(/ready/);
  await touch(page, 'hen');
  await touch(page, 'sun');
  await expect(page.locator('.next')).toHaveClass(/ready/);
});

test('counts the turtles out loud', async ({ page }) => {
  await openBook(page, 'One, Two, Splash!');
  await page.getByRole('button', { name: 'Next page' }).click();
  await pageIsOpen(page, 2);
  await touch(page, 'turtle-2');
  await expect(page.getByRole('status')).toHaveText('Turtle: 1');
  await touch(page, 'turtle-1');
  await expect(page.getByRole('status')).toHaveText('Turtle: 2');
});

test('turns the page with a swipe, and lets go of a half-hearted one', async ({ page }) => {
  await openBook(page, 'Sleepy Little Forest');
  const { width, height } = page.viewportSize()!;
  const swipe = async (from: number, to: number, pause: number): Promise<void> => {
    await page.mouse.move(width * from, height * 0.62);
    await page.mouse.down();
    await page.mouse.move(width * to, height * 0.62, { steps: 12 });
    await page.waitForTimeout(pause);
    await page.mouse.up();
  };
  await swipe(0.6, 0.45, 200);
  await page.waitForTimeout(400);
  await pageIsOpen(page, 1);
  await swipe(0.9, 0.15, 0);
  await pageIsOpen(page, 2);
  await swipe(0.1, 0.85, 0);
  await pageIsOpen(page, 1);
});

test('can be read with a keyboard', async ({ page }) => {
  await page.goto('./');
  await page.locator('html.ready').waitFor();
  await page.getByRole('button', { name: 'What Colour Is Coco?' }).focus();
  await page.keyboard.press('Enter');
  await pageIsOpen(page, 1);
  await page.keyboard.press('ArrowRight');
  await pageIsOpen(page, 2);
  await everybodyIsHere(page);
  await page.getByRole('button', { name: 'Red strawberry', exact: true }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('status')).toHaveText('Red strawberry: Red!');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'What Colour Is Coco?' })).toBeVisible({ timeout: 12_000 });
});

test('closes the book with the browser back button', async ({ page }) => {
  await openBook(page, 'Beep Beep, Big Red Bus!');
  await page.goBack();
  await shelfIsReady(page);
});

test('survives a toddler mashing the screen', async ({ page }) => {
  await openBook(page, 'Wake Up, Sun!');
  const { width, height } = page.viewportSize()!;
  for (let i = 0; i < 50; i += 1) {
    const x = ((i * 137) % 100) / 100;
    const y = ((i * 71) % 100) / 100;
    await page.mouse.click(width * (0.12 + x * 0.76), height * (0.15 + y * 0.8));
  }
  await isNotStuck(page);
});

test('keeps the page when the phone is turned round', async ({ page }) => {
  await openBook(page, 'Wake Up, Sun!');
  await page.getByRole('button', { name: 'Next page' }).click();
  await pageIsOpen(page, 2);
  const { width, height } = page.viewportSize()!;
  await page.setViewportSize({ width: height, height: width });
  await page.waitForTimeout(500);
  await pageIsOpen(page, 2);
  await expect(page.locator('.caption')).toContainText('Rooster tries.');
});

test('remembers that the sound is off', async ({ page }) => {
  await page.goto('./');
  await page.getByRole('button', { name: 'Turn sound off' }).click();
  await page.reload();
  await expect(page.getByRole('button', { name: 'Turn sound on' })).toBeVisible();
});

test('fills the whole screen and comes back without losing the page', async ({ page }) => {
  await page.goto('./');
  const can = await page.evaluate(() => document.fullscreenEnabled || Boolean((document as { webkitFullscreenEnabled?: boolean }).webkitFullscreenEnabled));
  const button = page.getByRole('button', { name: 'Full screen', exact: true });
  if (!can) return expect(button).toBeHidden();
  await openBook(page, 'Wake Up, Sun!');
  await page.getByRole('button', { name: 'Next page' }).click();
  await pageIsOpen(page, 2);
  await button.click();
  const back = page.getByRole('button', { name: 'Leave full screen' });
  await expect(back).toBeVisible();
  expect(await page.evaluate(() => Boolean(document.fullscreenElement))).toBe(true);
  await pageIsOpen(page, 2);
  await back.click();
  await expect(button).toBeVisible();
  expect(await page.evaluate(() => Boolean(document.fullscreenElement))).toBe(false);
  await pageIsOpen(page, 2);
});

test('picks the story up again after a tap interrupts it', async ({ page }) => {
  await openBook(page, 'Stomp, Stomp, Dinosaurs!');
  const saying = async (): Promise<string | null> => (await snapshot(page)).saying;
  await expect.poll(saying, { timeout: 12_000 }).toBe('dino-1');
  await touch(page, 'trex');
  await expect.poll(saying).toBe('name-trex');
  await expect.poll(saying, { timeout: 8000 }).toBe('dino-1');
});
