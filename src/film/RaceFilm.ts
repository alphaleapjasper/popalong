import { Color, DirectionalLight, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type Object3D, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { wait, type Script } from '../core/script';
import { Critter, HEDGEHOG, MOLE } from './Critter';
import { Crow, ROBIN } from './Crow';
import { Dust } from './Dust';
import { lightOf, models, picture } from './files';
import { Film, RAD, type Rest } from './Film';
import { Hare } from './Hare';
import { CLOSE } from './Pip';
import { Plate } from './Plate';
import type { Sounds } from './Shot';
import { solids, TRACK, type Stage } from './racetrack';
import { spot } from './street';
import { Tortoise } from './Tortoise';

const { atan2, hypot, min, PI } = Math;
type Who = 'robin' | 'hedgehog' | 'mole';
export interface RaceFiles {
  readonly plate: Texture;
  readonly water: Texture;
  readonly around: Texture;
  readonly hare: GLTF;
  readonly tortoise: GLTF | null;
  readonly others: Readonly<Partial<Record<Who, GLTF>>>;
}
export async function raceFiles(at: (part: string) => string, who: readonly Who[], tortoise = true): Promise<RaceFiles> {
  const [plate, water, around, hare, slow, ...others] = await Promise.all([picture(at('plate.webp')), picture(at('water.webp')), picture(at('around.webp'), false), models.loadAsync(at('cast/hare.glb')), tortoise ? models.loadAsync(at('cast/tortoise.glb')) : null, ...who.map((name) => models.loadAsync(at(`cast/${name}.glb`)))]);
  return { plate, water, around, hare, tortoise: slow, others: Object.fromEntries(who.map((name, i) => [name, others[i]!])) };
}
/** The robin is made as large as a crow. */
const SMALL = 0.80;

/** What the five pages about the race have in common: the meadow, the light of one hour, one who is fast, and one who does not stop. */
export abstract class RaceFilm extends Film {
  protected readonly hare: Hare;
  protected readonly tortoise: Tortoise | null;
  protected readonly robin: Crow | null;
  protected readonly hedgehog: Critter | null;
  protected readonly mole: Critter | null;
  protected readonly dust = new Dust(9.81, 1800, new Color(0.46, 0.34, 0.23), 0.6);
  private readonly sun = new DirectionalLight('#ffffff', 11);

  protected constructor(renderer: WebGLRenderer, files: RaceFiles, sounds: Sounds, protected readonly stage: Stage, quiet: Partial<Rest> = {}) {
    super(renderer, sounds, TRACK.eye, { yaw: [0.5, 0], top: 21.5, bottom: -20.5, across: [60, 40], whole: true, ...quiet }, { exposure: 1.0, contrast: 1.12 });
    this.camera.far = 90;
    this.near.environment = this.keep(lightOf(renderer, files.around)).texture;
    this.near.environmentIntensity = stage.fill ?? 1;
    this.plate = new Plate({ plate: files.plate, frame: TRACK.plate, water: files.water, eye: TRACK.eye.y }, this.mirror.texture);
    this.hasWater = false;
    this.sun.color.setRGB(...(stage.tint as [number, number, number]));
    this.sun.intensity = stage.power;
    this.shadowed(this.sun, spot(0, 2.2, 0.3), { left: -2.8, right: 2.8, bottom: -2.2, top: 2.2 }, 2048);
    this.sun.shadow.normalBias = 0.006;
    this.sun.position.copy(stage.sun).multiplyScalar(14).add(this.sun.target.position);

    this.hare = new Hare(files.hare);
    this.tortoise = files.tortoise ? new Tortoise(files.tortoise) : null;
    const { robin, hedgehog, mole } = files.others;
    this.robin = robin ? new Crow(robin, ROBIN) : null;
    this.robin?.root.scale.setScalar(SMALL);
    this.hedgehog = hedgehog ? new Critter(hedgehog, HEDGEHOG) : null;
    this.mole = mole ? new Critter(mole, MOLE) : null;
    this.near.add(this.sun, this.sun.target, solids(stage.page, stage.shade));
    this.isPicky = true;
    this.close(this.hare.root, this.dust.points, ...[this.tortoise, this.robin, this.hedgehog, this.mole].flatMap((one) => (one ? [one.root] : [])));
    this.floor();
  }
  /** Those who are not in the picture, but in front of it. */
  protected close(...all: Object3D[]): void { this.near.add(...all); for (const one of all) one.traverse((part) => part.layers.set(CLOSE)); }

  private floor(): void {
    const ground = new Mesh(new PlaneGeometry(16, 14), new ShadowMaterial({ color: new Color(0.030, 0.024, 0.018), opacity: this.stage.shade, depthWrite: false }));
    ground.rotation.x = -PI / 2;
    ground.position.copy(spot(0, 6.4, 0.004));
    ground.receiveShadow = true;
    ground.renderOrder = -2;
    this.near.add(ground);
    this.shades.push(ground);
    const { hare, tortoise, hedgehog } = this;
    for (const paw of ['foreL', 'foreR', 'hindL', 'hindR'] as const) this.touch(() => ({ ...hare.sole(paw), yaw: hare.way }), 0.042, 0.062);
    this.touch(() => ({ at: hare.place, yaw: hare.way, up: 0.05 + hare.place.y }), 0.17, 0.36, 0.8);
    if (tortoise) {
      for (const foot of ['handL', 'handR', 'footL', 'footR'] as const) this.touch(() => ({ ...tortoise.sole(foot), yaw: tortoise.way }), 0.052, 0.056);
      this.touch(() => ({ at: tortoise.place, yaw: tortoise.way, up: 0.05 }), 0.26, 0.34, 0.9);
    }
    if (hedgehog) this.touch(() => ({ at: hedgehog.place, yaw: hedgehog.way, up: 0.01, ground: hedgehog.place.y - 0.004 }), 0.10, 0.09);
  }

  protected instant(script: Script): void {
    script.next();
    for (let i = 0; i < 400; i += 1) if (script.next(0.05).done) return;
  }
  protected override place(): void {
    const { robin } = this;
    if (robin) robin.stand(this.perch, this.towards(this.perch, this.eye) - 0.45);
    this.sets();
    this.settle();
  }
  /** Where everybody is when nothing happens. */
  protected abstract sets(): void;
  /** Where the robin sits. */
  protected get perch(): Vector3 { return spot(1, 2.3, 0.4); }
  protected towards(from: Vector3, to: Vector3): number { return atan2(to.x - from.x, to.z - from.z); }

  protected watch(at: Vector3): void { for (const one of [this.hare, this.tortoise, this.robin, this.hedgehog, this.mole]) one?.watch(at); }
  protected settle(): void {
    const { hare, tortoise, robin, hedgehog, mole } = this;
    this.watch(this.eye);
    hare.show({ smile: 0.7, open: 0, wide: 0, cross: 0 });
    hare.tilt(0);
    hare.pant(0);
    tortoise?.show({ smile: 0.6, open: 0, glad: 0 });
    tortoise?.tilt(0);
    tortoise?.stretch(0);
    robin?.tilt(0);
    robin?.opens(0);
    for (const one of [hedgehog, mole]) { one?.show({ smile: 0.6, open: 0 }); one?.tilt(0); one?.hands(0, 0); }
  }

  /** The camera turns to a place. */
  protected sees(at: Vector3, fov: number, eager = 1.4, soft = 0.0018): void {
    const way = at.clone().sub(this.eye);
    const pitch = atan2(way.y, hypot(way.x, way.z)) / RAD;
    this.aim = { yaw: atan2(way.x, -way.z) / RAD, pitch: min(pitch, TRACK.plate.top - 1 - fov / 2), fov: this.isPortrait ? fov * 1.35 : fov, eager, soft };
  }
  /** Somebody notices something, and looks at the reader again. */
  protected *notices(at: Vector3, seconds = 1.7): Script { this.watch(at); yield* wait(seconds); this.settle(); }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    const { hare, tortoise, robin, hedgehog, mole } = this;
    const at = { hare: hare.brow, tortoise: tortoise?.head, robin: robin?.place.clone().add(new Vector3(0, 0.2, 0)), hedgehog: hedgehog?.head, mole: mole?.head }[id];
    return at ? { id: 'look', script: this.notices(at) } : null;
  }
  /** Dust behind somebody who is in a hurry. */
  protected kicks(at: Vector3, yaw: number, much = 6): void { this.dust.throw(at.clone().setY(0.012), new Vector3(-Math.sin(yaw) * 1.1, 0.75, -Math.cos(yaw) * 1.1), much, 0.5, 0.022); }

  protected override live(dt: number, time: number): void {
    this.hare.update(dt, time);
    this.tortoise?.update(dt, time);
    this.robin?.update(dt, time);
    this.hedgehog?.update(dt, time);
    this.mole?.update(dt, time);
    this.dust.update(dt, this.dark.film.height);
  }
}
