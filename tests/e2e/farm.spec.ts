import type { Page } from '@playwright/test';
import { everybodyIsHere, expect, pageIsOpen, shelfIsReady, test, visit } from './helpers';

/** Exercise the reader without even a software WebGL context. */
const withoutWebGL = async (page: Page) => {
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = new Proxy(HTMLCanvasElement.prototype.getContext, {
      apply: (get, canvas, args) => String(args[0]).includes('webgl') ? null : Reflect.apply(get, canvas, args),
    });
  });
};

const openFarm = async (page: Page) => {
  await page.goto('./#sun');
  await page.waitForFunction(() => (window as unknown as { popalong?: { ready: boolean } }).popalong?.ready &&
    document.querySelector('html.ready .farm-shot[data-page="1"]'));
};

const playing = (page: Page, motion: string) => page.evaluate((motion) =>
  Array.from(document.querySelectorAll<HTMLVideoElement>('.farm-shot video'))
    .filter((v) => v.dataset.motion === motion && v.currentTime > 0.05 && v.readyState >= 2 && !v.paused)
    .map((v) => v.dataset.animal).sort(), motion);

const tap = async (page: Page, id: string) => {
  const box = await page.locator(`[data-puppet="${id}"]`).boundingBox();
  if (!box) throw new Error('No touch target for ' + id);
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
};

/** Use the visible surface, including the current zoom. */
const touchPlace = async (page: Page, x: number, y: number) => {
  const box = (await page.locator('.farm-plate').boundingBox())!;
  const left = box.x + box.width * x / 1672, top = box.y + box.height * y / 941;
  if (await page.evaluate(() => navigator.maxTouchPoints > 0)) await page.touchscreen.tap(left, top);
  else await page.mouse.click(left, top);
};

test('touching the paws or the porch invites the action directly, including while the camera moves', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  await touchPlace(page, 422, 746);
  await expect(page.locator('video[data-take="cat-wash"]')).toBeVisible();
  await expect(page.getByRole('status')).toContainText('Purr!');
  await expect.poll(() => playing(page, 'call')).toEqual(['cat']);
  await touchPlace(page, 990, 756);
  await expect(page.locator('video[data-take="hen-peck"]')).toBeVisible();
  await expect.poll(() => playing(page, 'call')).toEqual(['cat', 'hen']);
  await expect.poll(() => playing(page, 'call')).toEqual([]);
  await touchPlace(page, 422, 746);
  await expect(page.locator('video[data-take="cat-wash"]')).toBeVisible();
  await expect.poll(() => playing(page, 'call')).toEqual(['cat']);
});

test('the farm photograph spans the two sides of each turning sheet', async ({ page }) => {
  await openFarm(page);
  const artwork = () => page.evaluate(() => {
    interface Print { image: HTMLCanvasElement; repeat: { x: number }; offset: { x: number } }
    interface Page { material: { map?: Print } }
    const { inside } = (window as unknown as { studio: { open: { book: { inside: Page[] } } } }).studio.open.book;
    return inside.flatMap(({ material: { map } }, i) => {
      if (i % 2 || !map || inside[i + 1]?.material.map?.image !== map.image) return [];
      const other = inside[i + 1]!.material.map!;
      return [[i / 2 + 1, map.offset.x, map.repeat.x, other.offset.x, other.repeat.x]];
    });
  });
  await expect.poll(artwork).toContainEqual([1, 0.5, -0.5, 0.5, 0.5]);
  // A picture from a forwarded address can only be printed if it was asked for this way.
  expect(await page.locator('.farm-shot img').evaluateAll((all) => all.map((img) => img.getAttribute('crossorigin')))).toEqual(['anonymous', 'anonymous', 'anonymous']);
  for (const number of [2, 3]) {
    await page.locator('.next').click();
    await pageIsOpen(page, number);
    await everybodyIsHere(page);
    await expect.poll(artwork).toContainEqual([number, 0.5, -0.5, 0.5, 0.5]);
  }
  await expect.poll(async () => (await artwork()).map(([n]) => n)).not.toContain(1);
});

test('without WebGL a short swipe reveals the next picture then returns to the same animals', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  const { width, height } = page.viewportSize()!;
  const x = width * 0.88, y = height * 0.48, travel = Math.min(width * 0.62, 620);
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x - 18 - travel * 0.53, y, { steps: 6 });
  await expect(page.locator('.farm-shot[data-page="2"] .farm-plate')).toBeVisible();
  const front = page.locator('.farm-shot[data-page="1"]');
  await expect(front).toHaveCSS('clip-path', /inset/);
  await expect(page.locator('.native-leaf')).toBeVisible();
  await page.mouse.move(x - 18 - travel * 0.12, y, { steps: 6 });
  // Hold the page still so this is a short pull and not a flick.
  await page.waitForTimeout(120);
  await page.mouse.up();
  await expect(page.locator('.farm-shot')).toHaveCount(1);
  await expect(front).toHaveCSS('clip-path', 'none');
  await expect(page.locator('.native-leaf')).toBeHidden();
  await pageIsOpen(page, 1);
  await tap(page, 'cat');
  await expect.poll(() => playing(page, 'call')).toContain('cat');
});

test('the farm stays alive without WebGL, turns both ways and leaves no playing films on the shelf', async ({ page }) => {
  await withoutWebGL(page);
  await visit(page);
  await page.getByRole('button', { name: 'Wake Up, Sun!' }).click();
  await everybodyIsHere(page);
  await expect.poll(() => playing(page, 'rest')).toContain('cat');
  await tap(page, 'hen');
  await expect.poll(() => playing(page, 'call')).toEqual(['hen']);
  await tap(page, 'cat');
  await expect.poll(() => playing(page, 'call')).toEqual(['cat', 'hen']);
  const { width, height } = page.viewportSize()!;
  await page.mouse.move(width * 0.87, height / 2);
  await page.mouse.down();
  await page.mouse.move(width * 0.3, height / 2, { steps: 6 });
  await page.mouse.up();
  await pageIsOpen(page, 2);
  await everybodyIsHere(page);
  await expect(page.locator('.farm-shot')).toHaveCount(1);
  await tap(page, 'rooster');
  await expect.poll(() => playing(page, 'call')).toContain('rooster');
  await expect.poll(() => playing(page, 'call')).toContain('chick');
  await page.locator('.back').click();
  await pageIsOpen(page, 1);
  await everybodyIsHere(page);
  await expect.poll(() => playing(page, 'rest')).toContain('hen');
  await page.locator('.home').click();
  await shelfIsReady(page);
  await expect(page.locator('.farm-shot, video')).toHaveCount(0);
});

test('without an H.264 decoder the farm selects a single playable copy of each clip', async ({ page }, { project }) => {
  test.skip(project.name !== 'laptop', 'Test the open codec path in Chromium.');
  await withoutWebGL(page);
  await page.addInitScript(() => {
    const original = HTMLMediaElement.prototype.canPlayType;
    HTMLMediaElement.prototype.canPlayType = function (type: string) {
      return type.includes('mp4') ? '' : original.call(this, type);
    };
  });
  const clips = new Set<string>();
  page.on('request', (request) => {
    const file = new URL(request.url()).pathname;
    if (file.includes('/films/sun-') && /\.(webm|mp4)$/.test(file)) clips.add(file);
  });
  await openFarm(page);
  await expect.poll(() => playing(page, 'rest')).toContain('cat');
  await tap(page, 'cat');
  await expect.poll(() => playing(page, 'call')).toContain('cat');
  expect(clips.size).toBeGreaterThanOrEqual(4);
  expect([...clips].every((file) => file.endsWith('.webm'))).toBe(true);
});

test('the kitten turns towards the hen, yields to a tap, and a second cluck becomes a peck', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  await tap(page, 'hen');
  await expect.poll(() => playing(page, 'reply')).toEqual(['cat']);
  await expect(page.locator('video[data-take="hen"]')).toBeVisible();
  await tap(page, 'cat');
  await expect.poll(() => playing(page, 'call')).toContain('cat');
  await expect.poll(() => playing(page, 'reply')).toEqual([]);
  await expect.poll(() => playing(page, 'call')).toEqual([]);
  await tap(page, 'hen');
  await expect(page.locator('video[data-take="hen-peck"]')).toBeVisible();
  await expect.poll(() => playing(page, 'call')).toEqual(['hen']);
});

test('a second tap lets the kitten wash a paw and purr, then the meow returns', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  for (const [take, text] of [['cat', 'Meow!'], ['cat-wash', 'Purr!'], ['cat', 'Meow!']] as const) {
    await tap(page, 'cat');
    await expect(page.locator(`video[data-take="${take}"]`)).toBeVisible();
    await expect(page.getByRole('status')).toContainText(text);
    await expect.poll(() => playing(page, 'call')).toContain('cat');
    await expect.poll(() => playing(page, 'call')).toEqual([]);
  }
});

test('contact sounds wait for the actual frame, even when playback stalls', async ({ page }, { project }) => {
  test.skip(project.name !== 'laptop', 'Check the media clock in Chromium.');
  await withoutWebGL(page);
  await openFarm(page);
  await page.evaluate(() => {
    interface SoundCheck {
      studio: { audio: { effect(name: string, options?: object): Promise<void> } };
      contacts: number[];
    }
    const w = window as unknown as SoundCheck;
    w.contacts = [];
    const audio = w.studio.audio, play = audio.effect.bind(audio);
    audio.effect = (name, options) => {
      if (name === 'peck') w.contacts.push(document.querySelector<HTMLVideoElement>('[data-take="hen-peck"]')!.currentTime);
      return play(name, options);
    };
  });
  const contacts = () => page.evaluate(() => (window as unknown as { contacts: number[] }).contacts);
  await tap(page, 'hen');
  await expect.poll(() => playing(page, 'call')).toContain('hen');
  // A film that is still buffering is not "playing", but a tap then would not start the next one.
  await expect(page.locator('video[data-animal="hen"][data-motion="call"]')).toHaveCount(0);
  await tap(page, 'hen');
  const film = page.locator('video[data-take="hen-peck"]');
  await expect(film).toBeVisible();
  await film.evaluate((video: HTMLVideoElement) => video.pause());
  await page.waitForTimeout(1550);
  expect(await contacts()).toEqual([]);
  // A sound can only come with a picture. Where the processor has to draw, the next one may be a while away.
  await page.evaluate(() => {
    const drawn = { last: performance.now(), longest: 0 };
    Object.assign(window, { drawn });
    const look = (now: number): void => {
      Object.assign(drawn, { last: now, longest: Math.max(drawn.longest, now - drawn.last) });
      requestAnimationFrame(look);
    };
    requestAnimationFrame(look);
  });
  await film.evaluate((video: HTMLVideoElement) => video.play());
  await expect.poll(contacts).toHaveLength(2);
  const times = await contacts();
  const wait = await page.evaluate(() => (window as unknown as { drawn: { longest: number } }).drawn.longest / 1000);
  const late = Math.max(0.13, wait + 1 / 24);
  for (const [i, frame] of [24, 33].entries()) {
    expect(times[i]!).toBeGreaterThanOrEqual(frame / 24);
    expect(times[i]!).toBeLessThan(frame / 24 + late);
  }
});

test('when the reader is hidden the meow pauses and resumes in place', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  await tap(page, 'cat');
  await expect.poll(() => playing(page, 'call')).toContain('cat');
  const film = await page.locator('video[data-take="cat"]').elementHandle();
  const hidden = (value: boolean) => page.evaluate((hidden) => {
    Object.defineProperty(document, 'hidden', { configurable: true, value: hidden });
    document.dispatchEvent(new Event('visibilitychange'));
  }, value);
  await hidden(true);
  const at = await film.evaluate((v) => (v as HTMLVideoElement).currentTime);
  await page.waitForTimeout(320);
  expect(await film.evaluate((v) => (v as HTMLVideoElement).paused)).toBe(true);
  expect(await film.evaluate((v) => (v as HTMLVideoElement).currentTime)).toBeCloseTo(at, 2);
  await hidden(false);
  await expect.poll(() => film.evaluate((v) => (v as HTMLVideoElement).currentTime)).toBeGreaterThan(at + 0.15);
});

test('the dog hears a quack and the sheep and piglet look at one another', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  for (const [n, actor, neighbour] of [[2, '', ''], [3, 'duck', 'dog'], [4, 'pig', 'sheep'], [5, 'sheep', 'pig']] as const) {
    await page.locator('.next').click();
    await pageIsOpen(page, n);
    await everybodyIsHere(page);
    if (!actor) continue;
    await tap(page, actor);
    await expect.poll(() => playing(page, 'call')).toContain(actor);
    await expect.poll(() => playing(page, 'reply')).toContain(neighbour);
    await tap(page, neighbour);
    await expect.poll(() => playing(page, 'call')).toContain(neighbour);
  }
});

test('the pig stays under its button while the camera pans from rooster to cow', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  for (const n of [2, 3, 4, 5]) {
    await page.locator('.next').click();
    await pageIsOpen(page, n);
    await everybodyIsHere(page);
  }
  await tap(page, 'rooster');
  await page.waitForTimeout(680);
  await tap(page, 'cow');
  // Sample throughout the pan. A stale pig button used to land on the sheep.
  const drift = await page.evaluate(async () => {
    const plate = document.querySelector('.farm-plate')!;
    const pig = document.querySelector('[data-puppet="pig"]')!;
    const start = performance.now();
    let worst = 0;
    do {
      await new Promise(requestAnimationFrame);
      const photo = plate.getBoundingClientRect(), button = pig.getBoundingClientRect();
      const centre = (button.left + button.width / 2 - photo.left) / photo.width;
      worst = Math.max(worst, Math.abs(centre - 0.3015));
    } while (performance.now() - start < 440);
    return worst;
  });
  expect(drift).toBeLessThan(0.02);
  await tap(page, 'pig');
  await expect(page.getByRole('status')).toContainText('Pig: Oink!');
});

test('the horse runs behind its friends, follows a second touch, then quiets on a turn', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  for (const number of [2, 3, 4]) {
    await page.locator('.next').click();
    await pageIsOpen(page, number);
    await everybodyIsHere(page);
  }
  await page.evaluate(() => {
    interface App { audio: { effect(sound: string, options?: object): Promise<void> } }
    const w = window as unknown as { studio: App; beats: number[] };
    w.beats = [];
    const a = w.studio.audio, play = a.effect.bind(a);
    a.effect = (sound, options) => {
      if (sound === 'hoof') w.beats.push(document.querySelector<HTMLVideoElement>('video[data-take="horse-run"]')!.currentTime);
      return play(sound, options);
    };
  });
  const beats = () => page.evaluate(() => (window as unknown as { beats: number[] }).beats);
  await tap(page, 'horse');
  const film = page.locator('video[data-take="horse-run"]');
  await expect(film).toBeVisible();
  await expect(page.locator('.farm-shot video')).toHaveCount(1);
  await expect.poll(() => film.evaluate((v: HTMLVideoElement) => v.currentTime), { intervals: [50] }).toBeGreaterThan(1.3);
  // The head passes through the centre of the frame, well outside the starting bounds.
  await touchPlace(page, 813, 346);
  await expect(page.getByRole('status')).toContainText('Clip-clop!');
  await expect.poll(() => page.locator('.farm-plate').evaluate((v) => v.getBoundingClientRect().width / v.clientWidth)).toBeGreaterThan(1.08);
  await tap(page, 'sheep');
  await expect(page.getByRole('status')).toContainText('Baa!');
  await expect(film).toHaveCount(1);
  await expect.poll(beats).toHaveLength(24);
  expect((await beats())[0]).toBeGreaterThanOrEqual(10 / 24);
  await expect(film).toHaveCount(0);
  await expect.poll(async () => (await playing(page, 'rest')).length).toBeGreaterThan(0);
  await touchPlace(page, 1330, 735);
  await expect.poll(async () => (await beats()).length).toBeGreaterThan(24);
  await page.locator('.next').click();
  await pageIsOpen(page, 5);
  await everybodyIsHere(page);
  const after = await beats();
  await expect(film).toHaveCount(0);
  await page.waitForTimeout(450);
  expect(await beats()).toEqual(after);
});

test('grain, grass and soil invite full movements even while another animal is playing', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  const turn = async (number: number) => {
    await page.locator('.next').click();
    await pageIsOpen(page, number);
    await everybodyIsHere(page);
  };
  const moving = async (take: string) => {
    const video = page.locator(`video[data-take="${take}"]`);
    await expect(video).toBeVisible();
    await expect.poll(() => video.evaluate((v: HTMLVideoElement) => v.currentTime)).toBeGreaterThan(0.16);
  };
  await turn(2);
  await touchPlace(page, 604, 782);
  await moving('chick-peck');
  await turn(3);
  await tap(page, 'dog');
  await moving('dog-bow');
  await touchPlace(page, 774, 745);
  await moving('duck-flap');
  await expect.poll(() => playing(page, 'call')).toEqual(['dog', 'duck']);
  await turn(4);
  await touchPlace(page, 934, 756);
  await moving('pig-root');
  await tap(page, 'horse');
  await moving('horse-run');
  await expect(page.locator('video[data-take="pig-root"]')).toHaveCount(0);
  await turn(5);
  await touchPlace(page, 776, 734);
  await moving('sheep-hop');
  await expect(page.locator('video[data-take="sheep-hop"]')).toHaveCount(0);
  await tap(page, 'sheep');
  await moving('sheep');
});

test('every page moves before a tap and the rising sun brings all five animals together', async ({ page }) => {
  await withoutWebGL(page);
  await openFarm(page);
  for (let n = 1; n <= 5; n++) {
    if (n > 1) await page.locator('.next').click();
    await pageIsOpen(page, n);
    await everybodyIsHere(page);
    await expect(page.locator('.farm-shot')).toHaveCount(1);
    await expect.poll(async () => (await playing(page, 'rest')).length).toBeGreaterThan(0);
  }
  await tap(page, 'sun');
  await expect.poll(() => playing(page, 'call')).toEqual(['cow', 'duck', 'pig', 'rooster', 'sheep']);
  await expect(page.getByRole('status')).toContainText('Good morning!');
  await page.locator('.next').click();
  await shelfIsReady(page);
});
