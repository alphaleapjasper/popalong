import { Color, DirectionalLight, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type MeshStandardMaterial, type Object3D, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, curves, during, over, wait, type Script } from '../core/script';
import { Bunny } from './Bunny';
import { Bus } from './Bus';
import { Dust } from './Dust';
import { Film, RAD } from './Film';
import { lightOf, models, picture } from './files';
import { Plate } from './Plate';
import { Signal } from './Signal';
import type { Sounds } from './Shot';
import { DOWN, street, TOWN, unseen } from './town';

const { atan2, PI, random } = Math;
/** How far across the street the middle of the bus is, at its stop. */
const LANE = TOWN.kerb + 1.72;
const REST = 10.2;
/** How far along the street its door is when it picks somebody up. */
const DOORSTEP = 5.2;

interface Files {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly bus: GLTF;
  readonly signal: GLTF;
  readonly bunny: GLTF;
  readonly suitcase: GLTF;
  readonly crate: GLTF;
}

/** The first page of the bus book: beep, beep! Here comes the big red bus. */
export class BusStop extends Film {
  private readonly bus: Bus;
  private readonly bunny: Bunny;
  private readonly signal: Signal;
  /** Whoever is small needs something to stand on. */
  private readonly crate: Object3D;
  private readonly spray = new Dust(9.81, 1800, new Color(0.62, 0.66, 0.70), 0.55);
  private readonly sun = new DirectionalLight('#ffffff', 10.5);
  private home = { at: new Vector3(), yaw: 0 };
  /** Where the bunny is on the bus, and which way it looks there, as the bus itself sees it. It goes wherever that goes. */
  private riding: { readonly at: Vector3; yaw: number } | null = null;
  private away = false;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<BusStop> {
    const [plate, water, around, bus, signal, bunny, suitcase, crate] = await Promise.all([
      picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), models.loadAsync(at('cast/bus.glb')), models.loadAsync(at('cast/signal.glb')), models.loadAsync(at('cast/bunny.glb')), models.loadAsync(at('cast/suitcase.glb')), models.loadAsync(at('cast/crate.glb')),
    ]);
    const film = new BusStop(renderer, { plate, water, around, bus, signal, bunny, suitcase, crate }, sounds);
    await film.warmUp([plate, water]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, TOWN.eye, { yaw: [-1.0, 1.5], top: 21.5, bottom: -17.5, across: [56, 33] }, { exposure: 0.98, contrast: 1.12 });
    this.camera.far = 220;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.plate = new Plate({ plate: files.plate, frame: TOWN.plate, water: files.water, eye: TOWN.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.92, 0.80);
    this.shadowed(this.sun, street(9, 4, 1), { left: -17, right: 17, bottom: -10, top: 12 }, 3072);
    this.sun.shadow.camera.far = 130;
    this.sun.shadow.radius = 2;
    this.sun.shadow.normalBias = 0.02;
    this.sun.position.copy(TOWN.sun).multiplyScalar(60).add(this.sun.target.position);
    this.near.add(this.sun, this.sun.target);

    this.bus = new Bus(files.bus);
    const load = files.suitcase.scene;
    load.traverse((o) => { if (o instanceof Mesh) o.castShadow = o.receiveShadow = true; });
    load.rotation.y = PI / 2 - 0.30;
    this.bunny = new Bunny(files.bunny, load);
    this.signal = new Signal(files.signal);
    this.signal.root.scale.setScalar(0.86);
    this.crate = files.crate.scene;
    this.crate.traverse((o) => { if (o instanceof Mesh) { o.castShadow = o.receiveShadow = true; const m = o.material as MeshStandardMaterial; m.aoMap = m.roughnessMap; } });
    const hidden = unseen();
    this.near.add(hidden, this.crate, this.bus.root, this.bunny.root, this.signal.root, this.spray.points);
    this.shades.push(...(hidden.children as Mesh[]));
    const shade = new Mesh(new PlaneGeometry(90, 90), new ShadowMaterial({ color: new Color(0.012, 0.016, 0.026), opacity: 0.72, depthWrite: false }));
    shade.rotation.x = -PI / 2;
    shade.position.set(0, 0.004, -20);
    shade.receiveShadow = true;
    shade.renderOrder = -2;
    this.near.add(shade);
    this.shades.push(shade);
    // Under something this large there is hardly any light, even where the sun does not come from that side.
    for (const [x, z, wide, long] of [[0, 0.3, 2.5, 7.8], [0.95, 3.41, 0.42, 0.62], [-0.95, 3.41, 0.42, 0.62], [0.88, -1.74, 0.62, 0.62], [-0.88, -1.74, 0.62, 0.62]] as const) {
      this.touch(() => { const { place, facing } = this.bus; const [s, c] = [Math.sin(facing), Math.cos(facing)]; return { at: new Vector3(place.x + x * c + z * s, 0, place.z - x * s + z * c), yaw: facing, up: 0 }; }, wide, long, wide > 2 ? 0.95 : 1.1);
    }
    for (const side of ['L', 'R'] as const) this.touch(() => this.bunny.sole(side), 0.075, 0.19, 1);
    this.touch(() => ({ at: this.crate.position, yaw: this.crate.rotation.y, up: 0 }), 0.46, 0.40, 1.2);
    this.touch(() => ({ at: this.signal.root.position, yaw: 0, up: 0 }), 0.22, 0.22, 1);
    this.place();
  }

  protected place(): void {
    const { bus, bunny, signal } = this;
    const at = street(REST, LANE);
    bus.stand(at.x, 0, at.z, DOWN);
    const [rabbit, light] = this.isPortrait ? [street(3.0, 0.78), street(3.0, 2.34)] : [street(3.05, 0.22), street(2.25, 2.66)];
    rabbit.y = CRATE;
    this.crate.position.copy(rabbit).setY(0);
    this.crate.rotation.y = DOWN + 0.42;
    this.home = { at: rabbit, yaw: atan2(-rabbit.x, -rabbit.z) - 0.25 };
    bunny.stand(rabbit.x, CRATE, rabbit.z, this.home.yaw);
    signal.root.position.copy(light);
    signal.root.rotation.y = atan2(-light.x, -light.z) + 0.12;
    signal.show('red', 'wait');
    this.settle();
  }

  protected watch(at: Vector3): void {
    this.bunny.watch(at);
  }

  protected settle(): void {
    this.bunny.watch(this.eye);
    this.bunny.show({ smile: 0.35, open: 0, wide: 0, ears: 1 });
  }

  protected greets(id: string): { readonly id: 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'bunny') return { id: 'wave', script: this.bunny.wave('L', 1) };
    if (id === 'light') return { id: 'hello', script: this.signal.blink('red') };
    return { id: 'hello', script: this.wink() };
  }

  private *wink(): Script {
    this.bus.signal(1.6);
    yield* wait(1.6);
  }

  protected override isSolo(id: string): boolean {
    return id === 'bus' || id === 'light';
  }

  protected override canStart(id: string): boolean {
    // Whoever is on the bus, or on the way to it, cannot be left behind.
    return !this.away || id === 'light';
  }

  protected does(id: string): Script | null {
    return id === 'bus' ? this.busDoes() : id === 'bunny' ? this.bunnyDoes() : id === 'light' ? this.lightDoes() : null;
  }

  private *busDoes(): Script {
    this.sounds('bus', { volume: 0.9 });
    this.bunny.show({ wide: 0.8, ears: 1.1 });
    this.bunny.watch(this.bus.at(0, 1.4, 4));
    yield* this.bus.toot();
    yield* this.signal.go();
    yield* this.round();
  }

  private *lightDoes(): Script {
    this.sounds('traffic-light', { volume: 0.8 });
    this.aim = { yaw: this.rest.yaw - 3, pitch: this.rest.pitch, fov: this.rest.fov * 0.93, eager: 1.0 };
    this.bunny.watch(this.signal.head);
    yield* this.signal.blink('wait');
    this.signal.show('red', 'amber');
    yield* wait(0.6);
    this.signal.show('green');
    yield* this.round();
  }

  /** Away it goes, past us, once round the houses, and back to its stop. */
  private *round(): Script {
    const { bus, bunny } = this;
    const splash = (wheel: Vector3, speed: number): void => this.splash(wheel, speed);
    const follow = (function* (self: BusStop): Script { for (;;) { self.bunny.watch(self.bus.at(0, 1.9, 3)); yield; } })(this);
    bus.signal(2.5);
    this.aim = { yaw: this.rest.yaw - 5, pitch: this.rest.pitch + 0.8, fov: this.rest.fov * 1.02, eager: 0.7 };
    const out = [REST, 4, -2, -9, -17].map((along, i) => street(along, LANE + [0, 0.12, 0.5, 0.8, 0.9][i]!));
    yield* during(bus.drive(out, { pace: 9, speedsUp: 1.9, brakes: 3, stops: false }, splash), follow, after(1.6, bunny.wave('L', 1.3)));
    // Now it is somewhere behind the houses.
    yield* all(this.signal.halt(), wait(0.35));
    this.sounds('bus', { volume: 0.35, delay: 0.5 });
    bunny.watch(street(55, LANE, 1));
    bunny.show({ smile: 0.8 });
    this.aim = null;
    this.signal.show('green', 'wait');
    yield* during(bus.drive(BACK, { pace: 11.5, speedsUp: 2, brakes: 2.3, from: 9 }, splash), follow, after(4.4, (function* (self: BusStop): Script { yield* self.signal.halt(); self.signal.show('red', 'wait'); })(this)));
    bus.stand(...street(REST, LANE).toArray(), DOWN);
    bunny.show({ smile: 1, open: 0.6 });
    yield* bunny.leap([bunny.place.clone()], { high: 0.12 });
    this.settle();
    yield* wait(0.3);
  }

  /** All aboard! The bus rolls up until its door is next to the bunny. That gets on, waves from the window, goes once round the town, and is back. */
  private *bunnyDoes(): Script {
    const { bunny, bus, home, signal } = this;
    const splash = (wheel: Vector3, speed: number): void => this.splash(wheel, speed);
    const pat = (): void => this.sounds('steps', { volume: 0.12, rate: 1.5, length: 0.12 });
    this.away = true;
    this.sounds('bunny-hello', { volume: 0.9 });
    bunny.show({ smile: 1, open: 0.8, ears: 1.1 });
    this.closer(home.at, 0.30, 1.40, 0.0022, 1.5, 21);
    bus.signal(1.2);
    signal.show('red', 'amber');
    const kerb = street(DOORSTEP, LANE - Bus.door.x);
    const aboard = atan2(ACROSS.x, ACROSS.z);
    yield* all(
      bus.drive([street(REST, LANE), street(REST - 3, LANE), street(DOORSTEP + Bus.door.z, LANE)], { pace: 5, speedsUp: 2.1, brakes: 2.3 }, splash),
      after(0.5, () => signal.show('green')),
      (function* (self: BusStop): Script {
        yield* bunny.wave('L', 0.75);
        self.sounds('bus', { volume: 0.5, length: 0.9 });
        bunny.show({ open: 0.15, wide: 0.5 });
        bunny.watch(bus.at(0, 1.6, 0));
        self.closer(street(DOORSTEP - 0.1, 2.9), -0.12, 1.95, 0.0010, 1.0, 21);
        yield* wait(0.25);
        yield* bunny.travel([street(3.9, 1.35), kerb], 1.2, { yaw: aboard, lands: pat });
        yield* bunny.peer(0.25);
      })(this),
    );
    // The door folds open, and in it goes.
    bunny.watch(bus.at(0.3, 1.2, -3.3));
    this.sounds('sizzle', { volume: 0.35, length: 0.4, rate: 1.3 });
    yield* bus.open(true);
    yield* bunny.leap([bus.at(...Bus.platform.toArray())], { high: 0.13, yaw: aboard, lands: () => { this.sounds('bump', { volume: 0.3 }); bus.shove(0.05, -0.02, 0.03); } });
    this.riding = { at: Bus.platform.clone(), yaw: aboard - bus.facing };
    bunny.show({ smile: 1, open: 0.5, ears: 1 });
    this.sounds('sizzle', { volume: 0.3, length: 0.35, rate: 1.2 });
    for (const delay of [0.35, 0.6]) this.sounds('tap-light', { volume: 0.4, rate: 1.7, delay });
    bunny.lamplight(0.16);
    this.closer(bus.at(1.15, 0, -1.95), 1.15, 2.45, 0, 1.5, 16);
    yield* all(bus.open(false), after(0.2, this.stroll(Bus.seat, PI / 2 - 0.55, 0.65)));

    // Off it goes, right past us, and somebody is at the window.
    bus.signal(2);
    bunny.show({ smile: 1, open: 0.8 });
    bunny.watch(this.eye);
    bunny.carries = false;
    this.start('wave', all(bunny.wave('L', 3.4), after(0.35, bunny.wave('R', 2.8))));
    yield* wait(1.05);
    const from = DOORSTEP + Bus.door.z;
    const out = [from, from - 2, -1.5, -4, -7].map((along, i) => street(along, LANE + [0, 0.03, 0.2, 0.4, 0.6][i]!));
    yield* during(bus.drive(out, { pace: 8.5, speedsUp: 1.45, brakes: 3, stops: false }, splash), this.gaze(() => bunny.place.clone().add(new Vector3(0, 0.46, 0)), 19, 3));
    signal.show('green', 'wait');
    this.aim = null;

    // Once round the houses. Now it sits upstairs, right at the front.
    this.riding = { at: Bus.upstairs.clone(), yaw: 0 };
    bunny.lamplight(0.42);
    this.sounds('bus', { volume: 0.35, delay: 0.4 });
    yield* during(bus.drive(BACK.slice(1), { pace: 14, speedsUp: 2, brakes: 3.0, from: 11 }, splash), all(bunny.wave('L', 4.9), bunny.wave('R', 4.7)), after(0.9, this.gaze(() => bus.at(0.35, 3.45, 3.6), 9, 1.5, 17)), after(3.4, (function* (): Script { yield* signal.halt(); signal.show('red', 'wait'); })()));
    bus.stand(...street(REST, LANE).toArray(), DOWN);

    // Down the stairs, out of the door, and home.
    const door = street(REST - Bus.door.z, LANE - 1.6);
    this.closer(door, 0.0, 2.6, 0.0006, 1.6, 15);
    this.sounds('sizzle', { volume: 0.3, length: 0.4, rate: 1.3 });
    this.riding = { at: Bus.platform.clone(), yaw: PI / 2 };
    bunny.lamplight(0);
    bunny.carries = true;
    bunny.watch(home.at.clone().setY(0.5));
    yield* bus.open(true);
    this.riding = null;
    yield* during(bunny.travel([street(REST - Bus.door.z - 0.6, 2.2), street(8.6, 1.4), street(4.45, 0.9), home.at], 1.6, { yaw: home.yaw, lands: pat }), after(0.6, bus.open(false)), after(0.55, () => { this.aim = null; }));
    this.away = false;
    this.settle();
    yield* wait(0.3);
  }

  /** Along the inside of the bus to a seat, and round to the window. */
  private *stroll(to: Vector3, yaw: number, seconds: number): Script {
    const { riding } = this;
    if (!riding) return;
    const [from, turned] = [riding.at.clone(), riding.yaw];
    const near = turned + atan2(Math.sin(-turned), Math.cos(-turned));
    yield* over(seconds, (t) => {
      const x = t < 0.75 ? from.x + (0.35 - from.x) * Math.min(1, t * 4) : 0.35 + (to.x - 0.35) * ((t - 0.75) / 0.25);
      riding.at.set(x, from.y + (to.y - from.y) * Math.min(1, t * 2.2) + 0.028 * Math.abs(Math.sin(t * PI * 4)), from.z + (to.z - from.z) * Math.min(1, t / 0.85));
      riding.yaw = t < 0.7 ? turned + (near - turned) * Math.min(1, t * 5) : near + (yaw - near) * ((t - 0.7) / 0.3);
    }, curves.even);
    riding.at.copy(to);
    riding.yaw = yaw;
  }

  /** The camera keeps somebody in the middle of the picture, for as long as the picture of the street is wide enough. `fov` is for somebody close by. */
  private *gaze(at: () => Vector3, fov: number, eager: number, near = 0): Script {
    for (;;) {
      const way = at().sub(this.eye);
      const flat = Math.hypot(way.x, way.z);
      // What comes nearer needs more room.
      const wide = near ? Math.min(this.rest.fov, Math.max(fov, (near * fov) / flat)) : fov;
      this.aim = { yaw: Math.max(-26, atan2(way.x, -way.z) / RAD), pitch: atan2(way.y, flat) / RAD - wide * 0.06, fov: Math.max(wide, this.isPortrait ? wide * 1.5 : wide), eager };
      yield;
    }
  }

  /** Where the rain is still standing, wheels throw it up on both sides. */
  private splash(wheel: Vector3, speed: number): void {
    if (random() > 0.55 || speed < 1.2) return;
    const pool = POOLS.find(([along, across, long, wide]) => { const at = street(along, across); const d = wheel.clone().sub(at); return ((d.dot(ALONG) / long) ** 2 + (d.dot(ACROSS) / wide) ** 2) < 1; });
    if (!pool) return;
    const side = random() < 0.5 ? 1 : -1;
    this.spray.throw(wheel.clone().setY(0.03), ACROSS.clone().multiplyScalar(side * (0.9 + speed * 0.20)).add(new Vector3(0, 1.1 + speed * 0.20, 0)), 5, 0.7, 0.02);
  }

  protected live(dt: number, time: number): void {
    const { bus, bunny, signal, spray } = this;
    bus.update(dt, time);
    if (this.riding) bunny.carry(bus.at(...this.riding.at.toArray()), bus.facing + this.riding.yaw);
    bunny.update(dt, time);
    signal.update(dt);
    spray.update(dt, this.dark.film.height);
    // Seven tonnes going past are felt by whoever stands at the kerb.
    this.shake = bus.speed > 1 ? 0.10 * bus.speed / 9 * Math.exp(-bus.place.distanceTo(this.eye) / 7) * 3 : this.shake * Math.exp(-4 * dt);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { bus, bunny, signal, camera } = this;
    return [
      this.box('bus', bus.place.clone(), bus.frame.tall, 5.4, camera, width, height),
      this.box('bunny', bunny.place.clone(), bunny.tall, 0.42, camera, width, height),
      this.box('light', signal.root.position.clone(), signal.tall * 0.86, 0.5, camera, width, height),
    ];
  }
}

/** How high the crate is. */
const CRATE = 0.46;
/** The puddles, as in studio/shots/town.py. */
const POOLS = [[3.2, 4.6, 2.6, 0.9], [7.4, 3.5, 1.7, 0.42], [9.6, 7.0, 2.6, 0.8], [15.5, 5.0, 2.4, 0.9], [24, 7.5, 4, 1.0]] as const;
const [ALONG, ACROSS] = [street(1, 0), street(0, 1)];
/** Out of the lane between the houses, and down the street to its stop. */
const BACK = [street(57.2, -9), street(57.2, -4), street(56.4, 1.2), street(52.6, LANE - 0.15), street(47, LANE), street(36, LANE), street(22, LANE), street(REST, LANE)];
