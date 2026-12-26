import { Color, DirectionalLight, Group, Mesh, PlaneGeometry, Quaternion, ShadowMaterial, TorusGeometry, TubeGeometry, LineCurve3, MeshStandardMaterial, Vector3, type Object3D, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import { clamp, ease, smoothstep } from '../core/spring';
import { Bear } from './Bear';
import { Bunny } from './Bunny';
import { Copter } from './Copter';
import { Dust } from './Dust';
import { Film, RAD } from './Film';
import { lightOf, models, picture } from './files';
import { FireEngine, FOLDED } from './FireEngine';
import { fireHat, policeCap } from './hats';
import { aimed, Hose, pointing } from './Hose';
import { Leaves } from './Leaves';
import { CLOSE } from './Pip';
import { Plate } from './Plate';
import { PoliceCar } from './PoliceCar';
import { Rainbow } from './Rainbow';
import type { Sounds } from './Shot';
import { Smoke } from './Smoke';
import { houses, inPool, spot, SQUARE } from './square';

const { atan2, cos, exp, floor, hypot, max, min, PI, random, sin } = Math;
const [X, Y] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0)];
/** How much larger the bunnies are here than at the bus stop. Whoever drives has to fit under a roof. */
const [GROWN, DRIVES] = [1.6, 1.38];
/** How fast water leaves the gun, in metres a second. */
const JET = 12.6;
/** From the hook of the winch down to the feet of whoever hangs there. */
const STROP = 1.22;

/** Under the roof of a car there is no room for ears like these. */
const LOW = -0.75;
/** How much of the rainbow is still there when nobody is making one. */
const FAINT = 0.07;

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly smokeA: Texture;
  readonly smokeB: Texture;
  readonly engine: GLTF;
  readonly police: GLTF;
  readonly copter: GLTF;
  readonly bear: GLTF;
  readonly bunny: GLTF;
}

/** Where everybody is: in a wide picture, and in a tall one. */
interface Place { readonly at: Vector3; readonly yaw: number }
interface Home { readonly engine: Place; readonly car: Place; readonly copter: Place; readonly lands: Vector3 }
const WIDE: Home = { engine: { at: spot(0.35, 13.4), yaw: 40 * RAD }, car: { at: spot(-3.7, 9.5), yaw: 27 * RAD }, copter: { at: spot(-7.2, 42, 11.5), yaw: 62 * RAD }, lands: spot(-0.75, 9.3) };
const TALL: Home = { engine: { at: spot(0.3, 17.0), yaw: 22 * RAD }, car: { at: spot(-1.35, 9.6), yaw: 22 * RAD }, copter: { at: spot(-4.6, 44, 17.0), yaw: 56 * RAD }, lands: spot(1.0, 9.7) };

const ahead = (yaw: number, far: number): Vector3 => new Vector3(sin(yaw) * far, 0, cos(yaw) * far);

/** The fourth page of the bus book: nee-naw, nee-naw! The fire engine is on its way. */
export class OnItsWay extends Film {
  private readonly engine: FireEngine;
  private readonly car: PoliceCar;
  private readonly copter: Copter;
  private readonly bear: Bear;
  private readonly pilot: Bear;
  /** One stands in the cage at the water gun, one drives the police car, and one comes down on the winch. */
  private readonly gunner: Bunny;
  private readonly officer: Bunny;
  private readonly jumper: Bunny;
  private readonly seats: readonly [Group, Group, Group];
  private readonly hose: Hose;
  private readonly rainbow: Rainbow;
  private readonly leaves: Leaves;
  private readonly spray = new Dust(9.81, 2600, new Color(0.60, 0.62, 0.64), 0.55);
  private readonly soot: Smoke;
  private readonly steam: Smoke;
  private readonly sun = new DirectionalLight('#ffffff', 10.5);
  private home: Home = WIDE;
  /** How badly the chimney smokes: 1 is badly, and 0 is not at all. */
  private burns = 1;
  private rests = 0;
  private wet = 0;
  /** How far the jumper has stepped out of the door: 0 is inside, and 1 is on the rope. And whether its feet are on the ground. */
  private steps = 0;
  private stands = 0;
  /** Its way home. Nobody has to wait for that: everybody else may do something meanwhile. */
  private homeward: Script | null = null;
  /** How strong the rainbow wants to be: in the last of the rain, and in the water from the gun. */
  private readonly bow = { rain: FAINT, mist: 0 };
  /** Whether the water gun points at the chimney. */
  private isAimed = false;
  /** How far the one in the cage has turned round to us, from 0 to 1, and how far it wants to. */
  private turns = { now: 0, goal: 0 };
  /** The same for the driver of the police car, who leans out of the window. */
  private leans = { now: 0, goal: 0 };
  private readonly puffs = { soot: 0, steam: 0, mist: 0 };

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<OnItsWay> {
    const [plate, water, around, smokeA, smokeB, engine, police, copter, bear, bunny] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), picture(at('cast/smoke-a.webp')), picture(at('cast/smoke-b.webp')),
      models.loadAsync(at('cast/engine.glb')), models.loadAsync(at('cast/police.glb')), models.loadAsync(at('cast/copter.glb')), models.loadAsync(at('cast/bear.glb')), models.loadAsync(at('cast/bunny.glb')),
    ]);
    const film = new OnItsWay(renderer, { plate, water, around, smokeA, smokeB, engine, police, copter, bear, bunny }, sounds);
    await film.warmUp([plate, water, smokeA, smokeB]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, SQUARE.eye, { yaw: [0.5, 0.6], top: 22, bottom: -15, across: [60, 33], lift: 4 }, { exposure: 1.08, contrast: 1.12 });
    this.camera.far = 140;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: SQUARE.plate, water: files.water, beams: 4, eye: SQUARE.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.81, 0.58);
    // The box has to hold the street on the left, where the fire engine comes from, as well as the square.
    this.shadowed(this.sun, spot(-2, 22, 2), { left: -17, right: 17, bottom: -9, top: 13 }, 3072);
    this.sun.shadow.camera.far = 170;
    this.sun.shadow.radius = 2;
    this.sun.shadow.normalBias = 0.02;
    this.sun.position.copy(SQUARE.sun).multiplyScalar(80).add(this.sun.target.position);

    const again = <T extends GLTF>(file: T): GLTF => ({ ...file, scene: clone(file.scene) as Group });
    const [second, third, pilot] = [again(files.bunny), again(files.bunny), again(files.bear)];
    const sunlight = new Color(3.0, 2.4, 1.7);
    this.engine = new FireEngine(files.engine);
    this.car = new PoliceCar(files.police);
    this.copter = new Copter(files.copter, new Color(3.4, 2.9, 2.3));
    this.bear = new Bear(files.bear, this.engine, 'fire helmet');
    this.pilot = new Bear(pilot, this.controls(), 'fire helmet');
    [this.gunner, this.officer, this.jumper] = [new Bunny(files.bunny), new Bunny(second), new Bunny(third)];
    for (const [who, hat, size] of [[this.gunner, fireHat(), 1.28], [this.officer, policeCap(), 1.15], [this.jumper, fireHat(), 1.28]] as const) { hat.scale.setScalar(size); who.wearHat(hat); }
    this.seats = [this.gunner, this.officer, this.jumper].map((who, i) => { const seat = new Group(); seat.scale.setScalar(i === 1 ? DRIVES : GROWN); seat.add(who.root); who.carries = false; return seat; }) as unknown as [Group, Group, Group];
    this.seats[2].add(harness());

    this.hose = new Hose(sunlight, new Color(0.62, 0.66, 0.74), (at, speed) => this.arrives(at, speed));
    this.rainbow = new Rainbow(SQUARE.eye, SQUARE.sun, [6, 33]);
    this.leaves = new Leaves(Array.from({ length: 90 }, () => spot(-7.5 + random() * 15, 3.4 + random() * 13)));
    const [none, haze, far] = [new Vector3(0, -900, 0), { value: new Color(0.34, 0.37, 0.44) }, { value: 900 }];
    // Smoke of burning soot is nearly black. Steam and spray are white.
    this.soot = new Smoke(files.smokeA, files.smokeB, { sun: SQUARE.sun, sunlight: new Color(0.58, 0.45, 0.32), sky: new Color(0.082, 0.085, 0.098), ground: new Color(0.045, 0.038, 0.032), fire: none, firelight: new Color(0, 0, 0) }, haze, far, 90);
    this.steam = new Smoke(files.smokeA, files.smokeB, { sun: SQUARE.sun, sunlight: new Color(2.9, 2.35, 1.75), sky: new Color(0.52, 0.56, 0.66), ground: new Color(0.30, 0.25, 0.19), fire: none, firelight: new Color(0, 0, 0) }, haze, far, 200);
    this.soot.wind = new Vector3(1.5, 0.25, -0.5);
    this.steam.wind = new Vector3(1.0, 0.1, -0.4);
    this.soot.mesh.renderOrder = 5;
    this.steam.mesh.renderOrder = 6;

    const hidden = houses();
    this.shades.push(...(hidden.children as Mesh[]));
    this.near.add(this.sun, this.sun.target, hidden, this.engine.root, this.car.root, this.copter.root, this.copter.rope, ...this.seats, this.hose.mesh, this.rainbow.mesh, this.leaves.mesh, this.spray.points, this.soot.mesh, this.steam.mesh);
    // The puddles only show what is large.
    this.isPicky = true;
    for (const small of [...this.seats, this.leaves.mesh, this.copter.rope]) small.traverse((part) => part.layers.set(CLOSE));
    this.floors();
    this.place();
  }

  /** What the pilot of the helicopter sits on and holds. */
  private controls(): ConstructorParameters<typeof Bear>[1] {
    const { copter } = this;
    const at = new Vector3(-0.34, 1.33, 1.62).sub(new Vector3(0, 2.76, 0));
    return { root: copter.root, sprung: copter.body, seat: at, speed: 0, get facing() { return copter.facing; }, tilt: 0, pushes: { ahead: 0 }, grip: (side: number) => at.clone().add(new Vector3(0.13 * side, 0.22, 0.46)), bar: new Quaternion().setFromAxisAngle(X, -0.5) };
  }

  /** The ground and the front of the houses are only in the picture. Shadows fall on them all the same. */
  private floors(): void {
    const shade = (wide: number, high: number): Mesh => {
      const mesh = new Mesh(new PlaneGeometry(wide, high), new ShadowMaterial({ color: new Color(0.020, 0.020, 0.030), opacity: 0.70, depthWrite: false }));
      mesh.receiveShadow = true;
      mesh.renderOrder = -2;
      this.near.add(mesh);
      this.shades.push(mesh);
      return mesh;
    };
    const ground = shade(60, 80);
    ground.rotation.x = -PI / 2;
    ground.position.copy(spot(0, 33, 0.004));
    shade(30, 11).position.copy(spot(13.2, 33.3, 5.5));
    // Under something this large there is hardly any light, even where the sun does not come from that side.
    const under = (what: { readonly root: Group; readonly facing: number }, x: number, z: number, wide: number, long: number, dark: number): void => this.touch(() => ({ at: what.root.localToWorld(new Vector3(x, 0, z)), yaw: what.facing, up: 0 }), wide, long, dark);
    under(this.engine, 0, 0, 2.4, 8.6, 0.9);
    under(this.car, 0, 0, 1.7, 4.6, 0.95);
    for (const x of [1, -1]) for (const [z, wide] of [[2.86, 0.42], [-2.86, 0.8]] as const) under(this.engine, x * (z > 0 ? 1.03 : 0.86), z, wide, 0.62, 1.1);
    for (const x of [0.735, -0.735]) for (const z of [1.455, -1.205]) under(this.car, x, z, 0.26, 0.40, 1.1);
    this.touch(() => ({ at: this.jumper.root.getWorldPosition(new Vector3()), yaw: 0, up: max(0, this.jumper.root.getWorldPosition(new Vector3()).y) }), 0.36, 0.36, 1);
  }

  protected place(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { engine, car, copter, home } = this;
    engine.stand(home.engine.at.x, 0, home.engine.at.z, home.engine.yaw);
    car.stand(home.car.at.x, 0, home.car.at.z, home.car.yaw);
    copter.stand(home.copter.at, home.copter.yaw);
    engine.gun.pitch = 0.30;
    for (const who of [this.gunner, this.officer, this.jumper]) who.stand(0, 0, 0, 0);
    [this.steps, this.stands, this.isAimed, this.homeward] = [0, 0, false, null];
    [this.bow.rain, this.bow.mist] = [FAINT, 0];
    [this.turns, this.leans] = [{ now: 0, goal: 0 }, { now: 0, goal: 0 }];
    this.settle();
  }

  protected watch(at: Vector3): void {
    for (const who of [this.bear, this.gunner, this.officer]) who.watch(at);
  }

  protected settle(): void {
    this.watch(this.eye);
    this.pilot.watch(this.eye);
    this.bear.show({ smile: 0.5, open: 0, wide: 0 });
    this.gunner.show({ smile: 0.45, open: 0, wide: 0, ears: 1 });
    this.officer.show({ smile: 0.4, open: 0, wide: 0, ears: LOW });
    this.jumper.show({ smile: 0.5, open: 0, wide: 0, ears: 0.5 });
  }

  protected greets(id: string): { readonly id: 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'fire') return { id: 'wave', script: all(this.gunner.wave('L', 1.1), after(0.3, this.bear.wave('L', 1.0))) };
    if (id === 'police') return { id: 'wave', script: this.leansOut(1.1) };
    if (id === 'helicopter' && !this.homeward) return { id: 'hello', script: this.nods() };
    return null;
  }

  /** Out of the window with its head, and it waves. Out there is room for its ears. */
  private *leansOut(seconds: number): Script {
    const { officer, leans } = this;
    leans.goal = 1;
    yield* all(after(0.35, () => officer.show({ ears: 0.75 })), after(0.30, officer.wave('R', seconds)));
    officer.show({ ears: LOW });
    leans.goal = 0;
    yield* wait(0.4);
  }

  /** The helicopter says hello: it drops a little, and comes up again. */
  private *nods(): Script {
    const { copter, home } = this;
    yield* copter.fly([home.copter.at.clone().add(new Vector3(0.6, -0.9, 0.8))], { pace: 1.4, speedsUp: 1.3, brakes: 1.2 });
    yield* copter.fly([home.copter.at.clone()], { pace: 1.4, speedsUp: 1.3, brakes: 1.2 });
  }

  protected override isSolo(id: string): boolean {
    // They all need the same square, one after the other.
    return id === 'fire' || id === 'helicopter' || id === 'police';
  }

  protected override canStart(id: string): boolean {
    return id !== 'helicopter' || !this.homeward;
  }

  protected does(id: string): Script | null {
    this.leans.goal = 0;
    this.officer.show({ ears: LOW });
    return id === 'fire' ? this.rescues() : id === 'helicopter' ? this.winches() : id === 'police' ? this.chases() : null;
  }

  /** The camera keeps something in the picture. `near` is how far away it is when it needs an angle of `fov`; what is further away gets less, down to `least`. */
  private *follow(at: () => Vector3, fov: number, eager: number, { near = 0, least = 0, lift = 0 } = {}): Script {
    for (;;) {
      const way = at().sub(this.eye);
      const flat = hypot(way.x, way.z);
      const need = near ? clamp((near * fov) / flat, least, fov) : fov;
      const wide = min(this.isPortrait ? need * 1.3 : need, this.rest.fov * 1.06);
      // There is no sky above the top of the picture.
      const pitch = min(atan2(way.y, flat) / RAD + lift * wide, SQUARE.plate.top - 1.5 - wide / 2);
      this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch, fov: wide, eager };
      yield;
    }
  }

  /** Everybody looks at something that moves. */
  private *stare(at: () => Vector3, ...who: readonly { watch(at: Vector3): void }[]): Script {
    for (;;) { const now = at(); for (const one of who) one.watch(now); yield; }
  }

  // --- the fire engine ------------------------------------------------------------------------------------

  /** Nee-naw! Off it goes, round the houses and back down the street. Up goes the ladder, and the bunny in the cage puts out the chimney. */
  private *rescues(): Script {
    const { engine, bear, gunner, officer, home, hose, bow } = this;
    const { at } = home.engine;
    const [here, yaw] = [engine.place.clone(), engine.facing];
    const splash = (wheel: Vector3, speed: number): void => this.splash(wheel, speed, 1.5);
    const siren = (loud: number): Script => every(2.2, (i) => { if (i) this.sounds('fire-engine', { volume: loud }); });
    this.burns = max(this.burns, 0.55);
    this.rests = 0;
    engine.siren = true;
    engine.engine = 2.2;
    this.sounds('fire-engine', { volume: 0.95 });
    engine.ring();
    bear.bounce();
    bear.show({ smile: 1, open: 0.6, wide: 0.3 });
    gunner.show({ smile: 1, open: 0.7, wide: 0.4, ears: 0.5 });
    gunner.watch(SQUARE.chimney);
    yield* wait(0.45);

    // Right past us.
    bear.watch(engine.at(0, 1.5, 14));
    const out = [here, here.clone().add(ahead(yaw, 4)), spot(6.8, 6.6), spot(12, 4.0), spot(15.5, 3.2)];
    yield* during(engine.drive(out, { pace: 9.5, speedsUp: 2.9, brakes: 4, stops: false }, splash), siren(0.7), this.stare(() => engine.at(0, 1.6, 2), officer), after(0.5, during(wait(2.0), this.follow(() => engine.at(0, 1.7, 2.5), 36, 1.0))));

    // Behind the houses it is only to be heard. Then it comes out of the street on the left.
    this.sounds('fire-engine', { volume: 0.4 });
    const street = spot(-11.4, 48, 1.5);
    this.aim = { yaw: -11.5, pitch: 2.5, fov: this.isPortrait ? 34 : 24, eager: 1.5 };
    officer.watch(street);
    bear.watch(this.eye);
    gunner.watch(this.eye);
    const back = [spot(-12.4, 56), spot(-11.3, 48), ...(this.isPortrait ? [spot(-8.8, 38), spot(-5.0, 29.0)] : [spot(-8.7, 36), spot(-5.9, 26), spot(-4.1, 20.2)]), at.clone().add(ahead(home.engine.yaw, -4.2)), at.clone()];
    engine.stand(...(back[0] as Vector3).toArray(), 0.1);
    yield* wait(0.35);
    yield* during(engine.drive(back, { pace: 14.5, speedsUp: 3, brakes: 4.3, from: 14 }, splash), siren(0.8), this.stare(() => engine.at(0, 1.6, 2), officer), after(0.2, this.follow(() => engine.at(0, 1.7, 1.5), 33, 1.5, { near: 15, least: 13, lift: 0.02 })));
    engine.engine = 1.6;

    // Its legs come out, and the ladder goes up.
    bear.watch(SQUARE.chimney);
    gunner.watch(SQUARE.chimney);
    gunner.show({ open: 0.3 });
    this.sounds('bump', { volume: 0.4, delay: 0.95, rate: 0.7 });
    const reach = engine.towards(this.perch());
    yield* all(engine.brace(true, 1.0), after(0.4, during(engine.move(reach, 3.1), this.follow(() => engine.inCage(0, 0.4, 0.4).lerp(SQUARE.chimney, 0.25), 33, 1.4, { lift: -0.10 }))));

    // Water!
    const view = SQUARE.chimney.clone().lerp(engine.inCage(0, 0.6, 0.6), 0.5);
    const sees = (fov: number, eager: number): void => { this.aim = { yaw: atan2(view.x, -view.z) / RAD + fov * 0.05, pitch: 21 - fov * 0.11, fov, eager }; };
    sees(this.isPortrait ? 40 : 28, 1.3);
    this.isAimed = true;
    this.wet = 0;
    yield* wait(0.35);
    hose.isOn = true;
    this.sounds('spray', { volume: 0.8 });
    gunner.show({ smile: 0.8, open: 0.8, wide: 0.5, ears: 0.4 });
    yield* during(
      (function* (self: OnItsWay): Script { yield* wait(1.1); while (self.burns > 0) { const dt: number = yield; self.burns = max(0, self.burns - dt / 2.6); } yield* wait(0.9); })(this),
      every(1.3, (i) => { if (i) this.sounds('spray', { volume: 0.6 }); }),
      after(0.8, () => sees(this.isPortrait ? 28 : 18.5, 0.75)),
      after(1.0, () => this.sounds('sizzle', { volume: 0.7 })),
      after(0.7, () => { [bow.rain, bow.mist] = [0.17, 0.52]; }),
    );
    hose.isOn = this.isAimed = false;
    [this.burns, this.rests] = [0, 26];
    yield* wait(0.5);

    // Hooray!
    this.turns.goal = 1;
    gunner.watch(this.eye);
    bear.watch(this.eye);
    gunner.show({ smile: 1, open: 0.9, wide: 0.2, ears: 1.1 });
    bear.show({ smile: 1, open: 0.7, wide: 0 });
    this.closer3(engine.inCage(0, 0.62, 0.4), this.isPortrait ? 7.5 : 5.0, 2.8);
    this.sounds('bunny-hello', { volume: 0.7, delay: 0.2 });
    yield* wait(0.25);
    yield* all(gunner.wave('L', 1.7), after(0.2, gunner.wave('R', 1.4)));
    engine.siren = false;
    [bow.rain, bow.mist] = [FAINT, 0];
    this.aim = null;
    this.turns.goal = 0;
    this.watch(this.eye);
    yield* all(engine.move(FOLDED, 3.2), after(2.6, engine.brace(false, 0.8)), after(0.6, bear.wave('L', 1.2)));
    engine.engine = 1;
    this.settle();
    yield* wait(0.3);
  }

  /** Where the cage has to be for the water to reach the chimney: on the line from the foot of the ladder to it, and a little higher. */
  private perch(): Vector3 {
    const { heel } = this.engine;
    const way = SQUARE.chimney.clone().sub(heel).setY(0);
    const far = way.length();
    return SQUARE.chimney.clone().addScaledVector(way, -10.6 / far).setY(SQUARE.chimney.y + 0.1);
  }

  /** The camera looks at something that is not on the ground. */
  private closer3(at: Vector3, fov: number, eager = 1.6): void {
    const way = at.clone().sub(this.eye);
    this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch: atan2(way.y, hypot(way.x, way.z)) / RAD, fov, eager, soft: 0.0016 };
  }

  /** Water has got somewhere: into the chimney, or on to a roof. */
  private arrives(at: Vector3, speed: Vector3): boolean {
    const top = SQUARE.chimney;
    const [x, z] = [at.x - top.x, at.z - top.z];
    if (hypot(x, z) < 0.62 && at.y < top.y + 0.05) {
      this.wet = 1;
      if (random() < 0.35) this.spray.throw(at.clone().setY(top.y + 0.04), new Vector3(speed.x * 0.10, 1.9, speed.z * 0.10), 4, 2.4, 0.05);
      return true;
    }
    // Some of it runs down its side.
    if (hypot(x, z) < 0.75 && at.y > top.y - 3.4 && random() < 0.5) { if (random() < 0.3) this.spray.throw(at.clone(), new Vector3(speed.x * 0.1, 0.2, 0.9), 3, 1.0, 0.04); return true; }
    return at.y < 9 || at.z < top.z - 6;
  }

  // --- the helicopter ---------------------------------------------------------------------------------------

  /** Chop, chop! It comes in low over the square, and somebody comes down on the winch to say hello. */
  private *winches(): Script {
    const { copter, jumper, pilot, home, gunner, officer } = this;
    const { lands } = home;
    const motor = (loud: () => number): Script => every(1.7, (i) => this.sounds('helicopter', { volume: i ? loud() : 0.8 }));
    const near = (): number => clamp(12 / copter.place.distanceTo(this.eye), 0.25, 0.75);
    // It shows us its side, with the open door. The winch has to be right over the place, not the helicopter.
    const heads = 80 * RAD;
    const off = new Vector3(-1.02, 0, 0.92).applyAxisAngle(Y, heads);
    const over_ = lands.clone().sub(off).setY(6.1);
    jumper.show({ smile: 0.8, open: 0.3, ears: 0.45 });
    pilot.show({ smile: 0.7 });
    [this.steps, this.stands] = [0, 0];
    copter.out = 0.9;
    const comes = [spot(-6.0, 32, 11.4), spot(-4.4, 21.5, 8.6), over_.clone().add(new Vector3(-0.5, 0.5, -2.2)), over_];
    const looks = this.stare(() => copter.on(0, 1, 2), this.bear, gunner, officer);
    yield* during((function* (self: OnItsWay): Script {
      yield* during(copter.fly(comes, { pace: 11.5, speedsUp: 3.6, brakes: 2.7 }, (share) => home.copter.yaw + (15 * RAD - home.copter.yaw) * smoothstep(0, 0.30, share) + (heads - 15 * RAD) * smoothstep(0.55, 0.97, share)), self.follow(() => copter.on(0, 1.0, 0), 40, 1.6, { near: 17, least: 23, lift: -0.06 }));
      // Out of the door, and down.
      jumper.watch(lands.clone().setY(0));
      yield* during(over(0.8, (t) => { self.steps = t; }), self.follow(() => copter.on(-0.6, 0.6, 0.4), 34, 1.6, { lift: -0.05 }));
      const down = copter.winch.y - STROP;
      copter.ground = STROP;
      const from = copter.out;
      yield* during(over(2.6, (t) => { copter.out = from + (down + 0.12 - from) * t; }), self.follow(() => copter.hook.clone().setY(max(0.85, copter.hook.y - 0.75)), 24, 3.0, { lift: 0.05 }));
      // Its feet are on the ground.
      self.sounds('steps', { volume: 0.3, length: 0.15 });
      jumper.show({ smile: 1, open: 0.8, wide: 0.2, ears: 0.6 });
      jumper.watch(self.eye);
      self.closer(lands, -0.12, 1.75, 0.0014, 1.7, self.isPortrait ? 11 : 15);
      yield* over(0.35, (t) => { self.stands = t; });
      self.sounds('bunny-hello', { volume: 0.9 });
      yield* all(jumper.wave('L', 1.7), after(0.5, gunner.wave('L', 1.2)), after(0.8, self.leansOut(1.0)));
      // And up again.
      jumper.show({ open: 0.4 });
      jumper.watch(copter.door);
      yield* wait(0.15);
      const long = copter.out;
      yield* all(over(0.3, (t) => { self.stands = 1 - t; }), during(over(2.5, (t) => { copter.out = long + (0.9 - long) * t; }), self.follow(() => copter.hook.clone().lerp(copter.on(0, 1, 0), 0.30), 34, 1.5)), after(0.25, () => { copter.ground = null; }));
      yield* over(0.7, (t) => { self.steps = 1 - t; });
    })(this), motor(near), looks);
    this.aim = null;
    this.settle();
    // It goes home by itself.
    this.homeward = during((function* (): Script {
      yield* copter.fly([copter.place.clone().add(new Vector3(0.6, 1.4, -2.5)), spot(-1.6, 21, 10.2), spot(-5.4, 33, 12.2), home.copter.at.clone()], { pace: 10, speedsUp: 2.8, brakes: 2.2 }, (share) => (share < 0.70 ? 165 * RAD : home.copter.yaw));
      copter.turn(home.copter.yaw);
      yield* wait(1);
    })(), motor(near));
    this.homeward.next();
    yield* wait(0.2);
  }

  // --- the police car -----------------------------------------------------------------------------------------

  /** Wee-oo! It races out past us, comes round from behind, and slides back into its place. */
  private *chases(): Script {
    const { car, officer, home, bear, gunner } = this;
    const { at, yaw } = home.car;
    const splash = (wheel: Vector3, speed: number): void => this.splash(wheel, speed, 1);
    car.siren = true;
    car.engine = 2.4;
    this.sounds('police-car', { volume: 0.95 });
    officer.show({ smile: 1, open: 0.7, wide: 0.4, ears: LOW });
    officer.watch(car.at(0, 1.1, 12));
    yield* wait(0.3);
    // Its back wheels spin on the wet stones before they grip.
    car.shove(0.02, 0.10);
    const spins = (function* (self: OnItsWay): Script { for (let t = 0; t < 0.8; t += yield) for (const x of [0.735, -0.735]) { const wheel = car.root.localToWorld(new Vector3(x, 0.03, -1.35)); self.spray.throw(wheel, ahead(car.facing, -3.4).add(new Vector3(0, 1.5, 0)), 5, 0.9, 0.03); if (random() < 0.3) self.mist(wheel, ahead(car.facing, -1.6), 0.25, 1.3, 0.11); } })(this);
    const out = [at.clone(), at.clone().add(ahead(yaw, 2.4)), spot(at.x + 3.2, 5.6), spot(at.x + 6.6, 5.0), spot(at.x + 10.8, 4.8), spot(at.x + 16, 3.6)];
    const looks = this.stare(() => car.at(0, 1, 1), bear, gunner);
    yield* during(car.drive(out, { pace: 11, speedsUp: 5.6, brakes: 5, stops: false }, splash), spins, looks, after(0.15, during(wait(1.7), this.follow(() => car.at(0, 0.7, 1), 34, 1.5, { lift: 0.04 }))));

    // Now it is behind us. It comes back on the left.
    const way = new Vector3(sin(16 * RAD), 0, -cos(16 * RAD));
    const [fast, far] = [9.6, PoliceCar.slides(9.6)];
    const start = at.clone().addScaledVector(way, -far);
    const round = [start.clone().add(new Vector3(-4.2, 0, 10.5)), start.clone().addScaledVector(way, -4.6), start];
    car.stand(...(round[0] as Vector3).toArray(), 0.3 + PI);
    this.aim = { yaw: this.isPortrait ? -9 : -19, pitch: this.rest.pitch - 1.5, fov: this.rest.fov * 0.97, eager: 1.9 };
    this.sounds('police-car', { volume: 0.55 });
    const left = car.place;
    for (const who of [bear, gunner]) who.watch(spot(-6, 2, 1));
    yield* wait(0.25);
    yield* during(car.drive(round, { pace: fast, speedsUp: 5, brakes: 5, from: fast, stops: false }, splash), this.stare(() => left.clone().setY(1), bear, gunner));
    officer.show({ open: 1, wide: 0.7 });
    this.sounds('spray', { volume: 0.75, rate: 1.25 });
    yield* during(car.slide(at, yaw, (wheel, speed) => this.skids(wheel, speed, way)), this.stare(() => car.at(0, 1, 0), bear, gunner), after(0.2, this.follow(() => at.clone().setY(0.9), 30, 1.6)));
    this.sounds('bump', { volume: 0.25, rate: 1.4 });
    car.engine = 1;

    officer.show({ smile: 1, open: 0.6, wide: 0 });
    officer.watch(this.eye);
    for (const who of [bear, gunner]) who.watch(this.eye);
    this.closer(at.clone().add(ahead(yaw, 0.6)), -0.25, 2.2, 0.0010, 1.6, this.isPortrait ? 20 : 26);
    this.sounds('bunny-hello', { volume: 0.7, delay: 0.25 });
    yield* wait(0.2);
    yield* all(this.leansOut(1.7), after(0.3, gunner.wave('L', 1.1)), after(1.3, () => { car.siren = false; }));
    this.aim = null;
    this.settle();
    yield* wait(0.3);
  }

  // --- water ----------------------------------------------------------------------------------------------------

  private mist(at: Vector3, speed: Vector3, from: number, to: number, dense: number, life = 1.0): void {
    this.steam.add({ at: at.clone().setY(max(0.12, at.y)), speed: speed.clone().add(new Vector3((random() - 0.5) * 0.8, 0.5 * random(), (random() - 0.5) * 0.8)), from, to, life: life * (0.7 + random() * 0.6), dense, drag: 1.8, rises: 0 });
  }

  /** Everything is wet. Where water stands, wheels throw it up on both sides; from the stones they only lift a little spray. */
  private splash(wheel: Vector3, speed: number, heavy: number): void {
    if (speed < 1.5) return;
    if (inPool(wheel)) {
      if (random() > 0.75) return;
      const side = new Vector3(random() - 0.5, 0, random() - 0.5).normalize().multiplyScalar((0.9 + speed * 0.18) * heavy);
      this.spray.throw(wheel.clone().setY(0.03), side.setY((1.2 + speed * 0.20) * heavy), 7, 0.9, 0.028);
      if (random() < 0.35) this.mist(wheel, side.multiplyScalar(0.4), 0.3, 1.5 * heavy, 0.20);
    } else if (random() < speed * 0.022) {
      this.spray.throw(wheel.clone().setY(0.04), new Vector3((random() - 0.5) * 0.9, 0.7 + speed * 0.05, (random() - 0.5) * 0.9), 3, 0.5, 0.02);
      if (random() < 0.30) this.mist(wheel, new Vector3(), 0.2, 1.1 * heavy, 0.08);
    }
  }

  /** Tyres that slide push the water in front of them. */
  private skids(wheel: Vector3, speed: number, way: Vector3): void {
    if (speed < 0.8 || random() > 0.8) return;
    const from = wheel.clone().setY(0.04);
    this.spray.throw(from, way.clone().multiplyScalar(speed * 0.85).add(new Vector3(0, 0.9 + speed * 0.14, 0)), 6, 1.0, 0.03);
    if (random() < 0.36) this.mist(from, way.clone().multiplyScalar(speed * 0.35), 0.3, 1.8, 0.14, 1.0);
  }

  /** The air that the helicopter rides on comes down on the square, and runs off over the ground. */
  private blows(dt: number): number {
    const { copter, leaves, spray } = this;
    const { place } = copter;
    const strong = 11 * exp(-max(0, place.y - 3) / 5.2);
    if (strong < 0.6) return 0;
    leaves.press(place, strong, 4.2, dt);
    for (let i = floor(dt * strong * 26 + random()); i > 0; i -= 1) {
      const [a, r] = [random() * PI * 2, 1.5 + random() * 6.5];
      const at = new Vector3(place.x + sin(a) * r, 0.03, place.z + cos(a) * r);
      const blown = new Vector3(sin(a), 0, cos(a)).multiplyScalar(strong * 0.8);
      const pool = inPool(at);
      if (pool || random() < 0.2) spray.throw(at, blown.clone().setY(0.35 + random() * 0.4), pool ? 5 : 2, 0.7, 0.016);
      if (random() < (pool ? 0.35 : 0.06)) this.mist(at, blown.multiplyScalar(0.8), 0.4, 2.2, 0.09, 1.3);
    }
    return strong;
  }

  // --- every picture --------------------------------------------------------------------------------------------

  protected live(dt: number, time: number): void {
    const { engine, car, copter, bear, pilot, gunner, officer, jumper, hose, rainbow, leaves, spray, soot, steam, seats } = this;
    if (this.homeward?.next(dt).done) this.homeward = null;
    engine.update(dt, time);
    car.update(dt, time);
    copter.update(dt, time);
    engine.flash(dt, this.eye, this.calm);
    car.flash(dt, this.eye, this.calm);
    this.sweeps();
    bear.update(dt, time);

    const wind = this.blows(dt);
    const gusts = (who: Bunny, at: Vector3, own: Vector3): void => {
      const [x, z] = [at.x - copter.place.x, at.z - copter.place.z];
      const far = max(0.5, hypot(x, z));
      who.gust.set(x / far, 0, z / far).multiplyScalar(wind * 0.045 * exp(-((far / 9) ** 2))).addScaledVector(own, -0.035);
    };
    for (const [thing, wide, much] of [[engine, 2.6, 1], [car, 1.8, 1]] as const) if (thing.speed > 2) leaves.drag(thing.place, ahead(thing.facing, thing.speed * much), wide, dt);

    // The one in the cage has both paws on the water gun.
    this.aims(dt);
    const { turns } = this;
    turns.now = ease(turns.now, turns.goal, 4.5, dt);
    const [cage, stands] = [engine.cageWay, engine.inCage(0, -0.124, 0.45)];
    const round = atan2(this.eye.x - stands.x, this.eye.z - stands.z) - cage;
    const way = cage + atan2(sin(round), cos(round)) * turns.now * 0.85;
    gusts(gunner, engine.inCage(0, 0, 0.4), ahead(engine.facing, engine.speed));
    gunner.carry(stands.divideScalar(GROWN), way);
    const grip = new Quaternion().setFromAxisAngle(Y, cage + engine.gun.yaw).multiply(new Quaternion().setFromAxisAngle(X, -1.15 - engine.gun.pitch * 0.6));
    gunner.hold(turns.now > 0.25 ? null : (side) => ({ at: engine.onGun(side === 'L' ? 1 : -1), way: grip }));
    gunner.update(dt, time);

    // The driver of the police car holds the steering wheel.
    const { leans } = this;
    leans.now = ease(leans.now, leans.goal, 6, dt);
    const out = smoothstep(0, 1, leans.now);
    const [x, y, z] = PoliceCar.seat.toArray();
    const [seat, hips] = [seats[1], car.at(x, y + 0.12, z)];
    seat.quaternion.setFromAxisAngle(ahead(car.facing, 1), 0.46 * out);
    seat.position.copy(hips).sub(hips.clone().applyQuaternion(seat.quaternion));
    officer.carry(car.at(x - 0.27 * out, y + 0.33 * out, z - 0.02 * out).divideScalar(DRIVES), car.facing - 0.12 * out);
    const held = new Quaternion().setFromAxisAngle(Y, car.facing).multiply(new Quaternion().setFromAxisAngle(X, -0.75));
    // The paw that does not wave holds on to the door.
    officer.hold((side) => ({ at: car.grip(side === 'L' ? 1 : -1).lerp(car.at(-0.70, 0.94, 0.16), side === 'L' ? out : 0), way: held }));
    officer.update(dt, time);

    // Nobody can see who is in the helicopter while it is far away.
    const isNear = copter.place.distanceTo(this.eye) < 37;
    pilot.root.visible = seats[2].visible = isNear;
    if (isNear) { pilot.update(dt, time); this.hangs(dt, time); }
    copter.rope.visible = isNear && this.steps > 0.02;
    if (isNear) { gusts(jumper, copter.hook, new Vector3()); jumper.update(dt, time); }

    // The chimney smokes, until somebody puts it out. After a while it starts again.
    if (this.rests > 0) this.rests -= dt;
    else if (!hose.isOn) this.burns = min(1, this.burns + dt / 14);
    this.fumes(dt);
    // It comes quickly and goes slowly.
    rainbow.rain = ease(rainbow.rain, this.bow.rain, this.bow.rain > rainbow.rain ? 0.7 : 0.22, dt);
    rainbow.mist = ease(rainbow.mist, this.bow.mist, 1.1, dt);
    rainbow.cloud.copy(SQUARE.chimney).lerp(engine.inCage(0, 0.5, 1), 0.35).sub(this.eye);
    rainbow.update();
    leaves.update(dt, time);
    spray.update(dt, this.dark.film.height);
    soot.update(dt, this.camera);
    steam.update(dt, this.camera);
    // Fifteen tonnes going past are felt by whoever stands there. And so is the air under a helicopter.
    const passes = engine.speed > 1 ? 0.034 * engine.speed * exp(-engine.place.distanceTo(this.eye) / 8) * 3 : 0;
    this.shake = max(passes, wind * 0.018, this.shake * exp(-4 * dt));
  }

  /** The gun points where the water has to go, and the water flies. */
  private aims(dt: number): void {
    const { engine, hose } = this;
    const mouth = engine.onGun('mouth');
    if (this.isAimed) {
      const top = SQUARE.chimney.clone().add(new Vector3(0.10 * sin(this.time * 2.3), 0, 0.12 * sin(this.time * 1.7)));
      const pitch = aimed(mouth, top, JET);
      const yaw = atan2(top.x - mouth.x, top.z - mouth.z) - engine.cageWay;
      engine.gun.yaw = ease(engine.gun.yaw, atan2(sin(yaw), cos(yaw)), 14, dt);
      if (pitch !== null) engine.gun.pitch = ease(engine.gun.pitch, pitch, 14, dt);
    } else {
      engine.gun.yaw = ease(engine.gun.yaw, 0, 2, dt);
      engine.gun.pitch = ease(engine.gun.pitch, 0.30, 2, dt);
    }
    hose.update(dt, mouth, pointing(engine.cageWay + engine.gun.yaw, engine.gun.pitch), JET, this.eye);
    if (!hose.isOn) return;
    // On its way it loses drops, and the drops become mist. That is what the rainbow is in.
    for (let i = 0; i < 3; i += 1) { const drop = hose.drop(); if (drop && random() < 0.7) this.spray.throw(drop.at, drop.speed.clone().multiplyScalar(0.86), 3, 1.3, 0.05); }
    this.puffs.mist += dt * 13;
    while (this.puffs.mist > 1) { this.puffs.mist -= 1; const drop = hose.drop(); if (drop) this.steam.add({ at: drop.at.clone(), speed: drop.speed.clone().multiplyScalar(0.45), from: 0.35, to: 2.4, life: 1.5 + random(), dense: 0.10, drag: 1.4, rises: -0.8 }); }
  }

  /** Every lamp on the roofs sweeps over the ground. */
  private sweeps(): void {
    const { plate, engine, car } = this;
    if (!plate) return;
    const lamps = [...engine.beacons.slice(0, 2).map((lamp, i) => [lamp, engine, i ? 0.55 : 1.07] as const), ...car.beacons.map((lamp, i) => [lamp, car, i ? 0.33 : -0.33] as const)];
    plate.isSwept = lamps.some(([lamp]) => lamp.strength > 0.02);
    lamps.forEach(([lamp, on, x], i) => {
      const beam = plate.beams[i];
      if (!beam) return;
      const at = on === engine ? engine.at(x, 2.35, 4) : car.at(x, 1.45, -0.2);
      beam.from.set(at.x, at.y, at.z, lamp.way + on.facing);
      const much = lamp.strength * (this.calm ? 0 : on === engine ? 19 : 9);
      if (i % 2 === (on === engine ? 1 : 0)) beam.light.set(1, 0.05, 0.03); else beam.light.set(0.05, 0.20, 1);
      beam.light.multiplyScalar(much);
    });
  }

  /** Whoever hangs on the winch: in the door, on the rope, or with both feet on the ground. */
  private hangs(dt: number, time: number): void {
    const { copter, jumper, steps, stands } = this;
    const seat = this.seats[2];
    const top = copter.winch;
    const [door, hook] = [copter.door, copter.hook];
    const feet = new Vector3(0, -STROP / GROWN, 0);
    // The strop hangs along the rope. On the ground it hangs straight down.
    const line = top.clone().sub(hook).normalize().lerp(Y, max(stands, 1 - steps));
    seat.quaternion.setFromUnitVectors(Y, line.normalize());
    seat.position.copy(door).setY(door.y + STROP).lerp(hook, steps);
    const out = copter.facing - PI / 2;
    const yaw = out + atan2(sin(atan2(this.eye.x - hook.x, this.eye.z - hook.z) - out), cos(atan2(this.eye.x - hook.x, this.eye.z - hook.z) - out)) * smoothstep(0.2, 1, steps) + 0.35 * sin(time * 0.9) * steps * (1 - stands);
    const free = steps * (1 - stands);
    jumper.dangle(feet, yaw, free, 0.05 * sin(time * 4.1) * free);
    const held = new Quaternion().setFromAxisAngle(Y, yaw).multiply(new Quaternion().setFromAxisAngle(X, -1.7));
    // Both paws on the straps, on either side of its face.
    jumper.hold(steps < 0.05 ? null : (side) => { const s = side === 'L' ? 1 : -1; return { at: seat.localToWorld(new Vector3(0.050 * s * cos(yaw) + 0.045 * sin(yaw), -0.285, -0.050 * s * sin(yaw) + 0.045 * cos(yaw))), way: held }; });
    void dt;
  }

  /** What comes out of the chimney: black smoke, and white steam once there is water in it. */
  private fumes(dt: number): void {
    const { burns, puffs, soot, steam } = this;
    const top = SQUARE.chimney;
    const at = (): Vector3 => top.clone().add(new Vector3((random() - 0.5) * 0.7, 0.05, (random() - 0.5) * 0.3));
    puffs.soot += dt * 11 * burns;
    while (puffs.soot > 1) { puffs.soot -= 1; soot.add({ at: at(), speed: new Vector3((random() - 0.5) * 0.4, 1.5 + random() * 0.9, 0), from: 0.55, to: 3.2 + random() * 2.2, life: 4.8 + random() * 2.2, dense: 0.86 * burns + 0.06, drag: 0.7, rises: 1.1 }); }
    this.wet = max(0, this.wet - dt * 0.7);
    puffs.steam += dt * 15 * this.wet;
    while (puffs.steam > 1) { puffs.steam -= 1; steam.add({ at: at(), speed: new Vector3((random() - 0.5) * 1.4, 2.0 + random() * 1.6, (random() - 0.5) * 0.8), from: 0.40, to: 2.6 + random() * 1.8, life: 2.2 + random() * 1.4, dense: 0.42, drag: 1.0, rises: 1.2 }); }
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { engine, car, copter, camera } = this;
    return [
      this.box('fire', engine.place.clone(), engine.frame.tall + 0.4, 6.8, camera, width, height),
      this.box('helicopter', copter.root.position.clone(), copter.tall + 0.4, 9, camera, width, height),
      this.box('police', car.place.clone(), car.frame.tall, 3.8, camera, width, height),
    ];
  }
}

/** A broad orange strop under its arms, and two straps from there up to the hook. As the bunny itself measures, with the hook at the top. */
function harness(): Object3D {
  const all_ = new Group();
  const band = Object.assign(new MeshStandardMaterial(), { name: 'strop', color: new Color(0.72, 0.16, 0.015), roughness: 0.62 });
  const steel = Object.assign(new MeshStandardMaterial(), { name: 'hook', color: new Color(0.6, 0.6, 0.62), roughness: 0.25, metalness: 0.9 });
  const ring = new Mesh(new TorusGeometry(0.100, 0.0125, 10, 36), band);
  ring.position.set(0, -0.478, 0.006);
  ring.rotation.x = PI / 2;
  ring.scale.y = 1.08;
  const loop = new Mesh(new TorusGeometry(0.018, 0.0045, 8, 20), steel);
  all_.add(ring, loop);
  for (const x of [1, -1]) all_.add(new Mesh(new TubeGeometry(new LineCurve3(new Vector3(0.100 * x, -0.478, 0.006), new Vector3(0.006 * x, -0.012, 0)), 1, 0.0050, 6), band));
  for (const part of all_.children) part.castShadow = part.receiveShadow = true;
  return all_;
}
