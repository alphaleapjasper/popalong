import { Color, DirectionalLight, Group, Mesh, PlaneGeometry, Quaternion, ShadowMaterial, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { clamp, ease } from '../core/spring';
import { FIELD, fence, spot } from './airfield';
import { Balloon } from './Balloon';
import { Bear } from './Bear';
import { Biplane } from './Biplane';
import { Bunny } from './Bunny';
import { Bus } from './Bus';
import { Dust } from './Dust';
import { Film, RAD } from './Film';
import { lightOf, models, picture } from './files';
import { Plate } from './Plate';
import type { Sounds } from './Shot';
import { Smoke } from './Smoke';
import { Windsock } from './Windsock';

const { atan2, cos, exp, hypot, max, min, PI, random, sin } = Math;
const X = new Vector3(1, 0, 0);
/** How much larger the bunny in front of us is than at the bus stop, the one in the basket, and the one on the bus. */
const [GROWN, FLIES, RIDES] = [1.62, 2.3, 1.38];
/** Upstairs in the bus, at the window behind the first seat. */
const WINDOW = [0.78, 2.97, 2.75] as const;
/** Under the roof of a bus there is no room for ears like these. */
const LOW = -0.6;

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly smokeA: Texture;
  readonly smokeB: Texture;
  readonly bus: GLTF;
  readonly biplane: GLTF;
  readonly basket: GLTF;
  readonly bear: GLTF;
  readonly bunny: GLTF;
  readonly suitcase: GLTF;
}

interface Place { readonly at: Vector3; readonly yaw: number }
/** Where everybody is: in a wide picture, and in a tall one. */
interface Home { readonly bus: Place; readonly plane: Place; readonly balloon: Vector3; readonly bunny: Place }
const WIDE: Home = { bus: { at: spot(-3.6, 15.5), yaw: -56 * RAD }, plane: { at: spot(9.4, 27), yaw: 22 * RAD }, balloon: spot(8.5, 84, 3.0), bunny: { at: spot(0.75, 5.75), yaw: -10 * RAD } };
const TALL: Home = { bus: { at: spot(-1.9, 16.7), yaw: -53 * RAD }, plane: { at: spot(8.2, 34), yaw: 12 * RAD }, balloon: spot(-1.5, 88, 19), bunny: { at: spot(0.95, 5.9), yaw: -8 * RAD } };

const ahead = (yaw: number, far: number): Vector3 => new Vector3(sin(yaw) * far, 0, cos(yaw) * far);

/** The last page of the bus book: up goes the plane, and bye-bye, big red bus! */
export class Goodbye extends Film {
  private readonly bus: Bus;
  private readonly plane: Biplane;
  private readonly balloon: Balloon;
  private readonly sock = new Windsock(5.6);
  private readonly driver: Bear;
  private readonly pilot: Bear;
  /** One says goodbye, one waves from the bus, right at the front upstairs, and one flies away in the basket. */
  private readonly bunny: Bunny;
  private readonly rider: Bunny;
  private readonly flier: Bunny;
  private readonly stands = new Group();
  private readonly rides = new Group();
  private readonly dust: Smoke;
  private readonly crumbs = new Dust(9.81, 1200, new Color(0.40, 0.27, 0.15), 0.6);
  private readonly sun = new DirectionalLight('#ffffff', 15);
  private home: Home = WIDE;
  private puffs = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Goodbye> {
    const [plate, water, around, smokeA, smokeB, bus, biplane, basket, bear, bunny, suitcase] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), picture(at('cast/smoke-a.webp')), picture(at('cast/smoke-b.webp')),
      models.loadAsync(at('cast/bus.glb')), models.loadAsync(at('biplane.glb')), models.loadAsync(at('basket.glb')), models.loadAsync(at('cast/bear.glb')), models.loadAsync(at('cast/bunny.glb')), models.loadAsync(at('cast/suitcase.glb')),
    ]);
    const film = new Goodbye(renderer, { plate, water, around, smokeA, smokeB, bus, biplane, basket, bear, bunny, suitcase }, sounds);
    await film.warmUp([plate, water, smokeA, smokeB]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, FIELD.eye, { yaw: [0.5, 1.6], top: 23, bottom: -15.5, across: [61, 33], lift: 5 }, { exposure: 1.0, contrast: 1.12 });
    this.camera.far = 420;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: FIELD.plate, water: files.water, eye: FIELD.eye.y }, this.mirror.texture);
    // It has not rained here for days.
    this.hasWater = false;
    this.sun.color.setRGB(1, 0.62, 0.34);
    // The sun is so low that shadows are eight times as long as whoever throws them. The box is wide enough for the bus, the plane and the strip.
    this.shadowed(this.sun, spot(6, 24, 2), { left: -34, right: 30, bottom: -7, top: 9 }, 4096);
    this.sun.shadow.camera.far = 190;
    this.sun.shadow.radius = 2.2;
    this.sun.shadow.normalBias = 0.03;
    this.sun.position.copy(FIELD.sun).multiplyScalar(95).add(this.sun.target.position);

    const again = <T extends GLTF>(file: T): GLTF => ({ ...file, scene: clone(file.scene) as Group });
    const [second, third, other] = [again(files.bunny), again(files.bunny), again(files.bear)];
    this.bus = new Bus(files.bus);
    this.plane = new Biplane(files.biplane, new Color(2.6, 1.55, 0.80));
    this.balloon = new Balloon(files.basket, FIELD.sun, new Color(9.5, 5.7, 2.85));
    this.driver = new Bear(files.bear, this.cab(), 'hard hat');
    this.pilot = new Bear(other, this.cockpit());
    const load = files.suitcase.scene;
    load.traverse((o) => { if (o instanceof Mesh) o.castShadow = o.receiveShadow = true; });
    load.rotation.y = PI / 2 - 0.30;
    [this.bunny, this.rider, this.flier] = [new Bunny(files.bunny, load), new Bunny(second), new Bunny(third)];
    this.rider.carries = this.flier.carries = false;
    this.stands.scale.setScalar(GROWN);
    this.stands.add(this.bunny.root);
    this.rides.scale.setScalar(RIDES);
    this.rides.add(this.rider.root);
    const basket = new Group();
    basket.scale.setScalar(FLIES);
    basket.position.set(0, 0.62, 0.22);
    basket.add(this.flier.root);
    this.balloon.hold(basket);

    const [none, haze, far] = [new Vector3(0, -900, 0), { value: new Color(0.60, 0.42, 0.36) }, { value: 2300 }];
    this.dust = new Smoke(files.smokeA, files.smokeB, { sun: FIELD.sun, sunlight: new Color(1.55, 0.90, 0.42), sky: new Color(0.20, 0.19, 0.20), ground: new Color(0.13, 0.095, 0.06), fire: none, firelight: new Color(0, 0, 0) }, haze, far, 190);
    this.dust.wind = new Vector3(0.9, 0.05, 0.1);
    this.dust.mesh.renderOrder = 5;
    this.sock.root.position.copy(spot(24, 50));

    const hidden = fence();
    this.shades.push(...(hidden.children as Mesh[]));
    this.near.add(this.sun, this.sun.target, hidden, this.bus.root, this.plane.root, this.balloon.root, this.sock.root, this.stands, this.rides, this.dust.mesh, this.crumbs.points);
    this.floors();
    this.place();
  }

  /** The driver sits behind the engine, on the side away from the door. */
  private cab(): ConstructorParameters<typeof Bear>[1] {
    const { bus } = this;
    const at = new Vector3(-0.62, 1.50, 2.62);
    return { root: bus.root, sprung: bus.body, seat: at, get speed() { return bus.speed; }, get facing() { return bus.facing; }, tilt: 0, pushes: bus.pushes, grip: (side: number) => at.clone().add(new Vector3(0.16 * side, 0.26, 0.40)), bar: new Quaternion().setFromAxisAngle(X, -0.5) };
  }

  private cockpit(): ConstructorParameters<typeof Bear>[1] {
    const { plane } = this;
    const at = new Vector3(0, 1.66, -1.16);
    return { root: plane.root, sprung: plane.body, seat: at, get speed() { return plane.speed + 5 * plane.power; }, get facing() { return plane.facing; }, get tilt() { return plane.tilt * 0.3; }, pushes: plane.pushes, grip: (side: number) => at.clone().add(new Vector3(0.10 * side, 0.20, 0.36)), bar: new Quaternion().setFromAxisAngle(X, -0.4) };
  }

  /** The ground is only in the picture. Shadows fall on it all the same. */
  private floors(): void {
    const ground = new Mesh(new PlaneGeometry(150, 130), new ShadowMaterial({ color: new Color(0.020, 0.018, 0.026), opacity: 0.66, depthWrite: false }));
    ground.rotation.x = -PI / 2;
    ground.position.copy(spot(10, 60, 0.004));
    ground.receiveShadow = true;
    ground.renderOrder = -2;
    this.near.add(ground);
    this.shades.push(ground);
    const { bus, plane, bunny, stands } = this;
    for (const [x, z, wide, long] of [[0, 0.3, 2.5, 7.8], [0.95, 3.41, 0.42, 0.62], [-0.95, 3.41, 0.42, 0.62], [0.88, -1.74, 0.62, 0.62], [-0.88, -1.74, 0.62, 0.62]] as const) this.touch(() => ({ at: bus.root.localToWorld(new Vector3(x, 0, z)), yaw: bus.facing, up: 0 }), wide, long, wide > 2 ? 0.95 : 1.1);
    const under = (x: number, z: number, wide: number, long: number, dark: number): void => this.touch(() => ({ at: plane.place.clone().add(new Vector3(x, 0, z).applyAxisAngle(new Vector3(0, 1, 0), plane.facing)), yaw: plane.facing, up: plane.place.y * 0.35 }), wide, long, dark);
    under(0, -1.0, 1.1, 4.6, 0.55);
    for (const x of [0.86, -0.86]) under(x, 0, 0.24, 0.46, 1.1);
    for (const side of ['L', 'R'] as const) this.touch(() => { const sole = bunny.sole(side); return { ...sole, at: stands.localToWorld(sole.at), up: sole.up * GROWN }; }, 0.075 * GROWN, 0.19 * GROWN, 1);
  }

  protected place(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { bus, plane, balloon, bunny, home } = this;
    bus.stand(home.bus.at.x, 0, home.bus.at.z, home.bus.yaw);
    plane.stand(home.plane.at, home.plane.yaw);
    balloon.stand(home.balloon);
    this.turnBack();
    bunny.stand(home.bunny.at.x / GROWN, 0, home.bunny.at.z / GROWN, home.bunny.yaw);
    this.rider.stand(0, 0, 0, 0);
    this.flier.stand(0, 0, 0, 0);
    this.settle();
  }

  /** Whoever is in the basket always looks our way. */
  private turnBack(): void {
    const { balloon, eye } = this;
    const way = atan2(eye.x - balloon.place.x, eye.z - balloon.place.z);
    this.flier.carry(new Vector3(), way - balloon.root.rotation.y);
  }

  protected watch(at: Vector3): void {
    for (const who of [this.bunny, this.driver, this.pilot, this.rider, this.flier]) who.watch(at);
  }

  protected settle(): void {
    this.watch(this.eye);
    this.bunny.show({ smile: 0.45, open: 0, wide: 0, ears: 1 });
    this.rider.show({ smile: 0.6, open: 0.2, wide: 0, ears: LOW });
    this.flier.show({ smile: 0.6, open: 0.2, wide: 0, ears: 1 });
    this.driver.show({ smile: 0.5, open: 0, wide: 0 });
    this.pilot.show({ smile: 0.6, open: 0, wide: 0 });
  }

  protected greets(id: string): { readonly id: 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'bunny') return { id: 'wave', script: this.bunny.wave('L', 1.1) };
    if (id === 'plane') return { id: 'wave', script: this.pilot.wave('L', 1.3) };
    if (id === 'balloon') return { id: 'wave', script: all(this.flier.wave('L', 1.5), this.puff(0.5)) };
    return { id: 'wave', script: all(this.rider.wave('L', 1.4), after(0.3, this.rider.wave('R', 1.1))) };
  }

  protected override isSolo(id: string): boolean {
    return id === 'plane' || id === 'bus';
  }

  protected does(id: string): Script | null {
    return id === 'plane' ? this.flies() : id === 'balloon' ? this.rises() : id === 'bus' ? this.leaves() : id === 'bunny' ? this.waves() : null;
  }

  /** The camera keeps something in the picture. `near` is how far away it is when it needs an angle of `fov`; what is further away gets less, down to `least`. `leads` is how much it looks ahead of something fast, so that it does not trail behind it. */
  private *follow(at: () => Vector3, fov: number, eager: number, { near = 0, least = 0, lift = 0, most = 58, leads = 0 } = {}): Script {
    for (let [was, turns, dt] = [NaN, 0, 0]; ; ) {
      const way = at().sub(this.eye);
      const flat = hypot(way.x, way.z);
      const need = near ? clamp((near * fov) / flat, least, fov) : fov;
      const wide = min(this.isPortrait ? need * 1.35 : need, this.rest.fov * 1.06);
      const pitch = max(-14 + wide / 2, min(atan2(way.y, flat) / RAD + lift * wide, FIELD.plate.top - 1.5 - wide / 2));
      const yaw = atan2(way.x, -way.z) / RAD;
      if (dt > 0) turns = ease(turns, clamp((yaw - was) / dt, -60, 60), 6, dt);
      was = yaw;
      this.aim = { yaw: clamp(yaw + (turns * leads * 1.12) / eager, -most, most), pitch, fov: wide, eager };
      dt = yield;
    }
  }

  /** Everybody looks at something that moves. */
  private *stare(at: () => Vector3, ...who: readonly { watch(at: Vector3): void }[]): Script {
    for (;;) { const now = at(); for (const one of who) one.watch(now); yield; }
  }

  // --- the plane --------------------------------------------------------------------------------------------

  /** Zoom! It swings round, races down the strip, climbs into the evening, comes past to rock its wings at the bus, and lands again. */
  private *flies(): Script {
    const { plane, pilot, bunny, rider, driver, home, sock } = this;
    const { at, yaw } = home.plane;
    const motor = (loud: () => number): Script => every(1.9, (i) => this.sounds('plane', { volume: i ? loud() : 0.95 }));
    const near = (): number => clamp(16 / plane.place.distanceTo(this.eye), 0.16, 0.8);
    pilot.show({ smile: 1, open: 0.6, wide: 0.2 });
    pilot.watch(plane.on(0, 2.2, 20));
    bunny.show({ smile: 1, open: 0.6, wide: 0.4, ears: 1.1 });
    plane.power = 0.7;
    sock.gust = 0.12;
    const looks = this.stare(() => plane.on(0, 1.8, 0), bunny, rider, driver, this.flier);
    yield* during((function* (self: Goodbye): Script {
      yield* during(wait(0.55), pilot.wave('L', 0.4));
      // Round it goes, on one wheel nearly, with its tail swinging out.
      const turn = self.isPortrait ? 10 : 6.4;
      const swing = [18, 44, 72, 100, 124].map((a) => at.clone().add(ahead(yaw + PI / 2, turn)).add(ahead(yaw - PI / 2 + a * RAD, turn)));
      const run = swing[4] as Vector3;
      const strip = new Vector3(0.64, 0, -0.77);
      const along = (far: number, high = 0, aside = 0): Vector3 => run.clone().addScaledVector(strip, far).add(new Vector3(-0.77 * aside, high, -0.64 * aside));
      yield* during(plane.go(swing, { pace: (t) => 3.4 + 3.4 * t, speedsUp: 4.2, brakes: 4 }), self.follow(() => plane.on(0, 1.5, 0), 27, 1.5, { near: 24, least: 18, lift: 0.03 }), self.blast());
      plane.power = 1;
      pilot.show({ open: 0.3 });
      // A tall picture is narrow: there the plane has to stay in the middle of it.
      const leads = self.isPortrait ? 0.85 : 0.3;
      // Down the strip and up into the light, round behind the balloon, and back past us.
      const up = [along(12), along(27), along(33, 0.35), along(46, 3.6), along(60, 8.2), spot(60, 85, 12.2), spot(57, 100, 15.6), spot(46, 112, 18.2), spot(30, 117, 19.6), spot(13, 113, 19.6), spot(0, 101, 18.2), spot(-6, 85, 15.8), spot(-4, 67, 12.8), spot(4, 51, 10.0), spot(16, 39, 8.4), spot(31, 32.5, 9.0), spot(50, 29, 13)];
      yield* during(
        plane.go(up, { pace: (t) => (t < 0.30 ? 27 : t < 0.72 ? 24 : 27), speedsUp: 6.2, brakes: 3 }),
        during(wait(8.6), self.follow(() => plane.on(0, 1.5, 0), 27, 2.2, { near: 27, least: 9.5, lift: 0.02, most: 54, leads })),
        after(8.6, self.follow(() => plane.on(0, 1.5, 3.5), 27, 3.4, { near: 40, least: 14, most: 54, leads })),
        self.blast(),
        (function* (): Script { while (plane.place.z < -57 || plane.place.y < 5 || plane.place.x > 20) yield; self.sounds('whoosh', { volume: 0.55 }); pilot.watch(self.eye); pilot.show({ smile: 1, open: 0.8 }); plane.rocks = 1; self.start('hello', all(self.bunny.wave('L', 1.6), after(0.2, rider.wave('L', 1.5)), after(0.3, rider.wave('R', 1.3)))); yield* wait(2.1); plane.rocks = 0; })(),
      );
      // While it goes round behind us, somebody waves after it.
      self.closer(home.bunny.at, 0.15, 1.75, 0.0012, 2.0, self.isPortrait ? 15 : 25);
      plane.power = 0.25;
      yield* wait(0.65);
      // It comes down out of the light, and rolls home.
      const left = (a: number): Vector3 => new Vector3(cos(a), 0, -sin(a));
      const round = (a: number): Vector3 => at.clone().add(left(yaw).sub(left(a)).multiplyScalar(7));
      const heads = atan2(-strip.x, -strip.z);
      const final = (far: number, high = 0): Vector3 => round(heads).addScaledVector(strip, far).setY(high);
      const land = [final(60, 4.6), final(43, 1.25), final(36, 0.34), final(31, 0.06), final(27), final(14), final(5), round(heads), round(heads + (yaw - heads) * 0.35), round(heads + (yaw - heads) * 0.7), at.clone()];
      plane.speed = 19;
      let down = false;
      yield* during(plane.go(land, { pace: (t) => (t < 0.38 ? 18 : max(0.6, 17 * (1 - (t - 0.38) / 0.62) ** 0.60)), speedsUp: 2, brakes: 6.5, low: true }, true),
        self.follow(() => plane.on(0, 1.5, 0), 27, 2.6, { near: 25, least: 15, lift: 0.02 }),
        (function* (): Script { for (;;) { if (!down && !plane.isUp) { down = true; plane.bump(0.7); self.sounds('bump', { volume: 0.3, rate: 1.2 }); for (const x of [0.86, -0.86]) self.cloud(plane.on(x, 0.05, 0), new Vector3(-2, 0.7, 2), 0.3, 2.0, 0.22, 1.5); } yield; } })());
    })(this), motor(near), looks);
    plane.speed = 0;
    plane.power = 0;
    sock.gust = 0;
    this.aim = null;
    this.watch(this.eye);
    pilot.show({ smile: 1, open: 0.6 });
    yield* pilot.wave('L', 0.6);
    this.settle();
  }

  /** What the propeller blows away: dust and bits of dry grass. */
  private *blast(): Script {
    const { plane } = this;
    for (let t = 0; ; ) {
      t += yield;
      if (t < 0.045 || plane.place.y > 1.2) continue;
      t = 0;
      const back = ahead(plane.facing, -1);
      const from = plane.place.clone().addScaledVector(back, 2.4 + random() * 3).add(new Vector3((random() - 0.5) * 1.8, 0.05, (random() - 0.5) * 1.8));
      this.cloud(from, back.clone().multiplyScalar(5.5), 0.5, 2.6 + random() * 1.4, 0.13, 1.3);
      if (random() < 0.6) this.crumbs.throw(from, back.clone().multiplyScalar(4).setY(1.3), 3, 1.6, 0.012);
    }
  }

  private cloud(at: Vector3, speed: Vector3, from: number, to: number, dense: number, life: number): void {
    this.dust.add({ at: at.clone().setY(max(0.10, at.y)), speed: speed.clone().add(new Vector3((random() - 0.5) * 0.9, 0.35 * random(), (random() - 0.5) * 0.9)), from, to, life: life * (0.7 + random() * 0.6), dense, drag: 1.9, rises: 0.12 });
  }

  // --- the balloon --------------------------------------------------------------------------------------------

  /** The burner roars for a moment. */
  private *puff(seconds: number): Script {
    this.balloon.burner = 1;
    yield* wait(seconds);
    this.balloon.burner = 0;
    yield* wait(0.3);
  }

  /** Up, up! Fire from the burner, and it rises like a lamp into the evening. Then it sinks back slowly. */
  private *rises(): Script {
    const { balloon, flier, home, bunny } = this;
    this.sounds('balloon', { volume: 0.9 });
    flier.show({ smile: 1, open: 0.7, wide: 0.3, ears: 1.1 });
    bunny.show({ smile: 0.9, open: 0.4, wide: 0.4 });
    const middle = (): Vector3 => balloon.place.clone().setY(balloon.place.y + 11.5);
    const looks = this.stare(() => middle().setY(balloon.place.y + 5), bunny, this.rider, this.pilot, this.driver);
    yield* during((function* (self: Goodbye): Script {
      yield* during(self.puff(1.5), self.follow(middle, 25, 1.1));
      // The wind brings it a little closer, too.
      balloon.towards(self.isPortrait ? spot(0, 60, 25) : spot(5.5, 55, 13), 5.6);
      self.start('hello', flier.wave('L', 1.6));
      yield* during(wait(1.3), self.follow(middle, 25, 1.1));
      self.sounds('sizzle', { volume: 0.30, rate: 0.6 });
      yield* during(self.puff(1.1), self.follow(middle, 25, 1.1));
      yield* during(wait(0.7), self.follow(middle, 25, 1.1));
      // Somebody up there has a good view.
      self.start('hello', all(flier.wave('L', 2.9), after(0.4, flier.wave('R', 2.3))));
      yield* during(all(after(0.9, self.puff(0.9)), wait(3.0)), self.follow(() => balloon.on(0, 1.75, 0), 4.1, 2.8, { lift: 0.10 }));
      self.aim = null;
      balloon.towards(home.balloon, 8);
      yield* wait(1.2);
      yield* self.puff(0.45);
      yield* wait(1.8);
    })(this), looks);
    this.settle();
  }

  // --- the bus --------------------------------------------------------------------------------------------------

  /** Beep, beep! It drives away, with somebody waving upstairs, and there it comes again, from the town. */
  private *leaves(): Script {
    const { bus, rider, driver, bunny, home, balloon } = this;
    this.sounds('bus', { volume: 0.9 });
    rider.show({ smile: 1, open: 0.7, wide: 0.2 });
    driver.show({ smile: 1, open: 0.4 });
    bunny.show({ smile: 1, open: 0.7, wide: 0.3, ears: 1.1 });
    bunny.watch(bus.at(0, 2.6, 3));
    const wheels = (wheel: Vector3, speed: number): void => { if (speed > 1.5 && random() < speed * 0.028) this.cloud(wheel, ahead(bus.facing, -0.12 * speed), 0.35, 2.4 + random() * 1.6, 0.13, 1.7); if (speed > 2 && random() < 0.10) this.crumbs.throw(wheel.clone().setY(0.03), ahead(bus.facing, -1.6).setY(1.1), 2, 0.8, 0.014); };
    const looks = this.stare(() => bus.at(0, 2.4, 2), bunny, this.pilot, this.flier);
    yield* during((function* (self: Goodbye): Script {
      yield* during(bus.toot(), self.follow(() => bus.at(0.2, 2.5, 1.5), 26, 1.3));
      bus.signal(1.4);
      self.start('hello', all(rider.wave('L', 3.4), after(0.3, rider.wave('R', 3.0)), after(0.2, bunny.wave('L', 2.6)), after(0.6, driver.wave('L', 1.4))));
      const from = home.bus.at.clone();
      const out = [from, from.clone().add(ahead(home.bus.yaw, 2.2)), spot(-8.4, 12.3), spot(-14, 8.8), spot(-21, 4.9), spot(-30, 0.6)];
      yield* during(bus.drive(out, { pace: 8.2, speedsUp: 2.1, brakes: 3, stops: false }, wheels), after(0.2, self.follow(() => bus.at(0.3, 2.7, 2.6), 27, 1.5, { near: 13.5, least: 17, most: 34 })));
      // Once round by the town. The balloon says goodbye meanwhile.
      balloon.burner = 0.9;
      self.aim = { yaw: self.rest.yaw - 4, pitch: 5.5, fov: self.isPortrait ? 30 : 19, eager: 1.7 };
      bunny.watch(spot(-10, 80, 2));
      self.sounds('bus', { volume: 0.3, delay: 0.45 });
      const back = [spot(-12.8, 97), spot(-11.8, 82), spot(-6, 52), spot(1.6, 34), spot(3.4, 25), spot(2.6, 20.8), ...(self.isPortrait ? [spot(0.9, 18.7)] : [spot(-0.2, 17.8)]), home.bus.at.clone()];
      bus.stand(...(back[0] as Vector3).toArray(), 0.05);
      yield* wait(0.45);
      balloon.burner = 0;
      yield* during(bus.drive(back, { pace: 15.5, speedsUp: 2.5, brakes: 3.1, from: 15 }, wheels), self.follow(() => bus.at(0, 2.1, 1), 29, 1.7, { near: 15.5, least: 9 }), after(3.6, all(rider.wave('L', 1.6), after(0.2, rider.wave('R', 1.4)))));
    })(this), looks);
    this.aim = null;
    this.sounds('sizzle', { volume: 0.18, rate: 1.3, length: 0.35 });
    this.settle();
    yield* wait(0.3);
  }

  // --- the bunny ------------------------------------------------------------------------------------------------

  /** Bye-bye! It waves to everybody, runs a little way after the bus, and comes back. */
  private *waves(): Script {
    const { bunny, bus, rider, driver, home, stands } = this;
    const pat = (at: Vector3): void => { this.sounds('steps', { volume: 0.12, rate: 1.5, length: 0.12 }); this.cloud(stands.localToWorld(at.clone()).setY(0.05), new Vector3(0, 0.1, 0), 0.10, 0.55, 0.16, 0.7); };
    const [here, yaw] = [bunny.place.clone(), home.bunny.yaw];
    this.sounds('bunny-hello', { volume: 0.9 });
    bunny.show({ smile: 1, open: 0.8, ears: 1.1 });
    this.closer(home.bunny.at, 0.02, 2.0, 0.0016, 1.5, this.isPortrait ? 14 : 21);
    yield* bunny.wave('L', 1.3);
    // After it, as far as the path goes. The ones on the bus have seen it.
    bunny.watch(bus.at(0.5, 3, 3));
    this.aim = null;
    const near = spot(-0.75, 8.4).divideScalar(GROWN);
    yield* bunny.travel([near], 0.85, { yaw: atan2(bus.place.x - near.x * GROWN, bus.place.z - near.z * GROWN), lands: pat });
    this.start('hello', all(bus.toot(), after(0.2, rider.wave('L', 1.7)), after(0.4, rider.wave('R', 1.4)), after(0.3, driver.wave('L', 1.3))));
    this.sounds('bus', { volume: 0.6 });
    yield* all(bunny.peer(0.7), after(0.1, bunny.wave('L', 1.5)));
    bunny.show({ smile: 1, open: 0.5 });
    bunny.watch(this.eye);
    yield* bunny.travel([here], 0.9, { yaw, lands: pat });
    this.settle();
    yield* wait(0.25);
  }

  // --- every picture --------------------------------------------------------------------------------------------

  protected live(dt: number, time: number): void {
    const { bus, plane, balloon, sock, bunny, rider, flier, driver, pilot, dust, crumbs } = this;
    bus.update(dt, time);
    plane.update(dt, time);
    balloon.update(dt, time);
    sock.update(dt, time);
    driver.update(dt, time);
    pilot.update(dt, time);
    const seat = bus.at(...WINDOW);
    rider.carry(seat.clone().divideScalar(RIDES), atan2(this.eye.x - seat.x, this.eye.z - seat.z));
    for (const who of [bunny, rider, flier]) who.update(dt, time);
    // Its engine ticks over, and coughs a little.
    this.puffs += dt * (plane.place.y > 1 ? 0 : 5 + 9 * plane.power);
    while (this.puffs > 1) { this.puffs -= 1; dust.add({ at: plane.on(0.44, 0.72, 0.02), speed: ahead(plane.facing, -1.2 - 2.5 * plane.power).add(new Vector3((random() - 0.5) * 0.3, 0.1, (random() - 0.5) * 0.3)), from: 0.07, to: 0.62 + random() * 0.4, life: 0.8 + random() * 0.6, dense: 0.10, drag: 1.6, rises: 0.4 }); }
    dust.update(dt, this.camera);
    crumbs.update(dt, this.dark.film.height);
    this.shake = max(bus.speed > 1 ? 0.10 * (bus.speed / 9) * exp(-bus.place.distanceTo(this.eye) / 7) * 3 : 0, plane.power * 0.22 * exp(-plane.place.distanceTo(this.eye) / 14), this.shake * exp(-4 * dt));
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { bus, plane, balloon, bunny, stands, camera } = this;
    return [
      this.box('plane', plane.place.clone(), plane.tall, 8, camera, width, height),
      this.box('balloon', balloon.place.clone(), balloon.tall, 17, camera, width, height),
      this.box('bus', bus.place.clone(), bus.frame.tall, 6.2, camera, width, height),
      this.box('bunny', stands.localToWorld(bunny.place.clone()), bunny.tall * GROWN, 0.42 * GROWN, camera, width, height),
    ];
  }
}
