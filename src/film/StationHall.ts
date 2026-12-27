import { Color, CylinderGeometry, DirectionalLight, Group, Mesh, MeshStandardMaterial, PlaneGeometry, PointLight, Quaternion, ShadowMaterial, TorusGeometry, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import type { PickTarget } from '../core/pick';
import { after, all, wait, type Script } from '../core/script';
import { ease } from '../core/spring';
import { Bell } from './Bell';
import { Film, RAD } from './Film';
import { lightOf, models, picture } from './files';
import { Firefighter } from './Firefighter';
import { building, HALL, spot } from './hall';
import { Motes } from './Motes';
import { Plate } from './Plate';
import type { Sounds } from './Shot';
import type { Side } from './Pip';

const { cos, max, PI, sin, tan } = Math;
const Y = new Vector3(0, 1, 0);
const SIDES = ['L', 'R'] as const;

interface Files {
  readonly plate: Texture;
  readonly shine: Texture;
  readonly alarmA: Texture;
  readonly alarmB: Texture;
  readonly around: Texture;
  readonly tan: Texture;
  readonly firefighter: GLTF;
  readonly crew: GLTF;
  readonly bell: GLTF;
}

/** Where everybody is. The bell stands on one side in a wide picture, and between them in a tall one. */
const HERS = { at: spot(0.40, 5.02), yaw: 0.02 };
const BOOTS = spot(0.40, 4.70);
const BELL = { wide: { at: spot(-2.62, 5.5), yaw: 0.42 }, tall: { at: spot(-0.40, 6.5), yaw: 0.06 } };
const HELMET = { at: spot(0.90, 5.12, HALL.chest.y + 0.150), turn: new Quaternion().setFromAxisAngle(Y, -0.42) };
/** Which way somebody faces who has just come down the pole, and how high up they wait for their turn. */
const [LANDS, WAITS] = [0.24, 4.5];
/** Past us, and out through the gate. */
const [OUT_LEFT, OUT_RIGHT] = [[spot(-1.72, 4.1), spot(-1.95, 2.5), spot(-2.05, 0.6), spot(-2.05, -1.4)], [spot(0.95, 3.7), spot(1.45, 2.4), spot(1.62, 0.6), spot(1.62, -1.4)]] as const;

/** The first page of the book about the fire engine: the bell rings, and down they come. */
export class StationHall extends Film {
  private readonly her: Firefighter;
  /** The two who slide down the pole, in turn: one of them is down here, and the other is upstairs. */
  private readonly crew: readonly [Firefighter, Firefighter];
  private down = 0;
  private readonly bell: Bell;
  private readonly motes: Motes;
  private readonly sun = new DirectionalLight('#ffffff', 11);
  private readonly red = new PointLight(new Color(1, 0.05, 0.02), 0, 14, 1.6);
  /** How strongly the red lamps want to shine. */
  private alert = 0.24;
  private danger = 0.24;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<StationHall> {
    const [plate, shine, alarmA, alarmB, around, tan, firefighter, crew, bell] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('alarm-a.webp')), picture(at('alarm-b.webp')), picture(at('around.webp'), false), picture(at('cast/turnout-tan.webp')),
      models.loadAsync(at('cast/firefighter.glb')), models.loadAsync(at('cast/crew.glb')), models.loadAsync(at('bell.glb')),
    ]);
    const film = new StationHall(renderer, { plate, shine, alarmA, alarmB, around, tan, firefighter, crew, bell }, sounds);
    await film.warmUp([plate, shine, alarmA, alarmB]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, HALL.eye, { yaw: [0, -0.9], top: 20.5, bottom: -18.2, across: [56, 37], lift: 2 }, { exposure: 1.0, contrast: 1.12 });
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: HALL.plate, layers: [files.alarmA, files.alarmB], water: files.shine, polish: true, eye: HALL.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.72, 0.45);
    this.shadowed(this.sun, spot(0, 5, 1.2), { left: -4.2, right: 4.2, bottom: -2.6, top: 4.2 }, 2048);
    this.sun.position.copy(HALL.sun).multiplyScalar(13).add(this.sun.target.position);
    this.red.position.copy(spot(0.6, 4.6, 3.6));

    this.her = new Firefighter(files.firefighter, { cloth: files.tan });
    const dark = new Map<string, MeshStandardMaterial>(this.her.suits);
    const again = (): GLTF => ({ ...files.crew, scene: clone(files.crew.scene) as Group });
    // The others wear dark coats of the same make.
    const cloth = this.her.suits.get('turnout') as MeshStandardMaterial;
    const other = cloth.clone();
    other.map = this.her.printed;
    dark.set('turnout', other);
    const wears = { suits: dark } as unknown as Firefighter;
    this.crew = [new Firefighter(again(), { like: wears }), new Firefighter(again(), { like: wears })];
    this.bell = new Bell(files.bell);
    this.motes = new Motes(420, spot(-4.5, 11, 0.1), spot(4.5, 1, 4.2), [3.2, 5.6], tan(15 * RAD) / cos(22 * RAD), new Color(1.25, 0.9, 0.58));

    const hidden = building();
    this.shades.push(...(hidden.children as Mesh[]));
    for (const who of [this.her, ...this.crew]) who.measure();
    this.near.add(this.sun, this.sun.target, this.red, hidden, this.pole(), this.her.root, this.her.empty.L, this.her.empty.R, ...this.crew.map((c) => c.root), this.bell.root, this.motes.points);
    // Whatever stands here throws a shadow on the floor of the picture.
    const floor = new Mesh(new PlaneGeometry(14, 16), new ShadowMaterial({ color: new Color(0.018, 0.018, 0.026), opacity: 0.66, depthWrite: false }));
    floor.rotation.x = -PI / 2;
    floor.position.copy(spot(0, 7, 0.003));
    floor.receiveShadow = true;
    floor.renderOrder = -2;
    this.near.add(floor);
    this.shades.push(floor);
    for (const who of [this.her, ...this.crew]) for (const s of SIDES) this.touch(() => who.foot(s), 0.14, 0.24);
    for (const s of SIDES) this.touch(() => ({ at: new Vector3().setFromMatrixPosition(this.her.empty[s].matrixWorld).setX(BOOTS.x + this.beside(s)).setZ(BOOTS.z), yaw: HERS.yaw, up: this.her.empty[s].visible ? 0 : 9 }), 0.13, 0.22);
    this.touch(() => ({ at: this.bell.root.position, yaw: this.bell.root.rotation.y, up: 0 }), 0.2, 0.2);
    this.place();
  }

  /** The pole itself: brass, and polished by a thousand pairs of trousers. */
  private pole(): Group {
    const all = new Group();
    const brass = new MeshStandardMaterial({ color: new Color(0.80, 0.55, 0.22), metalness: 1, roughness: 0.16 });
    const rod = new Mesh(new CylinderGeometry(0.036, 0.036, 6.6, 40), brass);
    rod.position.copy(HALL.pole).setY(3.36);
    const foot = new Mesh(new CylinderGeometry(0.075, 0.095, 0.05, 40), brass);
    foot.position.copy(HALL.pole).setY(0.094);
    const ring = new Mesh(new TorusGeometry(0.044, 0.012, 12, 40), brass);
    ring.rotation.x = PI / 2;
    ring.position.copy(HALL.pole).setY(0.125);
    for (const part of [rod, foot, ring]) { part.castShadow = part.receiveShadow = true; all.add(part); }
    return all;
  }

  /** How far to the side of the middle a boot stands. */
  private beside(s: Side): number {
    return s === 'L' ? 0.135 : -0.135;
  }

  protected place(): void {
    const { her, crew, bell } = this;
    const at = this.isPortrait ? BELL.tall : BELL.wide;
    bell.stand(at.at, at.yaw);
    bell.rings = false;
    this.alert = 0.24;
    for (const who of [her, ...crew]) who.rest();
    her.stand(HERS.at.x, HERS.at.z, HERS.yaw);
    for (const s of SIDES) { her.leaveBoot(s, BOOTS.x + this.beside(s), BOOTS.z, HERS.yaw + (s === 'L' ? 0.13 : -0.13)); her.wearsBoot(s, false); }
    her.leaveHelmet(HELMET.at, HELMET.turn);
    her.visor = 1;
    this.waits(crew[this.down] as Firefighter);
    this.upstairs(crew[1 - this.down] as Firefighter);
    this.settle();
  }

  /** One of them stands at the foot of the pole, with a hand on it. */
  private waits(who: Firefighter): void {
    who.hang(HALL.pole, 0, LANDS);
    who.rest();
    who.holds(HALL.pole);
  }

  private upstairs(who: Firefighter): void {
    who.rest();
    who.hang(HALL.pole, WAITS, LANDS - 0.9);
  }

  protected watch(at: Vector3): void {
    for (const who of [this.her, ...this.crew]) if (!who.isAway) who.watch(at);
  }

  protected settle(): void {
    this.watch(this.eye);
    this.her.show({ smile: 0.8, brows: 0, wide: 0, jaw: 0 });
    for (const who of this.crew) who.show({ smile: 0.8, brows: 0, wide: 0, jaw: 0 });
  }

  protected override hush(): void {
    if (this.her.isActing) this.her.stop();
  }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'boots') return { id: 'wave', script: this.her.act('wave', 1) };
    if (id === 'bell') return { id: 'hello', script: this.tinkles() };
    return { id: 'look', script: this.lookRound(spot(HALL.pole.x, -HALL.pole.z, 3.4), 2.0) };
  }

  protected does(id: string): Script | null {
    return id === 'pole' ? this.slides() : id === 'bell' ? this.rings() : id === 'boots' ? this.dresses() : null;
  }

  /** Whee! Whoever is down here runs off, and the next one comes down. */
  private *slides(): Script {
    const { her, crew, sounds, isPortrait } = this;
    const [first, next] = [crew[this.down] as Firefighter, crew[1 - this.down] as Firefighter];
    const { rest } = this;
    first.holds(null);
    first.watch(spot(-1.9, 0, 1.5));
    this.aim = { yaw: isPortrait ? -8.5 : -7, pitch: rest.pitch + (isPortrait ? 7 : 5.5), fov: rest.fov * (isPortrait ? 0.94 : 0.90), eager: 2.4 };
    this.start('out', this.runsOff(first));
    sounds('slide', { volume: 0.9, delay: 0.12 });
    const landing = next.slide(LANDS, () => {
      sounds('boots', { volume: 0.9 });
      this.shake = 0.35;
      this.aim = { yaw: isPortrait ? -8 : -6, pitch: rest.pitch, fov: rest.fov * (isPortrait ? 0.86 : 0.80), eager: 2.2 };
    });
    her.show({ smile: 1.1, brows: 0.4, jaw: 0.1 });
    let done = false;
    const watches = (function* (self: StationHall): Script { while (!done) { her.watch(next.root.position.clone().setY(next.air + 1.5)); self.shake = max(0, self.shake - 0.02); yield; } })(this);
    yield* all(watches, (function* (): Script { yield* landing; done = true; })());
    next.holds(HALL.pole);
    next.watch(this.eye);
    this.down = 1 - this.down;
    this.shake = 0;
    yield* all(next.thumbsUp(), her.act('clap', 1.1));
    this.aim = null;
    this.settle();
  }

  private *runsOff(who: Firefighter): Script {
    yield* who.go(OUT_LEFT, 3.7, { starts: 0.5, step: () => this.sounds('steps', { volume: 0.4, length: 0.22 }) });
    this.upstairs(who);
  }

  /** Ring, ring! The hall is full of red light, and everybody looks up. */
  private *rings(): Script {
    const { bell, her, sounds, isPortrait, rest } = this;
    const at = bell.heart;
    this.watch(at);
    her.show({ smile: 0.2, brows: 0.8, wide: 0.7, jaw: 0.12 });
    her.sink(0.03);
    this.aim = { yaw: isPortrait ? rest.yaw : rest.yaw - 6.5, pitch: rest.pitch + 1.2, fov: rest.fov * (isPortrait ? 0.84 : 0.80), eager: 1.8 };
    bell.rings = true;
    this.alert = 1;
    sounds('alarm', { volume: 0.85 });
    yield* wait(0.55);
    her.sink(0);
    yield* wait(1.1);
    // She looks at us: that means us!
    her.watch(this.eye);
    her.show({ smile: 0.9, brows: 0.5, wide: 0.3, jaw: 0.05 });
    yield* wait(1.15);
    bell.rings = false;
    this.alert = 0.24;
    yield* all(her.thumbsUp(), after(0.4, wait(0.9)));
    this.aim = null;
    this.settle();
  }

  private *tinkles(): Script {
    this.bell.rings = true;
    this.alert = 0.6;
    this.watch(this.bell.heart);
    yield* wait(0.28);
    this.bell.rings = false;
    yield* wait(1.1);
    this.alert = 0.24;
    this.settle();
  }

  /** Quick, quick: into the boots, on with the helmet, and off she goes. A moment later she is back, because it was only practice. */
  private *dresses(): Script {
    const { her, sounds, isPortrait } = this;
    const closer = (x: number, from: number, to: number): void => this.closer({ x, z: BOOTS.z }, from, to, 0.004, 1.9, isPortrait ? 15 : 30);
    closer(0.45, 0.0, 1.9);
    her.show({ smile: 0.8, brows: 0.3 });
    her.watch(BOOTS.clone().setY(0.2));
    for (const s of SIDES) {
      const into = her.stepTo(s, BOOTS.x + this.beside(s), BOOTS.z, 0.37, 0.72);
      yield* all(into, after(0.60, this.now(() => { her.wearsBoot(s, true); sounds('boots', { volume: 0.7, length: 0.3 }); })), after(0.15, her.shiftTo(BOOTS.x, HERS.at.z + (BOOTS.z - HERS.at.z) * (s === 'L' ? 0.45 : 1), 0.6)));
    }
    her.sink(0.03);
    yield* wait(0.12);
    her.sink(0);
    // The helmet waits on the chest beside her.
    her.watch(HELMET.at);
    yield* her.turnTo(0.95, 3, 0.30);
    yield* her.takeHelmet(() => sounds('helmet', { volume: 0.8 }));
    her.watch(this.eye);
    her.show({ smile: 1.2, brows: 0.3, jaw: 0.05 });
    yield* her.turnTo(0.05, 3, 0.28);
    yield* her.thumbsUp();
    // And off to the fire.
    her.watch(spot(1.6, -1, 1.5));
    this.aim = null;
    yield* her.go(OUT_RIGHT, 3.6, { starts: 0.5, step: () => sounds('steps', { volume: 0.45, length: 0.22 }) });
    her.stand(1.75, -0.2, PI);
    yield* wait(0.4);
    her.watch(spot(0.6, 5, 1.4));
    yield* her.go([spot(1.35, 2.2), spot(1.0, 3.6), spot(0.60, 4.55), spot(0.44, 4.72)], 2.7, { stops: true, step: () => sounds('steps', { volume: 0.25, length: 0.2 }) });
    her.watch(HELMET.at);
    yield* her.turnTo(this.nearest(her.facing, 0.95), 3, 0.30);
    yield* her.putBack();
    her.watch(this.eye);
    yield* all(her.turnTo(HERS.yaw, 3, 0.30), her.shiftTo(BOOTS.x, BOOTS.z, 0.8));
    for (const s of SIDES) {
      this.start(`leaves-${s}`, after(0.2, this.now(() => { her.leaveBoot(s, BOOTS.x + this.beside(s), BOOTS.z, HERS.yaw + (s === 'L' ? 0.13 : -0.13)); her.wearsBoot(s, false); })));
      yield* all(her.stepTo(s, HERS.at.x + this.beside(s), HERS.at.z, 0.37, 0.66), after(0.15, her.shiftTo(HERS.at.x, BOOTS.z + (HERS.at.z - BOOTS.z) * (s === 'L' ? 0.45 : 1), 0.5)));
    }
    this.settle();
  }

  private *now(what: () => void): Script {
    what();
  }

  /** The same way round, without a whole turn. */
  private nearest(from: number, to: number): number {
    return from + Math.atan2(sin(to - from), cos(to - from));
  }

  protected live(dt: number, time: number): void {
    const { plate, bell, crew } = this;
    for (const who of [this.her, ...crew]) who.update(dt, time);
    // The red lamps swell and fade in turn, once a second. They never flash.
    this.danger = ease(this.danger, this.alert, 3, dt);
    const beat = time * 2 * PI * 0.95;
    const [a, b] = [(0.5 - 0.5 * cos(beat)) ** 1.5 * this.danger, (0.5 + 0.5 * cos(beat)) ** 1.5 * this.danger];
    if (plate) [plate.shares[0], plate.shares[1]] = [a, b];
    this.red.intensity = 26 * a + 5 * b;
    bell.glow = a;
    bell.update(dt, time);
    this.motes.update(this.calm ? 0 : time);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const camera = this.camera.clone();
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('pole', HALL.pole.clone().setY(0), 2.5, 0.85), at('bell', this.bell.root.position.clone().setY(1.5), 0.95, 0.5), at('boots', spot(0.62, 4.9), 1.75, 1.0)];
  }
}

