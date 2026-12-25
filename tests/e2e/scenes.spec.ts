import { expect, test } from '@playwright/test';
import { BOOK_IDS } from '../../src/data/types';

/** Things that are meant to go off the page: the train has to get to the other end of the bridge somehow. */
const MAY_LEAVE = new Set(['bus:2:train']);
/** Longer than this, and a toddler has turned the page. The rescue of the kitten takes a little more. */
const LONGEST = 18.5;

/** Enough of the app to play every scene without waiting for it. */
interface Backstage {
  step(dt: number): void;
  loop: { stop(): void };
  open: { book: { turnTo(page: number): void; openAmount: number; spread(page: number): World | null }; reader: { tap(id: string): void; show: { isPlaying: boolean } | null } };
}
interface World {
  isUp: boolean;
  format: { pageWidth: number; sceneryHeight: number };
  puppets: { def: { id: string; stays?: boolean }; home: Place; stage: { position: Place; scale: Place; rotation: Place }; part: unknown; pose: string }[];
}
interface Place { x: number; y: number; z: number }

const SHAPES = { 'an open book': { width: 460, height: 300 }, 'an upright phone': { width: 220, height: 460 } };

for (const [shape, viewport] of Object.entries(SHAPES))
  for (const id of BOOK_IDS)
    test(`plays every scene of "${id}" from beginning to end in ${shape}`, async ({ page }, { project }) => {
      test.skip(project.name !== 'laptop', 'The scenes are the same everywhere.');
      await page.setViewportSize(viewport);
      const errors: string[] = [];
      page.on('pageerror', (error) => errors.push(error.message));
      // The app chooses its own look, which is the quickest one if there is no graphics chip. A scene goes the same way in
      // all of them, and `speed.spec.ts` plays one in each.
      await page.goto(`./#${id}`);
      await page.waitForFunction(() => {
        const { scene, ready, open } = (window as never as { popalong: { scene: string; ready: boolean; open: number } }).popalong;
        return scene === 'reading' && ready && open > 0.99;
      }, null, { timeout: 60_000 });
      const problems = await page.evaluate(async ({ id, may, longest }) => {
        const app = (window as never as { studio: Backstage }).studio;
        const ready = (): boolean => (window as never as { popalong: { ready: boolean } }).popalong.ready;
        // From here on, time only passes when it is told to.
        app.loop.stop();
        const { book, reader } = app.open;
        const problems: string[] = [];
        for (let page = 1; page <= 5; page += 1) {
          book.turnTo(page);
          for (let i = 0; i < 8000; i += 1) {
            app.step(1 / 40);
            if (i < 60) continue;
            await new Promise((go) => setTimeout(go, 4));
            if (book.spread(page)?.isUp && book.openAmount > 0.99 && ready()) break;
          }
          const world = book.spread(page);
          if (!world) return [...problems, `page ${page} never opened`];
          const { pageWidth, sceneryHeight } = world.format;
          for (const { def } of world.puppets) {
            const name = `${id}:${page}:${def.id}`;
            for (let i = 0; i < 60; i += 1) app.step(1 / 40);
            reader.tap(def.id);
            if (!reader.show?.isPlaying) problems.push(`${name} has no scene`);
            const away = new Map<string, number>();
            let seconds = 0;
            for (; reader.show?.isPlaying && seconds < 40; seconds += 1 / 30) {
              app.step(1 / 30);
              for (const { def: who, home, stage } of world.puppets) {
                const [x, y, z] = [home.x + stage.position.x, home.y + stage.position.y, home.z + stage.position.z];
                if (![x, y, z, stage.scale.x, stage.rotation.z].every(Number.isFinite)) return [...problems, `${name}: ${who.id} is nowhere`];
                away.set(who.id, Math.max(away.get(who.id) ?? 0, Math.abs(x) - pageWidth, z - 1.75, -1.3 - z, y - sceneryHeight * 1.15));
              }
            }
            if (seconds > longest) problems.push(`${name} takes ${seconds.toFixed(1)} seconds`);
            for (const [who, far] of away) if (far > 0.3 && !may.includes(name)) problems.push(`${name}: ${who} leaves the page by ${far.toFixed(2)}`);
            // Whoever went all the way round does not turn all the way back.
            const turned = new Map(world.puppets.map((puppet) => [puppet, { was: puppet.stage.rotation.y, far: 0 }]));
            for (let i = 0; i < 80; i += 1) {
              app.step(1 / 40);
              for (const [{ stage }, seen] of turned) {
                const by = stage.rotation.y - seen.was;
                seen.far += Math.abs(Math.atan2(Math.sin(by), Math.cos(by)));
                seen.was = stage.rotation.y;
              }
            }
            for (const [{ def: who }, { far }] of turned) if (far > 4.5) problems.push(`${name}: ${who.id} spins round when it is over`);
            for (const puppet of world.puppets) if (puppet.part) problems.push(`${name}: ${puppet.def.id} does not get home`);
            if (def.stays && world.puppets.find((p) => p.def.id === def.id)?.pose !== 'b') problems.push(`${name} forgets to stay that way`);
          }
          // Now everybody at once, twice over, and the page is turned in the middle of it.
          for (const { def } of [...world.puppets, ...world.puppets]) {
            reader.tap(def.id);
            for (let i = 0; i < 6; i += 1) app.step(1 / 30);
          }
        }
        return problems;
      }, { id, may: [...MAY_LEAVE], longest: LONGEST });
      expect([...errors, ...problems]).toEqual([]);
    });
