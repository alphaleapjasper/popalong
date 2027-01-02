import { readdirSync, readFileSync } from 'node:fs';
import { Bone, Color, Group, MeshStandardMaterial, Object3D, PerspectiveCamera, ShaderLib, Vector3, type Material, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it, vi } from 'vitest';
import { sunBook } from '../../src/data/books/sun';
import { farmCues } from '../../src/film/farmActions';
import { FIELDS, type Morning } from '../../src/film/farmLayout';
import { filmFile, filmFiles, filmOf } from '../../src/data/files';
import { LIBRARY } from '../../src/data/library';
import { FILM_NOISES } from '../../src/data/noises';
import { Bot } from '../../src/film/Bot';
import { reach } from '../../src/film/limbs';
import { Projector, type Makers } from '../../src/film/Projector';
import { Rocket } from '../../src/film/Rocket';
import type { Shot } from '../../src/film/Shot';
import { skin, wet } from '../../src/film/skin';
import type { Smoke } from '../../src/film/Smoke';
import { tame } from '../../src/film/look';

const FRAME = 1 / 60;

describe('the files of a film', () => {
  it('belong to a page of a book', () => {
    expect(LIBRARY.flatMap((book) => book.spreads).filter(filmOf).map(filmOf)).toEqual(['sun-1', 'sun-2', 'sun-3', 'sun-4', 'sun-5', 'sea-1', 'sea-2', 'sea-3', 'sea-4', 'sea-5', 'coco-1', 'coco-2', 'coco-3', 'coco-4', 'coco-5', 'bus-1', 'bus-2', 'bus-3', 'bus-4', 'bus-5', 'hare-1', 'hare-2', 'hare-3', 'hare-4', 'hare-5', 'lion-1', 'lion-2', 'lion-3', 'lion-4', 'lion-5', 'fire-1', 'fire-2', 'fire-3', 'fire-4', 'fire-5', 'space-1', 'space-2', 'space-3', 'space-4', 'space-5']);
  });

  it('come in a lighter version for phones', () => {
    expect(filmFiles('space-1', 'small')).toHaveLength(filmFiles('space-1', 'full').length);
    expect(filmFile('space-1', 'pip.glb', 'small')).not.toBe(filmFile('space-1', 'pip.glb', 'full'));
  });

  it('include every sound that is made in it', () => {
    // Every page has a director of its own, and only directors make sounds, or whoever they share their page with.
    const directors = { 'sun-1': ['Farm'], 'sun-2': [], 'sun-3': [], 'sun-4': [], 'sun-5': [], 'bus-1': ['BusStop'], 'bus-2': ['RiverSide'], 'bus-3': ['Digging'], 'bus-4': ['OnItsWay'], 'bus-5': ['Goodbye'], 'fire-1': ['StationHall'], 'fire-2': ['StationStreet'], 'fire-3': ['StationYard'], 'fire-4': ['HighUp'], 'fire-5': ['AllGone'], 'space-1': ['Launch', 'PadFilm'], 'space-2': ['Countdown', 'PadFilm'], 'space-3': ['Orbit'], 'space-4': ['MoonWalk'], 'space-5': ['Homeward'] } as const;
    const madeIn = (file: string): string[] => [...readFileSync(`src/film/${file}`, 'utf8').matchAll(/sounds\('([\w-]+)'/g)].map(([, name]) => name as string);
    // The sea keeps its sounds in one list. See sea.test.ts
    for (const [film, files] of Object.entries(directors)) {
      const farm = sunBook.spreads.find((spread) => spread.voice === film);
      const sounds = [...(farm?.puppets.map((p) => p.sound) ?? []), ...files.flatMap((file) => madeIn(`${file}.ts`))];
      if (farm) {
        // Exercise the same cue sheets as real touches, including alternate actions.
        const page = (sunBook.spreads.indexOf(farm) + 1) as Morning;
        for (const actor of FIELDS[page].cast) {
          const call = farm.puppets.find((p) => p.id === actor.id)!.sound;
          for (const name of [actor.id, actor.action?.name]) {
            if (name) for (const cue of farmCues((sound) => sounds.push(sound), actor, call, name)) cue.run();
          }
        }
      }
      expect([...FILM_NOISES[film as keyof typeof directors]].sort(), film).toEqual([...new Set(sounds)].sort());
    }
    const all = new Set(Object.values(directors).flat().map((file) => `${file}.ts`));
    for (const file of readdirSync('src/film')) if (!all.has(file as never)) expect(madeIn(file), file).toEqual([]);
  });
});

describe('the rocket', () => {
  const smoke = { add: vi.fn() } as unknown as Smoke;
  const build = (): Rocket => new Rocket({ scene: new Group() } as unknown as GLTF, new Vector3(23, 25, -385), 1, { value: new Color() }, { value: 2600 });
  const camera = new PerspectiveCamera();
  const nose = (rocket: Rocket): Vector3 => new Vector3(0, 1, 0).applyQuaternion(rocket.root.quaternion);

  it('stays on its pad until its boosters are lit', () => {
    const rocket = build();
    for (let t = 0; t < 3; t += FRAME) rocket.update(FRAME, t, smoke, camera);
    expect(rocket.height).toBe(0);
    rocket.light();
    for (let t = 0; t < 2; t += FRAME) rocket.update(FRAME, t, smoke, camera);
    expect(rocket.blaze).toBeGreaterThan(0.1);
    expect(rocket.height).toBe(0);
  });

  it('gathers speed, flies nose first, and never turns round', () => {
    const rocket = build();
    rocket.light();
    let [high, fast] = [0, 0];
    for (let t = 0; t < 15; t += FRAME) {
      rocket.update(FRAME, t, smoke, camera);
      expect(rocket.height).toBeGreaterThanOrEqual(high);
      expect(rocket.speed.length()).toBeGreaterThanOrEqual(fast);
      [high, fast] = [rocket.height, rocket.speed.length()];
      if (fast > 8) expect(nose(rocket).angleTo(rocket.speed)).toBeLessThan(0.2);
      expect(nose(rocket).y).toBeGreaterThan(0.6);
    }
    expect(high).toBeGreaterThan(600);
  });

  it('leans over slowly, never all at once', () => {
    const rocket = build();
    rocket.light();
    let before = nose(rocket);
    for (let t = 0; t < 15; t += FRAME) {
      rocket.update(FRAME, t, smoke, camera);
      const now = nose(rocket);
      expect(now.angleTo(before) / FRAME).toBeLessThan(0.15);
      before = now;
    }
  });

  it('is as good as new when another one is rolled out', () => {
    const rocket = build();
    rocket.light();
    for (let t = 0; t < 9; t += FRAME) rocket.update(FRAME, t, smoke, camera);
    rocket.reset();
    expect([rocket.height, rocket.blaze, rocket.clock]).toEqual([0, 0, -1]);
    expect(nose(rocket).y).toBeCloseTo(1);
  });
});

describe('the robot on one wheel', () => {
  const build = (): Bot => {
    const scene = new Group();
    const names = ['wheel', 'fork', 'spring', 'body', 'iris', 'mast', ...['L', 'R'].flatMap((s) => [...Array.from({ length: 9 }, (_, i) => `arm${s}${i}`), `hand${s}`, `finger${s}0`, `finger${s}1`])];
    for (const name of names) scene.add(Object.assign(new Bone(), { name }));
    return new Bot({ scene } as unknown as GLTF);
  };
  const inside = (bot: Bot): { pitch: number; roll: number; speed: number } => bot as unknown as { pitch: number; roll: number; speed: number };

  it('keeps its balance while it stands still', () => {
    const bot = build();
    bot.stand(1, -4, 0);
    for (let t = 0; t < 20; t += FRAME) bot.update(FRAME, t);
    expect(bot.place.distanceTo(new Vector3(1, 0, -4))).toBeLessThan(0.1);
    expect(Math.abs(inside(bot).pitch)).toBeLessThan(0.05);
  });

  it('drives round and comes home, leaning into the bends without falling over', () => {
    const bot = build();
    bot.stand(1.2, -3.6, -0.36);
    const drive = bot.drive([[0.4, -3], [-0.6, -2.9], [-1.8, -3.3], [-1.7, -4.8], [0, -5.2], [1.1, -4.7], [1.2, -3.6]].map(([x, z]) => new Vector3(x, 0, z)), 2.5);
    let [seconds, leaned] = [0, 0];
    for (; !drive.next(FRAME).done && seconds < 13; seconds += FRAME) {
      bot.update(FRAME, seconds);
      const { pitch, roll } = inside(bot);
      expect(Math.abs(pitch)).toBeLessThan(0.55);
      leaned = Math.max(leaned, Math.abs(roll));
    }
    expect(seconds).toBeLessThan(12);
    expect(leaned).toBeGreaterThan(0.15);
    expect(bot.place.distanceTo(new Vector3(1.2, 0, -3.6))).toBeLessThan(0.12);
  });

  it('behaves the same on a slow computer', () => {
    const [quick, slow] = [build(), build()];
    for (const bot of [quick, slow]) bot.stand(0, 0, 0);
    const run = (bot: Bot, dt: number): void => {
      const drive = bot.drive([new Vector3(0, 0, 3)], 2);
      for (let t = 0; t < 1.5 - 1e-9; t += dt) { drive.next(dt); bot.update(dt, t); }
    };
    run(quick, 1 / 60);
    run(slow, 1 / 20);
    expect(slow.place.z).toBeCloseTo(quick.place.z, 0);
  });
});

describe('skin and eyes', () => {
  /** What three.js would hand to the graphics chip. */
  const compiled = (material: Material): { vertexShader: string; fragmentShader: string } => {
    const shader = { uniforms: {}, vertexShader: ShaderLib.physical.vertexShader, fragmentShader: ShaderLib.physical.fragmentShader };
    material.onBeforeCompile(shader as never, {} as WebGLRenderer);
    return shader;
  };

  it('still finds the places in three.js where light falls on skin', () => {
    const { fragmentShader } = compiled(skin(new MeshStandardMaterial()));
    expect(fragmentShader).toContain('open * scattered( geometryNormal');
    expect(fragmentShader).toContain('open = smoothstep(');
  });

  it('keeps her eyes clear, and lets the shade of her lids fall on them', () => {
    const material = wet();
    expect(material.depthWrite).toBe(false);
    expect(compiled(material).fragmentShader).toContain('shade * 0.86');
  });

  it('can tame a material that already has a mind of its own', () => {
    const material = skin(new MeshStandardMaterial());
    tame(material, 3);
    const { fragmentShader } = compiled(material);
    expect(fragmentShader).toContain('scattered(');
    expect(fragmentShader).toContain('3.00 / max(');
  });
});

describe('an arm that reaches for something', () => {
  const arm = (): readonly [Object3D, Object3D, Object3D] => {
    const [upper, fore, hand] = [new Object3D(), new Object3D(), new Object3D()];
    fore.position.set(0.3, 0, 0);
    hand.position.set(0.28, 0, 0.02);
    upper.add(fore);
    fore.add(hand);
    new Group().add(upper);
    return [upper, fore, hand];
  };
  const at = (part: Object3D): Vector3 => part.getWorldPosition(new Vector3());

  it('gets its hand there, with the elbow on the side that was asked for', () => {
    const [upper, fore, hand] = arm();
    const goal = new Vector3(0.1, 0.3, 0.2);
    reach(upper, fore, hand, goal, new Vector3(0, -1, 0));
    expect(at(hand).distanceTo(goal)).toBeLessThan(1e-3);
    expect(at(fore).y).toBeLessThan(0.15);
  });

  it('stretches as far as it can towards what is too far away', () => {
    const [upper, fore, hand] = arm();
    reach(upper, fore, hand, new Vector3(0, 5, 0), new Vector3(1, 0, 0));
    expect(at(hand).y).toBeGreaterThan(0.57);
    expect(at(hand).x).toBeCloseTo(0, 2);
  });

  it('goes only part of the way when it is asked to', () => {
    const [upper, fore, hand] = arm();
    const [from, goal] = [at(hand), new Vector3(0.1, 0.3, 0.2)];
    reach(upper, fore, hand, goal, new Vector3(0, -1, 0), 0.5);
    expect(at(hand).distanceTo(from.lerp(goal, 0.5))).toBeLessThan(1e-3);
  });
});

describe('the projector', () => {
  const film = (): Shot => ({ isBusy: false, calm: false, resize: vi.fn(), update: vi.fn(), render: vi.fn(), targets: () => [], tap: () => true, beckon: vi.fn(), look: vi.fn(), dispose: vi.fn() });
  const start = (make: () => Promise<Shot>): Projector => new Projector({} as WebGLRenderer, vi.fn(), { 'space-1': async () => make } as unknown as Makers);
  const pass = (projector: Projector, seconds: number): void => { for (let t = 0; t < seconds; t += FRAME) projector.update(FRAME, t); };

  it('fades a film in, and out again', async () => {
    const shot = film();
    const projector = start(async () => shot);
    await projector.prepare('space-1');
    expect(projector.solid).toBe(0);
    projector.show(projector.film('space-1'));
    pass(projector, 0.4);
    expect(projector.solid).toBeGreaterThan(0);
    expect(projector.isFading).toBe(true);
    pass(projector, 1);
    expect(projector.solid).toBe(1);
    expect(projector.isFading).toBe(false);
    projector.show(null);
    pass(projector, 0.7);
    expect(projector.solid).toBe(0);
    expect(projector.isFading).toBe(false);
  });

  it('knows the size of the screen even if the film arrives later', async () => {
    const shot = film();
    const projector = start(async () => shot);
    projector.resize(800, 600);
    await projector.prepare('space-1');
    expect(shot.resize).toHaveBeenCalledWith(800, 600);
  });

  it('fetches a film once, but tries again when that has failed', async () => {
    const make = vi.fn<() => Promise<Shot>>().mockRejectedValueOnce(new Error('no connection')).mockResolvedValue(film());
    const projector = start(make);
    await expect(projector.prepare('space-1')).rejects.toThrow();
    await Promise.all([projector.prepare('space-1'), projector.prepare('space-1')]);
    expect(make).toHaveBeenCalledTimes(2);
  });

  it('puts a film away for good when the reader has gone on', async () => {
    const shot = film();
    const projector = start(async () => shot);
    await projector.prepare('space-1');
    projector.show(shot);
    pass(projector, 2);
    projector.keepOnly([]);
    expect(shot.dispose).toHaveBeenCalledOnce();
    expect(projector.film('space-1')).toBeNull();
    expect(projector.solid).toBe(0);
  });

  it('throws away a film that arrives after everybody has left', async () => {
    const shot = film();
    let arrive = (_: Shot): void => undefined;
    const projector = start(() => new Promise((done) => (arrive = done)));
    const waiting = projector.prepare('space-1');
    await Promise.resolve();
    await Promise.resolve();
    projector.keepOnly([]);
    arrive(shot);
    await expect(waiting).resolves.toBeNull();
    expect(shot.dispose).toHaveBeenCalledOnce();
  });
});
