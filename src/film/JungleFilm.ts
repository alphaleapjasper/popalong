import { Color, DirectionalLight, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type Object3D, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { during, every, wait, type Script } from '../core/script';
import { Butterfly } from './Butterfly';
import { Coco, type Bough, type Dress } from './Coco';
import { Film, RAD, type Rest } from './Film';
import { lightOf, models, picture } from './files';
import { Frog } from './Frog';
import { Fruit } from './Fruit';
import { boughOf, boughShade, JUNGLE, type Hour } from './jungle';
import { Motes } from './Motes';
import { CLOSE } from './Pip';
import { Plate } from './Plate';
import type { Sounds } from './Shot';
import { spot } from './street';

const { atan2, cos, hypot, min, PI, sin } = Math;

export const FRUIT = { strawberry: 0.098, blueberries: 0.090, orange: 0.088, pear: 0.100, sunflower: -0.62 } as const;
export type FruitName = keyof typeof FRUIT;
type Who = 'frog' | FruitName;
/** Whatever hangs there and can be pushed. */
export interface Tasty { readonly middle: Vector3; readonly size: number; nudge(right: number, near?: number, round?: number): void }
export interface JungleFiles {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly chameleon: GLTF;
  readonly others: Readonly<Partial<Record<Who, GLTF>>>;
}
export async function jungleFiles(at: (part: string) => string, who: readonly Who[]): Promise<JungleFiles> {
  const [plate, water, around, chameleon, ...others] = await Promise.all([picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), models.loadAsync(at('cast/chameleon.glb')), ...who.map((name) => models.loadAsync(at(`cast/${name}.glb`)))]);
  return { plate, water, around, chameleon, others: Object.fromEntries(who.map((name, i) => [name, others[i]!])) };
}

/** What the five pages about Coco have in common: the jungle, the light of one hour, a bough, and a chameleon that wants to be like everybody else. */
export abstract class JungleFilm extends Film {
  protected readonly coco: Coco;
  protected readonly frog: Frog | null;
  protected readonly butterfly: Butterfly | null;
  protected readonly fruit = new Map<FruitName, Fruit>();
  protected readonly bough: Bough;
  private readonly motes: Motes;
  private readonly sun = new DirectionalLight('#ffffff', 10);

  protected constructor(renderer: WebGLRenderer, files: JungleFiles, sounds: Sounds, protected readonly hour: Hour, more: { readonly butterfly?: boolean; readonly water?: number } = {}, quiet: Partial<Rest> = {}) {
    super(renderer, sounds, JUNGLE.eye, { yaw: [0.5, 0], top: 20.5, bottom: -20.5, across: [60, 43], whole: true, ...quiet }, { exposure: 1.22, contrast: 1.16 });
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.near.environmentIntensity = hour.fill ?? 1;
    this.plate = new Plate({ plate: files.plate, frame: JUNGLE.plate, water: files.water, eye: JUNGLE.eye.y }, this.mirror.texture);
    this.hasWater = more.water !== undefined;
    if (more.water !== undefined) this.level = more.water;
    this.sun.color.setRGB(...(hour.tint as [number, number, number]));
    this.sun.intensity = hour.power;
    this.shadowed(this.sun, spot(0, 1.15, 1.15), { left: -1.9, right: 1.9, bottom: -1.5, top: 1.5 }, 2048);
    this.sun.shadow.normalBias = 0.004;
    this.sun.position.copy(hour.sun).multiplyScalar(14).add(this.sun.target.position);

    this.bough = boughOf(hour.page);
    this.coco = new Coco(files.chameleon, 1.35);
    this.frog = files.others.frog ? new Frog(files.others.frog, 1.75) : null;
    this.butterfly = more.butterfly ? new Butterfly(0.088) : null;
    for (const [name, file] of Object.entries(files.others) as [Who, GLTF][]) if (name !== 'frog') this.fruit.set(name, new Fruit(file, FRUIT[name], name === 'sunflower' ? 1.35 : 1.15));
    // What the sun finds in the air of a jungle.
    this.motes = new Motes(260, spot(-2.4, 4.2, 0.2), spot(2.4, 0.6, 2.6), [99, 99], 0, new Color(1.0, 0.92, 0.62).multiplyScalar(2.2));
    const cast: Object3D[] = [this.coco.root, this.coco.tongue, ...[this.frog, this.butterfly, ...this.fruit.values()].flatMap((one) => (one ? [one.root] : []))];
    this.near.add(this.sun, this.sun.target, boughShade(hour.page, 0.72), this.motes.points, ...cast);
    this.isPicky = true;
    for (const one of cast) one.traverse((part) => part.layers.set(CLOSE));
  }

  /** Something level that somebody sits on: it is in the picture, but a shadow falls on it. */
  protected leafShade(at: Vector3, wide: number, long: number, dark = 0.6): void {
    const mesh = new Mesh(new PlaneGeometry(wide, long), new ShadowMaterial({ color: new Color(0.012, 0.018, 0.008), opacity: dark, depthWrite: false }));
    mesh.rotation.x = -PI / 2;
    mesh.position.copy(at);
    mesh.receiveShadow = true;
    mesh.renderOrder = -2;
    this.near.add(mesh);
    this.shades.push(mesh);
  }

  protected instant(script: Script): void {
    script.next();
    for (let i = 0; i < 400; i += 1) if (script.next(0.05).done) return;
  }
  protected override place(): void {
    this.sets();
    this.settle();
  }
  /** Where everybody is when nothing happens. */
  protected abstract sets(): void;
  protected towards(from: Vector3, to: Vector3): number { return atan2(to.x - from.x, to.z - from.z); }

  protected watch(at: Vector3): void {
    this.coco.watch(at);
    this.frog?.watch(at);
  }
  protected settle(): void {
    const { coco, frog } = this;
    this.watch(this.eye);
    coco.aims(false);
    coco.show({ smile: 0.5, open: 0, puff: 0 });
    coco.tilt(0);
    coco.rolls(1);
    frog?.show({ smile: 0.5, open: 0, croak: 0 });
    frog?.tilt(0);
  }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    if (id === 'coco') return { id: 'hello', script: this.wonders() };
    const at = id === 'frog' ? this.frog?.head : id === 'butterfly' ? this.butterfly?.place.clone() : this.fruit.get(id as FruitName)?.middle;
    if (!at) return null;
    this.fruit.get(id as FruitName)?.nudge(0.5, 0.2);
    return { id: 'look', script: this.lookRound(at, 1.7) };
  }
  private *wonders(): Script {
    const { coco } = this;
    coco.tilt(1);
    coco.rolls(0.75);
    yield* wait(0.8);
    coco.tilt(-0.7);
    coco.rolls(1);
    yield* wait(0.7);
    this.settle();
  }

  /** The camera turns to a place. */
  protected sees(at: Vector3, fov: number, eager = 1.4, soft = 0.0022): void {
    const way = at.clone().sub(this.eye);
    const pitch = atan2(way.y, hypot(way.x, way.z)) / RAD;
    this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch: min(pitch, JUNGLE.plate.top - 1 - fov / 2), fov: this.isPortrait ? fov * 1.4 : fov, eager, soft };
  }

  /** Coco turns the colour of whatever it looks at. */
  protected *becomes(dress: Dress, seconds = 1.5, fromTail = false): Script {
    this.sounds('sparkle', { volume: 0.45 });
    yield* this.coco.turns(dress, seconds, fromTail);
  }

  /** Out goes the long tongue. It only wants to know how something tastes. */
  protected *tastes(fruit: Tasty, push = 1.5): Script {
    const { coco } = this;
    const from = coco.mouth;
    coco.watch(fruit.middle);
    // Where its tongue meets the skin, on the side that Coco sees.
    const skin = (): Vector3 => { const at = fruit.middle; return at.add(from.clone().sub(at).normalize().multiplyScalar(0.044 * fruit.size)); };
    yield* during(coco.shoots(skin, () => {
      this.sounds('pop', { volume: 0.6 });
      const way = fruit.middle.sub(from).normalize();
      fruit.nudge(way.x * push, way.z * push, 2.2);
    }), every(0.03, () => coco.watch(fruit.middle)));
    this.sounds('munch', { volume: 0.7 });
    coco.watch(this.eye);
    coco.show({ smile: 1 });
    yield* coco.chews(3);
  }

  /** What is behind Coco is something for its tail. */
  protected *strokes(fruit: Tasty): Script {
    const { coco } = this;
    coco.watch(fruit.middle);
    const from = coco.place;
    const skin = (): Vector3 => { const at = fruit.middle; const way = from.clone().setY(at.y - 0.05).sub(at).normalize(); return at.add(way.multiplyScalar(0.052 * fruit.size)); };
    yield* coco.feels(skin, () => { this.sounds('tap-light', { volume: 0.5 }); fruit.nudge((fruit.middle.x - from.x) * 1.2, 0.3, 1.6); });
  }

  /** Round and round something. */
  protected loop(middle: Vector3, wide: number, high: number, many = 6, from = 0): Vector3[] {
    return Array.from({ length: many }, (_, i) => { const a = from + (i / many) * PI * 2; return middle.clone().add(new Vector3(sin(a) * wide, sin(a * 2 + 1) * high, cos(a) * wide * 0.7)); });
  }

  protected live(dt: number, time: number): void {
    this.coco.update(dt, time);
    this.frog?.update(dt, time);
    this.butterfly?.update(dt, time);
    for (const fruit of this.fruit.values()) fruit.update(dt, time);
    (this.motes.points.material.uniforms.uHigh as { value: number }).value = this.dark.film.height;
    this.motes.update(time);
  }
}
