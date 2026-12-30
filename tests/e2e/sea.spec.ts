import type { Page } from '@playwright/test';
import { seaBook } from '../../src/data/books/sea';
import { SEA, type Depth } from '../../src/film/seaLayout';
import { everybodyIsHere, expect, pageIsOpen, shelfIsReady, snapshot, test, visit } from './helpers';

/** The counting book needs no graphics chip, so these leave it out. farm.spec.ts looks at the printed pages. */
const withoutWebGL = (page: Page): Promise<unknown> => page.addInitScript(() => {
  HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, {
    apply: (get, canvas, args) => String(args[0]).includes('webgl') ? null : Reflect.apply(get, canvas, args),
  });
});

/** Below ten pictures a second the book goes slower and does not jump. Without a graphics chip it is that slow, so whatever the book times itself may take a while. */
const UNHURRIED = { timeout: 45_000 };

const openSea = async (page: Page, hasChip = false): Promise<void> => {
  if (!hasChip) await withoutWebGL(page);
  await page.addInitScript(() => {
    const told = new Set<string>();
    Object.assign(window, { told });
    setInterval(() => {
      const { saying } = (window as unknown as { popalong?: { saying: string | null } }).popalong ?? {};
      if (saying) told.add(saying);
    }, 50);
  });
  await page.goto('./#sea');
  await page.waitForFunction(() => document.querySelector('html.ready .sea-shot[data-page="1"]'));
  // Browsers are silent until somebody touches something. A child has tapped on the cover by now.
  await page.keyboard.press('Shift');
};

const turnTo = async (page: Page, number: number): Promise<void> => {
  for (let n = (await snapshot(page)).page + 1; n <= number; n += 1) {
    await everybodyIsHere(page);
    await page.locator('.next').click();
    await pageIsOpen(page, n);
  }
  await everybodyIsHere(page);
};

/** The films of one kind that can be seen to move: what everybody does all the time, or what a tap sets off. */
const playing = (page: Page, kind: 'rest' | 'call'): Promise<string[]> => page.evaluate((motion) =>
  Array.from(document.querySelectorAll<HTMLVideoElement>(`.sea-shot video[data-motion="${motion}"]`))
    .filter((v) => v.currentTime > 0.05 && v.readyState >= 2 && !v.paused && Number(v.style.opacity) > 0.5)
    .map((v) => v.dataset.take!).sort(), kind);
const performing = (page: Page): Promise<string[]> => playing(page, 'call');

/** What moves on a page when nobody touches it. The chest only lifts its lid now and then. */
const alive = (page: Depth): string[] => [...SEA[page].cast.map(({ rest }) => rest), ...(SEA[page].scenery ?? [])]
  .filter(({ pause }) => pause === undefined).map(({ name }) => name).sort();

const tap = async (page: Page, id: string): Promise<void> => {
  const box = await page.locator(`[data-puppet="${id}"]`).boundingBox();
  if (!box) throw new Error(`Nowhere to touch ${id}`);
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
};

const film = (page: Page, take: string) => page.locator(`.sea-shot video[data-take="${take}"]`);

/** Nobody is performing, and the story has been told. */
const isCalm = async (page: Page): Promise<void> => {
  await page.waitForFunction(() => {
    const { told, popalong } = window as unknown as { told: Set<string>; popalong: { page: number } };
    return told.has(`sea-${popalong.page}`);
  }, null, { timeout: 20_000 });
  await expect.poll(async () => (await snapshot(page)).saying, { timeout: 20_000 }).toBeNull();
  await expect(page.locator('.sea-call')).toHaveCount(0, { timeout: 20_000 });
};

/** Where a height in the photograph is on the screen. */
const heightOf = async (page: Page, y: number): Promise<number> => {
  const box = (await page.locator('.sea-plate').boundingBox())!;
  return box.y + (box.height * y) / 1080;
};

test('the book opens under water, and comes up to the surface for the blow', async ({ page }) => {
  // The page writes down itself how it began: on a busy machine it is over before anybody can ask.
  await page.addInitScript(() => {
    const look = (): void => {
      const plate = document.querySelector('html.ready .sea-shot[data-page="1"] .sea-plate');
      if (!plate) return void requestAnimationFrame(look);
      const { top, height } = plate.getBoundingClientRect();
      const { saying } = (window as unknown as { popalong: { saying: string | null } }).popalong;
      Object.assign(window, { began: { sky: top + (height * 300) / 1080, saying } });
    };
    requestAnimationFrame(look);
  });
  await openSea(page);
  await page.waitForFunction(() => 'began' in window);
  // Nothing but water at first, and the storyteller is still quiet.
  const { sky, saying } = await page.evaluate(() => (window as unknown as { began: { sky: number; saying: string | null } }).began);
  expect(sky).toBeLessThan(0);
  expect(saying).toBeNull();
  await expect.poll(async () => (await snapshot(page)).saying, UNHURRIED).toBe('sea-1');
  await expect.poll(() => performing(page), UNHURRIED).toEqual(['whale-blow']);
  await expect.poll(() => heightOf(page, 300), UNHURRIED).toBeGreaterThan(0);
  // She goes on swimming below her fountain.
  expect(await playing(page, 'rest')).toContain('whale-1-rest');
  await isCalm(page);
});

test('nobody ever stands still, on any page', async ({ page }) => {
  test.setTimeout(100_000);
  await openSea(page);
  for (const number of [1, 2, 3, 4, 5] as const) {
    await turnTo(page, number);
    await isCalm(page);
    await expect.poll(async () => (await playing(page, 'rest')).filter((name) => alive(number).includes(name)), { timeout: 15_000 }).toEqual(alive(number));
  }
});

for (const [i, { puppets }] of seaBook.spreads.entries()) {
  test(`everybody on page ${i + 1} of the sea answers with a film of their own, and goes back to where they were`, async ({ page }) => {
    test.setTimeout(120_000);
    await openSea(page);
    await turnTo(page, i + 1);
    await expect(page.locator('.sea-shot')).toHaveCount(1);
    await isCalm(page);
    let counted = 0;
    for (const { id, word, counts } of puppets) {
      await tap(page, id);
      // Whoever can be counted says how many there are so far.
      if (counts) counted += 1;
      await expect(page.getByRole('status')).toContainText(counts ? String(counted) : word);
      await expect.poll(() => performing(page)).toContain(id);
      await expect(film(page, id)).toHaveCount(0, { timeout: 14_000 });
      // How wide the photograph is when the camera is not close to anybody.
      await expect.poll(() => page.locator('.sea-plate').evaluate((plate: HTMLElement) => plate.getBoundingClientRect().width - plate.offsetWidth), UNHURRIED).toBeLessThan(1);
    }
  });
}

/** Browsers forget what a graphics chip has painted right after showing it. To look at it, it has to be kept. */
const keepPaintings = (page: Page) => page.addInitScript(() => {
  HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, {
    apply: (get, canvas, [kind, more]) => Reflect.apply(get, canvas, [kind, kind === 'webgl' ? { ...more, preserveDrawingBuffer: true } : more]),
  });
});

/** How solid somebody who is cut out of their film is at some places of it, from 0 to 255. */
const solidAt = (page: Page, take: string, places: readonly (readonly [x: number, y: number])[]): Promise<number[]> =>
  page.locator(`.sea-shot canvas[data-take="${take}"]`).evaluate((canvas: HTMLCanvasElement, at) => {
    const copy = Object.assign(document.createElement('canvas'), { width: canvas.width, height: canvas.height }).getContext('2d')!;
    copy.drawImage(canvas, 0, 0);
    return at.map(([x, y]) => copy.getImageData(x, y, 1, 1).data[3]!);
  }, places);

/** Its head, the rock below it, and the water above. */
const OCTOPUS = [[344, 260], [400, 500], [400, 40]] as const;

test('the octopus is cut out, so that jellyfish can swim behind it', async ({ page }) => {
  await keepPaintings(page);
  await openSea(page, true);
  await turnTo(page, 4);
  await expect.poll(() => playing(page, 'rest')).toContain('octopus-rest');
  await isCalm(page);
  const [head, rock, water] = await solidAt(page, 'octopus-rest', OCTOPUS);
  expect(head).toBeGreaterThan(250);
  expect(rock).toBeGreaterThan(250);
  expect(water).toBeLessThan(5);
});

test('without a graphics chip the whole film is shown instead, but never its outline', async ({ page }) => {
  await openSea(page);
  await turnTo(page, 4);
  await expect.poll(() => playing(page, 'rest')).toContain('octopus-rest');
  await isCalm(page);
  for (const solid of await solidAt(page, 'octopus-rest', OCTOPUS)) expect(solid).toBeGreaterThan(250);
  const shape = await page.locator('.sea-shot canvas[data-take="octopus-rest"]').evaluate((canvas: HTMLCanvasElement) => [canvas.width, canvas.height]);
  expect(shape).toEqual([800, 520]);
});

test('somebody who performs is not seen resting at the same time', async ({ page }) => {
  await openSea(page);
  await isCalm(page);
  await tap(page, 'clam');
  await expect.poll(() => performing(page)).toEqual(['clam']);
  await expect(film(page, 'clam-rest')).toHaveCount(0);
  await expect(film(page, 'clam')).toHaveCount(0, { timeout: 12_000 });
  await expect.poll(() => playing(page, 'rest')).toContain('clam-rest');
});

test('the crabs dance and the fish leap when the story says so, and can still be counted', async ({ page }) => {
  test.setTimeout(80_000);
  await openSea(page);
  await turnTo(page, 3);
  await expect.poll(() => performing(page)).toEqual(expect.arrayContaining(['crab-1', 'crab-3']));
  await tap(page, 'crab-1');
  await expect(page.getByRole('status')).toContainText('Crab: 1');
  await expect(film(page, 'crab-1')).toHaveCount(1);
  await turnTo(page, 5);
  await expect.poll(() => performing(page), { timeout: 12_000 }).toEqual(expect.arrayContaining(['fish-2', 'fish-5']));
  await isCalm(page);
});

test('finding everybody makes them all do it together', async ({ page }) => {
  test.setTimeout(80_000);
  await openSea(page);
  await turnTo(page, 5);
  await isCalm(page);
  for (const { id } of seaBook.spreads[4]!.puppets) await tap(page, id);
  await expect.poll(async () => (await performing(page)).filter((name) => SEA[5].finale.includes(name)).length, { timeout: 15_000 }).toBe(SEA[5].finale.length);
  await isCalm(page);
});

test('water answers with bubbles, the sky does not', async ({ page }) => {
  await openSea(page);
  await isCalm(page);
  const at = async (x: number, y: number): Promise<void> => {
    const box = (await page.locator('.sea-plate').boundingBox())!;
    await page.mouse.click(box.x + (box.width * x) / 1920, box.y + (box.height * y) / 1080);
  };
  await at(960, 120);
  await page.waitForTimeout(250);
  await expect(page.locator('.sea-bubble')).toHaveCount(0);
  await at(1100, 860);
  await expect(page.locator('.sea-bubble').first()).toBeAttached();
  await expect(page.locator('.sea-bubble')).toHaveCount(0);
});

test('a hidden sea stands still, and carries on where it was', async ({ page }) => {
  await openSea(page);
  await isCalm(page);
  await tap(page, 'starfish');
  await expect.poll(() => performing(page)).toContain('starfish');
  const hide = (value: boolean): Promise<void> => page.evaluate((hidden) => {
    Object.defineProperty(document, 'hidden', { configurable: true, value: hidden });
    document.dispatchEvent(new Event('visibilitychange'));
  }, value);
  const time = (): Promise<number> => film(page, 'starfish').evaluate((v: HTMLVideoElement) => v.currentTime);
  await hide(true);
  const stopped = await time();
  await page.waitForTimeout(300);
  expect(await time()).toBeCloseTo(stopped, 2);
  expect(await page.locator('.sea-shot video').evaluateAll((all) => all.every((v) => (v as HTMLVideoElement).paused))).toBe(true);
  await hide(false);
  await expect.poll(time).toBeGreaterThan(stopped + 0.15);
});

test('without movement the photographs, words and sounds are still there', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await openSea(page);
  await everybodyIsHere(page);
  await expect.poll(async () => (await snapshot(page)).saying).toBe('sea-1');
  await tap(page, 'whale-1');
  await expect(page.getByRole('status')).toContainText('Whale: 1');
  await expect(page.locator('.sea-shot video')).toHaveCount(0);
  // The camera is up at the surface from the beginning.
  expect(await heightOf(page, 300)).toBeGreaterThan(0);
});

test('both film books stand on the shelf without WebGL, and leave nothing playing there', async ({ page }) => {
  await withoutWebGL(page);
  await visit(page);
  await expect(page.locator('.book')).toHaveCount(2);
  await page.getByRole('button', { name: seaBook.title }).click();
  await pageIsOpen(page, 1);
  await turnTo(page, 2);
  await expect.poll(() => playing(page, 'rest')).toContain('turtle-1-rest');
  await page.locator('.home').click();
  await shelfIsReady(page);
  await expect(page.locator('.sea-shot, video')).toHaveCount(0);
  await page.getByRole('button', { name: 'Wake Up, Sun!' }).click();
  await pageIsOpen(page, 1);
  await expect(page.locator('.farm-shot[data-page="1"]')).toBeVisible();
  await page.goBack();
  await shelfIsReady(page);
  await page.goForward();
  await pageIsOpen(page, 1);
});

test('without an H.264 decoder only the open copy of each film is fetched', async ({ page }, { project }) => {
  test.skip(project.name !== 'laptop', 'Test the open codec path in Chromium.');
  await page.addInitScript(() => {
    const original = HTMLMediaElement.prototype.canPlayType;
    HTMLMediaElement.prototype.canPlayType = function (type: string) { return type.includes('mp4') ? '' : original.call(this, type); };
  });
  const clips = new Set<string>();
  page.on('request', (request) => {
    const file = new URL(request.url()).pathname;
    if (/\/films\/sea-.*\.(webm|mp4)$/.test(file)) clips.add(file);
  });
  await openSea(page);
  await expect.poll(() => playing(page, 'rest')).toContain('whale-1-rest');
  await expect.poll(() => clips.size).toBeGreaterThanOrEqual(3);
  expect([...clips].every((file) => file.endsWith('.webm'))).toBe(true);
});

test('on a phone that is held sideways the camera looks up at whoever leaps', async ({ page }) => {
  await page.setViewportSize({ width: 844, height: 390 });
  await openSea(page);
  await isCalm(page);
  await expect.poll(() => heightOf(page, 40)).toBeLessThan(0);
  await tap(page, 'whale-1');
  await expect.poll(() => performing(page)).toContain('whale-1');
  await expect.poll(() => heightOf(page, 40)).toBeGreaterThan(0);
  await expect(film(page, 'whale-1')).toHaveCount(0, { timeout: 12_000 });
  await expect.poll(() => heightOf(page, 40)).toBeLessThan(0);
});

test('a page full of cut-out animals uses the graphics chip only a few times at once', async ({ page }) => {
  test.slow();
  await page.addInitScript(() => {
    const users = new Set<WebGLRenderingContext>();
    const chip = { most: 0, performed: new Set<string>() };
    Object.assign(window, { chip });
    HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, {
      apply: (get, canvas: HTMLCanvasElement, args) => {
        const context = Reflect.apply(get, canvas, args);
        if (context && String(args[0]).includes('webgl')) users.add(context);
        chip.most = Math.max(chip.most, [...users].filter((gl) => !gl.isContextLost()).length);
        return context;
      },
    });
    // Whoever has been seen to perform, however many of them at the same moment.
    setInterval(() => {
      for (const { currentTime, dataset } of document.querySelectorAll<HTMLVideoElement>('.sea-shot video[data-motion="call"]')) {
        if (currentTime > 0.05) chip.performed.add(dataset.take!);
      }
    }, 50);
  });
  await openSea(page, true);
  await turnTo(page, 5);
  await isCalm(page);
  const everybody = ['fish-1', 'fish-2', 'fish-3', 'fish-4', 'fish-5', 'dolphin'];
  await page.evaluate((names) => {
    const { open } = (window as unknown as { studio: { open: { reader: { tap(name: string): void } } } }).studio;
    for (const name of names) open.reader.tap(name);
  }, everybody);
  const chip = (): Promise<{ most: number; performed: string[] }> => page.evaluate(() => {
    const { most, performed } = (window as unknown as { chip: { most: number; performed: Set<string> } }).chip;
    return { most, performed: [...performed] };
  });
  await expect.poll(async () => (await chip()).performed, UNHURRIED).toEqual(expect.arrayContaining(everybody));
  // Android browsers allow about eight, and take the oldest away: the book itself.
  expect((await chip()).most).toBeLessThan(6);
});
