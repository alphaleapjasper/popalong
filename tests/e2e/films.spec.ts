import type { Page } from '@playwright/test';
import { everybodyIsHere, expect, pageIsOpen, test } from './helpers';

/** Longer than this, and a toddler has turned the page. */
const LONGEST = 18.5;

/** Enough of the app to play a film without waiting for it. */
interface Backstage {
  step(dt: number): void;
  loop: { stop(): void };
  stage: { render(took: number): void; film: { solid: number } };
  open: { reader: { tap(id: string): void; isBusy: boolean } };
  projector: { film(name: string): Film | null };
}
interface Spot { x: number; y: number; z: number }
interface Film {
  isBusy: boolean;
  beckon(id: string): void;
  targets(width: number, height: number): { id: string; bounds: { left: number; right: number; top: number; bottom: number } }[];
  pip: { helmetIsOn: boolean; look: { goal: Spot }; root: { position: Spot }; hands: Record<'L' | 'R', { hand: { getWorldPosition(into: unknown): Spot } }>; helmet: { position: { constructor: new () => unknown } } };
  bot: { place: Spot };
  rocket: { height: number; clock: number };
}

/** A computer without a graphics chip gets the pop-up, unless it is told to show the film. With this few pixels it can. */
const openFilm = async (page: Page, query = '?look=2'): Promise<void> => {
  await page.addInitScript(() => Object.defineProperty(window, 'devicePixelRatio', { get: () => 0.12 }));
  await page.goto(`./${query}#space`);
  // Without a graphics chip, the works take a while to unpack.
  await page.waitForFunction(() => (window as never as { studio?: Backstage }).studio?.stage.film.solid === 1, null, { timeout: 90_000 });
};

test.describe('a page that is made like a film', () => {
  test.beforeEach(({}, { project }) => test.skip(!['laptop', 'android-phone'].includes(project.name), 'These need a screen with very few pixels.'));

  test('fades in over the book, can be left, and comes back', async ({ page }) => {
    await openFilm(page);
    await everybodyIsHere(page);
    await page.locator('.next').click();
    await pageIsOpen(page, 2);
    await everybodyIsHere(page);
    const solid = (): Promise<number> => page.evaluate(() => (window as never as { studio: Backstage }).studio.stage.film.solid);
    await expect.poll(solid).toBe(0);
    await page.locator('.back').click();
    await pageIsOpen(page, 1);
    await expect.poll(solid, { timeout: 30_000 }).toBe(1);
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

  test('is still a pop-up on a computer that could not draw it', async ({ page }) => {
    await page.goto('./#space');
    await pageIsOpen(page, 1);
    await everybodyIsHere(page);
    expect(await page.evaluate(() => (window as never as { studio: Backstage }).studio.projector.film('space-1'))).toBeNull();
    await expect(page.locator('.puppet-button, [aria-label="Astronaut Pip"], [title="Astronaut Pip"]').first()).toBeAttached();
  });
});
