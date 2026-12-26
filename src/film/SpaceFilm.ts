import { DirectionalLight, Vector3, type PerspectiveCamera, type Texture, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { ease } from '../core/spring';
import { Film, RAD, type Rest } from './Film';
import { lightOfSpace, Stars, type World } from './Heavens';
import type { Ship } from './Ship';
import type { Sounds } from './Shot';

const { asin, cos, max, min, sin, tan } = Math;

/** A place so many degrees to the right, so many up, and so far away. */
export const towards = (yaw: number, pitch: number, far: number): Vector3 => new Vector3(sin(yaw * RAD) * cos(pitch * RAD), sin(pitch * RAD), -cos(yaw * RAD) * cos(pitch * RAD)).multiplyScalar(far);

/** Any page out in space. There is no ground and no plate: we float, and everything we see is really there, from a telescope next to us to a planet. */
export abstract class SpaceFilm extends Film {
  protected readonly sun = new DirectionalLight('#ffffff', 13);
  /** What a planet that is lit by the sun throws back at everything on our side of it. */
  protected readonly glow = new DirectionalLight('#ffffff', 0);
  protected readonly fill = new DirectionalLight('#ffffff', 2.2);
  protected readonly stars: Stars;
  protected readonly worlds: World[] = [];
  protected abstract readonly ship: Ship;
  /** Readers who asked for less movement get a sky that does not turn. */
  protected starlight = 1;

  protected constructor(renderer: WebGLRenderer, sounds: Sounds, quiet: Rest, protected readonly sunny: Vector3, band: Texture, lamps: Parameters<typeof lightOfSpace>[1], turned: readonly [number, number, number]) {
    super(renderer, sounds, new Vector3(0, 0, 0), quiet, { exposure: 1.02, contrast: 1.16 });
    Object.assign(this.camera, { near: 0.6, far: 9000 });
    this.near.environment = this.keep(lightOfSpace(renderer, lamps)).texture;
    this.stars = new Stars(band, turned);
    this.far.add(this.stars.root);
    this.sun.color.setRGB(1, 0.975, 0.945);
  }

  /** The sun, with sharp shadows on everything that is close. A photographer would turn it a little, so that we see the side it shines on. */
  protected shine(at: Vector3, wide: number, high: number, way = this.sunny): void {
    this.shadowed(this.sun, at, { left: -wide, right: wide, bottom: -high, top: high }, 4096);
    this.sun.shadow.radius = 1.2;
    this.sun.shadow.normalBias = 0.02;
    this.sun.shadow.camera.far = 100;
    this.sun.position.copy(way).multiplyScalar(50).add(at);
    this.fill.color.setRGB(0.85, 0.92, 1);
    this.fill.position.set(0.25, 0.1, 1);
    this.near.add(this.sun, this.sun.target, this.glow, this.fill);
  }

  protected live(dt: number, time: number): void {
    for (const world of this.worlds) world.update(dt, this.sunny, this.eye);
    this.ship.update(dt, time, this.eye);
    this.stars.update(time, this.dark.film.height, this.starlight);
    this.shake = ease(this.shake, this.ship.shakes(this.eye) * 2.4, 6, dt);
  }

  protected override get mustFollow(): boolean {
    return this.ship.isAway;
  }

  protected override isSolo(id: string): boolean {
    return id === 'rocket';
  }

  /** A world, for whoever wants to tap it. */
  protected ball(id: string, world: World, wide: number, width: number, height: number): PickTarget {
    const { camera } = this;
    const at = world.root.position.clone().project(camera);
    const [x, y] = [((at.x + 1) / 2) * width, ((1 - at.y) / 2) * height];
    const r = (tan(asin(world.radius / world.root.position.length())) / tan((camera.fov / 2) * RAD)) * (height / 2);
    return { id, bounds: { left: x - r * wide, right: x + r * wide, top: y - r, bottom: y + r }, depth: world.root.position.length(), isSolid: () => true };
  }

  /** The rocket, or as much of it as there is to see. */
  protected hull(width: number, height: number, camera: PerspectiveCamera = this.camera): PickTarget {
    const { root, long } = this.ship;
    const ends = [-0.46, 0, 0.46].map((share) => new Vector3(0, long * share, 0).multiplyScalar(root.scale.x).applyQuaternion(root.quaternion).add(root.position).project(camera));
    const [xs, ys] = [ends.map(({ x }) => ((x + 1) / 2) * width), ends.map(({ y }) => ((1 - y) / 2) * height)];
    const spare = height * 0.03;
    return { id: 'rocket', bounds: { left: min(...xs) - spare, right: max(...xs) + spare, top: min(...ys) - spare, bottom: max(...ys) + spare }, depth: root.position.length(), isSolid: () => true };
  }
}

