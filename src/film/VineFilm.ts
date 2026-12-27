import { Color, DirectionalLight, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type InstancedMesh, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { over, wait, type Script } from '../core/script';
import { Bee } from './Bee';
import { Crow } from './Crow';
import { Dust } from './Dust';
import { Film, RAD, type Rest } from './Film';
import { lightOf, models, picture } from './files';
import { Fox } from './Fox';
import { Grapes, forget, grape, purple } from './Grapes';
import { Leaves } from './Leaves';
import { CLOSE } from './Pip';
import { Plate } from './Plate';
import type { Sounds } from './Shot';
import { Squirrel } from './Squirrel';
import { spot } from './street';
import { hook, timber, VINE, type View } from './vineyard';

const { atan2, cos, hypot, min, PI, random, sin } = Math;
const PAWS = ['foreL', 'foreR', 'hindL', 'hindR'] as const;

type Who = 'bee' | 'crow' | 'squirrel';
export interface VineFiles {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly fox: GLTF;
  readonly bee?: GLTF;
  readonly crow?: GLTF;
  readonly squirrel?: GLTF;
}
export async function vineFiles(at: (part: string) => string, who: readonly Who[]): Promise<VineFiles> {
  const [plate, water, around, fox, ...others] = await Promise.all([picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), models.loadAsync(at('cast/fox.glb')), ...who.map((name) => models.loadAsync(at(`cast/${name}.glb`)))]);
  return { plate, water, around, fox, ...Object.fromEntries(who.map((name, i) => [name, others[i]])) };
}

/** What the five pages about the fox and the grapes have in common: the hill, the light of one hour, the fox, and the bunch that hangs too high. */
export abstract class VineFilm extends Film {
  protected readonly fox: Fox;
  protected readonly grapes = new Grapes(5, { many: 118, long: 0.28, thick: 0.0168 });
  protected readonly bee: Bee | null;
  protected readonly crow: Crow | null;
  protected readonly squirrel: Squirrel | null;
  protected readonly leaves: Leaves;
  protected readonly dust = new Dust(9.81, 1200, new Color(0.42, 0.30, 0.20), 0.6);
  /** A grape that has come off, if there is one. */
  protected readonly loose: Mesh;
  private readonly sun = new DirectionalLight('#ffffff', 11);

  protected constructor(renderer: WebGLRenderer, files: VineFiles, sounds: Sounds, protected readonly view_: View, quiet: Partial<Rest> = {}) {
    super(renderer, sounds, VINE.eye, { yaw: [1.0, 0], top: 21.5, bottom: -22.5, across: [62, 37], whole: true, ...quiet }, { exposure: 1.0, contrast: 1.12 });
    forget();
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.near.environmentIntensity = view_.fill ?? 1;
    this.plate = new Plate({ plate: files.plate, frame: VINE.plate, water: files.water, eye: VINE.eye.y }, this.mirror.texture);
    this.hasWater = false;
    this.sun.color.setRGB(...(view_.tint as [number, number, number]));
    this.sun.intensity = view_.power;
    this.shadowed(this.sun, spot(0.1, 2.1, 0.6), { left: -2.6, right: 2.6, bottom: -2.2, top: 2.2 }, 2048);
    this.sun.shadow.normalBias = 0.006;
    this.sun.position.copy(view_.sun).multiplyScalar(14).add(this.sun.target.position);

    this.fox = new Fox(files.fox);
    this.bee = files.bee ? new Bee(files.bee) : null;
    this.crow = files.crow ? new Crow(files.crow) : null;
    this.squirrel = files.squirrel ? new Squirrel(files.squirrel) : null;
    // A few leaves lie about, and some hang in the vine until somebody shakes it.
    this.leaves = new Leaves(Array.from({ length: 16 }, () => spot(-1.6 + 3.4 * random(), 2.2 + 1.2 * random())));
    const { shape, material } = grape();
    const own = material.clone();
    own.onBeforeCompile = material.onBeforeCompile;
    own.customProgramCacheKey = () => 'loose-grape';
    own.color = purple(0.4);
    this.loose = new Mesh(shape, own);
    this.loose.scale.setScalar(0.0165);
    this.loose.castShadow = this.loose.receiveShadow = true;
    this.loose.visible = false;
    const small = [this.fox.root, this.grapes.root, this.leaves.mesh as InstancedMesh, this.loose, this.dust.points, ...[this.bee, this.crow, this.squirrel].flatMap((who) => (who ? [who.root] : []))];
    this.near.add(this.sun, this.sun.target, timber(view_), ...small);
    this.isPicky = true;
    for (const one of small) one.traverse((part) => part.layers.set(CLOSE));
    this.floor();
    this.grapes.root.position.copy(hook(view_));
  }

  private floor(): void {
    const ground = new Mesh(new PlaneGeometry(14, 12), new ShadowMaterial({ color: new Color(0.030, 0.024, 0.020), opacity: this.view_.shade, depthWrite: false }));
    ground.rotation.x = -PI / 2;
    ground.position.copy(spot(0, 5.4, 0.004));
    ground.receiveShadow = true;
    ground.renderOrder = -2;
    this.near.add(ground);
    this.shades.push(ground);
    for (const paw of PAWS) this.touch(() => ({ ...this.fox.sole(paw), yaw: this.fox.way }), 0.050, 0.062);
    this.touch(() => ({ at: this.fox.place, yaw: this.fox.way, up: 0.05 + this.fox.place.y }), 0.17, 0.40, 0.8);
    this.touch(() => ({ at: this.loose.position, yaw: 0, up: this.loose.visible ? this.loose.position.y - 0.016 : 9 }), 0.018, 0.018);
    if (this.crow && this.view_.post) { const { y } = this.view_.post; this.touch(() => ({ at: this.crow!.place, yaw: this.crow!.way, up: Math.abs(this.crow!.place.y - y), ground: y - 0.004 }), 0.045, 0.040); }
  }

  /** Does all of something at once. */
  protected instant(script: Script): void {
    script.next();
    for (let i = 0; i < 400; i += 1) if (script.next(0.05).done) return;
  }

  protected override place(): void {
    const { crow, view_, loose } = this;
    loose.visible = false;
    this.grapes.whole();
    if (crow && view_.post) crow.stand(this.perch, this.towards(this.perch, this.eye) + (view_.post.x > 0 ? -0.55 : 0.55));
    this.sets();
    this.settle();
  }
  /** Where everybody is when nothing happens. */
  protected abstract sets(): void;

  /** On top of the old post. */
  protected get perch(): Vector3 { return (this.view_.post ?? new Vector3()).clone(); }
  protected towards(from: Vector3, to: Vector3): number { return atan2(to.x - from.x, to.z - from.z); }

  protected watch(at: Vector3): void {
    this.fox.watch(at);
    this.crow?.watch(at);
    this.squirrel?.watch(at);
  }

  protected settle(): void {
    const { fox, crow, squirrel } = this;
    this.watch(this.eye);
    fox.show({ smile: 0.35, open: 0, wide: 0, cross: 0 });
    fox.wag(0.35);
    fox.pant(0);
    fox.tilt(0);
    crow?.tilt(0);
    squirrel?.show({ smile: 0.6, open: 0, full: 0 });
    squirrel?.holds(null);
    squirrel?.tilt(0);
  }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'grapes') return { id: 'look', script: this.lookRound(this.grapes.middle, 1.7) };
    if (id === 'crow') return { id: 'hello', script: this.nods() };
    if (id === 'fox') return { id: 'hello', script: this.wonders() };
    return { id: 'look', script: this.lookRound((id === 'bee' ? this.bee?.place : this.squirrel?.place)?.clone() ?? this.eye, 1.5) };
  }

  private *nods(): Script {
    this.crow?.tilt(1);
    yield* wait(0.6);
    this.crow?.tilt(-1);
    yield* wait(0.6);
    this.settle();
  }
  private *wonders(): Script {
    this.fox.tilt(1);
    this.fox.show({ wide: 0.6 });
    yield* wait(1.2);
    this.settle();
  }

  /** The camera turns to a place. Nearly nothing leaves the picture. */
  protected sees(at: Vector3, fov: number, eager = 1.5, soft = 0.0015): void {
    const way = at.clone().sub(this.eye);
    const pitch = atan2(way.y, hypot(way.x, way.z)) / RAD;
    this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch: min(pitch, VINE.plate.top - 1 - fov / 2), fov: this.isPortrait ? fov * 1.45 : fov, eager, soft };
  }

  /** The bunch swings, and a leaf or two comes down. */
  protected swings(strong = 1): void {
    this.grapes.nudge(3.2 * strong, 1.4 * strong, 2.4 * strong);
    this.leaves.shed(this.grapes.root.position.clone().add(new Vector3(0, 0.05, 0.1)), strong > 1.2 ? 5 : 2);
  }

  /** One grape comes off, falls, bounces a little and rolls to a place on the ground. */
  protected *drops(to: Vector3, from: Vector3 | null = this.grapes.loses(), thud?: () => void): Script {
    const { loose } = this;
    if (!from) return;
    loose.visible = true;
    loose.position.copy(from);
    const low = 0.0165;
    const long = Math.sqrt((2 * (from.y - low)) / 9.81);
    const down = from.clone().lerp(to, 0.35).setY(low);
    yield* over(long, (t) => { loose.position.lerpVectors(from, down, t).setY(from.y - (from.y - low) * t * t); loose.rotation.x += 0.1; }, (t) => t);
    thud?.();
    const next = down.clone().lerp(to, 0.45);
    yield* over(0.30, (t) => { loose.position.lerpVectors(down, next, t).setY(low + 0.10 * 4 * t * (1 - t)); }, (t) => t);
    yield* over(0.16, (t) => { loose.position.lerpVectors(next, next.clone().lerp(to, 0.3), t).setY(low + 0.028 * 4 * t * (1 - t)); }, (t) => t);
    const last = loose.position.clone();
    const way = to.clone().sub(last);
    yield* over(0.7, (t) => { loose.position.lerpVectors(last, to, t).setY(low); loose.rotation.set(way.z * t / low, 0, -way.x * t / low); }, (t) => 1 - (1 - t) ** 2);
  }

  /** Flies through the air to somebody's mouth. Whoever eats it says when. */
  protected *tosses(from: Vector3, to: () => Vector3, high = 0.1, seconds = 0.5): Script {
    const { loose } = this;
    loose.visible = true;
    yield* over(seconds, (t) => { const end = to(); loose.position.lerpVectors(from, end, t); loose.position.y += high * 4 * t * (1 - t); loose.rotation.x += 0.12; }, (t) => t);
    loose.visible = false;
  }

  /** Round and round something, on a line like an eight. */
  protected loop(middle: Vector3, wide: number, high: number, many = 8, from = 0): Vector3[] {
    return Array.from({ length: many }, (_, i) => { const a = from + (i / many) * PI * 2; return middle.clone().add(new Vector3(sin(a) * wide, sin(a * 2) * high, cos(a) * wide * 0.8)); });
  }

  protected live(dt: number, time: number): void {
    this.fox.update(dt, time);
    this.grapes.update(dt, time);
    this.bee?.update(dt, time);
    this.crow?.update(dt, time);
    this.squirrel?.update(dt, time);
    this.leaves.update(dt, time);
    this.dust.update(dt, this.dark.film.height);
  }
}
