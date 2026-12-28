import { CylinderGeometry, Color, DirectionalLight, Group, Mesh, MeshBasicMaterial, PlaneGeometry, Quaternion, ShadowMaterial, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { Film, RAD } from './Film';
import { FireEngine } from './FireEngine';
import { lightOf, models, picture } from './files';
import { Firefighter } from './Firefighter';
import { Kitten } from './Kitten';
import { CLOSE } from './Pip';
import { Plate } from './Plate';
import type { Sounds } from './Shot';
import { BOUGH, PERCH, spot } from './street';

const { atan2, hypot, min, PI } = Math;
const PAWS = ['foreL', 'foreR', 'hindL', 'hindR'] as const;
const Y = new Vector3(0, 1, 0);

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly tan: Texture;
  readonly engine: GLTF;
  readonly firefighter: GLTF;
  readonly kitten: GLTF;
}
/** Where the foot of the ladder is, where its tip points, which rung she waits on, and how far she climbs. Then how far to the right the kitten sits, and where it goes to see her. */
interface Home { readonly heel: Vector3; readonly tip: Vector3; readonly rung: number; readonly climbs: number; readonly sits: number; readonly edge: number }
const WIDE: Home = { heel: spot(-3.05, 3.75), tip: spot(2.65, 2.34, 10.97), rung: 5, climbs: 3, sits: 0.60, edge: 0.03 };
const TALL: Home = { heel: spot(-2.45, 4.2), tip: spot(3.25, 2.79, 10.97), rung: 4, climbs: 3, sits: 0.40, edge: 0.02 };

/** The fourth page of the book about the fire engine: up, up, up goes the long ladder, to a kitten that has climbed too high. */
export class HighUp extends Film {
  private readonly engine: FireEngine;
  private readonly her: Firefighter;
  private readonly kitten: Kitten;
  private readonly sun = new DirectionalLight('#ffffff', 11);
  private home: Home = WIDE;
  /** Where the kitten sits on her, if it does: seen from the top of her helmet. */
  private rides: Vector3 | null = null;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<HighUp> {
    const [plate, water, around, tan, engine, firefighter, kitten] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), picture(at('cast/turnout-tan.webp')),
      models.loadAsync(at('cast/engine.glb')), models.loadAsync(at('cast/firefighter.glb')), models.loadAsync(at('cast/kitten.glb')),
    ]);
    const film = new HighUp(renderer, { plate, water, around, tan, engine, firefighter, kitten }, sounds);
    await film.warmUp([plate, water]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, PERCH.eye, { yaw: [-3.5, -1.5], top: 9.5, bottom: -30, across: [62, 36] }, { exposure: 1.0, contrast: 1.12 });
    this.camera.far = 90;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: PERCH.plate, water: files.water, eye: PERCH.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.92, 0.80);
    this.shadowed(this.sun, spot(-1.0, 5.5, 5), { left: -8, right: 8, bottom: -7, top: 7 }, 3072);
    this.sun.shadow.camera.far = 90;
    this.sun.shadow.normalBias = 0.014;
    this.sun.position.copy(PERCH.sun).multiplyScalar(40).add(this.sun.target.position);

    this.engine = new FireEngine(files.engine);
    this.engine.bare();
    this.her = new Firefighter(files.firefighter, { cloth: files.tan });
    this.her.measure();
    this.kitten = new Kitten(files.kitten);
    this.kitten.narrow = 0.5;
    const tree = this.tree();
    this.near.add(this.sun, this.sun.target, this.engine.root, this.her.root, this.kitten.root, tree);
    this.isPicky = true;
    for (const small of [this.her.root, this.kitten.root]) small.traverse((part) => part.layers.set(CLOSE));
    const ground = new Mesh(new PlaneGeometry(50, 40), new ShadowMaterial({ color: new Color(0.020, 0.020, 0.030), opacity: 0.74, depthWrite: false }));
    ground.rotation.x = -PI / 2;
    ground.position.copy(spot(0, 14, 0.004));
    ground.receiveShadow = true;
    ground.renderOrder = -2;
    this.near.add(ground);
    this.shades.push(ground);
    const under = (x: number, z: number, wide: number, long: number, dark: number): void => this.touch(() => ({ at: this.engine.root.localToWorld(new Vector3(x, 0, z)), yaw: this.engine.facing, up: 0 }), wide, long, dark);
    under(0, 0, 2.4, 8.6, 0.9);
    for (const x of [1, -1]) for (const [z, wide] of [[2.86, 0.42], [-2.86, 0.8]] as const) under(x * (z > 0 ? 1.03 : 0.86), z, wide, 0.62, 1.1);
    for (const paw of PAWS) this.touch(() => { const { at, up } = this.kitten.sole(paw); return { at, up: this.rides ? 9 : up + Math.max(0, at.y - this.on(at.x).y), yaw: this.kitten.way, ground: at.y - 0.004 }; }, 0.030, 0.036);
    this.place();
  }

  /** The bough is only in the picture. It hides whatever is behind it, and shadows fall on it. */
  private tree(): Group {
    const all_ = new Group();
    const [nothing, shade] = [new MeshBasicMaterial({ colorWrite: false }), new ShadowMaterial({ color: new Color(0.018, 0.016, 0.014), opacity: 0.72, depthWrite: false })];
    for (let i = 1; i < BOUGH.length; i += 1) {
      const [a, b] = [BOUGH[i - 1]!, BOUGH[i]!];
      const way = b.at.clone().sub(a.at);
      for (const [material, more] of [[nothing, 0.985], [shade, 1.03]] as const) {
        const part = new Mesh(new CylinderGeometry(b.thick * more, a.thick * more, way.length(), 28, 1, true), material);
        part.position.copy(a.at).add(b.at).multiplyScalar(0.5);
        part.quaternion.copy(new Quaternion().setFromUnitVectors(Y, way.clone().normalize()));
        part.receiveShadow = material === shade;
        part.renderOrder = material === shade ? -2 : -3;
        all_.add(part);
      }
    }
    return all_;
  }

  /** On top of the bough, so far to the right. */
  private on(right: number): Vector3 {
    let i = 1;
    while (i < BOUGH.length - 1 && right < BOUGH[i]!.at.x) i += 1;
    const [a, b] = [BOUGH[i - 1]!, BOUGH[i]!];
    const t = (right - a.at.x) / (b.at.x - a.at.x);
    const at = a.at.clone().lerp(b.at, t);
    return at.setY(at.y + (a.thick + (b.thick - a.thick) * t) * 0.97);
  }

  protected place(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { engine, her, kitten, home } = this;
    // Its cab points away from us, and the ladder comes back over its tail.
    engine.stand(home.heel.x, 0, home.heel.z - 4.12, PI);
    engine.root.updateMatrixWorld(true);
    engine.siren = false;
    void this.instant(engine.move(engine.towards(home.tip), 0.001));
    void this.instant(engine.brace(true, 0.001));
    engine.settled();
    her.rest();
    her.visor = 1;
    her.climbs(() => engine.rungs, home.rung);
    this.rides = null;
    kitten.narrow = 0.5;
    const at = this.on(home.sits);
    kitten.stand(at.x, at.y, at.z, this.kittenYaw);
    void this.instant(kitten.sit());
    this.settle();
  }

  /** Does all of something at once. */
  private instant(script: Script): void {
    script.next();
    for (let i = 0; i < 400; i += 1) if (script.next(0.05).done) return;
  }

  /** Along the bough towards her, and a little to us. */
  private get kittenYaw(): number {
    return -PI / 2 + 0.75;
  }

  protected watch(at: Vector3): void {
    this.her.watch(at);
    this.kitten.watch(at);
  }

  protected settle(): void {
    const { her, kitten } = this;
    this.watch(this.eye);
    her.show({ smile: 0.85, brows: 0, wide: 0, jaw: 0 });
    her.offers(null);
    kitten.show({ smile: 0.3, open: 0, wide: 0 });
    kitten.wag(0.5);
    kitten.tilt(0);
  }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'ladder') return { id: 'look', script: this.lookRound(this.engine.rungs.at(26), 1.6) };
    if (id === 'climber') return { id: 'hello', script: this.nods() };
    return { id: 'hello', script: this.wonders() };
  }

  protected override isSolo(): boolean {
    return true;
  }

  protected does(id: string): Script | null {
    return id === 'ladder' ? this.rises() : id === 'climber' ? this.climbs() : id === 'kitten' ? this.leaps() : null;
  }

  private *nods(): Script {
    this.her.show({ smile: 1.2, brows: 0.4 });
    yield* wait(1.1);
    this.settle();
  }

  private *wonders(): Script {
    this.kitten.tilt(1);
    this.kitten.show({ wide: 0.5 });
    yield* wait(1.2);
    this.settle();
  }

  private sees(at: Vector3, fov: number, eager: number, lift = 0, soft = 0): void {
    const way = at.clone().sub(this.eye);
    const pitch = atan2(way.y, hypot(way.x, way.z)) / RAD + lift;
    this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch: min(pitch, PERCH.plate.top - 1 - fov / 2), fov, eager, soft };
  }

  private get face(): Vector3 { return this.her.head; }

  // --- the ladder -----------------------------------------------------------------------------------------

  /** Up, up, up, and she holds on tight. */
  private *rises(): Script {
    const { engine, her, kitten, sounds, home, rest } = this;
    const low = engine.reached;
    const high = { ...low, out: low.out + (this.isPortrait ? 2.0 : 2.3) };
    engine.engine = 2;
    her.show({ smile: 0.6, brows: 0.5, wide: 0.5 });
    her.watch(home.tip);
    yield* wait(0.25);
    sounds('ladder', { volume: 0.9 });
    const follows = every(0.05, () => { kitten.watch(this.face); this.sees(this.face.add(new Vector3(0.15, -0.15, 0)), rest.fov * 0.8, 1.6); });
    yield* during(engine.move(high, 3.0), follows, every(1.4, (i) => { if (i) sounds('ladder', { volume: 0.6 }); }));
    // What a view! It sways a little up there.
    her.show({ smile: 1.4, brows: 0.6, wide: 0.2, jaw: 0.12 });
    her.watch(this.eye);
    yield* during(wait(1.5), every(0.05, () => { kitten.watch(this.face); }));
    sounds('ladder', { volume: 0.7 });
    her.show({ smile: 0.9, jaw: 0, wide: 0 });
    this.aim = null;
    yield* during(engine.move(low, 2.6), every(0.05, () => { kitten.watch(this.face); }));
    engine.engine = 1;
    this.settle();
    yield* wait(0.4);
  }

  // --- the climber ----------------------------------------------------------------------------------------

  /** Hand over hand, until she can reach the kitten. It is a brave one: it comes to smell at her glove. */
  private *climbs(): Script {
    const { her, kitten, sounds, home, isPortrait } = this;
    const step = (): void => sounds('boots', { volume: 0.5 });
    her.watch(this.on(home.edge).setY(this.eye.y));
    kitten.watch(this.face);
    kitten.show({ wide: 0.5 });
    this.sees(this.on(-0.35).setY(this.eye.y - 0.42), isPortrait ? 50 : 31, 1.2);
    yield* all(
      during(her.climb(home.climbs, 0.80, step), every(0.05, () => kitten.watch(this.face))),
      after(0.5, (function* (self: HighUp): Script { yield* kitten.rise(); yield* kitten.go([self.on(home.edge)], 0.45); })(this)),
    );
    // Hello, little one.
    const nose = this.on(home.edge).add(new Vector3(-0.235, 0.20, 0.03));
    her.offers(nose, 'L');
    her.watch(kitten.place.clone().add(new Vector3(0, 0.25, 0)));
    her.show({ smile: 1.3, brows: 0.4 });
    kitten.watch(nose);
    yield* wait(0.7);
    kitten.show({ smile: 1, wide: 0 });
    sounds('purr', { volume: 0.8 });
    yield* during(kitten.bow(0.8), wait(1.0));
    kitten.watch(this.face);
    yield* kitten.meow();
    sounds('cat', { volume: 0.6 });
    her.offers(null);
    yield* wait(0.25);
    this.aim = null;
    yield* all(her.climb(-home.climbs, 0.74, step), after(0.3, this.goesHome()));
    this.settle();
    yield* wait(0.3);
  }

  /** Back to where it sat. */
  private *goesHome(): Script {
    const { kitten, home } = this;
    yield* kitten.turn(PI / 2);
    yield* kitten.go([this.on(home.sits)], 0.5);
    yield* kitten.turn(this.kittenYaw);
    yield* kitten.sit();
  }

  // --- the kitten -----------------------------------------------------------------------------------------

  /** Miaow! That helmet looks like a good place to sit. */
  private *leaps(): Script {
    const { her, kitten, sounds, home, isPortrait } = this;
    this.sees(kitten.place.clone().add(new Vector3(-0.05, 0.20, 0)), isPortrait ? 24 : 15, 1.8, 0, 0.002);
    sounds('cat', { volume: 0.9 });
    yield* kitten.meow(0.8);
    yield* kitten.rise();
    kitten.watch(this.top);
    her.watch(kitten.place.clone().add(new Vector3(0, 0.25, 0)));
    kitten.wag(1);
    this.sees(this.on(-0.30).setY(this.eye.y - 0.38), isPortrait ? 54 : 37, 1.7);
    yield* kitten.go([this.on(home.edge)], 0.6);
    her.show({ brows: 0.8, wide: 1, smile: 0.4 });
    yield* wait(0.35);
    // Here it comes!
    sounds('boing', { volume: 0.5 });
    yield* kitten.leap(this.top, 0.12, this.wayTo(this.top));
    this.rides = new Vector3();
    her.watch(this.eye.clone().setY(this.eye.y + 1.2));
    her.show({ brows: 0.6, wide: 0.5, smile: 1.3, jaw: 0.1 });
    this.sees(this.top.add(new Vector3(0, -0.12, 0)), isPortrait ? 32 : 21, 1.6, 0, 0.002);
    yield* kitten.turn(this.wayTo(this.eye));
    kitten.watch(this.eye);
    kitten.show({ smile: 1 });
    sounds('purr', { volume: 0.9 });
    yield* kitten.sit();
    yield* wait(1.5);
    her.watch(this.eye);
    yield* kitten.rise();
    // And back to its tree.
    this.sees(this.on(-0.30).setY(this.eye.y - 0.38), isPortrait ? 54 : 37, 1.7);
    const back = this.on(home.edge + 0.08);
    kitten.watch(back.clone().add(new Vector3(0.5, 0.1, 0)));
    yield* kitten.turn(this.wayTo(back));
    this.rides = null;
    her.watch(back);
    yield* kitten.leap(back, 0.18, PI / 2 + 0.1);
    this.aim = null;
    sounds('cat', { volume: 0.5 });
    yield* kitten.go([this.on(home.sits)], 0.6);
    yield* kitten.turn(this.kittenYaw);
    yield* kitten.sit();
    this.settle();
  }

  private wayTo(at: Vector3): number {
    const { place } = this.kitten;
    return atan2(at.x - place.x, at.z - place.z);
  }

  /** The top of her helmet. */
  private get top(): Vector3 { return this.her.crown; }

  // --- every picture --------------------------------------------------------------------------------------

  protected live(dt: number, time: number): void {
    const { engine, her, kitten } = this;
    engine.update(dt, time);
    engine.root.updateMatrixWorld(true);
    her.update(dt, time);
    if (this.rides) kitten.carry(this.top);
    kitten.update(dt, time);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera } = this;
    const { x, y, z } = this.kitten.place;
    const feet = this.engine.rungs.at(this.home.rung);
    const up = this.engine.rungs.at(this.home.rung + 10);
    return [
      this.box('kitten', new Vector3(x, y - 0.03, z), 0.44, 0.42, camera, width, height),
      this.box('climber', new Vector3(feet.x, feet.y, feet.z), 1.72, 0.72, camera, width, height),
      this.box('ladder', new Vector3(up.x, up.y - 0.4, up.z), 1.2, 0.8, camera, width, height),
    ];
  }
}
