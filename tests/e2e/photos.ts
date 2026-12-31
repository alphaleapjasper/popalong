import type { Page } from '@playwright/test';
import type { Water } from '../../src/film/seaLayout';
import { everybodyIsHere, expect, pageIsOpen, snapshot } from './helpers';

/** What the tests of all books with photographed pages have in common. */

/** Most of what these pages do needs no graphics chip, so most tests leave it out. */
export const withoutWebGL = (page: Page): Promise<unknown> => page.addInitScript(() => {
  HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, {
    apply: (get, canvas, args) => String(args[0]).includes('webgl') ? null : Reflect.apply(get, canvas, args),
  });
});

/** Browsers forget what a graphics chip has painted right after showing it. To look at it, it has to be kept. */
export const keepPaintings = (page: Page) => page.addInitScript(() => {
  HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, {
    apply: (get, canvas, [kind, more]) => Reflect.apply(get, canvas, [kind, kind === 'webgl' ? { ...more, preserveDrawingBuffer: true } : more]),
  });
});

/** Below ten pictures a second the book goes slower and does not jump. Without a graphics chip it is that slow, so whatever the book times itself may take a while. */
export const UNHURRIED = { timeout: 45_000 };

export const openPhotos = async (page: Page, book: string, hasChip = false): Promise<void> => {
  if (!hasChip) await withoutWebGL(page);
  await page.addInitScript(() => {
    const told = new Set<string>();
    Object.assign(window, { told });
    setInterval(() => {
      const { saying } = (window as unknown as { popalong?: { saying: string | null } }).popalong ?? {};
      if (saying) told.add(saying);
    }, 50);
  });
  await page.goto(`./#${book}`);
  // Browsers are silent until somebody touches something. A child has tapped on the cover before the page opens.
  await page.waitForFunction(() => {
    const { popalong } = window as unknown as { popalong?: { scene: string; settled: boolean } };
    // Until the app is there to listen, it says that it is opening, and that nothing is settled.
    return popalong && (popalong.settled || popalong.scene !== 'opening');
  });
  await page.keyboard.press('Shift');
  await page.waitForFunction((name) => document.querySelector(`html.ready .sea-shot[data-book="${name}"][data-page="1"]`), book);
};

export const turnTo = async (page: Page, number: number): Promise<void> => {
  for (let n = (await snapshot(page)).page + 1; n <= number; n += 1) {
    await everybodyIsHere(page);
    await page.locator('.next').click();
    await pageIsOpen(page, n);
  }
  await everybodyIsHere(page);
};

/** The films of one kind that can be seen to move: what everybody does all the time, or what a tap sets off. */
export const playing = (page: Page, kind: 'rest' | 'call'): Promise<string[]> => page.evaluate((motion) =>
  Array.from(document.querySelectorAll<HTMLVideoElement>(`.sea-shot video[data-motion="${motion}"]`))
    .filter((v) => v.currentTime > 0.05 && v.readyState >= 2 && !v.paused && Number(v.style.opacity) > 0.5)
    .map((v) => v.dataset.take!).sort(), kind);
export const performing = (page: Page): Promise<string[]> => playing(page, 'call');

/** What moves on a page when nobody touches it, whoever it belongs to. Those who rest between their films, such as the chest in the sea, do not count. */
export const everythingIsAlive = async (page: Page, { cast, scenery = [] }: Pick<Water, 'cast' | 'scenery'>): Promise<void> => {
  const alive = [...cast.map(({ rest }) => rest), ...scenery].filter(({ pause }) => pause === undefined).map(({ name }) => name).sort();
  await expect.poll(async () => (await playing(page, 'rest')).filter((name) => alive.includes(name)), { timeout: 15_000 }).toEqual(alive);
};

export const tap = async (page: Page, id: string): Promise<void> => {
  const box = await page.locator(`[data-puppet="${id}"]`).boundingBox();
  if (!box) throw new Error(`Nowhere to touch ${id}`);
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
};

export const film = (page: Page, take: string) => page.locator(`.sea-shot video[data-take="${take}"]`);

/** Nobody is performing, and the story has been told. */
export const storyIsOver = async (page: Page, book: string): Promise<void> => {
  await page.waitForFunction((name) => {
    const { told, popalong } = window as unknown as { told: Set<string>; popalong: { page: number } };
    return told.has(`${name}-${popalong.page}`);
  }, book, { timeout: 20_000 });
  await expect.poll(async () => (await snapshot(page)).saying, { timeout: 20_000 }).toBeNull();
  await expect(page.locator('.sea-call')).toHaveCount(0, { timeout: 20_000 });
};
