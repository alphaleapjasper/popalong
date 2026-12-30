import type { Page } from '@playwright/test';
import { everybodyIsHere, expect, openBook, pageIsOpen, shelfIsReady, snapshot, softwareRenderer, test, visit } from './helpers';

const SUN = 'Wake Up, Sun!';
const POP_UP = 'One, Two, Splash!';

interface Uploads {
  /** How many pictures went to the graphics chip in each frame that had any. */
  readonly perFrame: number[];
  /** Pictures the browser still had to unpack while drawing. */
  readonly packed: number;
}

/** Notes every picture handed to the graphics chip. */
const watchUploads = async (page: Page): Promise<void> => {
  await page.addInitScript(() => {
    const seen = { perFrame: [] as number[], packed: 0 };
    let inFrame = 0;
    const request = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = (run) =>
      request((now) => {
        inFrame = 0;
        run(now);
        if (inFrame) seen.perFrame.push(inFrame);
      });
    const upload = WebGL2RenderingContext.prototype.texSubImage2D as (...parts: unknown[]) => void;
    WebGL2RenderingContext.prototype.texSubImage2D = function (this: WebGL2RenderingContext, ...parts: unknown[]) {
      const source = parts.at(-1);
      if (source instanceof HTMLImageElement) seen.packed += 1;
      if (source instanceof ImageBitmap || source instanceof HTMLCanvasElement || source instanceof HTMLImageElement) inFrame += 1;
      upload.apply(this, parts);
    } as typeof WebGL2RenderingContext.prototype.texSubImage2D;
    Object.defineProperty(window, 'uploads', { get: () => seen });
  });
};

const uploads = (page: Page): Promise<Uploads> => page.evaluate(() => (window as never as { uploads: Uploads }).uploads);

/** Every model and cover the page asks for. */
const watchFiles = (page: Page): string[] => {
  const asked: string[] = [];
  page.on('request', (request) => {
    const file = new URL(request.url()).pathname.match(/\/(?:models|covers)\/(.+)$/)?.[1];
    if (file) asked.push(file);
  });
  return asked;
};

test('pictures are unpacked beforehand and handed over one at a time', async ({ page }) => {
  await watchUploads(page);
  await visit(page);
  const { perFrame: before } = await uploads(page);
  // Native videos never go through texSubImage2D. Exercise a 3D spread here.
  await page.getByRole('button', { name: POP_UP }).click();
  await pageIsOpen(page, 1);
  await page.keyboard.press('ArrowRight');
  await pageIsOpen(page, 2);
  const { perFrame, packed } = await uploads(page);
  expect(packed).toBe(0);
  expect(perFrame.length).toBeGreaterThan(before.length);
  expect(Math.max(...perFrame.slice(before.length))).toBe(1);
});

test('phones get simple models and bigger screens get detailed ones', async ({ page }) => {
  const asked = watchFiles(page);
  await openBook(page, SUN);
  const small = asked.filter((name) => name.startsWith('small/'));
  const phone = await page.evaluate(() => Math.min(screen.width, screen.height) <= 500);
  // Tall covers are made for phones, so they only come in one size.
  if (phone) expect(asked.filter((name) => !name.startsWith('small/') && !name.endsWith('-tall.webp'))).toEqual([]);
  else expect(small).toEqual([]);
  expect(asked.length).toBeGreaterThan(10);
});

test('the bookcase opens before everything further down has arrived', async ({ page }) => {
  let release = (): void => undefined;
  const held = new Promise<void>((resolve) => (release = resolve));
  // The scenery at the very bottom.
  await page.route('**/tree-pine.glb*', async (route) => {
    await held;
    await route.continue();
  });
  await page.goto('./');
  await page.locator('html.ready').waitFor({ timeout: 8000 });
  await shelfIsReady(page);
  release();
});

test.describe('without a connection', () => {
  test.use({ expectNetworkErrors: true });

  test('a book in view has its first page ready before it is tapped', async ({ page, context }) => {
    await softwareRenderer(page);
    const asked: string[] = [];
    page.on('request', (request) => asked.push(new URL(request.url()).pathname.replace(/\.(webm|mp4)$/, '')));
    await visit(page);
    await expect.poll(() => asked, { timeout: 15_000 }).toEqual(expect.arrayContaining(
      ['plate.webp', 'cat-rest', 'cat', 'hen-rest', 'hen'].map((file) => '/films/sun-1/full/' + file),
    ));
    await page.waitForLoadState('networkidle');
    await context.setOffline(true);
    await page.getByRole('button', { name: SUN }).click();
    await pageIsOpen(page, 1);
    await everybodyIsHere(page);
    await expect(page.locator('.farm-shot .farm-plate')).toBeVisible();
    await page.locator('[data-puppet="cat"]').press('Enter');
    await expect(page.getByRole('status')).toContainText('Meow!');
  });
});

test('the scene comes back if the device takes the graphics chip away', async ({ page }) => {
  await openBook(page, POP_UP);
  await page.waitForTimeout(2500); // Until the light has settled.
  const before = await page.locator('#stage').screenshot();
  await page.evaluate(async () => {
    const gl = document.querySelector<HTMLCanvasElement>('#stage')?.getContext('webgl2');
    const switcher = gl?.getExtension('WEBGL_lose_context');
    switcher?.loseContext();
    await new Promise((resolve) => setTimeout(resolve, 200));
    switcher?.restoreContext();
  });
  await expect
    .poll(async () => {
      const after = await page.locator('#stage').screenshot();
      return Math.abs(after.length - before.length) / before.length;
    }, { timeout: 12_000 })
    .toBeLessThan(0.08);
});

test('a graphics reset keeps the farm on screen and accepts the next tap and turn', async ({ page }) => {
  await openBook(page, SUN);
  await everybodyIsHere(page);
  const plate = await page.locator('.farm-plate').elementHandle();
  await page.evaluate(async () => {
    const canvas = document.querySelector<HTMLCanvasElement>('#stage')!;
    const swap = canvas.getContext('webgl2')?.getExtension('WEBGL_lose_context');
    if (!swap) return;
    const restored = new Promise<void>((done) => canvas.addEventListener('webglcontextrestored', () => done(), { once: true }));
    canvas.addEventListener('webglcontextlost', () => setTimeout(() => swap.restoreContext(), 100), { once: true });
    swap.loseContext();
    await restored;
  });
  await page.locator('[data-puppet="cat"]').press('Enter');
  await expect(page.locator('video[data-motion="call"][data-animal="cat"]')).toBeVisible();
  expect(await plate.evaluate((image) => image.isConnected)).toBe(true);
  await page.locator('.next').click();
  await pageIsOpen(page, 2);
  await everybodyIsHere(page);
  await expect(page.locator('.farm-shot[data-page="2"]')).toBeVisible();
});

/** How many pictures are drawn in the next second and a half. */
const picturesDrawn = async (page: Page): Promise<number> => {
  const { pictures } = await snapshot(page);
  await page.waitForTimeout(1500);
  return (await snapshot(page)).pictures - pictures;
};

test('nothing is drawn while nobody is touching the book, and a touch wakes everybody up', async ({ page }) => {
  test.setTimeout(240_000);
  await page.emulateMedia({ reducedMotion: 'reduce' }); // The wait is shorter for readers who prefer less movement.
  await visit(page);
  await expect.poll(async () => (await snapshot(page)).resting, { timeout: 90_000 }).toBe(true);
  expect(await picturesDrawn(page)).toBe(0);
  await page.getByRole('button', { name: SUN }).click();
  await pageIsOpen(page, 1);
  await everybodyIsHere(page);
  await expect.poll(async () => (await snapshot(page)).resting, { timeout: 90_000 }).toBe(true);
  expect(await picturesDrawn(page)).toBe(0);
  await page.keyboard.press('ArrowRight');
  await pageIsOpen(page, 2);
  expect((await snapshot(page)).resting).toBe(false);
});

/** Where a graphics chip can keep very bright light, some pages are films. Everywhere else they are pop-ups, and those have to work as well. */
const staysPopUp = (page: Page): Promise<unknown> => page.addInitScript(() => {
  const ask = WebGL2RenderingContext.prototype.getExtension as (this: WebGL2RenderingContext, name: string) => unknown;
  WebGL2RenderingContext.prototype.getExtension = function (this: WebGL2RenderingContext, name: string) { return /color_buffer_(half_)?float/.test(name) ? null : ask.call(this, name); } as typeof WebGL2RenderingContext.prototype.getExtension;
});

for (const [look, what] of Object.entries({ 0: 'everything', 1: 'a softer picture with thinner fur', 2: 'no lens', 3: 'no fur, and plain shadows' }))
  test(`draws a scene with ${what}`, async ({ page }) => {
    await staysPopUp(page);
    await page.goto(`./?look=${look}#fire`);
    await expect.poll(async () => (await snapshot(page)).scene, { timeout: 40_000 }).toBe('reading');
    await expect.poll(async () => { const { ready, open } = await snapshot(page); return ready && open > 0.99; }, { timeout: 60_000 }).toBe(true);
    // The firefighter puts the fire out: skin, cloth, a puppy's coat, clouds, flames, water and smoke, all at once.
    // Any complaint from the graphics chip about a shader fails the test, and so does a picture with nothing on it.
    const seen = await page.evaluate(async () => {
      interface Backstage {
        step(dt: number): void;
        loop: { stop(): void };
        stage: { render(took: number): void; renderer: { domElement: HTMLCanvasElement } };
        open: { book: { turnTo(page: number): void; openAmount: number; spread(page: number): { isUp: boolean } | null }; reader: { tap(id: string): void; show: { isPlaying: boolean } | null } };
      }
      const app = (window as never as { studio: Backstage }).studio;
      app.loop.stop();
      app.open.book.turnTo(5);
      for (let i = 0; i < 8000; i += 1) {
        app.step(1 / 40);
        if (i < 60) continue;
        await new Promise((go) => setTimeout(go, 4));
        if (app.open.book.spread(5)?.isUp && app.open.book.openAmount > 0.99 && (window as never as { popalong: { ready: boolean } }).popalong.ready) break;
      }
      app.open.reader.tap('firefighter');
      const small = Object.assign(document.createElement('canvas'), { width: 32, height: 20 });
      const pen = small.getContext('2d')!;
      const tones: number[] = [];
      let played = 0;
      for (; app.open.reader.show?.isPlaying && played < 90; played += 1) {
        app.step(1 / 30);
        if (played % 18 !== 17) continue;
        app.stage.render(0);
        pen.drawImage(app.stage.renderer.domElement, 0, 0, 32, 20);
        const { data } = pen.getImageData(0, 0, 32, 20);
        tones.push(new Set(Array.from({ length: 640 }, (_, i) => (data[i * 4]! >> 4) * 256 + (data[i * 4 + 1]! >> 4) * 16 + (data[i * 4 + 2]! >> 4))).size);
      }
      return { played, tones };
    });
    expect(seen.played).toBe(90);
    expect(Math.min(...seen.tones)).toBeGreaterThan(25);
  });

test('the street on the page runs on past the edge of the book, and the bus goes down it and comes back', async ({ page }, { project }) => {
  test.skip(project.name !== 'laptop', 'Real places are for wide screens.');
  await staysPopUp(page);
  await page.goto('./?look=2#bus');
  await expect.poll(async () => { const { scene, ready, open } = await snapshot(page); return scene === 'reading' && ready && open > 0.99; }, { timeout: 90_000 }).toBe(true);
  const trip = await page.evaluate(async () => {
    interface Backstage {
      step(dt: number): void;
      loop: { stop(): void };
      stage: { render(took: number): void; place: unknown };
      open: { book: { spread(page: number): { place: unknown; format: { pageWidth: number }; puppets: { def: { id: string }; home: { x: number }; stage: { position: { x: number } } }[] } | null }; reader: { tap(id: string): void; show: { isPlaying: boolean } | null } };
    }
    const app = (window as never as { studio: Backstage }).studio;
    app.loop.stop();
    for (let i = 0; i < 60; i += 1) app.step(1 / 30);
    const world = app.open.book.spread(1);
    const bus = world?.puppets.find((p) => p.def.id === 'bus');
    if (!world?.place || !bus) return null;
    app.open.reader.tap('bus');
    let [furthest, nearest] = [0, 0];
    for (let i = 0; app.open.reader.show?.isPlaying && i < 500; i += 1) {
      app.step(1 / 30);
      if (i % 40 === 0) app.stage.render(0);
      const x = bus.home.x + bus.stage.position.x;
      [furthest, nearest] = [Math.max(furthest, x), Math.min(nearest, x)];
    }
    return { furthest: furthest / world.format.pageWidth, nearest: nearest / world.format.pageWidth, home: Math.abs(bus.stage.position.x) };
  });
  expect(trip!.furthest).toBeGreaterThan(2);
  expect(trip!.nearest).toBeLessThan(-2);
  expect(trip!.home).toBeLessThan(0.05);
});
