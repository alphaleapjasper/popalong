import { Color, DirectionalLight, Mesh, MeshStandardMaterial, PlaneGeometry, ShadowMaterial, Vector3, type Group, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import { ease } from '../core/spring';
import { Dust } from './Dust';
import { Film, RAD } from './Film';
import { Fire } from './Fire';
import { FireEngine, FOLDED } from './FireEngine';
import { lightOf, models, picture } from './files';
import { Firefighter } from './Firefighter';
import { Hose, pointing } from './Hose';
import { OUTLET } from './Insides';
import { Nozzle } from './Nozzle';
import { CLOSE } from './Pip';
import { Pipeline } from './Pipeline';
import { Plate } from './Plate';
import { Puppy } from './Puppy';
import { Smoke } from './Smoke';
import type { Sounds } from './Shot';
import { DUSK, spot, STREET } from './street';

const { atan2, cos, exp, hypot, max, min, PI, random, sin } = Math;
const SIDES = ['L', 'R'] as const;
const PAWS = ['foreL', 'foreR', 'hindL', 'hindR'] as const;
/** How fast water leaves the hose, and the gun on the ladder, in metres a second. */
const [JET, GUN] = [8.2, 10.5];

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly tan: Texture;
  readonly smokeA: Texture;
  readonly smokeB: Texture;
  readonly flames: Texture;
  readonly engine: GLTF;
  readonly firefighter: GLTF;
  readonly crew: GLTF;
  readonly puppy: GLTF;
}
interface Place { readonly at: Vector3; readonly yaw: number }
interface Home { readonly engine: Place; readonly her: Place; readonly him: Place; readonly dog: Place; readonly line: readonly Vector3[] }
const WIDE: Home = {
  engine: { at: spot(4.7, 13.4, DUSK.road), yaw: -0.10 }, her: { at: spot(1.05, 5.55), yaw: -1.30 }, him: { at: spot(2.55, 7.9), yaw: -0.42 }, dog: { at: spot(0.0, 4.35), yaw: -0.10 },
  line: [spot(2.75, 11.6, DUSK.road), spot(2.0, 10.4), spot(1.5, 9.2), spot(1.9, 7.6), spot(1.75, 6.4)],
};
const TALL: Home = {
  engine: { at: spot(3.75, 16.2, DUSK.road), yaw: -0.04 }, her: { at: spot(0.62, 5.95), yaw: -1.22 }, him: { at: spot(1.45, 9.4), yaw: -0.25 }, dog: { at: spot(-0.12, 4.45), yaw: 0.0 },
  line: [spot(2.4, 14.0, DUSK.road), spot(1.8, 12.4), spot(1.0, 10.8), spot(1.2, 8.6), spot(1.2, 7.0)],
};
const ahead = (yaw: number, far: number): Vector3 => new Vector3(sin(yaw) * far, 0, cos(yaw) * far);

/** The last page of the book about the fire engine. Swoosh! The fire is out. Well done, firefighters! */
export class AllGone extends Film {
  private readonly engine: FireEngine;
  private readonly her: Firefighter;
  private readonly him: Firefighter;
  private readonly dog: Puppy;
  private readonly fire: Fire;
  private readonly nozzle = new Nozzle();
  private readonly hose = new Pipeline(new Color(0.60, 0.53, 0.38));
  private readonly jet: Hose;
  private readonly bow: Hose;
  private readonly spray = new Dust(9.81, 2600, new Color(1.5, 1.05, 0.68), 0.5);
  private readonly mist: Smoke;
  private readonly sun = new DirectionalLight('#ffffff', 15);
  private home: Home = WIDE;
  private readonly points = { yaw: 0, pitch: -0.5, wantYaw: 0, wantPitch: -0.5 };
  private puffs = 0;
  private fumes = 0;
  /** How much steam comes off what is hot and wet. */
  private steam = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<AllGone> {
    const [plate, water, around, tan, smokeA, smokeB, flames, engine, firefighter, crew, puppy] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), picture(at('cast/turnout-tan.webp')), picture(at('cast/smoke-a.webp')), picture(at('cast/smoke-b.webp')), picture(at('cast/campfire.webp')),
      models.loadAsync(at('cast/engine.glb')), models.loadAsync(at('cast/firefighter.glb')), models.loadAsync(at('cast/crew.glb')), models.loadAsync(at('cast/puppy.glb')),
    ]);
    const film = new AllGone(renderer, { plate, water, around, tan, smokeA, smokeB, flames, engine, firefighter, crew, puppy }, sounds);
    await film.warmUp([plate, water, smokeA, smokeB, flames]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, DUSK.eye, { yaw: [1.5, -3.0], top: 19.5, bottom: -16.5, across: [58, 34], lift: 2 }, { exposure: 1.0, contrast: 1.12 });
    this.camera.far = 90;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: STREET.plate, water: files.water, eye: DUSK.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.64, 0.37);
    this.shadowed(this.sun, spot(1.6, 7.5, 1.2), { left: -8, right: 8, bottom: -5, top: 6 }, 3072);
    this.sun.shadow.camera.far = 90;
    this.sun.shadow.normalBias = 0.018;
    this.sun.position.copy(DUSK.sun).multiplyScalar(40).add(this.sun.target.position);

    this.engine = new FireEngine(files.engine);
    this.her = new Firefighter(files.firefighter, { cloth: files.tan });
    const dark = new Map<string, MeshStandardMaterial>(this.her.suits);
    const other = (this.her.suits.get('turnout') as MeshStandardMaterial).clone();
    other.map = this.her.printed;
    dark.set('turnout', other);
    this.him = new Firefighter({ ...files.crew, scene: clone(files.crew.scene) as Group }, { like: { suits: dark } as unknown as Firefighter });
    for (const who of [this.her, this.him]) who.measure();
    this.dog = new Puppy(files.puppy);
    this.fire = new Fire(files.flames, 1.0);
    this.fire.root.position.copy(DUSK.fire);
    const [sunlight, sky] = [new Color(4.6, 2.9, 1.6), new Color(0.50, 0.55, 0.66)];
    this.jet = new Hose(sunlight, sky, (at, speed) => this.lands(at, speed));
    this.bow = new Hose(sunlight, sky, (at, speed) => this.lands(at, speed));
    const light = { sun: DUSK.sun, sunlight: new Color(5.4, 3.7, 2.3), sky: new Color(0.62, 0.65, 0.74), ground: new Color(0.24, 0.20, 0.17), fire: DUSK.fire.clone().setY(0.2), firelight: new Color(1.6, 0.55, 0.12) };
    this.mist = new Smoke(files.smokeA, files.smokeB, light, { value: new Color(0.62, 0.55, 0.50) }, { value: 1500 }, 200);
    this.mist.wind = new Vector3(0.28, 0.10, 0.05);
    this.mist.eddies = 0.4;
    this.mist.mesh.renderOrder = 6;

    this.near.add(this.sun, this.sun.target, this.engine.root, this.her.root, this.him.root, this.dog.root, this.fire.root, this.fire.sparks.points, this.nozzle.root, this.hose.mesh, this.jet.mesh, this.bow.mesh, this.spray.points, this.mist.mesh);
    this.isPicky = true;
    for (const small of [this.her.root, this.him.root, this.dog.root, this.nozzle.root, this.mist.mesh]) small.traverse((part) => part.layers.set(CLOSE));
    this.floors();
    this.place();
  }

  private floors(): void {
    // The pavement and the lawn, and the road below them.
    for (const [x, wide, y] of [[-7.0, 17.9, 0.004], [12.0, 20.0, DUSK.road + 0.004]] as const) {
      const ground = new Mesh(new PlaneGeometry(wide, 44), new ShadowMaterial({ color: new Color(0.030, 0.022, 0.026), opacity: 0.70, depthWrite: false }));
      ground.rotation.x = -PI / 2;
      ground.position.copy(spot(x, 21, y));
      ground.receiveShadow = true;
      ground.renderOrder = -2;
      this.near.add(ground);
      this.shades.push(ground);
    }
    const under = (x: number, z: number, wide: number, long: number, dark: number): void => this.touch(() => ({ at: this.engine.root.localToWorld(new Vector3(x, 0, z)), yaw: this.engine.facing, up: 0, ground: DUSK.road }), wide, long, dark);
    under(0, 0, 2.4, 8.6, 0.9);
    for (const x of [1, -1]) for (const [z, wide] of [[2.86, 0.42], [-2.86, 0.8]] as const) under(x * (z > 0 ? 1.03 : 0.86), z, wide, 0.62, 1.1);
    for (const who of [this.her, this.him]) for (const s of SIDES) this.touch(() => who.foot(s), 0.14, 0.24);
    for (const paw of PAWS) this.touch(() => ({ ...this.dog.sole(paw), yaw: this.dog.way }), 0.045, 0.055);
    this.touch(() => ({ at: this.dog.place, yaw: this.dog.way, up: 0.04 }), 0.16, 0.34, 0.8);
  }

  protected place(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { engine, her, him, dog, home, points, hose, jet, bow, fire } = this;
    engine.stand(home.engine.at.x, DUSK.road, home.engine.at.z, home.engine.yaw);
    engine.siren = false;
    for (const [who, { at, yaw }] of [[her, home.her], [him, home.him]] as const) { who.rest(); who.visor = 1; who.stand(at.x, at.z, yaw); }
    her.aims(() => this.nozzle);
    dog.stand(home.dog.at.x, 0, home.dog.at.z, home.dog.yaw);
    [hose.filled, hose.pressure, jet.isOn, bow.isOn, fire.strength, this.steam] = [1.1, 0.6, false, false, 1, 0];
    Object.assign(points, { yaw: home.her.yaw, pitch: -0.42, wantYaw: home.her.yaw, wantPitch: -0.42 });
    this.settle();
  }

  protected watch(at: Vector3): void {
    for (const who of [this.her, this.him, this.dog]) who.watch(at);
  }

  protected settle(): void {
    const { her, him, dog } = this;
    this.watch(this.eye);
    for (const who of [her, him]) who.show({ smile: 0.85, brows: 0, wide: 0, jaw: 0 });
    dog.show({ smile: 0.4, open: 0, wide: 0 });
    dog.wag(0.55);
    dog.pant(0.8);
    dog.tilt(0);
  }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'firefighter') return { id: 'look', script: this.lookRound(this.fire.middle, 1.6) };
    if (id === 'flame') return { id: 'hello', script: this.flickers() };
    if (id === 'engine') return { id: 'wave', script: this.him.act('wave', 1) };
    return { id: 'hello', script: this.wonders() };
  }

  protected override isSolo(id: string): boolean {
    return id !== 'dog';
  }

  protected does(id: string): Script | null {
    return id === 'firefighter' ? this.putsOut() : id === 'flame' ? this.flares() : id === 'dog' ? this.plays() : id === 'engine' ? this.salutes() : null;
  }

  private *flickers(): Script {
    this.fire.crackle(16);
    this.watch(this.fire.middle);
    yield* wait(1.2);
    this.settle();
  }

  private *wonders(): Script {
    this.dog.pant(0);
    this.dog.tilt(1);
    this.dog.wag(1);
    yield* wait(1.2);
    this.settle();
  }

  private sees(at: Vector3, fov: number, eager: number, lift = 0): void {
    const way = at.clone().sub(this.eye);
    this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch: atan2(way.y, hypot(way.x, way.z)) / RAD + lift, fov: min(fov, this.rest.fov * 1.05), eager };
  }

  private towards(at: Vector3): number {
    const { position } = this.her.root;
    return atan2(at.x - position.x, at.z - position.z);
  }

  // --- the fire -------------------------------------------------------------------------------------------

  /** Water on the fire until it is out. */
  private *swoosh(seconds: number): Script {
    const { her, fire, sounds, points } = this;
    const from = this.nozzle.along(0.21);
    const far = hypot(DUSK.fire.x - from.x, DUSK.fire.z - from.z) - 0.1;
    points.wantYaw = this.towards(DUSK.fire);
    // As far down as the water needs to fall right into it.
    points.wantPitch = atan2(0.30 - from.y - 0.05 + (9.81 * (far / JET) ** 2) / 2, far);
    this.engine.engine = 2.2;
    yield* wait(0.35);
    this.jet.isOn = true;
    this.shake = 0.10;
    sounds('spray', { volume: 0.95 });
    her.show({ smile: 0.6, brows: -0.2 });
    yield* wait(0.32);
    sounds('sizzle', { volume: 0.9 });
    this.steam = 1;
    fire.crackle(20);
    yield* over(seconds, (t) => (fire.strength = 1 - t), (t) => t);
    fire.strength = 0;
    yield* wait(0.45);
    this.jet.isOn = false;
    this.engine.engine = 1;
    points.wantPitch = -0.42;
    yield* over(0.8, (t) => (this.steam = 0.8 * (1 - t)), (t) => t);
    this.steam = 0;
  }

  /** The embers are still warm. A little later there is a small flame again, and then it burns as before. */
  private *comesBack(): Script {
    const { fire } = this;
    fire.crackle(6);
    yield* over(0.6, (t) => (fire.strength = 0.22 * t));
    yield* over(1.3, (t) => (fire.strength = 0.22 + 0.78 * t));
  }

  /** Swoosh! */
  private *putsOut(): Script {
    const { her, him, dog, sounds, rest, isPortrait } = this;
    this.watch(this.fire.middle);
    dog.pant(0);
    this.sees(spot(-0.35, 5.5, 0.92), rest.fov * (isPortrait ? 0.86 : 0.74), 1.5);
    yield* her.braces(0.18, 0.30);
    yield* this.swoosh(1.7);
    // Well done!
    this.aim = null;
    this.watch(this.eye);
    for (const who of [her, him]) who.show({ smile: 1.4, brows: 0.5, jaw: 0.10 });
    dog.show({ smile: 1 });
    dog.wag(1, 0.4);
    sounds('cheer', { volume: 0.6 });
    yield* all(him.act('cheer', 1), after(0.15, (function* (): Script { yield* dog.hop(0.16); sounds('dog', { volume: 0.7 }); yield* dog.bark(2); })()), her.braces(0, 0.30));
    this.points.wantYaw = this.home.her.yaw;
    yield* this.comesBack();
    this.settle();
  }

  /** "All gone!" It flares up once, and then there is only a cloud of steam. Look what shape it has! */
  private *flares(): Script {
    const { fire, sounds, dog, rest, isPortrait } = this;
    this.watch(fire.middle);
    dog.pant(0);
    dog.show({ wide: 1 });
    this.sees(DUSK.fire.clone().setY(0.80), rest.fov * (isPortrait ? 0.70 : 0.56), 1.7);
    fire.crackle(36);
    yield* over(0.5, (t) => (fire.strength = 1 + 0.30 * t));
    yield* wait(0.35);
    yield* this.swoosh(1.0);
    yield* wait(0.7);
    sounds('whoosh', { volume: 0.5 });
    // For a moment there is no wind at all.
    this.mist.wind.set(0.01, 0.06, 0);
    this.mist.eddies = 0;
    this.fumes = -8;
    this.heart(DUSK.fire.clone().setY(1.10));
    for (const who of [this.her, this.him]) who.show({ smile: 1.3, brows: 0.6, wide: 0.4 });
    dog.tilt(1);
    this.watch(DUSK.fire.clone().setY(1.5));
    yield* wait(2.3);
    this.mist.wind.set(0.28, 0.10, 0.05);
    this.mist.eddies = 0.4;
    this.aim = null;
    this.settle();
    yield* this.comesBack();
  }

  /** Puffs of steam, each where a heart has its line. */
  private heart(at: Vector3): void {
    const right = new Vector3().crossVectors(new Vector3(0, 1, 0), this.eye.clone().sub(at).setY(0).normalize());
    const many = 30;
    for (let i = 0; i < many; i += 1) {
      const a = (i / many) * PI * 2;
      const [x, y] = [16 * sin(a) ** 3, 13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a)];
      const place = at.clone().addScaledVector(right, x * 0.021).add(new Vector3(0, y * 0.021, 0));
      this.mist.add({ at: place, speed: new Vector3(0, 0.10, 0), from: 0.12, to: 0.24, life: 2.9 + random() * 0.4, dense: 0.62, drag: 0.6, rises: 0.02 });
    }
  }

  // --- the puppy ------------------------------------------------------------------------------------------

  /** Hooray! */
  private *plays(): Script {
    const { dog, him, home, sounds, isPortrait } = this;
    dog.pant(0);
    dog.show({ smile: 1, wide: 0.4 });
    this.closer(home.dog.at, 0, isPortrait ? 0.95 : 0.8, 0.003, 1.8, isPortrait ? 17 : 26);
    yield* dog.bow(0.4);
    sounds('dog', { volume: 0.9 });
    yield* dog.bark(2);
    this.aim = null;
    if (!him.isActing) this.start('claps', him.act('cheer', 1));
    const { at } = home.dog;
    const run = [[0.45, -0.30], [0.48, -0.95], [0.0, -1.35], [-0.38, -0.95], [-0.30, -0.25]].map(([x, z]) => at.clone().add(new Vector3(x, 0, z)));
    yield* dog.go([...run, at.clone().sub(ahead(home.dog.yaw, 0.12))], 2.5);
    yield* dog.turn(home.dog.yaw);
    yield* dog.hop(0.2);
    sounds('dog', { volume: 0.7 });
    yield* dog.bark(1);
    this.settle();
  }

  // --- the engine -----------------------------------------------------------------------------------------

  /** Nee-naw! And its water gun throws a high bow over the road, golden in the last of the sun. */
  private *salutes(): Script {
    const { engine, him, dog, sounds, rest, isPortrait } = this;
    sounds('fire-engine', { volume: 0.9 });
    engine.siren = true;
    engine.ring();
    this.watch(engine.at(0, 2.7, 3.2));
    this.sees(engine.at(0, 2.7, 1.5), rest.fov * (isPortrait ? 0.80 : 0.72), 1.5);
    dog.pant(0);
    const [low, high] = [FOLDED, { round: 0, up: 0.10, out: 0 }];
    engine.gun.pitch = 0.2;
    yield* all(engine.move(high, 1.5), over(1.2, (t) => { engine.gun.pitch = 0.2 + 0.28 * t; engine.gun.yaw = -1.40 * t; }));
    this.bow.isOn = true;
    sounds('spray', { volume: 0.8 });
    this.aim = { yaw: rest.yaw - (isPortrait ? 0 : 1), pitch: rest.pitch + 7, fov: rest.fov * 1.05, eager: 1.4 };
    this.watch(this.bow.drop()?.at ?? engine.at(0, 4, 5));
    for (const who of [this.her, him]) who.show({ smile: 1.4, brows: 0.6, wide: 0.3 });
    this.start('dances', (function* (): Script { yield* dog.hop(0.18); yield* dog.bark(1); yield* dog.hop(0.15); })());
    yield* during(all(over(2.8, (t) => (engine.gun.yaw = -1.40 + 0.22 * sin(PI * 2 * t)), (t) => t), him.act('wave', 1)), every(1.3, (i) => { if (i) sounds('spray', { volume: 0.5 }); }));
    this.bow.isOn = false;
    engine.siren = false;
    this.aim = null;
    yield* all(engine.move(low, 1.5), over(1.3, (t) => { engine.gun.pitch = 0.48 * (1 - t); engine.gun.yaw = -1.40 * (1 - t); }));
    this.settle();
  }

  // --- every picture --------------------------------------------------------------------------------------

  private lands(at: Vector3, speed: Vector3): boolean {
    const fire = this.fire.root.position;
    const near = hypot(at.x - fire.x, at.z - fire.z) < 0.42;
    if (at.y > (near ? 0.22 : 0.03)) return false;
    if (random() < 0.7) this.spray.throw(at.clone().setY(max(0.03, at.y)), new Vector3(speed.x * 0.14, 1.2 + random() * 0.9, speed.z * 0.14), 3, 1.0, 0.014);
    if (random() < 0.10) this.mist.add({ at: at.clone().setY(0.15), speed: new Vector3((random() - 0.5) * 0.8, 0.5, (random() - 0.5) * 0.8), from: 0.3, to: 1.5, life: 1.4 + random(), dense: 0.08, drag: 1.2, rises: -0.2 });
    return true;
  }

  protected live(dt: number, time: number): void {
    const { engine, her, him, dog, hose, nozzle, points, jet, bow, home, fire, mist } = this;
    engine.update(dt, time);
    engine.root.updateMatrixWorld(true);
    engine.flash(dt, this.eye, this.calm);

    const kick = jet.isOn ? 0.012 : 0;
    points.yaw = ease(points.yaw, points.wantYaw, 5, dt);
    points.pitch = ease(points.pitch, points.wantPitch, 4.5, dt);
    const way = pointing(points.yaw + kick * sin(time * 23) + 0.03 * sin(time * 1.1), points.pitch + kick * sin(time * 31));
    const at = her.root.position.clone().addScaledVector(ahead(her.facing, 1), 0.36).addScaledVector(ahead(her.facing + PI / 2, 1), -0.06);
    nozzle.point(at.setY(1.02 + 0.10 * max(0, points.pitch + 0.4) + kick * 0.5 * sin(time * 27)), way);
    her.update(dt, time);
    him.update(dt, time);
    dog.update(dt, time);

    const end = nozzle.along(-0.2);
    const behind = her.root.position.clone().addScaledVector(ahead(her.facing + PI / 2, 1), -0.30);
    const out = engine.at(OUTLET.x, OUTLET.y, OUTLET.z);
    const side = ahead(engine.facing - PI / 2, 1);
    hose.lay([out, out.clone().addScaledVector(side, 0.13), out.clone().addScaledVector(side, 0.36).setY(0.40), out.clone().addScaledVector(side, 0.62).setY(DUSK.road + 0.02), ...home.line, behind.clone().setY(0.12).addScaledVector(ahead(her.facing, 1), -0.32), behind.clone().setY(0.62).addScaledVector(ahead(her.facing, 1), -0.16), end.clone().addScaledVector(nozzle.way, -0.16), end], time);

    jet.update(dt, nozzle.along(0.21), nozzle.way, JET, this.eye);
    bow.update(dt, engine.onGun('mouth'), this.gunWay(), GUN, this.eye);
    for (const [one, much] of [[jet, 1], [bow, 1.4]] as const) if (one.isOn) {
      for (let i = 0; i < 3; i += 1) { const drop = one.drop(); if (drop && random() < 0.7) this.spray.throw(drop.at, drop.speed.clone().multiplyScalar(0.86), 3, 1.0, 0.034); }
      this.puffs += dt * 9 * much;
      while (this.puffs > 1) { this.puffs -= 1; const drop = one.drop(); if (drop) mist.add({ at: drop.at.clone(), speed: drop.speed.clone().multiplyScalar(0.4), from: 0.25, to: 1.6 * much, life: 1.2 + random(), dense: 0.07, drag: 1.4, rises: -0.8 }); }
    }
    fire.update(dt, time, this.camera, this.dark.film.height, this.calm);
    // A thin thread of smoke, and great clouds of steam when there is water on it.
    this.fumes += dt * (7.0 + 17 * this.steam);
    while (this.fumes > 1) {
      this.fumes -= 1;
      const hot = this.steam > 0.05;
      const from = DUSK.fire.clone().add(new Vector3((random() - 0.5) * 0.5, hot ? 0.18 : 0.85 * fire.strength + 0.15, (random() - 0.5) * 0.5));
      mist.add({ at: from, speed: new Vector3((random() - 0.4) * 0.5, hot ? 1.5 + random() : 0.55, (random() - 0.5) * 0.4), from: hot ? 0.24 : 0.20, to: hot ? 1.2 + random() * 0.6 : 0.75, life: hot ? 1.6 + random() * 0.8 : 1.9, dense: hot ? 0.22 : 0.008, drag: 0.8, rises: hot ? 0.8 : 0.35 });
    }
    this.spray.update(dt, this.dark.film.height);
    mist.update(dt, this.camera);
    this.shake *= exp(-3 * dt);
  }

  /** Which way the gun on the ladder points. */
  private gunWay(): Vector3 {
    const { gun, cageWay } = this.engine;
    return pointing(cageWay + gun.yaw, gun.pitch);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const camera = this.camera.clone();
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    const { engine, dog, her } = this;
    return [at('dog', dog.place.clone(), 0.55, 0.75), at('flame', DUSK.fire.clone(), 1.05, 0.95), at('firefighter', her.root.position.clone(), her.tall, 0.8), at('engine', engine.at(0, 0, 2).setY(0), 2.7, 2.7)];
  }
}
