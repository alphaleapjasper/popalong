import { Color, DirectionalLight, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type MeshStandardMaterial, type Object3D, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, wait, type Script } from '../core/script';
import { Bunny } from './Bunny';
import { Bus } from './Bus';
import { Dust } from './Dust';
import { Film } from './Film';
import { lightOf, models, picture } from './files';
import { Plate } from './Plate';
import { Signal } from './Signal';
import type { Sounds } from './Shot';
import { DOWN, street, TOWN, unseen } from './town';

const { atan2, PI, random } = Math;
/** How far across the street the middle of the bus is, at its stop. */
const LANE = TOWN.kerb + 1.72;
const REST = 10.2;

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
  /** The bunny is on the bus, and goes wherever that goes. */
  private aboard = false;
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
    this.shadowed(this.sun, street(9, 4, 1), { left: -17, right: 17, bottom: -10, top: 12 }, 4096);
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
    for (const side of [-0.075, 0.075]) this.touch(() => { const { root } = this.bunny; const [s, c] = [Math.sin(root.rotation.y), Math.cos(root.rotation.y)]; return { at: new Vector3(root.position.x + side * c - 0.03 * s * 0, 0, root.position.z - side * s - 0.03 * c), yaw: root.rotation.y, up: Math.max(0, root.position.y) }; }, 0.075, 0.19, 1);
    this.touch(() => ({ at: this.crate.position, yaw: this.crate.rotation.y, up: 0 }), 0.46, 0.40, 1.2);
    this.touch(() => ({ at: this.signal.root.position, yaw: 0, up: 0 }), 0.22, 0.22, 1);
    this.place();
  }

  protected place(): void {
    const { bus, bunny, signal } = this;
    const at = street(REST, LANE);
    bus.stand(at.x, 0, at.z, DOWN);
    const [rabbit, light] = this.isPortrait ? [street(3.0, 0.78), street(2.75, 2.45)] : [street(3.05, 0.22), street(2.25, 2.66)];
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
    const back = [street(57.2, -9), street(57.2, -4), street(56.4, 1.2), street(52.6, LANE - 0.15), street(47, LANE), street(36, LANE), street(22, LANE), street(REST, LANE)];
    yield* during(bus.drive(back, { pace: 11.5, speedsUp: 2, brakes: 2.3, from: 9 }, splash), follow, after(4.4, (function* (self: BusStop): Script { yield* self.signal.halt(); self.signal.show('red', 'wait'); })(this)));
    bus.stand(...street(REST, LANE).toArray(), DOWN);
    bunny.show({ smile: 1, open: 0.6 });
    yield* bunny.hop(bunny.place.x, bunny.place.z, 0.11);
    this.settle();
    yield* wait(0.3);
  }

  /** All aboard! It hops onto the platform, says goodbye, changes its mind and comes back. */
  private *bunnyDoes(): Script {
    const { bunny, bus, home } = this;
    this.sounds('bunny-hello', { volume: 0.9 });
    bunny.show({ smile: 1, open: 0.8, ears: 1.1 });
    this.closer(home.at, 0.30, 1.38, 0.0022, 1.5, 21);
    yield* bunny.hop(home.at.x, home.at.z, 0.12);
    yield* bunny.wave('L', 1.1);
    this.away = true;
    this.aim = null;
    bunny.show({ open: 0.2 });
    const step = bus.at(...Bus.step.toArray()).setY(0);
    bunny.watch(bus.at(0.6, 1.2, -3.2));
    yield* bunny.travel([street(4.3, 1.0), street(6.6, 1.6), step], 1.5, 0.20);
    const platform = bus.at(...Bus.platform.toArray());
    yield* during(bunny.hop(platform.x, platform.z, 0.12, platform.y, 1.2), after(0.5, () => { this.sounds('bump', { volume: 0.3 }); bus.shove(0.05, -0.02, 0.03); }));
    this.aboard = true;
    bunny.turn(atan2(-platform.x, -platform.z));
    bunny.watch(this.eye);
    bunny.show({ smile: 1, open: 0.7 });
    this.closer(platform, 0.35, 1.75, 0.0012, 1.1, 13);
    yield* all(bunny.wave('L', 1.4), after(0.2, this.bus.toot()));
    this.sounds('bus', { volume: 0.5, length: 0.9 });
    this.aim = null;
    this.aboard = false;
    bunny.watch(home.at.clone().setY(0.4));
    yield* bunny.hop(step.x, step.z, 0.06, 0, 1.2);
    bus.shove(-0.03, 0.012, -0.02);
    yield* bunny.travel([street(6.6, 1.6), street(4.3, 1.0)], 1.6, 0.20);
    yield* bunny.hop(home.at.x, home.at.z, 0.10, CRATE);
    bunny.turn(home.yaw);
    this.away = false;
    this.settle();
    yield* wait(0.35);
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
    if (this.aboard) { const at = bus.at(...Bus.platform.toArray()); bunny.stand(at.x, at.y, at.z, bunny.root.rotation.y); }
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
