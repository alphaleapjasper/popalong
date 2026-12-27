import { Color, DirectionalLight, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type Object3D, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { wait, type Script } from '../core/script';
import { Critter, MEERKAT, MOUSE } from './Critter';
import { Dust } from './Dust';
import { lightOf, models, picture } from './files';
import { Film, RAD, type Rest } from './Film';
import { Lion } from './Lion';
import { CLOSE } from './Pip';
import { Plate } from './Plate';
import { hill, HILLS, PLAINS, type Watch } from './plains';
import type { Sounds } from './Shot';
import { spot } from './street';

const { atan2, cos, hypot, min, PI, sin } = Math;
export interface PlainsFiles {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly lion: GLTF;
  readonly mouse: GLTF;
  readonly meerkat: GLTF;
}
export async function plainsFiles(at: (part: string) => string): Promise<PlainsFiles> {
  const [plate, water, around, lion, mouse, meerkat] = await Promise.all([picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), models.loadAsync(at('cast/lion.glb')), models.loadAsync(at('cast/mouse.glb')), models.loadAsync(at('cast/meerkat.glb'))]);
  return { plate, water, around, lion, mouse, meerkat };
}

/** What the five pages about the lion have in common: a clearing in the grass, the light of one hour, somebody very large, somebody very small, and somebody who sees everything. */
export abstract class PlainsFilm extends Film {
  protected readonly lion: Lion;
  protected readonly mouse: Critter;
  protected readonly meerkat: Critter;
  protected readonly dust = new Dust(9.81, 2200, new Color(0.56, 0.31, 0.16), 0.6);
  private readonly sun = new DirectionalLight('#ffffff', 11);

  protected constructor(renderer: WebGLRenderer, files: PlainsFiles, sounds: Sounds, protected readonly hour: Watch, quiet: Partial<Rest> = {}) {
    super(renderer, sounds, PLAINS.eye, { yaw: [0.5, 0], top: 20.5, bottom: -22.5, across: [60, 42], whole: true, ...quiet }, { exposure: 1.0, contrast: 1.12 });
    this.camera.far = 90;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.near.environmentIntensity = hour.fill ?? 1;
    this.plate = new Plate({ plate: files.plate, frame: PLAINS.plate, water: files.water, eye: PLAINS.eye.y }, this.mirror.texture);
    this.hasWater = false;
    this.sun.color.setRGB(...(hour.tint as [number, number, number]));
    this.sun.intensity = hour.power;
    this.shadowed(this.sun, spot(0, 2.8, 0.4), { left: -3, right: 3, bottom: -2.4, top: 2.4 }, 2048);
    this.sun.shadow.normalBias = 0.008;
    this.sun.position.copy(hour.sun).multiplyScalar(14).add(this.sun.target.position);
    this.lion = new Lion(files.lion);
    this.mouse = new Critter(files.mouse, MOUSE);
    this.meerkat = new Critter(files.meerkat, MEERKAT);
    this.near.add(this.sun, this.sun.target, hill(hour.page, hour.shade));
    this.isPicky = true;
    this.close(this.lion.root, this.mouse.root, this.meerkat.root, this.dust.points);
    this.floor();
  }
  /** Those who are not in the picture, but in front of it. */
  protected close(...all: Object3D[]): void { this.near.add(...all); for (const one of all) one.traverse((part) => part.layers.set(CLOSE)); }

  private floor(): void {
    const ground = new Mesh(new PlaneGeometry(18, 16), new ShadowMaterial({ color: new Color(0.045, 0.024, 0.016), opacity: this.hour.shade, depthWrite: false }));
    ground.rotation.x = -PI / 2;
    ground.position.copy(spot(0, 7.4, 0.004));
    ground.receiveShadow = true;
    ground.renderOrder = -2;
    this.near.add(ground);
    this.shades.push(ground);
    const { lion, mouse, meerkat } = this;
    for (const paw of ['foreL', 'foreR', 'hindL', 'hindR'] as const) this.touch(() => ({ ...lion.sole(paw), yaw: lion.way }), 0.115, 0.145);
    this.touch(() => ({ at: lion.place, yaw: lion.way, up: this.isLow ? 0.02 : 0.14 }), 0.42, 0.88, 0.85);
    this.touch(() => ({ at: mouse.place, yaw: mouse.way, up: mouse.place.y }), 0.075, 0.075);
    this.touch(() => ({ at: meerkat.place, yaw: meerkat.way, up: 0.004, ground: HILLS[this.hour.page].y }), 0.080, 0.085);
  }
  /** Whether the lion lies on the ground. */
  protected get isLow(): boolean { return false; }

  protected instant(script: Script): void {
    script.next();
    for (let i = 0; i < 400; i += 1) if (script.next(0.05).done) return;
  }
  /** Where the meerkat stands: on the hill, or before it on an upright screen, where there is no room for the hill. */
  protected get post(): Vector3 { return HILLS[this.hour.page].clone().add(new Vector3(0, -0.006, 0)); }
  protected override place(): void {
    const { post, meerkat } = this;
    meerkat.stand(post, this.towards(post, this.eye) - Math.sign(post.x) * 0.35);
    meerkat.root.visible = true;
    this.sets();
    this.settle();
  }
  /** Where everybody is when nothing happens. */
  protected abstract sets(): void;
  protected towards(from: Vector3, to: Vector3): number { return atan2(to.x - from.x, to.z - from.z); }
  protected onward(from: Vector3, yaw: number, far: number): Vector3 { return from.clone().add(new Vector3(sin(yaw), 0, cos(yaw)).multiplyScalar(far)); }

  protected watch(at: Vector3): void { for (const one of [this.lion, this.mouse, this.meerkat]) one.watch(at); }
  protected settle(): void {
    const { lion, mouse, meerkat } = this;
    this.watch(this.eye);
    lion.show({ smile: 0.4, open: 0, wide: 0, cross: 0 });
    lion.tilt(0);
    for (const one of [mouse, meerkat]) { one.show({ smile: 0.6, open: 0 }); one.tilt(0); one.hands(0, 0); }
  }
  /** The camera turns to a place. */
  protected sees(at: Vector3, fov: number, eager = 1.4, soft = 0.0018): void {
    const way = at.clone().sub(this.eye);
    const pitch = atan2(way.y, hypot(way.x, way.z)) / RAD;
    this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch: min(pitch, PLAINS.plate.top - 1 - fov / 2), fov: this.isPortrait ? fov * 1.35 : fov, eager, soft };
  }
  protected *notices(at: Vector3, seconds = 1.7): Script { this.watch(at); yield* wait(seconds); this.settle(); }
  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    const { lion, mouse, meerkat } = this;
    const at = { lion: lion.brow, friends: lion.brow, mouse: mouse.head, meerkat: meerkat.head }[id];
    return at ? { id: 'look', script: this.notices(at) } : null;
  }
  /** The meerkat has seen enough: it is behind its hill before anybody can say boo. */
  protected *ducks(): Script { const { meerkat } = this; meerkat.hands(0.6, -0.6); yield* meerkat.moves(this.post.clone().add(new Vector3(0, -0.66, -0.02)), 0.20); meerkat.root.visible = false; }
  protected *peeps(): Script {
    const { meerkat, post } = this;
    meerkat.root.visible = true;
    yield* meerkat.moves(post.clone().add(new Vector3(0, -0.28, 0)), 0.35);
    yield* wait(0.45);
    yield* meerkat.moves(post, 0.3);
    meerkat.hands(0, 0);
  }

  protected override live(dt: number, time: number): void {
    this.lion.update(dt, time);
    this.mouse.update(dt, time);
    this.meerkat.update(dt, time);
    this.dust.update(dt, this.dark.film.height);
  }
}
