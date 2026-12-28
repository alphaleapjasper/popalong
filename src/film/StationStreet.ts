import { Color, DirectionalLight, Group, Mesh, MeshStandardMaterial, PlaneGeometry, ShadowMaterial, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { clamp, ease } from '../core/spring';
import { Bear } from './Bear';
import { Film, RAD } from './Film';
import { FireEngine } from './FireEngine';
import { lightOf, models, picture } from './files';
import { Firefighter } from './Firefighter';
import { CLOSE } from './Pip';
import { Plate } from './Plate';
import { Puppy } from './Puppy';
import { Scooter } from './Scooter';
import type { Sounds } from './Shot';
import { down, facing, OLD, SUNNY, walls } from './oldstreet';

const { atan2, cos, hypot, min, PI, sin } = Math;
const SIDES = ['L', 'R'] as const;
const PAWS = ['foreL', 'foreR', 'hindL', 'hindR'] as const;

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly tan: Texture;
  readonly engine: GLTF;
  readonly firefighter: GLTF;
  readonly crew: GLTF;
  readonly puppy: GLTF;
  readonly scooter: GLTF;
  readonly bear: GLTF;
}
interface Place { readonly at: Vector3; readonly yaw: number }
/** Where everybody waits, and which way they run to the doors on both sides of the engine. */
interface Home { readonly engine: Place; readonly her: Place; readonly him: Place; readonly dog: Place; readonly left: readonly Vector3[]; readonly right: readonly Vector3[] }
const WIDE: Home = {
  engine: { at: down(0.4, 13.4), yaw: facing(0.47, -0.88) }, her: { at: down(2.72, 4.10), yaw: -0.42 }, him: { at: down(6.55, 7.35), yaw: -0.46 }, dog: { at: down(1.62, 4.25), yaw: 0.12 },
  left: [down(3.7, 6.2), down(4.5, 8.6), down(4.3, 10.4), down(3.4, 11.3)], right: [down(4.9, 6.9), down(2.4, 7.3), down(0.5, 8.2), down(0.0, 9.2), down(0.45, 9.85)],
};
const TALL: Home = {
  engine: { at: down(3.0, 17.0), yaw: facing(0.17, -0.98) }, her: { at: down(2.85, 5.0), yaw: -0.30 }, him: { at: down(3.95, 9.9), yaw: -0.10 }, dog: { at: down(1.50, 4.30), yaw: 0 },
  left: [down(4.2, 7.0), down(5.9, 10.4), down(6.1, 13.0), down(5.2, 14.1)], right: [down(2.7, 10.4), down(1.5, 11.6), down(1.95, 13.6)],
};
/** How high above the seat hips are, and a little further back. */
const HIPS = new Vector3(0, 0.07, -0.16);
const ahead = (yaw: number, far: number): Vector3 => new Vector3(sin(yaw) * far, 0, cos(yaw) * far);

/** The second page of the book about the fire engine: in they jump, and off they go. Make way! */
export class StationStreet extends Film {
  private readonly engine: FireEngine;
  private readonly her: Firefighter;
  private readonly him: Firefighter;
  private readonly dog: Puppy;
  private readonly scooter: Scooter;
  private readonly rider: Bear;
  private readonly water: Texture;
  private readonly sun = new DirectionalLight('#ffffff', 15.5);
  private home: Home = WIDE;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<StationStreet> {
    const [plate, water, around, tan, engine, firefighter, crew, puppy, scooter, bear] = await Promise.all([
      picture(at('street.webp')), picture(at('pools.webp')), picture(at('light.webp'), false), picture(at('cast/turnout-tan.webp')),
      ...['engine', 'firefighter', 'crew', 'dalmatian', 'scooter', 'bear'].map((name) => models.loadAsync(at(`cast/${name}.glb`))) as [Promise<GLTF>, Promise<GLTF>, Promise<GLTF>, Promise<GLTF>, Promise<GLTF>, Promise<GLTF>],
    ]);
    const film = new StationStreet(renderer, { plate, water, around, tan, engine, firefighter, crew, puppy, scooter, bear }, sounds);
    await film.warmUp([plate, water]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, OLD.eye, { yaw: [0, -2.5], top: 20, bottom: -17, across: [58, 34], lift: 3 }, { exposure: 1.05, contrast: 1.12 });
    this.water = files.water;
    this.camera.far = 110;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: OLD.plate, water: files.water, beams: 4, eye: OLD.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.66, 0.38);
    this.shadowed(this.sun, down(2, 10.5, 1.5), { left: -13, right: 13, bottom: -5, top: 8 }, 3072);
    this.sun.shadow.camera.far = 90;
    this.sun.shadow.normalBias = 0.018;
    this.sun.shadow.radius = 2;
    this.sun.position.copy(OLD.sun).multiplyScalar(40).add(this.sun.target.position);

    this.engine = new FireEngine(files.engine, SUNNY);
    this.her = new Firefighter(files.firefighter, { cloth: files.tan });
    const dark = new Map<string, MeshStandardMaterial>(this.her.suits);
    const other = (this.her.suits.get('turnout') as MeshStandardMaterial).clone();
    other.map = this.her.printed;
    dark.set('turnout', other);
    this.him = new Firefighter({ ...files.crew, scene: clone(files.crew.scene) as Group }, { like: { suits: dark } as unknown as Firefighter });
    this.dog = new Puppy(files.puppy);
    this.scooter = new Scooter(files.scooter);
    this.rider = new Bear(files.bear, this.scooter, 'goggles', { apart: 0.0052, layers: 24, stands: 0.95, lies: 1.7, deep: 0.24, wild: 0.85 });
    for (const who of [this.her, this.him]) who.measure();

    const hidden = walls();
    this.shades.push(...(hidden.children as Mesh[]));
    this.near.add(this.sun, this.sun.target, hidden, this.engine.root, this.her.root, this.him.root, this.dog.root, this.scooter.root);
    this.isPicky = true;
    for (const small of [this.her.root, this.him.root, this.dog.root, this.scooter.root]) small.traverse((part) => part.layers.set(CLOSE));
    this.floors();
    this.place();
  }

  private floors(): void {
    const dark = new ShadowMaterial({ color: new Color(0.002, 0.010, 0.024), opacity: 0.72, depthWrite: false });
    // Where houses keep the sun out, that is in the picture already. Nobody throws a second shadow there.
    dark.onBeforeCompile = (shader) => {
      const { left, right, bottom, top } = OLD.plate;
      Object.assign(shader.uniforms, { uPools: { value: this.water }, uSees: { value: [left, bottom, right, top].map((d) => d * RAD) }, uEye: { value: OLD.eye.y } });
      shader.vertexShader = shader.vertexShader.replace('void main() {', 'varying vec3 vPlace;\nvoid main() {\n  vPlace = (modelMatrix * vec4(position, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader.replace('void main() {', `varying vec3 vPlace; uniform vec4 uSees; uniform sampler2D uPools; uniform float uEye;\nfloat sunny(vec3 p) { ${SUNNY} }\nvoid main() {`).replace(/}\s*$/, `
        gl_FragColor.a *= sunny(vPlace) * step(vPlace.x * ${cos(OLD.way).toFixed(5)} - vPlace.z * ${sin(OLD.way).toFixed(5)}, 10.9);
        // Water does not get darker in the shade: one sees what it mirrors.
        vec2 seen = vec2(atan(vPlace.x, -vPlace.z), -atan(uEye, length(vPlace.xz)));
        gl_FragColor.a *= 1.0 - 0.9 * texture2D(uPools, (seen - uSees.xy) / (uSees.zw - uSees.xy)).r;
      }`);
    };
    const ground = new Mesh(new PlaneGeometry(70, 60), dark);
    ground.rotation.x = -PI / 2;
    ground.position.copy(down(0, 21, 0.004));
    ground.receiveShadow = true;
    ground.renderOrder = -2;
    this.near.add(ground);
    this.shades.push(ground);
    const under = (x: number, z: number, wide: number, long: number, dark: number): void => this.touch(() => ({ at: this.engine.root.localToWorld(new Vector3(x, 0, z)), yaw: this.engine.facing, up: 0 }), wide, long, dark);
    under(0, 0, 2.4, 8.6, 0.9);
    for (const x of [1, -1]) for (const [z, wide] of [[2.86, 0.42], [-2.86, 0.8]] as const) under(x * (z > 0 ? 1.03 : 0.86), z, wide, 0.62, 1.1);
    for (const who of [this.her, this.him]) for (const s of SIDES) this.touch(() => ({ ...who.foot(s), up: who.isSitting ? 9 : who.foot(s).up }), 0.14, 0.24);
    for (const paw of PAWS) this.touch(() => ({ ...this.dog.sole(paw), yaw: this.dog.way }), 0.045, 0.055);
    this.touch(() => ({ at: this.dog.place, yaw: this.dog.way, up: 0.04 }), 0.16, 0.34, 0.8);
    for (const front of [true, false]) this.touch(() => this.scooter.sole(front), 0.07, 0.17, 1.2);
    this.touch(() => ({ at: this.scooter.place, yaw: this.scooter.facing, up: 0 }), 0.24, 0.72, 0.75);
  }

  protected place(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { engine, her, him, dog, scooter, home } = this;
    engine.stand(home.engine.at.x, 0, home.engine.at.z, home.engine.yaw);
    engine.siren = false;
    for (const [who, { at, yaw }] of [[her, home.her], [him, home.him]] as const) { who.rest(); who.visor = 1; who.ease = who === her ? 1 : -1; who.stand(at.x, at.z, yaw); }
    dog.stand(home.dog.at.x, 0, home.dog.at.z, home.dog.yaw);
    scooter.park(down(-30, 6), PI / 2);
    scooter.root.visible = false;
    this.settle();
  }

  protected watch(at: Vector3): void {
    for (const who of [this.her, this.him, this.dog]) who.watch(at);
  }

  protected settle(): void {
    const { her, him, dog, rider } = this;
    this.watch(this.eye);
    rider.watch(this.eye);
    her.show({ smile: 0.8, brows: 0, wide: 0, jaw: 0 });
    him.show({ smile: 0.8, brows: 0, wide: 0, jaw: 0 });
    dog.show({ smile: 0.4, open: 0, wide: 0 });
    dog.wag(0.55);
    dog.pant(0.8);
    dog.tilt(0);
  }

  protected override hush(): void {
    for (const who of [this.her, this.him]) if (who.isActing) who.stop();
  }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'engine') return { id: 'wave', script: all(this.her.act('wave', 1), after(0.3, this.him.act('wave', 1))) };
    if (id === 'siren') return { id: 'hello', script: this.blinks() };
    return { id: 'hello', script: this.wonders() };
  }

  protected override isSolo(id: string): boolean {
    return id === 'engine' || id === 'siren';
  }

  protected does(id: string): Script | null {
    return id === 'engine' ? this.leaves() : id === 'siren' ? this.makesWay() : id === 'dog' ? this.plays() : null;
  }

  private *blinks(): Script {
    this.engine.siren = true;
    yield* wait(1.3);
    this.engine.siren = false;
  }

  private *wonders(): Script {
    const { dog } = this;
    dog.pant(0);
    dog.tilt(1);
    dog.wag(1);
    yield* wait(1.2);
    this.settle();
  }

  /** Somebody jumps in, and sits down. */
  private boards(who: Firefighter, side: 1 | -1): void {
    const { engine } = this;
    const at = new Vector3(engine.seat.x * side, engine.seat.y, engine.seat.z).add(HIPS);
    who.sit(() => ({ hips: engine.at(at.x, at.y, at.z), yaw: engine.facing, hold: side > 0 ? (s) => engine.sprung.localToWorld(engine.grip(s === 'L' ? 1 : -1)) : undefined }));
    engine.shove(0.05, 0.004, -0.03 * side);
  }

  private *follow(at: () => Vector3, fov: number, eager: number, lift = 0): Script {
    for (;;) {
      const way = at().sub(this.eye);
      const wide = min(this.isPortrait ? fov * 1.25 : fov, this.rest.fov * 1.05);
      this.aim = { yaw: clamp(atan2(way.x, -way.z) / RAD, -50, 50), pitch: atan2(way.y, hypot(way.x, way.z)) / RAD + lift * wide, fov: wide, eager };
      yield;
    }
  }

  private *stare(at: () => Vector3, ...who: readonly { watch(at: Vector3): void }[]): Script {
    for (;;) { const now = at(); for (const one of who) one.watch(now); yield; }
  }

  // --- the engine -----------------------------------------------------------------------------------------

  /** In they jump. Nee-naw, past us and once round the houses, and back they come at the far end of the street: it was only practice. */
  private *leaves(): Script {
    const { engine, her, him, dog, home, sounds, rest } = this;
    const steps = { starts: 0.4, step: () => sounds('steps', { volume: 0.4, length: 0.2 }) };
    const cab = (): Vector3 => engine.at(0, 1.7, 3.0);
    dog.pant(0);
    dog.wag(1, 0.4);
    dog.watch(her.root.position.clone().setY(1));
    for (const who of [her, him]) { who.show({ smile: 0.9, brows: 0.5, wide: 0.3 }); who.watch(engine.at(1, 1.7, 3.6)); }
    this.start('him', (function* (self: StationStreet): Script {
      yield* him.go(home.right, 4.1, steps);
      yield* wait(0.25);
      self.boards(him, -1);
      him.watch(self.eye);
      sounds('bump', { volume: 0.35 });
    })(this));
    yield* during(her.go(home.left, 4.0, steps), this.stare(() => her.root.position.clone().setY(1), dog));
    yield* wait(0.2);
    this.boards(her, 1);
    sounds('bump', { volume: 0.4 });
    her.watch(this.eye);
    engine.siren = true;
    engine.engine = 2.2;
    sounds('fire-engine', { volume: 0.95 });
    dog.watch(cab());
    this.aim = { yaw: rest.yaw + (this.isPortrait ? 3 : 5), pitch: rest.pitch, fov: rest.fov * 0.80, eager: 1.6 };
    // Somebody waves through the window.
    this.start('waves', him.act('wave', 1));
    yield* wait(0.75);

    const { at, yaw } = home.engine;
    const out = [at.clone(), at.clone().add(ahead(yaw, 3.0)), ...(this.isPortrait ? [down(4.2, 9.5)] : [down(3.1, 8.0)]), down(3.7, 4.0), down(3.7, -2), down(3.7, -14)];
    const siren = (loud: number): Script => every(2.2, (i) => { if (i) sounds('fire-engine', { volume: loud }); });
    // The puppy runs along as far as it may, and barks.
    this.start('along', (function* (): Script {
      yield* wait(0.5);
      sounds('dog', { volume: 0.8 });
      yield* dog.go([down(0.5, 4.3), down(-0.5, 5.0), down(-0.75, 5.5)], 2.6, { step: () => {} });
      yield* dog.turn(facing(1, -0.2));
      yield* dog.bark(2);
    })());
    yield* during(engine.drive(out, { pace: 10, speedsUp: 3.4, brakes: 4, stops: false }), siren(0.7), this.stare(cab, dog), after(0.3, during(wait(3.0), this.follow(() => engine.at(0, 1.5, 2), 40, 1.3))));

    // One only hears it. Then it comes round the corner at the far end.
    { const { x, z } = down(-34, 52); engine.stand(x, 0, z, facing(1, 0)); }
    sounds('fire-engine', { volume: 0.35 });
    dog.watch(down(-8, 40, 1.5));
    dog.tilt(1);
    this.aim = { yaw: this.isPortrait ? -17 : -15, pitch: rest.pitch - 1, fov: rest.fov * 0.70, eager: 1.3 };
    const back = [down(-34, 52), down(-20, 51.5), down(-8, 48), down(-3.2, 40), ...(this.isPortrait ? [down(0.8, 28)] : [down(-2.8, 28), down(-2.2, 20.5)]), at.clone().sub(ahead(yaw, 3.0)), at.clone()];
    yield* during(
      engine.drive(back, { pace: 12.5, speedsUp: 3, brakes: 3.6, from: 12 }), siren(0.8), this.stare(cab, dog),
      after(1.4, (function* (): Script { dog.tilt(0); yield* dog.go([down(0.2, 4.7), home.dog.at.clone()], 1.7); yield* dog.turn(home.dog.yaw); })()),
      after(3.0, () => { this.aim = null; }),
    );
    engine.engine = 1;
    sounds('dog', { volume: 0.6 });

    // Out they jump.
    const off = (who: Firefighter, line: readonly Vector3[], { at: to, yaw: way }: Place, late: number): Script => (function* (self: StationStreet): Script {
      yield* wait(late);
      const way0 = line[line.length - 1] as Vector3;
      const before = line[line.length - 2] as Vector3;
      who.sit(null);
      who.stand(way0.x, way0.z, atan2(before.x - way0.x, before.z - way0.z));
      engine.shove(-0.04, 0, 0);
      yield* who.go([...line.slice(0, -1).reverse(), to.clone()], 3.4, { ...steps, stops: true });
      who.watch(self.eye);
      yield* who.turnTo(who.facing + atan2(sin(way - who.facing), cos(way - who.facing)), 3, 0.26);
    })(this);
    yield* all(off(her, home.left, home.her, 0.1), off(him, home.right, home.him, 0.35), after(0.9, () => { engine.siren = false; }));
    this.settle();
    yield* all(her.thumbsUp(), dog.hop());
  }

  // --- the siren ------------------------------------------------------------------------------------------

  /** Nee-naw! Whoever is on the road hears it, and makes way. */
  private *makesWay(): Script {
    const { engine, scooter, rider, her, him, dog, sounds, rest } = this;
    engine.siren = true;
    sounds('siren', { volume: 0.9 });
    engine.ring();
    dog.pant(0);
    dog.show({ wide: 0.6 });
    const roof = engine.at(0, 2.7, 3.2);
    const way = roof.clone().sub(this.eye);
    this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch: atan2(way.y, hypot(way.x, way.z)) / RAD - 1.5, fov: rest.fov * 0.5, eager: 2.2 };
    this.watch(roof);
    yield* wait(1.7);
    // Here comes somebody.
    scooter.root.visible = true;
    const far = this.isPortrait ? 3.4 : 5.9;
    scooter.park(down(-far - 6, 3.4), facing(1, 0.3));
    sounds('scooter', { volume: 0.6 });
    this.aim = { yaw: this.isPortrait ? rest.yaw - 4 : -7, pitch: rest.pitch - 1, fov: rest.fov * 0.94, eager: 1.5 };
    const there = (): Vector3 => scooter.root.localToWorld(new Vector3(0, 1.3, 0));
    rider.show({ smile: 0.2, open: 0.3, wide: 0.6 });
    const stop = this.isPortrait ? down(0.75, 5.9) : down(0.15, 5.5);
    yield* during(scooter.ride([down(-far - 6, 3.4), down(-far, 5.6), down(-2.6, 6.9), down(-0.9, 6.5), stop], { pace: 6.5, speedsUp: 3, brakes: 3.2 }), this.stare(there, her, him, dog), after(1.2, () => { rider.watch(engine.at(0, 2.7, 3.2)); sounds('siren', { volume: 0.6 }); }));
    // Thank you!
    rider.show({ smile: 1, open: 0.5, wide: 0 });
    rider.watch(this.eye);
    yield* all(rider.wave('L', 1.2), her.act('wave', 1.1));
    engine.siren = false;
    rider.watch(down(4.6, 5.4, 1.3));
    sounds('scooter', { volume: 0.6 });
    yield* during(scooter.ride([stop, down(1.5, 5.6), down(4.0, 5.9), down(5.5, 3.4), down(5.6, -5)], { pace: 7, speedsUp: 3, brakes: 9 }), this.stare(there, her, him, dog), after(0.8, () => { this.aim = null; }));
    scooter.root.visible = false;
    this.settle();
  }

  // --- the puppy ------------------------------------------------------------------------------------------

  /** Woof! It wants to come along, and shows how fast it is. */
  private *plays(): Script {
    const { dog, her, home, sounds, isPortrait } = this;
    const { at, yaw } = home.dog;
    dog.pant(0);
    dog.show({ smile: 1, wide: 0.4 });
    this.closer(at, 0, isPortrait ? 0.95 : 0.8, 0.003, 1.8, isPortrait ? 17 : 26);
    yield* dog.bow(0.45);
    sounds('dog', { volume: 0.9 });
    yield* dog.bark(2);
    this.aim = null;
    const [x, z] = [at.x, at.z];
    const round = isPortrait ? [[0.9, 0.35], [0.7, -1.3], [-0.6, -1.9], [-1.2, -0.7], [-0.7, 0.5]] : [[1.5, 0.35], [2.6, -0.7], [1.6, -1.9], [-0.6, -1.6], [-1.6, -0.2], [-0.8, 0.55]];
    const line = round.map(([dx, dz]) => new Vector3(x + (dx as number), 0, z + (dz as number)));
    her.show({ smile: 1.1 });
    yield* during((function* (): Script { yield* dog.go([...line, at.clone().add(ahead(yaw, -0.25))], 2.9); yield* dog.turn(yaw); })(), this.stare(() => dog.place.clone().setY(0.3), her), this.leads());
    dog.watch(this.eye);
    yield* dog.hop(0.16);
    sounds('dog', { volume: 0.8 });
    yield* dog.bark(1);
    this.settle();
  }

  /** While it runs, it looks where it is going. */
  private *leads(): Script {
    const { dog } = this;
    for (;;) { dog.watch(dog.place.clone().add(ahead(dog.way, 2)).setY(0.35)); yield; }
  }

  /** Its lamps sweep over the wet stones, and its headlights lie on them. */
  private sweeps(): void {
    const { plate, engine } = this;
    if (!plate) return;
    const much = engine.beacons[0]?.strength ?? 0;
    plate.isSwept = much > 0.02;
    plate.beams.forEach((beam, i) => {
      const lamp = engine.beacons[i < 2 ? i : 0];
      if (!lamp) return;
      const at = i < 2 ? engine.at(i ? 0.55 : 1.07, 2.35, 4) : engine.at(i === 2 ? 0.68 : -0.68, 0.95, 4.3);
      beam.from.set(at.x, at.y, at.z, i < 2 ? lamp.way + engine.facing : engine.facing);
      if (i >= 2) beam.light.set(1, 0.84, 0.58).multiplyScalar(much * 7); else { if (i) beam.light.set(1, 0.05, 0.03); else beam.light.set(0.05, 0.20, 1); beam.light.multiplyScalar(this.calm ? 0 : much * 19); }
    });
  }

  protected live(dt: number, time: number): void {
    const { engine, her, him, dog, scooter, rider } = this;
    engine.update(dt, time);
    engine.flash(dt, this.eye, this.calm);
    this.sweeps();
    engine.root.updateMatrixWorld(true);
    for (const who of [her, him]) who.update(dt, time);
    dog.update(dt, time);
    if (scooter.root.visible) { scooter.update(dt, time); rider.update(dt, time); }
    this.shake = ease(this.shake, 0, 3, dt);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const camera = this.camera.clone();
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const { engine, dog } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('engine', engine.at(0, 0, 0.2).setY(0), 2.35, this.isPortrait ? 3.6 : 6.4), at('siren', engine.at(0, 2.45, 3.3), 0.75, 1.7), at('dog', dog.place.clone(), 0.55, 0.75)];
  }
}
