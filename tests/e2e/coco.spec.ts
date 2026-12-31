import type { Page } from '@playwright/test';
import { cocoBook } from '../../src/data/books/coco';
import { GARDEN, type Garden } from '../../src/film/cocoLayout';
import { everybodyIsHere, expect, pageIsOpen, test } from './helpers';
import { everythingIsAlive, film, keepPaintings, openPhotos, performing, storyIsOver, tap, turnTo } from './photos';

const PAGES = Object.keys(GARDEN).map(Number) as Garden[];
/** Pop-ups need a graphics chip, so the book does as long as it has one of them. */
const NEEDS_CHIP = PAGES.length < cocoBook.spreads.length;
/** Coco's side, in the photograph. */
const FLANK: Readonly<Record<number, readonly [x: number, y: number]>> = { 1: [900, 560], 2: [1050, 560], 3: [900, 560], 4: [1050, 560], 5: [900, 560] };
/** Between which angles of the colour circle a colour lies. */
const HUES: Readonly<Record<string, readonly [from: number, to: number]>> = {
  red: [-20, 22], orange: [15, 42], yellow: [36, 66], green: [80, 160], blue: [195, 240], purple: [245, 300], pink: [310, 370],
};

/** The angle of the colour that Coco has at some place of the photograph. Pale is null. */
const hueAt = (page: Page, number: Garden, [x, y]: readonly [number, number]): Promise<number | null> => {
  const [left, top] = GARDEN[number].coco.box;
  return page.locator('.sea-shot .photo-skin').evaluate((canvas: HTMLCanvasElement, at) => {
    const { data } = canvas.getContext('2d')!.getImageData(at[0] - 20, at[1] - 20, 40, 40);
    const [r, g, b] = [0, 1, 2].map((c) => data.reduce((sum, value, i) => (i % 4 === c ? sum + value : sum), 0) / (data.length / 4)) as [number, number, number];
    const most = Math.max(r, g, b);
    const spread = most - Math.min(r, g, b);
    if (spread < most * 0.4) return null;
    const angle = most === r ? ((g - b) / spread) * 60 : most === g ? 120 + ((b - r) / spread) * 60 : 240 + ((r - g) / spread) * 60;
    return Math.round(angle);
  }, [x - left, y - top] as const);
};

const wears = async (page: Page, number: Garden, colour: string, where = FLANK[number]!): Promise<void> => {
  const [from, to] = HUES[colour]!;
  await expect.poll(async () => {
    const hue = await hueAt(page, number, where);
    return hue !== null && [hue, hue + 360].some((angle) => angle >= from && angle <= to);
  }, { message: `Coco is ${colour}`, timeout: 20_000 }).toBe(true);
};

for (const number of PAGES) {
  const { puppets } = cocoBook.spreads[number - 1]!;

  test(`Coco takes the colour of everybody who is touched on page ${number}, and all of them answer`, async ({ page }) => {
    test.setTimeout(120_000);
    await openPhotos(page, 'coco', NEEDS_CHIP);
    await turnTo(page, number);
    await storyIsOver(page, 'coco');
    await everythingIsAlive(page, GARDEN[number]);
    for (const { id, word, colour } of puppets) {
      await tap(page, id);
      await expect(page.getByRole('status')).toContainText(word);
      await expect.poll(() => performing(page)).toContain(id);
      if (colour && colour !== 'rainbow') await wears(page, number, colour);
      await expect(film(page, id)).toHaveCount(0, { timeout: 14_000 });
    }
  });
}

test('Coco is pale at first, and changes along with the story', async ({ page }) => {
  await openPhotos(page, 'coco', NEEDS_CHIP);
  await storyIsOver(page, 'coco');
  expect(await hueAt(page, 1, FLANK[1]!)).toBeNull();
  await turnTo(page, 2);
  await wears(page, 2, 'red');
  await wears(page, 2, 'yellow');
  await storyIsOver(page, 'coco');
  // What colour is Coco now?
  await wears(page, 2, 'yellow');
});

test('in the end Coco wears the whole rainbow, from the nose to the tail', async ({ page }) => {
  test.setTimeout(120_000);
  await openPhotos(page, 'coco', NEEDS_CHIP);
  await turnTo(page, 5);
  await storyIsOver(page, 'coco');
  await tap(page, 'coco');
  for (const [colour, ...where] of [['red', 1330, 470], ['orange', 1210, 480], ['yellow', 1000, 560], ['green', 860, 540], ['blue', 760, 550], ['purple', 600, 800]] as const) await wears(page, 5, colour, where);
});

test('with a graphics chip Coco has the same colours, also while moving', async ({ page }) => {
  await keepPaintings(page);
  await openPhotos(page, 'coco', true);
  await storyIsOver(page, 'coco');
  await tap(page, 'frog');
  await wears(page, 1, 'green');
  const seen = await page.locator('.sea-shot canvas[data-take="coco-rest"]').evaluate((canvas: HTMLCanvasElement, [x, y]) =>
    [...canvas.getContext('2d')!.getImageData(x, y, 1, 1).data], [FLANK[1]![0] - GARDEN[1].coco.box[0], FLANK[1]![1] - GARDEN[1].coco.box[1]] as const);
  expect(seen[1]).toBeGreaterThan(seen[0]! * 1.2);
  expect(seen[3]).toBeGreaterThan(250);
  // Next to Coco there is nothing, so that everybody behind can be seen.
  const beside = await page.locator('.sea-shot canvas[data-take="coco-rest"]').evaluate((canvas: HTMLCanvasElement) => canvas.getContext('2d')!.getImageData(8, 8, 1, 1).data[3]);
  expect(beside).toBeLessThan(5);
});

test('a colour that comes while the graphics chip is away is there as soon as the chip is back', async ({ page }) => {
  // Only Coco's table is a chip of the first kind. The book uses the second.
  await page.addInitScript(() => {
    const { getContext } = HTMLCanvasElement.prototype;
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, ...kind: unknown[]) {
      const context: unknown = Reflect.apply(getContext, this, kind);
      if (context instanceof WebGLRenderingContext) Object.assign(window, { chip: context.getExtension('WEBGL_lose_context') });
      return context;
    } as typeof getContext;
  });
  const chip = (what: 'loseContext' | 'restoreContext'): Promise<void> => page.evaluate((name) => (window as unknown as { chip: WEBGL_lose_context }).chip[name](), what);
  await openPhotos(page, 'coco', true);
  await storyIsOver(page, 'coco');
  await tap(page, 'butterfly');
  await wears(page, 1, 'orange');
  await expect.poll(() => performing(page), { timeout: 15_000 }).toEqual([]);
  await chip('loseContext');
  await tap(page, 'frog');
  // The colour has come all the way, and nobody has seen it.
  await page.waitForTimeout(2500);
  await wears(page, 1, 'orange');
  await chip('restoreContext');
  await wears(page, 1, 'green');
});

test('leafing back and forth does not fill up the graphics chip', async ({ page }) => {
  test.setTimeout(120_000);
  // Only Coco's table is a chip of the first kind. The book uses the second.
  await page.addInitScript(() => {
    const kept = new Set<WebGLTexture>();
    Object.assign(window, { kept });
    const { createTexture, deleteTexture } = WebGLRenderingContext.prototype;
    WebGLRenderingContext.prototype.createTexture = function () {
      const made = createTexture.call(this);
      kept.add(made);
      return made;
    };
    WebGLRenderingContext.prototype.deleteTexture = function (old) {
      if (old) kept.delete(old);
      deleteTexture.call(this, old);
    };
  });
  const kept = (): Promise<number> => page.evaluate(() => (window as unknown as { kept: Set<WebGLTexture> }).kept.size);
  await openPhotos(page, 'coco', true);
  await everybodyIsHere(page);
  await turnTo(page, 3);
  expect(await kept()).toBeGreaterThan(4);
  for (const back of [2, 1]) {
    await page.keyboard.press('ArrowLeft');
    await pageIsOpen(page, back);
    await everybodyIsHere(page);
  }
  await turnTo(page, 3);
  // Two pages are near enough to be kept: each with its photograph, Coco's outline and every colour that has been worn. All share one film and one pearl coat.
  const room = [2, 3].reduce((sum, number) => sum + 2 + new Set(Object.values(GARDEN[number as Garden].coco.colours)).size, 2);
  await expect.poll(kept).toBeLessThanOrEqual(room);
});

test('without movement Coco still changes colour, at once', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await openPhotos(page, 'coco', NEEDS_CHIP);
  await everybodyIsHere(page);
  await tap(page, 'butterfly');
  await wears(page, 1, 'orange');
  // The story does the same. It is what the book is about, and nothing has to move for it.
  await turnTo(page, 2);
  await wears(page, 2, 'red');
  await wears(page, 2, 'yellow');
  await expect(page.locator('.sea-shot video')).toHaveCount(0);
});
