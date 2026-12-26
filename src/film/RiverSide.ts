import { Color, DirectionalLight, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, wait, type Script } from '../core/script';
import { Bear } from './Bear';
import { Boat } from './Boat';
import { Bunny } from './Bunny';
import { Film, RAD } from './Film';
import { lightOf, models, picture } from './files';
import { Plate } from './Plate';
import { EASTWARDS, RIVER, spot, unseen, viaduct } from './river';
import { Scooter } from './Scooter';
import type { Sounds } from './Shot';
import { Smoke } from './Smoke';
import { Train } from './Train';
import { Wake } from './Wake';

const { atan2, hypot, max, min, random } = Math;
/** Where the bunny stands on the boat: in front of the mast. */
const DECK = new Vector3(0.12, 0.575, 1.42);

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly smokeA: Texture;
  readonly smokeB: Texture;
  readonly train: GLTF;
  readonly boat: GLTF;
  readonly scooter: GLTF;
  readonly bear: GLTF;
  readonly bunny: GLTF;
}

/** The second page of the bus book: choo, choo! A train goes over the bridge. */
export class RiverSide extends Film {
  private readonly train: Train;
  private readonly boat: Boat;
  private readonly wake: Wake;
  private readonly bunny: Bunny;
  private readonly scooter: Scooter;
  private readonly bear: Bear;
  private readonly steam: Smoke;
  private readonly sun = new DirectionalLight('#ffffff', 10);
  private home = { train: 3.4, boat: { at: new Vector3(), yaw: 0 }, bear: { at: new Vector3(), yaw: 0 } };

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<RiverSide> {
    const [plate, water, around, smokeA, smokeB, train, boat, scooter, bear, bunny] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), picture(at('cast/smoke-a.webp')), picture(at('cast/smoke-b.webp')),
      models.loadAsync(at('cast/train.glb')), models.loadAsync(at('cast/boat.glb')), models.loadAsync(at('cast/scooter.glb')), models.loadAsync(at('cast/bear.glb')), models.loadAsync(at('cast/bunny.glb')),
    ]);
    const film = new RiverSide(renderer, { plate, water, around, smokeA, smokeB, train, boat, scooter, bear, bunny }, sounds);
    await film.warmUp([plate, water, smokeA, smokeB]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, RIVER.eye, { yaw: [0, 0.5], top: 22.5, bottom: -18.5, across: [58, 33] }, { exposure: 0.98, contrast: 1.12 });
    this.camera.far = 260;
    this.level = RIVER.water;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: RIVER.plate, water: files.water, ripples: 0.10, eye: RIVER.eye.y - RIVER.water }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.90, 0.76);
    this.shadowed(this.sun, spot(2, 11, 1), { left: -13, right: 13, bottom: -9, top: 11 }, 3072);
    this.sun.shadow.camera.far = 120;
    this.sun.shadow.radius = 2;
    this.sun.shadow.normalBias = 0.016;
    this.sun.position.copy(RIVER.sun).multiplyScalar(60).add(this.sun.target.position);

    this.train = new Train(files.train, (along) => viaduct(along), EASTWARDS);
    this.boat = new Boat(files.boat);
    this.wake = new Wake(RIVER.water, new Color(1.5, 1.6, 1.6), 1.05);
    this.bunny = new Bunny(files.bunny);
    this.bunny.carries = false;
    this.scooter = new Scooter(files.scooter);
    this.bear = new Bear(files.bear, this.scooter);
    this.steam = new Smoke(files.smokeA, files.smokeB, { sun: RIVER.sun, sunlight: new Color(5.6, 5.1, 4.4), sky: new Color(0.72, 0.86, 1.10), ground: new Color(0.42, 0.40, 0.32), fire: new Vector3(0, -900, 0), firelight: new Color(0, 0, 0) }, { value: new Color(0.62, 0.66, 0.74) }, { value: 4000 }, 220);
    this.steam.wind = new Vector3(-1.5, 0.5, -1.1);
    this.steam.floor = -60;
    this.steam.mesh.layers.set(1);
    this.steam.mesh.renderOrder = 5;

    const hidden = unseen();
    this.shades.push(...(hidden.children as Mesh[]), this.wake.mesh);
    this.near.add(this.sun, this.sun.target, hidden, this.train.root, this.boat.root, this.wake.mesh, this.bunny.root, this.scooter.root, this.steam.mesh);
    const quay = new Mesh(new PlaneGeometry(60, 14), new ShadowMaterial({ color: new Color(0.020, 0.022, 0.034), opacity: 0.70, depthWrite: false }));
    quay.rotation.x = -Math.PI / 2;
    quay.position.set(0, 0.004, -(RIVER.edge - 7));
    quay.receiveShadow = true;
    quay.renderOrder = -2;
    this.near.add(quay);
    this.shades.push(quay);
    for (const front of [true, false]) this.touch(() => this.scooter.sole(front), 0.07, 0.17, 1.2);
    this.touch(() => ({ at: this.scooter.place, yaw: this.scooter.facing, up: 0 }), 0.24, 0.72, 0.75);
    this.train.onBeat = (strong) => { if (this.train.speed > 0.2 && this.train.speed < 9) this.sounds('spray', { volume: 0.10 + 0.16 * strong, rate: 0.62, length: 0.22 }); };
    this.place();
  }

  protected place(): void {
    const { train, boat, scooter, isPortrait } = this;
    this.home = isPortrait
      ? { train: 1.2, boat: { at: spot(1.9, 20.5), yaw: 1.42 }, bear: { at: spot(-0.55, 5.85), yaw: 1.02 } }
      : { train: 3.4, boat: { at: spot(4.7, 17.6), yaw: 1.42 }, bear: { at: spot(-2.55, 5.75), yaw: 1.05 } };
    train.stand(this.home.train);
    boat.stand(this.home.boat.at, this.home.boat.yaw);
    scooter.park(this.home.bear.at, this.home.bear.yaw);
    this.bunny.stand(0, 0, 0, 0);
    this.settle();
  }

  protected watch(at: Vector3): void {
    this.bear.watch(at);
    this.bunny.watch(at);
  }

  protected settle(): void {
    this.watch(this.eye);
    this.bear.show({ smile: 0.5, open: 0, wide: 0 });
    this.bunny.show({ smile: 0.4, open: 0, wide: 0, ears: 1 });
  }

  protected greets(id: string): { readonly id: 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'bear') return { id: 'wave', script: this.bear.wave('R', 1.1) };
    if (id === 'boat') return { id: 'wave', script: this.bunny.wave('L', 1.2) };
    return { id: 'hello', script: this.puff() };
  }

  private *puff(): Script {
    this.blow(5, 0.7);
    yield* wait(1);
  }

  /** Steam from its whistle, or from its cylinders, low down on both sides. */
  private blow(many: number, strong: number, low = false): void {
    for (let i = 0; i < many; i += 1) {
      const at = low ? this.train.spot(-1.35, 0.9, 8.2 + random() * 1.3) : this.train.spot(-0.2, 3.95, 7.6);
      const speed = low ? new Vector3((random() - 0.3) * 1.6, 0.6 + random() * 0.7, 2.2 + random() * 1.6).multiplyScalar(strong) : new Vector3((random() - 0.5) * 0.8, 5.5 + random() * 2.5, (random() - 0.5) * 0.8).multiplyScalar(strong);
      this.steam.add({ at, speed, from: 0.25, to: low ? 2.2 + random() : 1.5 + random() * 0.8, life: 1.4 + random() * 1.2, dense: low ? 0.55 : 0.8, drag: 1.9, rises: 0.7 });
    }
  }

  protected override isSolo(id: string): boolean {
    return id === 'train';
  }

  protected does(id: string): Script | null {
    return id === 'train' ? this.trainDoes() : id === 'boat' ? this.boatDoes() : id === 'bear' ? this.bearDoes() : null;
  }

  /** The camera keeps somebody in the picture. */
  private *follow(at: () => Vector3, fov: number, eager: number, most: number, lift = 0): Script {
    for (;;) {
      const way = at().sub(this.eye);
      const flat = hypot(way.x, way.z);
      const wide = this.isPortrait ? fov * 1.45 : fov;
      this.aim = { yaw: max(-most, min(most, atan2(way.x, -way.z) / RAD)), pitch: atan2(way.y, flat) / RAD + lift * wide, fov: min(wide, this.rest.fov), eager };
      yield;
    }
  }

  // --- the train ----------------------------------------------------------------------------------------

  /** Choo, choo! It pulls away, its wheels slip, its coaches go past one after the other, and a while later it comes over the bridge again. */
  private *trainDoes(): Script {
    const { train, bear, bunny, home } = this;
    const nose = (): Vector3 => train.spot(0, 1.4, 6);
    this.sounds('train', { volume: 0.95 });
    const looks = (function* (self: RiverSide): Script { for (;;) { self.watch(nose()); yield; } })(this);
    bear.show({ smile: 1, open: 0.7, wide: 0.6 });
    bunny.show({ smile: 1, open: 0.6, ears: 1.1 });
    // Two long whistles.
    const whistle = (seconds: number): Script => (function* (self: RiverSide): Script { for (let t = 0; t < seconds; t += yield) self.blow(random() < 0.45 ? 1 : 0, 1.1); })(this);
    yield* during(all(whistle(0.55), after(0.85, whistle(0.8))), this.follow(() => train.spot(0, 1.7, 3.2), 19, 1.5, 24), looks);
    // Steam hisses out of its cylinders, and before its wheels grip they turn on the spot.
    this.sounds('sizzle', { volume: 0.4, length: 1.2, rate: 0.8 });
    train.slips = 5.5;
    const away = 37 + train.length - 11;
    const cocks = (function* (self: RiverSide): Script { for (let t = 0; t < 3.2; t += yield) self.blow(random() < 0.4 ? 1 : 0, 1, true); })(this);
    yield* during(
      train.run(away, { pace: 19, speedsUp: 2.9, brakes: 3, stops: false }),
      all(cocks, after(0.6, bear.wave('R', 2.6)), after(1.1, bunny.wave('L', 2.4))),
      (function* (self: RiverSide): Script {
        yield* during(wait(2.1), self.follow(() => train.spot(0, 1.3, 2.4), 14, 1.3, 26));
        yield* during(wait(2.6), self.follow(() => train.spot(0, 1.8, 0), 34, 0.9, 20, 0.04));
        self.aim = null;
      })(this),
      looks,
    );
    this.aim = null;
    // Once round the hills. It is heard before it is seen.
    train.at = -47;
    train.speed = 15.5;
    this.sounds('train', { volume: 0.5, delay: 0.1 });
    bear.show({ open: 0.3, wide: 0.2 });
    yield* during(train.run(home.train, { pace: 15.5, speedsUp: 1, brakes: 2.25 }), looks, after(1.2, all(bear.wave('R', 2.4), bunny.wave('L', 2.4))));
    train.stand(home.train);
    this.sounds('sizzle', { volume: 0.35, length: 0.9, rate: 0.7 });
    this.blow(9, 0.8, true);
    yield* wait(0.5);
    this.settle();
    yield* wait(0.4);
  }

  // --- the boat -----------------------------------------------------------------------------------------

  /** Ahoy! A gust fills its sails, and it goes round in a wide bend. When the wind is on its other side, the sails swing over. */
  private *boatDoes(): Script {
    const { boat, bunny, home, bear } = this;
    this.sounds('sailboat', { volume: 0.9 });
    this.sounds('bunny-hello', { volume: 0.55, delay: 0.6 });
    bunny.show({ smile: 1, open: 0.9, ears: 1.1 });
    bunny.watch(this.eye);
    boat.gust = 2.2;
    const from = home.boat.at;
    const [x, d] = [from.x, -from.z];
    const course = this.isPortrait
      ? [from, spot(x + 3.2, d - 0.3), spot(x + 6.2, d + 1.6), spot(x + 3.6, d + 4.0), spot(x - 2.6, d + 3.9), spot(x - 6.6, d + 2.2), spot(x - 4.4, d + 0.2), from]
      : [from, spot(x + 5.0, d - 0.9), spot(x + 9.4, d + 1.2), spot(x + 6.0, d + 4.6), spot(x - 3.0, d + 4.9), spot(x - 10.5, d + 3.2), spot(x - 9.0, d + 0.4), spot(x - 4.5, d - 0.3), from];
    yield* during(
      boat.sail(course, 4.3),
      all(bunny.wave('L', 2.2), after(0.6, bunny.wave('R', 1.6))),
      after(0.9, during(wait(4.6), this.follow(() => boat.at(0, 2.2, 0.5), 23, 0.9, 24))),
      after(5.6, () => { this.aim = null; }),
      after(1.0, () => bear.watch(boat.at(0, 1, 0))),
      after(6.5, bunny.wave('L', 1.8)),
    );
    this.aim = null;
    this.settle();
    yield* wait(0.3);
  }

  // --- the bear -----------------------------------------------------------------------------------------

  /** Ring, ring! Its foot comes up, and away it goes along the quay, round, right past us, and back. */
  private *bearDoes(): Script {
    const { bear, scooter, home } = this;
    this.sounds('scooter', { volume: 0.9 });
    bear.show({ smile: 1, open: 0.8, wide: 0.3 });
    bear.watch(this.eye);
    bear.bounce();
    scooter.flash();
    const from = home.bear.at;
    this.closer(from, -0.05, 1.95, 0.0016, 1.6, 21);
    yield* wait(0.55);
    scooter.flash();
    yield* bear.wave('R', 0.8);
    bear.show({ open: 0.25 });
    this.aim = null;
    const [x, d] = [from.x, -from.z];
    const way = new Vector3(Math.sin(home.bear.yaw), 0, Math.cos(home.bear.yaw));
    const on = (s: number): Vector3 => from.clone().addScaledVector(way, s);
    const road = this.isPortrait
      ? [from, on(0.9), spot(x + 2.0, d - 0.75), spot(2.6, 5.5), spot(3.5, 4.9), spot(3.3, 3.85), spot(2.3, 3.25), spot(0.6, 3.15), spot(-1.8, 3.2), spot(-3.1, 3.75), spot(-3.6, 4.9), spot(-3.0, 6.1), on(-1.0), from]
      : [from, on(1.1), spot(x + 2.8, d - 0.95), spot(2.9, 5.8), spot(4.3, 5.85), spot(5.0, 5.0), spot(4.5, 4.0), spot(3.2, 3.35), spot(1.2, 3.1), spot(-1.4, 3.05), spot(-3.4, 3.25), spot(-4.8, 3.95), spot(-5.2, 5.05), spot(-4.8, 6.15), on(-1.15), from];
    const ahead = (function* (): Script { for (;;) { bear.watch(scooter.root.localToWorld(new Vector3(-6 * scooter.tilt, 1.35, 5))); yield; } })();
    yield* during(
      scooter.ride(road, { pace: 6.6, speedsUp: 3.0, brakes: 3.4 }),
      ahead,
      after(0.7, during(wait(6.2), this.follow(() => scooter.root.localToWorld(new Vector3(0, 1.45, 0.9)), this.rest.fov, this.isPortrait ? 3.6 : 2.2, 26, 0.05))),
      after(7.2, () => { this.aim = null; }),
      after(4.3, bear.wave('R', 0.9)),
    );
    scooter.park(from, home.bear.yaw);
    this.settle();
    bear.show({ smile: 1, open: 0.4 });
    yield* wait(0.7);
    this.settle();
  }

  protected live(dt: number, time: number): void {
    const { train, boat, wake, bunny, scooter, bear, steam } = this;
    boat.update(dt, time, RIVER.water);
    boat.root.updateMatrixWorld(true);
    bunny.carry(boat.at(DECK.x, DECK.y, DECK.z), boat.facing + 0.25);
    bunny.update(dt, time);
    wake.update(time, boat.at(0, 0, -1.4), boat.facing, min(1, boat.speed / 3.2));
    scooter.update(dt, time);
    bear.update(dt, time);
    train.update(dt, steam);
    steam.update(dt, this.camera);
    // Four hundred tonnes on an old bridge are felt on the quay.
    this.shake = min(0.10, train.speed * 0.006);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { train, boat, scooter, camera } = this;
    return [
      this.box('train', train.root.localToWorld(viaduct(train.at)), train.tall, 24, camera, width, height),
      this.box('boat', boat.place.clone(), boat.tall, 7.4, camera, width, height),
      this.box('bear', scooter.place.clone(), scooter.tall, 1.5, camera, width, height),
    ];
  }
}
