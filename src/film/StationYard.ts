import { Color, DirectionalLight, Matrix4, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import { clamp, ease } from '../core/spring';
import { Dust } from './Dust';
import { Film, RAD } from './Film';
import { FireEngine } from './FireEngine';
import { lightOf, models, picture } from './files';
import { Firefighter } from './Firefighter';
import { Hydrant } from './Hydrant';
import { Hose, pointing } from './Hose';
import { cutWindow, INLET, Insides, OUTLET, WINDOW } from './Insides';
import { Nozzle } from './Nozzle';
import { CLOSE } from './Pip';
import { Pipeline } from './Pipeline';
import { Plate } from './Plate';
import { Puppy } from './Puppy';
import { Smoke } from './Smoke';
import type { Sounds } from './Shot';
import { spot, STREET, YARD } from './street';

const { atan2, cos, exp, hypot, min, PI, random, sin } = Math;
const SIDES = ['L', 'R'] as const;
const PAWS = ['foreL', 'foreR', 'hindL', 'hindR'] as const;
const FULL = 0.86;
/** How fast water leaves the hose, in metres a second. */
const JET = 11.5;

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly tan: Texture;
  readonly smokeA: Texture;
  readonly smokeB: Texture;
  readonly engine: GLTF;
  readonly firefighter: GLTF;
  readonly puppy: GLTF;
}
interface Place { readonly at: Vector3; readonly yaw: number }
interface Home { readonly engine: Place; readonly her: Place; readonly dog: Place; readonly line: readonly Vector3[]; readonly rain: Vector3 }
/** `line` is how the hose lies on the ground, and `rain` is where the water comes down. */
const WIDE: Home = {
  engine: { at: spot(1.25, 9.0), yaw: 85 * RAD }, her: { at: spot(-2.55, 5.9), yaw: 0.30 }, dog: { at: spot(0.55, 4.9), yaw: -0.12 },
  line: [spot(2.2, 6.3), spot(1.3, 5.75), spot(0.2, 6.2), spot(-0.9, 6.7), spot(-1.8, 6.2), spot(-2.2, 6.15)], rain: spot(-6.8, 8.8),
};
const TALL: Home = {
  engine: { at: spot(0.62, 10.6), yaw: 85 * RAD }, her: { at: spot(-1.0, 5.9), yaw: 0.14 }, dog: { at: spot(0.62, 5.1), yaw: -0.10 },
  line: [spot(1.6, 7.9), spot(1.1, 6.9), spot(0.4, 6.6), spot(-0.2, 7.0), spot(-0.6, 6.4), spot(-0.75, 6.2)], rain: spot(-3.6, 10.2),
};
const ahead = (yaw: number, far: number): Vector3 => new Vector3(sin(yaw) * far, 0, cos(yaw) * far);

/** The third page of the book about the fire engine: the big tank is full of water, and the pump pushes it out. */
export class StationYard extends Film {
  private readonly engine: FireEngine;
  private readonly insides = new Insides();
  private readonly cut: (toBody: Matrix4) => void;
  private readonly her: Firefighter;
  private readonly dog: Puppy;
  private readonly nozzle = new Nozzle();
  private readonly hose = new Pipeline(new Color(0.60, 0.53, 0.38));
  private readonly supply = new Pipeline(new Color(0.40, 0.028, 0.018), 0.042);
  private readonly hydrant = new Hydrant();
  private readonly jet: Hose;
  private readonly spray = new Dust(9.81, 2600, new Color(0.80, 0.82, 0.84), 0.5);
  private readonly mist: Smoke;
  private readonly sun = new DirectionalLight('#ffffff', 11);
  private home: Home = WIDE;
  /** Where the hose points: round, and up. And how much of it the one who holds it has raised it. */
  private readonly points = { yaw: 0, pitch: -0.5, wantYaw: 0, wantPitch: -0.5 };
  /** How much water the tank loses in a second, and how much comes in. */
  private flows = 0;
  private fills = 0;
  private puffs = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<StationYard> {
    const [plate, water, around, tan, smokeA, smokeB, engine, firefighter, puppy] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), picture(at('cast/turnout-tan.webp')), picture(at('cast/smoke-a.webp')), picture(at('cast/smoke-b.webp')),
      models.loadAsync(at('cast/engine.glb')), models.loadAsync(at('cast/firefighter.glb')), models.loadAsync(at('cast/puppy.glb')),
    ]);
    const film = new StationYard(renderer, { plate, water, around, tan, smokeA, smokeB, engine, firefighter, puppy }, sounds);
    await film.warmUp([plate, water, smokeA, smokeB]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, YARD.eye, { yaw: [0, 0.4], top: 19, bottom: -17, across: [58, 34], lift: 2 }, { exposure: 1.0, contrast: 1.12 });
    this.camera.far = 90;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: STREET.plate, water: files.water, eye: YARD.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.92, 0.80);
    this.shadowed(this.sun, spot(0, 8, 1.4), { left: -8, right: 8, bottom: -5.5, top: 6.5 }, 3072);
    this.sun.shadow.camera.far = 80;
    this.sun.shadow.normalBias = 0.016;
    this.sun.position.copy(YARD.sun).multiplyScalar(40).add(this.sun.target.position);

    this.engine = new FireEngine(files.engine);
    this.cut = cutWindow(this.engine.body);
    this.engine.body.add(this.insides.group);
    this.her = new Firefighter(files.firefighter, { cloth: files.tan });
    this.her.measure();
    this.her.aims(() => this.nozzle);
    this.dog = new Puppy(files.puppy);
    const [sunlight, sky] = [new Color(3.4, 3.1, 2.7), new Color(0.62, 0.70, 0.80)];
    this.jet = new Hose(sunlight, sky, (at, speed) => this.lands(at, speed));
    const none = { sun: YARD.sun, sunlight: new Color(3.0, 2.7, 2.3), sky: new Color(0.62, 0.68, 0.78), ground: new Color(0.30, 0.29, 0.27), fire: new Vector3(0, -900, 0), firelight: new Color(0, 0, 0) };
    this.mist = new Smoke(files.smokeA, files.smokeB, none, { value: new Color(0.52, 0.62, 0.76) }, { value: 1500 }, 90);
    this.mist.wind = new Vector3(-0.5, 0.05, 0.2);
    this.mist.mesh.renderOrder = 6;

    this.near.add(this.sun, this.sun.target, this.engine.root, this.her.root, this.dog.root, this.nozzle.root, this.hose.mesh, this.supply.mesh, this.hydrant.root, this.jet.mesh, this.spray.points, this.mist.mesh);
    this.isPicky = true;
    for (const small of [this.her.root, this.dog.root, this.nozzle.root, this.mist.mesh]) small.traverse((part) => part.layers.set(CLOSE));
    this.floors();
    this.place();
  }

  private floors(): void {
    const ground = new Mesh(new PlaneGeometry(50, 40), new ShadowMaterial({ color: new Color(0.020, 0.020, 0.030), opacity: 0.74, depthWrite: false }));
    ground.rotation.x = -PI / 2;
    ground.position.copy(spot(0, 20, 0.004));
    ground.receiveShadow = true;
    ground.renderOrder = -2;
    this.near.add(ground);
    this.shades.push(ground);
    const under = (x: number, z: number, wide: number, long: number, dark: number): void => this.touch(() => ({ at: this.engine.root.localToWorld(new Vector3(x, 0, z)), yaw: this.engine.facing, up: 0 }), wide, long, dark);
    under(0, 0, 2.4, 8.6, 0.9);
    for (const x of [1, -1]) for (const [z, wide] of [[2.86, 0.42], [-2.86, 0.8]] as const) under(x * (z > 0 ? 1.03 : 0.86), z, wide, 0.62, 1.1);
    this.touch(() => ({ at: this.hydrant.root.position, yaw: 0, up: 0 }), 0.42, 0.42, 1);
    for (const s of SIDES) this.touch(() => this.her.foot(s), 0.14, 0.24);
    for (const paw of PAWS) this.touch(() => ({ ...this.dog.sole(paw), yaw: this.dog.way }), 0.045, 0.055);
    this.touch(() => ({ at: this.dog.place, yaw: this.dog.way, up: 0.04 }), 0.16, 0.34, 0.8);
  }

  protected place(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { engine, her, dog, home, insides, points, hose, supply, jet } = this;
    engine.stand(home.engine.at.x, 0, home.engine.at.z, home.engine.yaw);
    engine.root.updateMatrixWorld(true);
    this.hydrant.root.position.copy(engine.at(INLET.x, 0, INLET.z)).add(new Vector3(-6.0, 0, -0.9));
    this.hydrant.root.rotation.y = 0.35;
    this.hydrant.root.updateMatrixWorld(true);
    her.rest();
    her.visor = 1;
    her.stand(home.her.at.x, home.her.at.z, home.her.yaw);
    her.aims(() => this.nozzle);
    dog.stand(home.dog.at.x, 0, home.dog.at.z, home.dog.yaw);
    insides.level = FULL;
    insides.turns = 0;
    [hose.filled, hose.pressure, supply.filled, supply.pressure, jet.isOn, this.flows, this.fills] = [0, 0, 1.1, 0.3, false, 0, 0];
    Object.assign(points, { yaw: home.her.yaw, pitch: -0.42, wantYaw: home.her.yaw, wantPitch: -0.42 });
    this.settle();
  }

  protected watch(at: Vector3): void {
    this.her.watch(at);
    this.dog.watch(at);
  }

  protected settle(): void {
    const { her, dog } = this;
    this.watch(this.eye);
    her.show({ smile: 0.85, brows: 0, wide: 0, jaw: 0 });
    dog.show({ smile: 0.4, open: 0, wide: 0 });
    dog.wag(0.55);
    dog.pant(0.8);
    dog.tilt(0);
  }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'tank') return { id: 'hello', script: this.turnsOver() };
    if (id === 'hose') return { id: 'look', script: this.lookRound(this.nozzle.along(0.3), 1.6) };
    return { id: 'hello', script: this.wonders() };
  }

  protected override isSolo(id: string): boolean {
    return id === 'tank' || id === 'hose';
  }

  protected does(id: string): Script | null {
    return id === 'tank' ? this.pumps() : id === 'hose' ? this.sprays() : id === 'dog' ? this.plays() : null;
  }

  private *turnsOver(): Script {
    this.insides.turns = 0.7;
    this.insides.slosh(0.12);
    yield* wait(1.0);
    this.insides.turns = 0;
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
    this.aim = { yaw: clamp(atan2(way.x, -way.z) / RAD, -40, 40), pitch: atan2(way.y, hypot(way.x, way.z)) / RAD + lift, fov: min(fov, this.rest.fov * 1.05), eager };
  }

  /** The middle of the window in the side of the engine. */
  private get window(): Vector3 {
    return this.engine.at(-1.25, (WINDOW.low + WINDOW.high) / 2, (WINDOW.back + WINDOW.front) / 2);
  }

  /** The pump starts, and water runs along the hose until it is at the other end. */
  private *presses(seconds: number): Script {
    const { hose, insides } = this;
    insides.turns = 4.5;
    this.flows = 0.030;
    yield* over(seconds, (t) => { hose.filled = t; hose.pressure = 0.3 + 0.7 * t; }, (t) => t);
  }

  /** The pump stops, the hose goes flat, and the tank is filled again. */
  private *rests_(): Script {
    const { hose, insides, supply, sounds } = this;
    insides.turns = 0;
    [this.flows, this.jet.isOn] = [0, false];
    const from = hose.filled;
    sounds('pour', { volume: 0.6 });
    this.fills = 0.16;
    supply.pressure = 1;
    insides.slosh(-0.10);
    yield* during(over(1.5, (t) => { hose.filled = from * (1 - t); hose.pressure = 1 - t; }), (function* (): Script { for (;;) { insides.slosh((random() - 0.5) * 0.05); yield* wait(0.2); } })());
    while (insides.level < FULL - 0.002) yield;
    this.fills = 0;
    supply.pressure = 0.3;
  }

  // --- the tank and the pump -----------------------------------------------------------------------------

  /** Glug, glug! One sees the water go down in the tank, and round in the pump, and out it goes. */
  private *pumps(): Script {
    const { insides, her, dog, sounds, isPortrait, home, points } = this;
    const { window } = this;
    this.watch(window);
    dog.pant(0);
    dog.tilt(0.8);
    her.show({ smile: 1, brows: 0.4 });
    this.sees(window, isPortrait ? 26 : 17.5, 1.7, 0.3);
    yield* wait(0.5);
    sounds('pump', { volume: 0.9 });
    insides.slosh(0.45);
    this.engine.engine = 2.2;
    yield* wait(0.5);
    yield* during(this.presses(2.6), every(1.1, (i) => { if (i) sounds('pump', { volume: 0.6 }); }), after(1.5, () => this.sees(this.engine.at(-1.4, 0.95, 0.6), isPortrait ? 30 : 24, 1.1)));
    // And out it comes, at the other end of the hose.
    this.watch(this.nozzle.along(0.4));
    this.aim = null;
    her.watch(home.rain);
    points.wantYaw = this.towards(home.rain);
    points.wantPitch = 0.55;
    yield* wait(0.45);
    this.jet.isOn = true;
    sounds('spray', { volume: 0.8 });
    dog.wag(1, 0.4);
    yield* wait(2.1);
    this.jet.isOn = false;
    this.engine.engine = 1;
    points.wantYaw = home.her.yaw;
    points.wantPitch = -0.42;
    her.watch(this.eye);
    this.sees(window, isPortrait ? 34 : 24, 1.3);
    yield* this.rests_();
    this.aim = null;
    this.settle();
    if (!her.isActing) yield* wait(0.2);
  }

  private towards(at: Vector3): number {
    const { her } = this;
    return atan2(at.x - her.root.position.x, at.z - her.root.position.z);
  }

  // --- the hose ------------------------------------------------------------------------------------------

  /** Swoosh! She stands firmly, turns the hose to the side, and lets the water fly. The puppy cannot wait to get wet. */
  private *sprays(): Script {
    const { her, dog, sounds, home, points, isPortrait, rest } = this;
    const { rain } = home;
    const turned = home.her.yaw + (this.towards(rain) - home.her.yaw) * 0.72;
    her.show({ smile: 1, brows: 0.4 });
    this.sees(her.root.position.clone().setY(1.0), rest.fov * 0.72, 1.6, 1);
    sounds('pump', { volume: 0.6 });
    this.engine.engine = 2.2;
    dog.pant(0);
    dog.watch(her.root.position.clone().setY(1));
    her.watch(rain.clone().setY(2.4));
    points.wantYaw = turned;
    points.wantPitch = 0;
    yield* all(her.turnTo(turned, 3, 0.36), this.presses(1.7));
    yield* her.braces(0.20, 0.32);
    points.wantYaw = this.towards(rain);
    points.wantPitch = 0.62;
    yield* wait(0.3);
    this.jet.isOn = true;
    this.shake = 0.12;
    sounds('spray', { volume: 0.95 });
    this.aim = { yaw: isPortrait ? rest.yaw - 7 : rest.yaw - 11, pitch: rest.pitch + 3, fov: rest.fov * (isPortrait ? 1.05 : 1.0), eager: 1.5 };
    dog.wag(1, 0.5);
    this.start('wet', this.getsWet());
    yield* during((function* (): Script {
      yield* wait(1.6);
      points.wantPitch = 0.95;
      yield* wait(1.1);
      points.wantPitch = 0.52;
      yield* wait(1.4);
      points.wantPitch = 0.75;
      yield* wait(0.8);
    })(), every(1.3, (i) => { if (i) sounds('spray', { volume: 0.6 }); }));
    this.engine.engine = 1;
    her.show({ smile: 1.2, brows: 0.2, jaw: 0.06 });
    this.aim = null;
    points.wantPitch = -0.42;
    points.wantYaw = turned;
    this.start('refills', this.rests_());
    yield* wait(0.25);
    yield* her.braces(0, 0.30);
    points.wantYaw = home.her.yaw;
    her.watch(this.eye);
    yield* her.turnTo(home.her.yaw, 3, 0.36);
    yield* wait(1.0);
  }

  /** Into the falling water, round in it, and back again. And then it shakes itself. */
  private *getsWet(): Script {
    const { dog, home, sounds } = this;
    const { rain } = home;
    const looks = this.leads();
    const near = rain.clone().lerp(home.dog.at, 0.34);
    yield* during((function* (): Script {
      yield* wait(0.5);
      sounds('dog', { volume: 0.8 });
      yield* dog.go([home.dog.at.clone().lerp(near, 0.5).add(new Vector3(0, 0, 0.45)), near, near.clone().add(new Vector3(-0.9, 0, -0.5)), near.clone().add(new Vector3(-0.3, 0, -1.2)), near.clone().add(new Vector3(0.6, 0, -0.5))], 2.7);
    })(), looks);
    dog.watch(this.nozzle.at);
    yield* dog.hop(0.2);
    yield* dog.bark(1);
    yield* during(dog.go([near.clone().lerp(home.dog.at, 0.5).add(new Vector3(0, 0, 0.3)), home.dog.at.clone().sub(ahead(home.dog.yaw, 0.2))], 2.3), this.leads());
    yield* dog.turn(home.dog.yaw);
    dog.watch(this.eye);
    yield* this.shakesOff();
    this.settle();
  }

  private *leads(): Script {
    const { dog } = this;
    for (;;) { dog.watch(dog.place.clone().add(ahead(dog.way, 2)).setY(0.35)); yield; }
  }

  /** Drops fly off it all round. */
  private *shakesOff(): Script {
    const { dog, spray } = this;
    dog.pant(0);
    this.start('drops', (function* (): Script {
      yield* wait(0.18);
      for (let t = 0; t < 0.95; t += yield) for (let i = 0; i < 3; i += 1) {
        const a = random() * PI * 2;
        const from = dog.place.clone().add(ahead(dog.way, (random() - 0.4) * 0.4)).setY(0.24 + random() * 0.18);
        spray.throw(from, new Vector3(sin(a) * 1.7, 1.4 + random(), cos(a) * 1.7), 2, 0.5, 0.010);
      }
    })());
    yield* dog.shake(1.05);
  }

  // --- the puppy -----------------------------------------------------------------------------------------

  /** The water comes gently for a puppy. */
  private weak = 1;

  private *plays(): Script {
    const { dog, her, home, sounds, points, isPortrait } = this;
    dog.pant(0);
    dog.show({ smile: 1, wide: 0.4 });
    this.closer(home.dog.at, 0, isPortrait ? 0.95 : 0.8, 0.003, 1.8, isPortrait ? 17 : 26);
    yield* dog.bow(0.4);
    sounds('dog', { volume: 0.9 });
    yield* dog.bark(2);
    // She gives it a little shower.
    const isFree = this.insides.turns === 0 && !this.fills;
    this.aim = null;
    her.watch(dog.place.clone().setY(0.4));
    if (isFree) {
      points.wantYaw = this.towards(home.dog.at) - 0.1;
      points.wantPitch = 0.85;
      this.start('shower', (function* (self: StationYard): Script {
        yield* self.presses(0.6);
        self.weak = 0.42;
        self.jet.isOn = true;
        sounds('spray', { volume: 0.5 });
        yield* wait(1.5);
        self.jet.isOn = false;
        points.wantYaw = home.her.yaw;
        points.wantPitch = -0.42;
        yield* self.rests_();
        self.weak = 1;
      })(this));
    }
    yield* wait(0.7);
    yield* dog.hop(0.16);
    yield* dog.hop(0.22, dog.way + PI);
    yield* dog.hop(0.18, dog.way + PI);
    yield* wait(0.4);
    yield* dog.turn(home.dog.yaw);
    yield* this.shakesOff();
    sounds('dog', { volume: 0.7 });
    yield* dog.bark(1);
    this.settle();
  }

  // --- every picture --------------------------------------------------------------------------------------

  /** Whether a slice of water has reached the ground, and what happens there. */
  private lands(at: Vector3, speed: Vector3): boolean {
    if (at.y > 0.03) return false;
    if (random() < 0.7) this.spray.throw(at.clone().setY(0.03), new Vector3(speed.x * 0.16, 1.5 + random() * 0.9, speed.z * 0.16), 3, 1.1, 0.016);
    if (random() < 0.10) this.mist.add({ at: at.clone().setY(0.15), speed: new Vector3((random() - 0.5) * 0.8, 0.5, (random() - 0.5) * 0.8), from: 0.3, to: 1.7, life: 1.4 + random(), dense: 0.10, drag: 1.2, rises: -0.2 });
    return true;
  }

  protected live(dt: number, time: number): void {
    const { engine, her, dog, insides, hose, supply, nozzle, points, jet, home } = this;
    engine.update(dt, time);
    engine.root.updateMatrixWorld(true);
    this.cut(new Matrix4().copy(engine.body.matrixWorld).invert());
    insides.level = clamp(insides.level - this.flows * dt * (jet.isOn ? 1.6 : 1) + (insides.level < FULL ? this.fills * dt : 0), 0.2, FULL);
    insides.update(dt, time);

    // The water pushes back, so the hose is never quite still.
    const kick = jet.isOn ? 0.012 : 0;
    points.yaw = ease(points.yaw, points.wantYaw, 5, dt);
    points.pitch = ease(points.pitch, points.wantPitch, 4.5, dt);
    const way = pointing(points.yaw + kick * sin(time * 23) + 0.03 * sin(time * 1.1), points.pitch + kick * sin(time * 31));
    const at = her.root.position.clone().addScaledVector(ahead(her.facing, 1), 0.36).addScaledVector(ahead(her.facing + PI / 2, 1), -0.06);
    nozzle.point(at.setY(1.02 + 0.14 * clamp(points.pitch + 0.4) + kick * 0.5 * sin(time * 27)), way);
    her.update(dt, time);
    dog.update(dt, time);

    const end = nozzle.along(-0.2);
    const behind = her.root.position.clone().addScaledVector(ahead(her.facing + PI / 2, 1), -0.30);
    const out = engine.at(OUTLET.x, OUTLET.y, OUTLET.z);
    const side = ahead(engine.facing - PI / 2, 1);
    hose.lay([out, out.clone().addScaledVector(side, 0.13), out.clone().addScaledVector(side, 0.36).setY(0.48), out.clone().addScaledVector(side, 0.62).setY(0.02), ...home.line, behind.clone().setY(0.12).addScaledVector(ahead(her.facing, 1), -0.32), behind.clone().setY(0.62).addScaledVector(ahead(her.facing, 1), -0.16), end.clone().addScaledVector(nozzle.way, -0.16), end], time);
    const inlet = engine.at(INLET.x, INLET.y, INLET.z);
const from = this.hydrant.outlet;
    supply.lay([inlet, inlet.clone().addScaledVector(side, 0.14), inlet.clone().addScaledVector(side, 0.34).setY(0.2), inlet.clone().addScaledVector(side, 0.52).setY(0.02).add(new Vector3(-0.4, 0, 0)), inlet.clone().add(new Vector3(-2.2, 0, 0.7)).setY(0.02), inlet.clone().lerp(from, 0.68).add(new Vector3(0, 0, 0.5)).setY(0.02), from.clone().add(new Vector3(0.62, 0, 0.12)).setY(0.03), from.clone().add(new Vector3(0.26, -0.20, 0.02)), from.clone().add(new Vector3(0.10, -0.01, 0)), from], time);

    const power = JET * this.weak ** 0.5;
    jet.update(dt, nozzle.along(0.21), nozzle.way, power, this.eye);
    if (jet.isOn) {
      for (let i = 0; i < 3; i += 1) { const drop = jet.drop(); if (drop && random() < 0.7) this.spray.throw(drop.at, drop.speed.clone().multiplyScalar(0.86), 3, 1.0, 0.034); }
      this.puffs += dt * 11 * this.weak;
      while (this.puffs > 1) { this.puffs -= 1; const drop = jet.drop(); if (drop) this.mist.add({ at: drop.at.clone(), speed: drop.speed.clone().multiplyScalar(0.45), from: 0.3, to: 1.9, life: 1.3 + random(), dense: 0.09, drag: 1.4, rises: -0.8 }); }
    }
    this.spray.update(dt, this.dark.film.height);
    this.mist.update(dt, this.camera);
    this.shake *= exp(-3 * dt);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const camera = this.camera.clone();
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('tank', this.window.setY(WINDOW.low), WINDOW.high - WINDOW.low, 3.2), at('hose', this.her.root.position.clone(), 1.8, 0.9), at('dog', this.dog.place.clone(), 0.55, 0.75)];
  }
}
