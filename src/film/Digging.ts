import { Color, DirectionalLight, Mesh, PlaneGeometry, Quaternion, ShadowMaterial, Vector3, type Group, type Object3D, type Texture, type WebGLRenderer } from 'three';
import { Group as Holder } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import { clamp, pull, smoothstep, still, type Spring } from '../core/spring';
import { Bear } from './Bear';
import { Bunny } from './Bunny';
import { Clods } from './Clods';
import { Digger, type Hold } from './Digger';
import { Dumper, TIPS } from './Dumper';
import { Dust } from './Dust';
import { Fall } from './Fall';
import { Film, RAD } from './Film';
import { lightOf, models, picture } from './files';
import { concrete, Mixer, POURS } from './Mixer';
import { CLOSE } from './Pip';
import { Plate } from './Plate';
import type { Sounds } from './Shot';
import { Smoke } from './Smoke';
import { cone, earthen, Soil } from './Soil';
import { ground, spot, WORKS } from './works';

const { atan2, cos, hypot, max, min, PI, random, sin } = Math;
/** How much larger the bunnies are here than at the bus stop: they have to reach the levers. */
const GROWN = 1.6;
/** How the digger holds its bucket: over the skip, on the way there, and in front of the heap. Its rest is a little beside the dump truck. */
const HIGH: Hold = { ahead: 6.1, high: 3.9, scoop: -1.95 };
const REST: Hold = { ahead: 6.0, high: 1.55, scoop: -0.95 };

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly soil: Texture;
  readonly soilNormal: Texture;
  readonly smokeA: Texture;
  readonly smokeB: Texture;
  readonly digger: GLTF;
  readonly dumper: GLTF;
  readonly mixer: GLTF;
  readonly bear: GLTF;
  readonly bunny: GLTF;
}

/** Where everybody is: in a wide picture, and in a tall one. */
interface Home {
  readonly digger: { readonly at: Vector3; readonly tracks: number };
  readonly heap: Vector3;
  readonly dumper: { readonly at: Vector3; readonly yaw: number };
  readonly mixer: { readonly at: Vector3; readonly yaw: number };
}
const WIDE: Home = { digger: { at: spot(4.3, 14.4), tracks: -1.28 }, heap: spot(0.1, 18.3), dumper: { at: spot(-3.5, 12.1), yaw: 1.33 }, mixer: { at: spot(1.95, 6.1), yaw: -0.91 } };
const TALL: Home = { digger: { at: spot(3.2, 17.6), tracks: -1.15 }, heap: spot(-0.9, 20.8), dumper: { at: spot(-2.1, 12.4), yaw: 0.85 }, mixer: { at: spot(1.50, 8.7), yaw: -0.91 } };

/** The third page of the bus book: dig, dig, dig! The digger fills the dump truck. */
export class Digging extends Film {
  private readonly digger: Digger;
  private readonly dumper: Dumper;
  private readonly mixer: Mixer;
  private readonly bear: Bear;
  /** One stands at the mixer, and one drives the digger. */
  private readonly bunny: Bunny;
  private readonly driver: Bunny;
  private readonly heap: Soil;
  private readonly filled: Soil;
  private readonly clods: Clods;
  /** What comes over the lip of the skip, and over the teeth of the bucket. */
  private readonly falls: readonly [Fall, Fall];
  private readonly dust: Dust;
  private readonly smoke: Smoke;
  private readonly crate: Object3D;
  private readonly sun = new DirectionalLight('#ffffff', 10);
  private home: Home = WIDE;
  /** How far the bunny hangs on the lever of the mixer: 0 is standing on the crate. */
  private hangs: Spring = still(0);
  private hang = 0;
  private puffs = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Digging> {
    const [plate, water, around, soil, soilNormal, smokeA, smokeB, digger, dumper, mixer, bear, bunny] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), picture(at('cast/soil-colour.webp')), picture(at('cast/soil-normal.webp')), picture(at('cast/smoke-a.webp')), picture(at('cast/smoke-b.webp')),
      models.loadAsync(at('cast/digger.glb')), models.loadAsync(at('cast/dumper.glb')), models.loadAsync(at('cast/mixer.glb')), models.loadAsync(at('cast/bear.glb')), models.loadAsync(at('cast/bunny.glb')),
    ]);
    const film = new Digging(renderer, { plate, water, around, soil, soilNormal, smokeA, smokeB, digger, dumper, mixer, bear, bunny }, sounds);
    await film.warmUp([plate, water, soil, soilNormal, smokeA, smokeB]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, WORKS.eye, { yaw: [0, 0.4], top: 21, bottom: -20.5, across: [58, 33] }, { exposure: 0.98, contrast: 1.12 });
    this.camera.far = 120;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: WORKS.plate, water: files.water, eye: WORKS.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.91, 0.78);
    this.shadowed(this.sun, spot(0.3, 12.2, 1), { left: -13, right: 13, bottom: -8.5, top: 9.5 }, 3072);
    this.sun.shadow.camera.far = 80;
    this.sun.shadow.radius = 2;
    this.sun.shadow.normalBias = 0.018;
    this.sun.position.copy(WORKS.sun).multiplyScalar(40).add(this.sun.target.position);

    const earth = earthen(files.soil, files.soilNormal);
    const second = { ...files.bunny, scene: clone(files.bunny.scene) as Group };
    this.digger = new Digger(files.digger, earth);
    this.dumper = new Dumper(files.dumper, earth);
    this.mixer = new Mixer(files.mixer, concrete(files.soilNormal));
    this.crate = files.mixer.scene.getObjectByName('crate-joint') as Object3D;
    this.bear = new Bear(files.bear, this.dumper, 'hard hat');
    [this.bunny, this.driver] = [new Bunny(files.bunny), new Bunny(second)];
    this.heap = new Soil({ wide: 8.4, deep: 7.0, step: 0.075, low: () => -0.05, high: (x, z) => cone(2.45, 3.45, 3.1)(x, z), rough: 0.060, tile: 2.1 }, earth);
    this.filled = new Soil({ wide: 2.36, deep: 1.62, step: 0.08, low: () => -1.6, high: () => -0.95, rough: 0.05 }, earth);
    this.clods = new Clods(earth, 520);
    this.falls = [new Fall(earth), new Fall(earth)];
    this.dust = new Dust(9.81, 1500, new Color(0.30, 0.19, 0.10), 0.9);
    this.smoke = new Smoke(files.smokeA, files.smokeB, { sun: WORKS.sun, sunlight: new Color(3.0, 2.55, 2.0), sky: new Color(0.55, 0.60, 0.70), ground: new Color(0.36, 0.28, 0.19), fire: new Vector3(0, -900, 0), firelight: new Color(0, 0, 0) }, { value: new Color(0.62, 0.66, 0.74) }, { value: 4000 }, 90);
    this.smoke.wind = new Vector3(-0.7, 0.3, -0.4);
    this.smoke.mesh.renderOrder = 5;

    const holders = [this.bunny, this.driver].map((who) => { const h = new Holder(); h.scale.setScalar(GROWN); h.add(who.root); who.carries = false; who.wearHat(); return h; });
    const hidden = ground();
    this.shades.push(...(hidden.children as Mesh[]));
    this.near.add(this.sun, this.sun.target, hidden, this.digger.root, this.dumper.root, this.mixer.root, this.mixer.barrow, this.mixer.pour.mesh, this.crate, this.heap.mesh, this.filled.mesh, this.clods.mesh, ...this.falls.map(({ mesh }) => mesh), this.dust.points, this.smoke.mesh, ...holders);
    // The puddles only show what is large, and stands behind them.
    this.isPicky = true;
    for (const small of [...holders, this.mixer.root, this.mixer.barrow, this.mixer.pour.mesh, this.crate, this.filled.mesh, this.clods.mesh, ...this.falls.map(({ mesh }) => mesh)]) small.traverse((part) => part.layers.set(CLOSE));
    const { left, right, near, far } = WORKS.trench;
    this.filled.mesh.position.copy(spot((left + right) / 2, (near + far) / 2));
    // The sun does not shine through anybody: they all throw shadows on the ground, but not where the trench is.
    for (const [l, r, n, f] of [[-3.2, 7.5, 3.4, near], [-4.6, left, near, far], [right, 8.6, near, far], [-8.5, 13, far, 23.5]] as const) {
      const floor = new Mesh(new PlaneGeometry(r - l, f - n), new ShadowMaterial({ color: new Color(0.026, 0.020, 0.022), opacity: 0.66, depthWrite: false }));
      floor.rotation.x = -PI / 2;
      floor.position.copy(spot((l + r) / 2, (n + f) / 2, 0.004));
      floor.receiveShadow = true;
      floor.renderOrder = -2;
      this.near.add(floor);
      this.shades.push(floor);
    }
    for (const [x, z] of [[0.68, 1.03], [-0.68, 1.03], [0.68, -0.815], [-0.68, -0.815]] as const) this.touch(() => ({ at: this.dumper.root.localToWorld(new Vector3(x, 0, z).applyAxisAngle(new Vector3(0, 1, 0), z > 0 ? this.dumper.facing + this.dumper.bent : this.dumper.facing)), yaw: this.dumper.facing, up: 0 }), 0.20, 0.26, 1.1);

    // Whatever falls lands on the heap, in the skip, in the trench, or on the ground.
    this.clods.catchers.push(
      { height: (p) => this.dumper.height(p), take: (p, much) => { const at = this.dumper.inSkip(p); this.dumper.load.pour(at.x, at.z, much, 0.30, 0.34); return random() < 0.93; } },
      { height: (p) => this.heap.height(p.x - this.heap.mesh.position.x, p.z - this.heap.mesh.position.z), take: (p, much) => { if (this.heap.height(p.x - this.heap.mesh.position.x, p.z - this.heap.mesh.position.z)! < 0.05) return false; this.heap.pour(p.x - this.heap.mesh.position.x, p.z - this.heap.mesh.position.z, much, 0.30); return random() < 0.8; } },
      { height: (p) => (this.inTrench(p) ? (this.filled.height(p.x - this.filled.mesh.position.x, p.z - this.filled.mesh.position.z) ?? -1.5) : null), take: (p, much) => { this.filled.pour(p.x - this.filled.mesh.position.x, p.z - this.filled.mesh.position.z, much * 0.55, 0.34); return true; } },
      { height: (p) => (this.inTrench(p) ? null : 0) },
    );
    this.clods.onLand = (at, hard) => { if (random() < 0.35) this.dust.throw(at, new Vector3(0, hard * 0.16, 0), 3, 0.9, 0.012); };
    this.place();
  }

  private inTrench({ x, z }: Vector3): boolean {
    const { left, right, near, far } = WORKS.trench;
    return x > left && x < right && -z > near && -z < far;
  }

  protected place(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { digger, dumper, mixer, heap, home } = this;
    digger.stand(home.digger.at, home.digger.tracks, REST, 0);
    heap.mesh.position.copy(home.heap);
    dumper.stand(home.dumper.at, home.dumper.yaw);
    mixer.stand(home.mixer.at, home.mixer.yaw, PI / 2 + 0.12);
    digger.stand(home.digger.at, home.digger.tracks, REST, this.aside);
    this.crate.position.copy(mixer.at(0.95, 0, -0.33));
    this.crate.rotation.y = home.mixer.yaw + 0.06;
    for (const who of [this.bunny, this.driver]) who.stand(0, 0, 0, 0);
    [this.hangs, this.hang] = [still(0), 0];
    // Somebody has already been at work.
    dumper.load.pour(0, 0.03, 0.46, 0.62, 0.72);
    this.settle();
  }

  /** Where the digger looks while it waits: past the dump truck. */
  private get aside(): number {
    return this.digger.towards(this.overSkip) - 0.42;
  }

  /** The middle of the skip, where the earth has to go. */
  private get overSkip(): Vector3 {
    return this.dumper.fromSkip(0, 0.7, 0.02);
  }

  protected watch(at: Vector3): void {
    this.bear.watch(at);
    // They are larger than they think.
    this.bunny.watch(at);
    this.driver.watch(at);
  }

  protected settle(): void {
    this.watch(this.eye);
    this.driver.watch(this.dumper.place.clone().setY(1.5));
    this.bear.show({ smile: 0.5, open: 0, wide: 0 });
    for (const who of [this.bunny, this.driver]) who.show({ smile: 0.4, open: 0, wide: 0, ears: 1 });
  }

  protected greets(id: string): { readonly id: 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'dumptruck') return { id: 'wave', script: this.bear.wave('R', 1.1) };
    if (id === 'mixer') return { id: 'wave', script: this.bunny.wave('L', 1.2) };
    if (id === 'digger') return { id: 'hello', script: this.nods() };
    return null;
  }

  /** The digger says hello with its bucket, as diggers do. */
  private *nods(): Script {
    const { digger } = this;
    yield* digger.move({ ...REST, high: REST.high + 0.35, scoop: REST.scoop - 0.35 }, null, 0.7);
    yield* digger.move({ ...REST, high: REST.high + 0.2, scoop: REST.scoop + 0.15 }, null, 0.5);
    yield* digger.move(REST, null, 0.8);
  }

  protected override isSolo(id: string): boolean {
    // They have to wait for each other: one cannot fill what is not there.
    return id === 'digger' || id === 'dumptruck';
  }

  protected does(id: string): Script | null {
    return id === 'digger' ? this.digs() : id === 'dumptruck' ? this.tips() : id === 'mixer' ? this.mixes() : null;
  }

  /** The camera keeps something in the picture. */
  private *follow(at: () => Vector3, fov: number, eager: number, most: number, lift = 0): Script {
    for (;;) {
      const way = at().sub(this.eye);
      const flat = hypot(way.x, way.z);
      const wide = this.isPortrait ? fov * 1.35 : fov;
      this.aim = { yaw: max(-most, min(most, atan2(way.x, -way.z) / RAD)), pitch: atan2(way.y, flat) / RAD + lift * wide, fov: min(wide, this.rest.fov), eager };
      yield;
    }
  }

  // --- the digger -----------------------------------------------------------------------------------------

  /** Earth falls out of the bucket: a handful for every picture, from all along its teeth. */
  private spill(much: number, dt: number): void {
    const { digger, clods } = this;
    const many = Math.floor(much * 900 + random());
    const [mouth, out] = [digger.mouth, digger.opens];
    const across = new Vector3(cos(digger.way), 0, -sin(digger.way));
    for (let i = 0; i < many; i += 1) {
      const at = mouth.clone().addScaledVector(across, (random() - 0.5) * 1.35).addScaledVector(out, random() * 0.2).add(new Vector3(0, (random() - 0.5) * 0.25, 0));
      clods.throw(at, out.clone().multiplyScalar(0.7 + random() * 0.7), Clods.size(0.085), much / many, 0.9);
    }
    this.falls[1].pour(much, digger.pin('teeth').lerp(mouth, 0.72), across, out.clone().multiplyScalar(0.8), 1.2, dt, 0.62);
    if (many) this.dust.throw(mouth, out.clone().multiplyScalar(0.8), min(34, 6 + many * 3), 1.5, 0.016);
  }

  /** Dig, dig! It pulls its bucket through the heap, swings round, and lets everything fall into the skip. */
  private *digs(): Script {
    const { digger, dumper, heap, bear, driver, clods } = this;
    digger.engine = 1.7;
    this.puffs = 1.2;
    driver.show({ smile: 1, open: 0.4, ears: 1.1 });
    const middle = heap.mesh.position;
    const reach = hypot(middle.x - digger.place.x, middle.z - digger.place.z);
    // Every time a little to one side of where it dug before.
    const slew = digger.towards(middle) + (random() - 0.5) * 0.12;
    const looks = (function* (self: Digging): Script { for (;;) { const at = digger.pin('bucket'); bear.watch(at); self.bunny.watch(at); driver.watch(at); yield; } })(this);
    const work = (function* (self: Digging): Script {
      yield* digger.move({ ahead: reach + 0.55, high: 3.1, scoop: 0.30 }, slew, 1.9);
      // Its teeth go in at the top, and it pulls them towards itself. What lies above them comes along.
      const cuts = (function* (): Script {
        for (;;) {
          yield;
          const [teeth, wrist] = [digger.pin('teeth').sub(middle), digger.pin('bucket').sub(middle)];
          const mid = teeth.clone().lerp(wrist, 0.35);
          const room = 1 - digger.fill;
          const much = heap.cut(mid.x, mid.z, 0.86, 0.70, () => teeth.y + 0.05);
          digger.fill = min(1, digger.fill + (much / 0.46) * (room > 0 ? 1 : 0));
          if (much > 0.0005 && random() < 0.6) { const [x, z] = Clods.anywhere(0.6); clods.throw(new Vector3(mid.x + x, max(teeth.y, 0) + 0.45, mid.z + z).add(middle), new Vector3((digger.place.x - middle.x) * 0.10, 0.3, (digger.place.z - middle.z) * 0.10), Clods.size(0.07), 0.0004, 0.7); }
          if (much > 0.002) self.shake = max(self.shake, 0.10);
        }
      })();
      const [from, to] = [reach + 0.55, reach - 2.15];
      yield* during(digger.follow(2.3, (t) => {
        const k = smoothstep(0, 1, t);
        return { ahead: from + (to - from) * k, high: 3.1 - 1.35 * sin(min(1, t * 1.45) * PI / 2) + 1.05 * max(0, t - 0.62) / 0.38, scoop: 0.30 - 2.35 * smoothstep(0.18, 1, t) };
      }, () => slew), cuts);
      digger.fill = max(digger.fill, 0.86);
      digger.push(-0.05);
      for (let i = 0; i < 14; i += 1) clods.throw(digger.mouth.add(new Vector3((random() - 0.5) * 1.2, 0, (random() - 0.5) * 0.6)), new Vector3(), Clods.size(0.08), 0.0006, 0.8);
      // Up, and round. On the way it loses a little.
      const over_ = digger.towards(self.overSkip);
      const far = hypot(self.overSkip.x - digger.place.x, self.overSkip.z - digger.place.z);
      yield* digger.move(HIGH, slew + (over_ - slew) * 0.12, 1.15);
      yield* during(digger.move({ ahead: far - 0.52, high: 3.55, scoop: -1.90 }, over_, 1.75), (function* (): Script { for (;;) { yield; if (random() < 0.16) clods.throw(digger.mouth.add(new Vector3((random() - 0.5) * 1.1, 0, (random() - 0.5) * 0.7)), new Vector3(), Clods.size(0.05), 0.0002, 0.4); } })());
      // Now it opens its bucket, not all at once.
      const pours = (function* (): Script {
        for (;;) {
          const dt: number = yield;
          const open = clamp((-digger.opens.y - 0.05) / 0.75);
          const much = min(digger.fill, dt * 1.9 * open * (0.35 + digger.fill));
          if (much > 0) { digger.fill = digger.fill - much < 0.02 ? 0 : digger.fill - much; self.spill(much * 0.46, dt); if (random() < 0.4) dumper.knock(0.022); }
        }
      })();
      const drop = { ahead: far - 0.80, high: 3.2, scoop: 0.34 };
      yield* during((function* (): Script {
        yield* digger.move(drop, null, 1.25);
        bear.bounce();
        bear.show({ open: 0.7, wide: 0.5, smile: 1 });
        // The rest is stuck. A good shake helps.
        for (let i = 0; i < 2; i += 1) { yield* digger.move({ ...drop, scoop: -0.12 }, null, 0.20); yield* digger.move({ ...drop, scoop: 0.44 }, null, 0.17); digger.push(0.03); }
        yield* wait(0.35);
      })(), pours);
      digger.fill = 0;
      yield* digger.move({ ahead: far - 1.0, high: 3.6, scoop: -0.3 }, null, 0.65);
      yield* digger.move(REST, self.aside, 1.7);
    })(this);
    yield* during(work, looks, every(1.9, (i) => this.sounds('digger', { volume: i ? 0.42 : 0.95, rate: i % 2 ? 0.94 : 1 })),
      after(0.2, during(wait(4.6), this.follow(() => digger.pin('bucket').lerp(digger.pin('stick'), 0.35), 27, 1.1, 16))),
      after(5.4, during(wait(4.4), this.follow(() => this.overSkip.clone().lerp(digger.pin('bucket'), 0.4), 22, 1.2, 22))),
      after(10.0, () => { this.aim = null; }),
      after(8.6, bear.wave('R', 1.5)));
    this.aim = null;
    digger.engine = 1;
    this.settle();
    yield* wait(0.3);
  }

  // --- the dump truck ----------------------------------------------------------------------------------------

  /** Crash! It drives round to the trench, tips everything into it, lets its skip fall back, and goes home the way it came. */
  private *tips(): Script {
    const { dumper, bear, digger } = this;
    const motor = (from: number): Script => every(1.9, (i) => this.sounds('dumptruck', { volume: i || !from ? 0.40 : 0.95 }));
    dumper.engine = 2.2;
    this.puffs = 1;
    bear.show({ smile: 1, open: 0.6, wide: 0.2 });
    bear.bounce();
    // The place where its front wheels touch the beam.
    const stop = spot((WORKS.trench.left + WORKS.trench.right) / 2, WORKS.trench.far + 0.36 + 0.39);
    const long = this.isPortrait ? dumper.plan(stop, 1.6, 0.8) : dumper.plan(stop, 0.6, 3.0);
    const ahead = (function* (): Script { for (;;) { bear.watch(dumper.root.localToWorld(new Vector3(sin(dumper.facing + dumper.bent * 2) * 7, 1.2, cos(dumper.facing + dumper.bent * 2) * 7))); yield; } })();
    yield* wait(0.25);
    yield* during(dumper.drive(long, { pace: 2.4, speedsUp: 1.9, brakes: 2.8 }), motor(1), ahead, this.follow(() => dumper.place.clone().setY(1.35), 30, 1.2, 20));
    dumper.knock(0.10, 0.05);
    bear.show({ open: 0.2 });
    bear.watch(stop.clone().setY(0));
    this.closer(stop.clone().add(spot(0, 0.4)), -1.35, 2.72, 0, 1.7, this.isPortrait ? 27 : 34);
    this.sounds('sizzle', { volume: 0.12, length: 0.5, rate: 0.6 });
    // Its skip goes up. The earth holds on for a while, and then everything goes at once.
    yield* wait(0.15);
    yield* during(over(1.75, (t) => { dumper.tip = TIPS * t; }), after(1.0, () => { this.shake = 0.16; }));
    yield* wait(0.75);
    dumper.load.sink(0.65);
    // A jerk shakes out what sticks to its bottom. Then it is let go, and falls.
    yield* over(0.16, (t) => { dumper.tip = TIPS - 0.10 * sin(t * PI); });
    yield* wait(0.12);
    let speed = 0;
    yield* over(0.55, (t) => { dumper.tip = TIPS + (0.62 - TIPS) * t; });
    while (dumper.tip > 0) { const dt: number = yield; speed += 7.5 * dt; dumper.tip = max(0, dumper.tip - speed * dt); }
    // Crash!
    this.sounds('bump', { volume: 1, rate: 0.55 });
    this.shake = 0.5;
    dumper.knock(0.34, 0.24);
    bear.bounce();
    bear.show({ open: 1, wide: 0.8, smile: 1 });
    for (let i = 0; i < 26; i += 1) { const p = dumper.fromSkip((random() - 0.5) * 1.3, 0.35, (random() - 0.3) * 1.2); this.clods.throw(p, new Vector3((random() - 0.5) * 0.8, 1.3 + random() * 0.8, (random() - 0.5) * 0.8), Clods.size(0.03), 0, 0.3); }
    this.dust.throw(dumper.fromSkip(0, 0.5, 0.3), new Vector3(0, 1.0, 0.5), 60, 2.2, 0.018);
    bear.watch(this.eye);
    yield* wait(0.45);
    yield* all(bear.wave('R', 0.9), after(0.5, () => { this.aim = null; }));
    // Backwards it looks over its shoulder.
    const behind = (function* (): Script { for (;;) { bear.watch(dumper.root.localToWorld(new Vector3(-sin(dumper.facing) * 4 + cos(dumper.facing) * 3, 1.4, -cos(dumper.facing) * 4 - sin(dumper.facing) * 3))); yield; } })();
    yield* during(dumper.drive(0, { pace: 2.3, speedsUp: 1.9, brakes: 2.5 }), motor(0), behind);
    dumper.engine = 1;
    digger.push(0);
    this.settle();
    yield* wait(0.4);
  }

  // --- the mixer --------------------------------------------------------------------------------------------

  /** Round and round! The bunny jumps off its crate and hangs on the lever, the drum tips over, and out runs the concrete. */
  private *mixes(): Script {
    const { mixer, bunny, bear } = this;
    bunny.show({ smile: 1, open: 0.7, ears: 1.15 });
    bunny.watch(this.eye);
    const at = mixer.at(0.35, 0, 0.45);
    this.closer(at, -0.02, 1.95, 0.0012, 1.5, this.isPortrait ? 19 : 25);
    mixer.pace = 1.05;
    this.sounds('mixer', { volume: 0.95 });
    for (const delay of [1.9, 3.8, 5.7]) this.sounds('mixer', { volume: 0.45, delay });
    yield* wait(0.85);
    bunny.watch(mixer.at(0.2, 0.6, 1.1));
    // Hop!
    bunny.show({ open: 0.9, ears: 0.8 });
    this.hang = 1;
    yield* wait(0.12);
    mixer.goal = POURS;
    this.sounds('bunny-hello', { volume: 0.4, delay: 0.1 });
    yield* wait(0.75);
    mixer.pour.runs = true;
    bear.watch(mixer.barrow.position.clone().setY(0.6));
    yield* during(wait(2.5), after(0.5, () => { bunny.watch(mixer.barrow.position.clone().setY(0.5)); bunny.show({ open: 0.4, ears: 1.1 }); }));
    mixer.pour.runs = false;
    yield* wait(0.3);
    // The drum is lighter now, and pulls the bunny up again.
    mixer.goal = 0;
    bunny.show({ open: 1, wide: 0.6, ears: 0.6 });
    yield* wait(0.62);
    this.hang = 0;
    yield* wait(0.45);
    mixer.pace = 0.42;
    bunny.watch(this.eye);
    bunny.show({ smile: 1, open: 0.6, wide: 0, ears: 1.1 });
    yield* bunny.wave('L', 1.0);
    this.aim = null;
    this.settle();
    yield* wait(0.3);
  }

  /** The bunny stands on its crate with both paws on the lever, or hangs on it. */
  private levers(dt: number): void {
    const { mixer, bunny, home } = this;
    this.hangs = pull(this.hangs, this.hang, 12, 0.7, dt);
    const h = clamp(this.hangs.at);
    const yaw = home.mixer.yaw - 0.40;
    // On the crate it leans towards the lever. When it hangs, its chin is over it, and its arms are bent.
    const stands = mixer.at(0.745, 0.56, 0.235);
    const hung = mixer.lever(-0.09).addScaledVector(new Vector3(sin(yaw), 0, cos(yaw)), -0.17);
    hung.y = max(0.02, hung.y - 0.69);
    const at = stands.clone().lerp(hung, h).setY(stands.y + (hung.y - stands.y) * h * h);
    const off = smoothstep(0.02, 0.14, at.y) * h;
    bunny.dangle(at.divideScalar(GROWN), yaw, off, 0.05 * sin(this.time * 5.2) * off, 0.30 * (1 - h));
    const held = new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), yaw).multiply(new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), -1.0 - 0.8 * h));
    bunny.hold((side) => ({ at: mixer.lever(side === 'L' ? -0.05 : -0.14).add(new Vector3(0, 0.012, 0)), way: held }));
  }

  protected live(dt: number, time: number): void {
    const { digger, dumper, mixer, bear, bunny, driver, heap, filled, clods, dust, smoke } = this;
    this.shake = max(0, this.shake - dt * 0.9);
    digger.update(dt, time);
    let gone = 0;
    dumper.load.update(dt, (x, much) => { gone += much; this.runsOut(x, much); });
    const yaw = dumper.facing + dumper.bent;
    const [ahead, across] = [new Vector3(sin(yaw), 0, cos(yaw)), new Vector3(cos(yaw), 0, -sin(yaw))];
    this.falls[0].pour(gone, dumper.fromSkip(0, (dumper.load.height(0, 0.9) ?? 0.3) * 0.5 + 0.12, 0.95), across, ahead.multiplyScalar(0.85).setY(-0.9), 1.28, dt);
    this.falls[0].update(dt, filled.mesh.position.y + (filled.height(0, 0.3) ?? -1) + 0.02);
    this.falls[1].update(dt, max(0, dumper.height(digger.mouth) ?? 0));
    dumper.update(dt, time);
    bear.update(dt, time);
    mixer.update(dt, time);
    this.levers(dt);
    bunny.update(dt, time);
    // Its driver stands in the cab, right behind the glass.
    driver.carry(digger.inHouse(0.96, 1.66, 0.34).divideScalar(GROWN), digger.way);
    driver.update(dt, time);
    heap.update(dt);
    filled.update(dt);
    if (filled.much > 2.5) filled.sink(dt * 0.01);
    clods.update(dt);
    dust.update(dt, this.dark.film.height);
    this.fumes(dt);
    smoke.update(dt, this.camera);
  }

  /** What slides over the lip of the skip falls into the trench. */
  private runsOut(x: number, much: number): void {
    this.late.much += much;
    if (this.late.much < 0.0018) return;
    const { dumper, clods } = this;
    const at = dumper.fromSkip(x, (dumper.load.height(x, 0.9) ?? 0.4) + 0.03, 0.96);
    const way = new Vector3(sin(dumper.facing + dumper.bent), 0, cos(dumper.facing + dumper.bent)).multiplyScalar(0.55 + random() * 0.6).setY(-0.8);
    clods.throw(at, way, Clods.size(0.09), this.late.much, 0.55);
    clods.throw(at.clone().add(new Vector3((random() - 0.5) * 0.2, random() * 0.1, 0)), way, Clods.size(0.05), 0, 0.6);
    if (random() < 0.5) this.dust.throw(at, way, 5, 0.9, 0.013);
    this.late.much = 0;
  }

  private readonly late = { much: 0 };

  /** Old engines smoke when they have to work. */
  private fumes(dt: number): void {
    this.puffs = max(0, this.puffs - dt);
    const { digger, dumper, smoke } = this;
    const add = (at: Vector3, dense: number): void => { smoke.add({ at, speed: new Vector3((random() - 0.5) * 0.2, 0.9 + random() * 0.5, (random() - 0.5) * 0.2), from: 0.10, to: 0.75 + random() * 0.5, life: 1.3 + random() * 0.8, dense, drag: 1.6, rises: 0.5 }); };
    if (random() < dt * (digger.haste > 0.15 ? 9 : 1.2)) add(digger.inHouse(-1.05, 3.05, -1.7), this.puffs > 0 ? 0.36 : 0.13);
    if (random() < dt * (dumper.engine > 1.5 ? 9 : 1.2)) add(dumper.pipe, dumper.engine > 1.5 ? 0.26 : 0.09);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { digger, dumper, mixer, camera } = this;
    return [
      this.box('digger', digger.place.clone().lerp(digger.pin('bucket').setY(0), 0.30), digger.tall, 6.4, camera, width, height),
      this.box('dumptruck', dumper.place.clone(), dumper.tall, 3.6, camera, width, height),
      this.box('mixer', mixer.place.clone(), mixer.tall, 2.0, camera, width, height),
    ];
  }
}
