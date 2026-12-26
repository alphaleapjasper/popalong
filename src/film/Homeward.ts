import { Group, Mesh, MeshStandardMaterial, Quaternion, Raycaster, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { all, curves, during, over, wait, type Script } from '../core/script';
import { ease } from '../core/spring';
import { Alien } from './Alien';
import { Dust } from './Dust';
import { models, picture } from './files';
import { Beacon, Mars, Saturn } from './Heavens';
import { tame } from './look';
import { Ship, type Stop } from './Ship';
import type { Sounds } from './Shot';
import { SpaceFilm, towards } from './SpaceFilm';

const { atan2, asin, cos, hypot, PI, sin, sqrt } = Math;
const DEG = 180 / PI;
const SUN = towards(124, 26, 1);
const FAR = 3000;
const Y = new Vector3(0, 1, 0);
/** On a world this small nobody weighs much. */
const GRAVITY = 1.15;

interface Files {
  readonly saturn: Texture;
  readonly ring: Texture;
  readonly mars: Texture;
  readonly bumps: Texture;
  readonly band: Texture;
  readonly ship: GLTF;
  readonly alien: GLTF;
  readonly stone: GLTF;
}

/** The last page of the space book: goodnight, everybody. Time to fly home. */
export class Homeward extends SpaceFilm {
  protected readonly ship: Ship;
  private readonly saturn: Saturn;
  private readonly mars: Mars;
  private readonly home = new Beacon();
  private readonly alien: Alien;
  /** Where the alien stands: on top of a world of its own. */
  private readonly perch = new Group();
  private readonly world = new Group();
  private readonly heights: number[] = [];
  private spun = 0;
  private readonly dust = new Dust(GRAVITY, 2400, undefined, 0.4);
  private readonly moons: { readonly mesh: Mesh; readonly far: number; readonly quick: number; readonly size: number; angle: number }[] = [];
  private hurry = 1;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Homeward> {
    const [saturn, ring, mars, bumps, band, ship, alien, stone] = await Promise.all([
      picture(at('cast/saturn.webp')), picture(at('cast/saturn-ring.webp')), picture(at('cast/mars-colour.webp')), picture(at('cast/mars-normal.webp')), picture(at('cast/milkyway.webp')), models.loadAsync(at('cast/ship.glb')), models.loadAsync(at('cast/alien.glb')), models.loadAsync(at('asteroid.glb')),
    ]);
    const film = new Homeward(renderer, { saturn, ring, mars, bumps, band, ship, alien, stone }, sounds);
    await film.warmUp([saturn, ring, mars, bumps, band]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, { yaw: 0, top: 17, bottom: -17, across: [54, 28] }, SUN, files.band, [
      { way: towards(-13, 6, 1), wide: 1.5, colour: [1.0, 0.72, 0.42] }, { way: towards(17, 9, 1), wide: 0.8, colour: [0.9, 0.42, 0.2] }, { way: towards(-150, 10, 1), wide: 6, colour: [0.09, 0.09, 0.14] }, { way: SUN, wide: 0.7, colour: [22, 21, 20] },
    ], [PI / 2 - 0.25, -0.5, 0.06]);
    this.saturn = new Saturn(FAR * sin(6.4 / DEG), files.saturn, files.ring, -0.38);
    this.saturn.root.rotation.x = 0.34;
    this.mars = new Mars(FAR * sin(4.1 / DEG), files.mars, files.bumps, 1.1);
    this.worlds.push(this.saturn, this.mars);
    this.ship = new Ship(files.ship);

    const stone = files.stone.scene.getObjectByProperty('isMesh', true) as Mesh;
    const material = stone.material as MeshStandardMaterial;
    material.aoMap = material.roughnessMap;
    tame(material, 6);
    // Mars has two moons, no larger than a town. They look like potatoes.
    for (const [far, quick, size, angle] of [[1.75, 0.5, 0.085, 0.4], [2.75, 0.19, 0.055, 2.6]] as const) {
      const mesh = new Mesh(stone.geometry, material);
      this.moons.push({ mesh, far, quick, size, angle });
      this.near.add(mesh);
    }
    stone.castShadow = stone.receiveShadow = true;
    stone.frustumCulled = false;
    this.world.add(files.stone.scene);
    this.measure(files.stone.scene);
    this.alien = new Alien(files.alien);
    this.perch.add(this.alien.root, this.dust.points);
    this.near.add(this.saturn.root, this.mars.root, this.home.mesh, this.ship.root, this.world, this.perch);
    this.shine(new Vector3(0.6, -1, -10), 9, 8, towards(142, 34, 1));
    this.sun.shadow.normalBias = 0.012;
    this.glow.color.setRGB(1, 0.74, 0.46);
    this.glow.intensity = 1.5;
    this.fill.intensity = 1.1;
    this.place();
  }

  /** How high the ground is, all the way round, along the line that the alien walks on. */
  private measure(stone: Group): void {
    stone.updateMatrixWorld(true);
    const ray = new Raycaster();
    for (let i = 0; i < 72; i += 1) {
      const a = (i / 72) * PI * 2;
      const way = new Vector3(0, cos(a), sin(a));
      // Both feet, and what lies between them.
      const hits = [-0.09, 0, 0.09].map((x) => { ray.set(way.clone().multiplyScalar(3).setX(x), way.clone().negate()); return 3 - (ray.intersectObject(stone, true)[0]?.distance ?? 2); });
      this.heights.push(Math.max(...hits) - 0.012);
    }
  }

  /** The height of the ground under its feet, when its world has turned so far. */
  private ground(turned: number): number {
    const at = ((((-turned / (PI * 2)) * 72) % 72) + 72) % 72;
    const i = Math.floor(at);
    const [a, b] = [this.heights[i] as number, this.heights[(i + 1) % 72] as number];
    return a + (b - a) * (at - i);
  }

  protected place(): void {
    const { saturn, mars, ship, home, world, glow } = this;
    if (this.isPortrait) {
      saturn.root.position.copy(towards(-3.5, 15.5, FAR));
      mars.root.position.copy(towards(8.2, 4.2, FAR));
      home.mesh.position.copy(towards(-8.5, 3.5, FAR));
      ship.stand(towards(-9.5, -9.5, 17), towards(-4.5, 0.5, 33), 0.4);
      world.position.copy(towards(6.6, -24.5, 5.7));
    } else {
      saturn.root.position.copy(towards(-14, 7.2, FAR));
      mars.root.position.copy(towards(17.5, 9.4, FAR));
      home.mesh.position.copy(towards(4.6, 8.4, FAR));
      ship.stand(towards(-12.5, -9.5, 15), towards(1.2, -0.6, 31), 0.4);
      world.position.copy(towards(14.2, -20.5, 5.0));
    }
    glow.position.copy(saturn.root.position);
    this.alien.stand(0, 0, -atan2(world.position.x, -world.position.z) * 0.9);
    this.settle();
  }

  protected watch(at: Vector3): void {
    this.alien.watch(at.clone().sub(this.perch.position));
  }

  protected settle(): void {
    this.watch(this.eye);
    this.alien.show({ smile: 0.6, open: 0, oh: 0, wide: 0 });
  }

  protected greets(id: string): { readonly id: 'hello' | 'wave'; readonly script: Script } {
    const { saturn, mars, ship, alien } = this;
    if (id === 'rocket') return { id: 'hello', script: ship.cough() };
    if (id === 'alien') return { id: 'wave', script: alien.wave('L', 1.1) };
    if (id === 'saturn') return { id: 'hello', script: over(1.8, (t) => (saturn.sparkle = sin(PI * t))) };
    return { id: 'hello', script: over(2.0, (t) => (mars.speed = 0.018 + 0.22 * sin(PI * t))) };
  }

  protected does(id: string): Script | null {
    return id === 'rocket' ? this.rocketDoes() : id === 'alien' ? this.alienDoes() : id === 'saturn' ? this.saturnDoes() : id === 'mars' ? this.marsDoes() : null;
  }

  /** Looks at a place among the stars, and takes in so much of it. */
  private regard(at: Vector3, share: number, aside = 0, up = 0): void {
    this.aim = { yaw: atan2(at.x, -at.z) * DEG + aside, pitch: asin(at.y / at.length()) * DEG + up, fov: this.rest.fov * share, eager: 0.85 };
  }

  /** It leans towards us, and the ice in its rings glitters. */
  private *saturnDoes(): Script {
    const { saturn } = this;
    this.sounds('planet', { volume: 0.8 });
    this.watch(saturn.root.position);
    this.alien.show({ oh: 0.7, wide: 0.6 });
    this.regard(saturn.root.position, this.isPortrait ? 0.86 : 0.74, 0.6, -1);
    const { x, z } = saturn.root.rotation;
    const calm = saturn.speed;
    this.sounds('sparkle', { volume: 0.5, delay: 1.2 });
    yield* over(7.2, (t) => {
      const there = sin(PI * t) ** 1.2;
      saturn.root.rotation.x = x + 0.36 * there;
      saturn.root.rotation.z = z + 0.30 * there * sin(PI * 2 * t);
      saturn.sparkle = there;
      saturn.speed = calm + 1.1 * there;
    }, curves.even);
    saturn.root.rotation.x = x;
    saturn.root.rotation.z = z;
    saturn.speed = calm;
    saturn.sparkle = 0;
    this.aim = null;
    this.settle();
    yield* wait(0.5);
  }

  /** One day there is as long as one of ours. Its two moons can hardly keep up. */
  private *marsDoes(): Script {
    const { mars } = this;
    this.sounds('planet', { volume: 0.8, rate: 1.2 });
    this.watch(mars.root.position);
    this.alien.show({ smile: 1, wide: 0.4 });
    this.regard(mars.root.position, this.isPortrait ? 0.58 : 0.46, this.isPortrait ? 0 : -1.2, 0);
    const from = mars.turn;
    const calm = mars.speed;
    mars.speed = 0;
    yield* over(7.4, (t) => {
      mars.turn = from + PI * 2 * t;
      this.hurry = 1 + 9 * sin(PI * t);
    });
    this.hurry = 1;
    mars.speed = calm;
    this.aim = null;
    this.settle();
    yield* wait(0.5);
  }

  /** Out past the rings of Saturn, once round it, and back for whoever wants to come along. */
  private *rocketDoes(): Script {
    const { ship, saturn, alien } = this;
    const [home, ahead, there] = [ship.rest, ship.ahead, saturn.root.position.clone()];
    const beside = (x: number, y: number, z: number): Vector3 => there.clone().add(new Vector3(x, y, z).multiplyScalar(saturn.radius));
    const along = (far: number): Vector3 => home.clone().addScaledVector(ahead, far);
    const way: Stop[] = [
      { at: home, when: 0, push: 1 },
      { at: along(2), when: 1.0, push: 1 },
      { at: along(26), when: 2.0, push: 1 },
      { at: along(150).add(new Vector3(14, 10, 0)), when: 2.9, push: 1 },
      { at: along(620).add(new Vector3(40, 130, 0)), when: 3.8, push: 0.9 },
      { at: beside(2.75, 0.55, 1.0), when: 5.2, push: 0.9 },
      { at: beside(1.75, 1.05, -1.5), when: 6.2, push: 0.9 },
      { at: beside(-0.6, 0.9, -2.7), when: 7.2, push: 0.9 },
      { at: beside(-2.55, -0.35, -0.6), when: 8.3, push: 0.9 },
      { at: beside(-1.75, -1.35, 1.4), when: 9.3, push: 1 },
      { at: new Vector3(-420, -190, -900), when: 10.3, push: 0.7 },
      { at: new Vector3(-90, -52, -130), when: 11.2, push: 0.3 },
      { at: along(-46).add(new Vector3(-16, -3, -20)), when: 12.1, push: 0.2, brakes: true },
      { at: along(-17).add(new Vector3(-2.5, 0, 0)), when: 13.0, push: 0.05, brakes: true },
      { at: along(-4), when: 13.9, push: 0.05, brakes: true },
      { at: home, when: 14.9, push: 0.3 },
    ];
    this.sounds('launch', { volume: 0.7 });
    alien.show({ oh: 1, wide: 0.9 });
    const follow = (function* (self: Homeward): Script { for (;;) { self.watch(ship.root.position); yield; } })(this);
    yield* during(ship.fly(way), follow, (function* (self: Homeward): Script {
      yield* wait(0.9);
      self.sounds('rocket-fly', { volume: 0.9 });
      alien.show({ oh: 0, smile: 1, open: 0.5, wide: 0.3 });
      yield* alien.wave('L', 1.6);
      self.regard(there, self.isPortrait ? 0.95 : 0.82, 1.5, -1.5);
      yield* wait(6.2);
      self.aim = null;
      yield* wait(1.2);
      self.sounds('rocket-fly', { volume: 0.55, rate: 0.85 });
      alien.show({ oh: 0, open: 0.6 });
      yield* alien.wave('R', 1.6);
    })(this));
    this.aim = null;
    this.settle();
    yield* wait(0.3);
  }

  /** Runs once round its own world, and is back where it was. To us it looks as if it ran on a ball. */
  private *alienDoes(): Script {
    const { alien, world, perch } = this;
    const faces = -atan2(world.position.x, -world.position.z) * 0.9;
    this.sounds('alien', { volume: 0.8 });
    const { x, z } = world.position;
    const far = hypot(x, z);
    this.aim = { yaw: atan2(x, -z) * DEG - (this.isPortrait ? 1.5 : 2.5), pitch: atan2(perch.position.y + 0.30, far) * DEG, fov: this.rest.fov * (this.isPortrait ? 0.62 : 0.74), eager: 1.1 };
    alien.flash();
    yield* alien.giggle(3);
    const steps = 5;
    // Sideways, so that we see it run.
    alien.turn(faces - 0.5);
    alien.watch(new Vector3(-2.5, 0.5, 2.2));
    const from = this.spun;
    for (let i = 0; i < steps; i += 1) {
      const high = 0.17 + 0.10 * (i % 2);
      const long = (2 * sqrt(2 * GRAVITY * high)) / GRAVITY;
      alien.show({ smile: 1, open: 0.7 });
      // Whatever pushes a small world away with its feet sets it spinning.
      const spin = (function* (self: Homeward): Script {
        yield* wait(0.2);
        self.dust.ring(new Vector3(0, 0, 0), 0.32, 12);
        self.sounds('boing', { volume: 0.4, rate: 1 + i * 0.07 });
        yield* over(long, (t) => (self.spun = from + ((i + t) / steps) * PI * 2), curves.even);
      })(this);
      yield* all(alien.leap(0, 0, high, GRAVITY, () => this.dust.ring(new Vector3(0, 0, 0), 0.42, 22)), spin);
    }
    this.spun = from;
    alien.turn(faces);
    this.watch(this.eye);
    alien.show({ smile: 1, open: 0.4 });
    yield* all(alien.wave('L', 1.5), alien.wave('R', 1.5));
    this.aim = null;
    this.settle();
    yield* wait(0.3);
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    const { world, perch, alien, mars } = this;
    // Its world floats, and gives way a little whenever somebody lands on it.
    world.quaternion.setFromAxisAngle(new Vector3(1, 0, 0), this.spun).multiply(new Quaternion().setFromAxisAngle(Y, 0));
    const high = ease(perch.position.y - world.position.y || this.ground(this.spun), this.ground(this.spun), 22, dt);
    perch.position.copy(world.position).setY(world.position.y + high);
    alien.update(dt, time);
    this.dust.update(dt, this.dark.film.height);
    this.home.update(time);
    for (const moon of this.moons) {
      moon.angle += moon.quick * this.hurry * dt;
      const r = moon.far * mars.radius;
      moon.mesh.position.set(cos(moon.angle) * r, sin(moon.angle) * r * 0.16, sin(moon.angle) * r).applyAxisAngle(new Vector3(0, 0, 1), -0.42).add(mars.root.position);
      moon.mesh.rotation.set(0.4, -moon.angle, 0.9);
      moon.mesh.scale.set(1.25, 0.9, 0.95).multiplyScalar(moon.size * mars.radius);
    }
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { alien, perch } = this;
    return [this.ball('saturn', this.saturn, 1.75, width, height), this.ball('mars', this.mars, 1, width, height), this.hull(width, height), this.box('alien', perch.position.clone(), alien.tall + 0.06, 0.62, this.camera, width, height)];
  }
}
