import type { Page } from '@playwright/test';
import { everybodyIsHere, expect, pageIsOpen, snapshot, softwareRenderer, test } from './helpers';

/** Longer than this, and a toddler has turned the page. */
const LONGEST = 18.5;
/** Unless it is a whole story: getting on the bus, waving from the window, once round the town, and home again. Or round the houses, up the ladder, and putting out a fire. Or down the strip, round the balloon, and back on the ground. Or the robin who calls, and with that starts the whole race. */
const STORIES: Readonly<Record<string, number>> = { 'bus-1 bunny': 26, 'bus-4 fire': 26, 'bus-5 plane': 26, 'fire-1 boots': 26, 'fire-2 engine': 26, 'hare-1 robin': 26 };

/** Enough of the app to play a film without waiting for it. */
interface Backstage {
  step(dt: number): void;
  loop: { stop(): void };
  stage: { render(took: number): void; film: { solid: number } };
  open: { reader: { tap(id: string): void; isBusy: boolean } };
  projector: { film(name: string): Film | null; showing: Film | null };
}
interface Spot { x: number; y: number; z: number }
interface Film {
  readonly native?: boolean;
  isOpening?: boolean;
  isMoving?: boolean;
  isBusy: boolean;
  beckon(id: string): void;
  targets(width: number, height: number): { id: string; bounds: { left: number; right: number; top: number; bottom: number } }[];
  pip: { helmetIsOn: boolean; look: { goal: Spot }; root: { position: Spot }; hands: Record<'L' | 'R', { hand: { getWorldPosition(into: unknown): Spot } }>; helmet: { position: { constructor: new () => unknown } } };
  bot: { place: Spot };
  rocket: { height: number; clock: number; light(): void };
  tap(id: string): boolean;
  update(dt: number, time: number): void;
}

/** A computer without a graphics chip gets the pop-up, unless it is told to show the film. With this few pixels it can. */
const openFilm = async (page: Page, query = '?look=2', book = 'space', number = 1): Promise<void> => {
  await page.addInitScript(() => Object.defineProperty(window, 'devicePixelRatio', { get: () => 0.12 }));
  await page.goto(`./${query}#${book}`);
  // Without a graphics chip, the works take a while to unpack.
  const isShowing = (): Promise<unknown> => page.waitForFunction(() => (window as never as { studio?: Backstage }).studio?.stage.film.solid === 1, null, { timeout: 90_000 });
  await isShowing();
  for (let i = 1; i < number; i += 1) {
    // Without a graphics chip, the next film is still being unpacked while this one is shown.
    await expect.poll(async () => (await snapshot(page)).ready, { timeout: 60_000 }).toBe(true);
    await page.locator('.next').click();
    await filmIsOpen(page, i + 1, book);
  }
};

/** The page is open, and the film that belongs to it has taken the place of the one before. */
const filmIsOpen = async (page: Page, number: number, book = 'space'): Promise<void> => {
  await expect.poll(async () => (await snapshot(page)).page, { timeout: 60_000 }).toBe(number);
  await page.waitForFunction((name) => {
    const { projector, stage } = (window as never as { studio: Backstage }).studio;
    return stage.film.solid === 1 && projector.showing !== null && projector.showing === projector.film(name);
  }, `${book}-${number}`, { timeout: 90_000 });
};

/** Who can be tapped in the other films. */
const OTHERS: Readonly<Record<string, readonly string[]>> = {
  'hare-1': ['hare', 'tortoise', 'robin'],
  'hare-2': ['hare', 'tortoise', 'hedgehog'],
  'hare-3': ['hare', 'ladybird', 'mole'],
  'hare-4': ['tortoise', 'hare', 'mole', 'ladybird'],
  'hare-5': ['tortoise', 'hare', 'robin', 'hedgehog', 'balloons'],
  'lion-1': ['lion', 'mouse', 'meerkat'],
  'lion-2': ['lion', 'mouse', 'meerkat'],
  'lion-3': ['lion', 'mouse', 'meerkat'],
  'lion-4': ['lion', 'mouse', 'meerkat'],
  'lion-5': ['friends', 'meerkat', 'butterfly', 'bird'],
  'sun-1': ['sun', 'cat', 'hen'],
  'sun-2': ['sun', 'rooster', 'chick', 'hen'],
  'sun-3': ['sun', 'cow', 'dog', 'duck'],
  'sun-4': ['sun', 'pig', 'sheep', 'horse'],
  'sun-5': ['sun', 'rooster', 'cow', 'pig', 'sheep', 'duck'],
  'coco-1': ['coco', 'frog', 'butterfly'],
  'coco-2': ['coco', 'strawberry', 'sunflower', 'blueberries'],
  'coco-3': ['coco', 'orange', 'pear', 'grapes'],
  'coco-4': ['coco', 'flamingo', 'bluebird', 'frog'],
  'coco-5': ['coco', 'strawberry', 'sunflower', 'frog', 'blueberries'],
  'sea-1': ['whale-1', 'starfish', 'clam'],
  'sea-2': ['turtle-1', 'turtle-2', 'seahorse'],
  'sea-3': ['crab-1', 'crab-2', 'crab-3', 'chest'],
  'sea-4': ['jellyfish-1', 'jellyfish-2', 'jellyfish-3', 'jellyfish-4', 'octopus'],
  'sea-5': ['fish-1', 'fish-2', 'fish-3', 'fish-4', 'fish-5', 'dolphin', 'pufferfish'],
  'bus-1': ['bus', 'bunny', 'light'],
  'bus-2': ['train', 'boat', 'bear'],
  'bus-3': ['digger', 'dumptruck', 'mixer'],
  'bus-4': ['fire', 'helicopter', 'police'],
  'bus-5': ['balloon', 'bunny', 'bus', 'plane'],
  'fire-1': ['pole', 'bell', 'boots'],
  'fire-2': ['engine', 'siren', 'dog'],
  'fire-3': ['tank', 'hose', 'dog'],
  'fire-4': ['ladder', 'climber', 'kitten'],
  'fire-5': ['firefighter', 'flame', 'dog', 'engine'],
  'space-2': ['light-1', 'light-2', 'light-3', 'light-4', 'light-5', 'rocket'],
  'space-3': ['rocket', 'earth', 'satellite'],
  'space-4': ['pip', 'buggy', 'alien'],
  'space-5': ['saturn', 'mars', 'rocket', 'alien'],
};

test.describe('a page that is made like a film', () => {
  test.beforeEach(({}, { project }) => test.skip(!['laptop', 'android-phone'].includes(project.name), 'These need a screen with very few pixels.'));

  test('a tap plays only the chosen farm animal and two taps can overlap with the idle motion', async ({ page }) => {
    await openFilm(page, '?look=2', 'sun');
    const moving = (kind = 'call') => page.evaluate((motion) =>
      Array.from(document.querySelectorAll<HTMLVideoElement>('.farm-shot video'))
        .filter((v) => v.dataset.motion === motion && v.currentTime > 0.08 && v.readyState >= 2 && !v.paused)
        .map((v) => v.dataset.animal).sort(), kind);
    const touch = async (name: string) => {
      const box = await page.locator(`[data-puppet="${name}"]`).boundingBox();
      if (!box) throw new Error(`Missing ${name}`);
      await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    };
    await expect.poll(() => moving('rest')).toContain('cat');
    await expect.poll(moving).toEqual([]);
    await touch('cat');
    await expect.poll(moving).toEqual(['cat']);
    await touch('hen');
    await expect.poll(moving).toEqual(['cat', 'hen']);
    await expect.poll(moving).toEqual([]);
    await touch('hen');
    await expect.poll(moving).toEqual(['hen']);
  });

  test('a reduced-motion farm still answers without moving the animals', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await openFilm(page, '?look=2', 'sun');
    const result = await page.evaluate(() => {
      const app = (window as never as { studio: Backstage }).studio;
      const farm = app.projector.showing!;
      app.loop.stop();
      app.open.reader.tap('hen');
      for (let i = 0; i < 12; i++) app.step(1 / 40);
      return { busy: farm.isBusy, videos: document.querySelectorAll('.farm-shot video').length };
    });
    expect(result).toEqual({ busy: true, videos: 0 });
    await expect(page.getByRole('status')).toContainText('Cluck!');
  });

  test('fades in over the book, makes way for the next one, comes back, and can be left', async ({ page }) => {
    await openFilm(page, '?look=2', 'space', 2);
    await expect.poll(async () => (await snapshot(page)).ready, { timeout: 60_000 }).toBe(true);
    await page.locator('.back').click();
    await filmIsOpen(page, 1);
    await page.locator('.home').click();
    await expect.poll(async () => (await snapshot(page)).scene, { timeout: 60_000 }).toBe('shelf');
    expect(await page.evaluate(() => (window as never as { studio: Backstage }).studio.stage.film.solid)).toBe(0);
  });

  test('has everybody in the picture, large enough to be tapped by a small finger', async ({ page }) => {
    await openFilm(page);
    const { boxes, wide, high } = await page.evaluate(() => {
      const film = (window as never as { studio: Backstage }).studio.projector.film('space-1');
      return { boxes: film?.targets(innerWidth, innerHeight) ?? [], wide: innerWidth, high: innerHeight };
    });
    expect(boxes.map(({ id }) => id).sort()).toEqual(['pip', 'robot', 'rocket']);
    for (const { id, bounds } of boxes) {
      const middle = [(bounds.left + bounds.right) / 2, (bounds.top + bounds.bottom) / 2] as const;
      expect(middle[0], id).toBeGreaterThan(0);
      expect(middle[0], id).toBeLessThan(wide);
      expect(middle[1], id).toBeGreaterThan(0);
      expect(bounds.bottom, id).toBeLessThan(high);
      expect(bounds.bottom - bounds.top, id).toBeGreaterThan(high * 0.2);
    }
  });

  test('can be tapped, and every scene ends where it began', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await openFilm(page);
    const seen = await page.evaluate(async ({ longest }) => {
      const app = (window as never as { studio: Backstage }).studio;
      app.loop.stop();
      const film = app.projector.film('space-1') as Film;
      const { reader } = app.open;
      const play = async (id: string, watch: (seconds: number) => void = () => undefined): Promise<number> => {
        for (let i = 0; i < 40; i += 1) app.step(1 / 40);
        reader.tap(id);
        let seconds = 0;
        for (; film.isBusy && seconds < longest + 10; seconds += 1 / 40) {
          app.step(1 / 40);
          watch(seconds);
          if (Math.round(seconds * 40) % 60 === 0) { app.stage.render(0); await new Promise((go) => setTimeout(go, 0)); }
        }
        return seconds;
      };
      const seen: Record<string, number | boolean> = {};
      const from = { ...film.bot.place };
      let far = 0;
      seen.robot = await play('robot', () => (far = Math.max(far, Math.hypot(film.bot.place.x - from.x, film.bot.place.z - from.z))));
      seen.robotWent = far;
      seen.robotIsBack = Math.hypot(film.bot.place.x - from.x, film.bot.place.z - from.z);
      // She was just being shown where the rocket is. Now she minds her own business: she looks at her helmet, and not into the distance.
      film.beckon('rocket');
      let away = 0;
      seen.pip = await play('pip', (seconds) => { if (seconds > 0.1) away = Math.max(away, Math.hypot(film.pip.look.goal.x, film.pip.look.goal.z)); });
      seen.pipLookedAway = away;
      seen.helmetIsOn = film.pip.helmetIsOn;
      seen.pipAgain = await play('pip');
      let high = 0;
      let highest = 0;
      let fell = false;
      // Nobody has to wait until they have finished pointing at it.
      film.beckon('rocket');
      seen.rocket = await play('rocket', () => {
        const { height, clock } = film.rocket;
        // It only ever goes up. When it is out of sight, the next one stands on the pad.
        if (height < high && clock >= 0) fell = true;
        high = height;
        highest = Math.max(highest, height);
      });
      seen.rocketFell = fell;
      seen.rocketWent = highest;
      seen.nextRocket = film.rocket.height === 0 && film.rocket.clock < 0;
      return seen;
    }, { longest: LONGEST });
    for (const id of ['robot', 'pip', 'pipAgain', 'rocket']) {
      expect(seen[id], id).toBeGreaterThan(1);
      expect(seen[id], id).toBeLessThan(LONGEST);
    }
    expect(seen).toMatchObject({ helmetIsOn: true, rocketFell: false, nextRocket: true });
    expect(seen.pipLookedAway).toBeLessThan(6);
    expect(seen.robotWent).toBeGreaterThan(1.5);
    expect(seen.robotIsBack).toBeLessThan(0.15);
    expect(seen.rocketWent).toBeGreaterThan(450);
    expect(errors).toEqual([]);
  });

  // The first page has a test of its own, because so much happens on it.
  for (const [name, who] of Object.entries(OTHERS)) {
    test(`${name}: everybody is there, everybody does something, and all of it comes to an end`, async ({ page }) => {
      const errors: string[] = [];
      page.on('pageerror', (error) => errors.push(error.message));
      const [book, number] = name.split('-') as [string, string];
      // Every page before it has to be unpacked first.
      test.setTimeout(120_000 + 20_000 * Number(number));
      await openFilm(page, '?look=2', book, Number(number));
      const { boxes, wide, high, seconds } = await page.evaluate(async ({ name, longest }) => {
        const app = (window as never as { studio: Backstage }).studio;
        const film = app.projector.film(name) as Film;
        // Native video advances on the media clock, independently of app.step.
        // Let the actual movie and the real render loop reach the end of each take.
        if (film.native) {
          // The sea begins with a camera that comes up from the reef. Until it is there, not everybody is in the picture.
          for (let left = 200; left > 0 && (film.isOpening || film.isMoving); left -= 1) await new Promise((go) => setTimeout(go, 50));
          const boxes = film.targets(innerWidth, innerHeight);
          const seconds: Record<string, number> = {};
          for (const { id } of boxes) {
            const start = performance.now();
            app.open.reader.tap(id);
            while (film.isBusy && performance.now() - start < longest * 1000)
              await new Promise((go) => setTimeout(go, 50));
            seconds[id] = (performance.now() - start) / 1000;
          }
          return { boxes, wide: innerWidth, high: innerHeight, seconds };
        }
        app.loop.stop();
        for (let i = 0; i < 60; i += 1) app.step(1 / 40);
        const boxes = film.targets(innerWidth, innerHeight);
        const seconds: Record<string, number> = {};
        for (const { id } of boxes) {
          for (let i = 0; i < 40; i += 1) app.step(1 / 40);
          app.open.reader.tap(id);
          let t = 0;
          for (; film.isBusy && t < longest + 10; t += 1 / 40) {
            app.step(1 / 40);
            if (Math.round(t * 40) % 80 === 0) { app.stage.render(0); await new Promise((go) => setTimeout(go, 0)); }
          }
          seconds[id] = t;
        }
        return { boxes, wide: innerWidth, high: innerHeight, seconds };
      }, { name, longest: 26 });
      expect(boxes.map(({ id }) => id).sort()).toEqual([...who].sort());
      for (const { id, bounds } of boxes) {
        expect((bounds.left + bounds.right) / 2, id).toBeGreaterThan(0);
        expect((bounds.left + bounds.right) / 2, id).toBeLessThan(wide);
        expect(bounds.top, id).toBeLessThan(high * 0.9);
        expect(bounds.bottom, id).toBeGreaterThan(high * 0.1);
        // A small finger needs something to aim at.
        expect(Math.max(bounds.bottom - bounds.top, bounds.right - bounds.left), id).toBeGreaterThan(Math.min(wide, high) * 0.09);
        expect(seconds[id], id).toBeGreaterThan(0.4);
        expect(seconds[id], id).toBeLessThan(STORIES[`${name} ${id}`] ?? LONGEST);
      }
      expect(errors).toEqual([]);
    });
  }

  test('space-2: the rocket leaves once, however quickly somebody counts', async ({ page }) => {
    await openFilm(page, '?look=2', 'space', 2);
    const launches = await page.evaluate(() => {
      const app = (window as never as { studio: Backstage }).studio;
      app.loop.stop();
      const film = app.projector.film('space-2') as Film;
      let launches = 0;
      const light = film.rocket.light.bind(film.rocket);
      film.rocket.light = () => { launches += 1; light(); };
      for (let i = 0; i < 20; i += 1) app.step(1 / 40);
      for (let i = 1; i <= 5; i += 1) {
        film.tap(`light-${i}`);
        for (let k = 0; k < 6; k += 1) film.update(1 / 40, 0);
      }
      for (let t = 0; film.isBusy && t < 30; t += 1 / 40) film.update(1 / 40, t);
      return launches;
    });
    expect(launches).toBe(1);
  });

  test('is still a pop-up on a computer that could not draw it', async ({ page }) => {
    await softwareRenderer(page);
    await page.goto('./#space');
    await pageIsOpen(page, 1);
    await everybodyIsHere(page);
    expect(await page.evaluate(() => (window as never as { studio: Backstage }).studio.projector.film('space-1'))).toBeNull();
    await expect(page.locator('.puppet-button, [aria-label="Astronaut Pip"], [title="Astronaut Pip"]').first()).toBeAttached();
  });
});
