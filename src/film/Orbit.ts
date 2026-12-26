import { Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, curves, during, over, wait, type Script } from '../core/script';
import { models, picture } from './files';
import { Earth } from './Heavens';
import { Ship, type Stop } from './Ship';
import type { Sounds } from './Shot';
import { SpaceFilm, towards } from './SpaceFilm';
import { Telescope } from './Telescope';

const { PI, sin } = Math;
const SUN = towards(-134, 27, 1);
const FAR = 3000;

interface Files {
  readonly day: Texture;
  readonly more: Texture;
  readonly band: Texture;
  readonly ship: GLTF;
  readonly telescope: GLTF;
}

/** The third page of the space book: up, up, up, until the Earth is small and blue. */
export class Orbit extends SpaceFilm {
  protected readonly ship: Ship;
  private readonly earth: Earth;
  private readonly telescope: Telescope;
  /** Where the sun is for the Earth. While its days fly past, that is not where it is for us. */
  private readonly noon = SUN.clone();
  private evening = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Orbit> {
    const [day, more, band, ship, telescope] = await Promise.all([picture(at('cast/earth-day.webp')), picture(at('cast/earth-more.webp')), picture(at('cast/milkyway.webp')), models.loadAsync(at('cast/ship.glb')), models.loadAsync(at('telescope.glb'))]);
    const film = new Orbit(renderer, { day, more, band, ship, telescope }, sounds);
    await film.warmUp([day, more, band]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, { yaw: 0, top: 17, bottom: -17, across: [54, 28] }, SUN, files.band, [
      { way: towards(9.5, 2.5, 1), wide: 2.6, colour: [0.34, 0.60, 1.05] }, { way: towards(-150, 20, 1), wide: 5, colour: [0.10, 0.11, 0.14] }, { way: SUN, wide: 0.7, colour: [22, 21, 20] },
    ], [PI / 2 + 0.5, 0.62, 0.10]);
    this.earth = new Earth(FAR * sin((10.4 * PI) / 180), files.day, files.more, -PI / 2 - 0.42);
    this.worlds.push(this.earth);
    this.ship = new Ship(files.ship);
    this.telescope = new Telescope(files.telescope);
    this.near.add(this.earth.root, this.ship.root, this.telescope.root);
    this.shine(new Vector3(0, 0, -20), 15, 13, towards(-150, 33, 1));
    this.glow.color.setRGB(0.42, 0.66, 1);
    this.glow.intensity = 2.6;
    this.place();
  }

  protected place(): void {
    const { earth, ship, telescope } = this;
    if (this.isPortrait) {
      earth.root.position.copy(towards(2.5, 13, FAR));
      ship.stand(towards(4.5, -5.5, 33), towards(-9.5, 0.5, 14), 0.5);
      telescope.stand(towards(4.5, -14.5, 20), 0.55, 0.12, 0.35, 0.235);
    } else {
      earth.root.position.copy(towards(9.5, 2.8, FAR));
      ship.stand(towards(-3.2, -5.2, 31), towards(-19.5, 8.5, 13.5), 0.5);
      telescope.stand(towards(18.5, -8.6, 19), 0.55, 0.12, 0.35, 0.26);
    }
    this.glow.position.copy(earth.root.position);
  }

  protected watch(): void {
    // It has no eyes for anything but the stars.
  }

  protected settle(): void {
    this.telescope.face(0, 0);
  }

  protected greets(id: string): { readonly id: 'hello'; readonly script: Script } {
    const { earth, ship, telescope } = this;
    if (id === 'rocket') return { id: 'hello', script: ship.cough() };
    if (id === 'satellite') return { id: 'hello', script: telescope.wink(0.3) };
    return { id: 'hello', script: over(2.4, (t) => (earth.speed = 0.012 + 0.16 * sin(PI * t))) };
  }

  protected does(id: string): Script | null {
    return id === 'rocket' ? this.rocketDoes() : id === 'earth' ? this.earthDoes() : id === 'satellite' ? this.satelliteDoes() : null;
  }

  /** Past us, round the whole Earth, and back. */
  private *rocketDoes(): Script {
    const { ship, earth } = this;
    const [home, ahead, there] = [ship.rest, ship.ahead, earth.root.position.clone()];
    const beside = (x: number, y: number, z: number): Vector3 => there.clone().add(new Vector3(x, y, z).multiplyScalar(earth.radius));
    const along = (far: number): Vector3 => home.clone().addScaledVector(ahead, far);
    const way: Stop[] = [
      { at: home, when: 0, push: 1 },
      { at: along(1.6), when: 1.0, push: 1 },
      { at: along(17), when: 2.3, push: 1 },
      { at: along(48).add(new Vector3(-9, 4, 0)), when: 3.0, push: 0.8 },
      { at: new Vector3(-330, 130, -260), when: 3.9, push: 0.8 },
      { at: beside(-1.9, 0.72, 0.6), when: 5.2, push: 0.9 },
      { at: beside(-1.05, 0.62, -0.7), when: 6.1, push: 0.9 },
      { at: beside(0.35, 0.25, -1.35), when: 7.0, push: 0.9 },
      { at: beside(1.32, -0.18, -0.2), when: 7.9, push: 1 },
      { at: beside(0.62, -0.42, 1.25), when: 9.1, push: 1 },
      { at: along(-1300), when: 10.2, push: 0.8 },
      { at: along(-420), when: 11.0, push: 0.5 },
      { at: along(-150), when: 11.7, push: 0.1 },
      { at: along(-55), when: 12.4, push: 0.05, brakes: true },
      { at: along(-19), when: 13.1, push: 0.05, brakes: true },
      { at: along(-4.5), when: 13.9, push: 0.05, brakes: true },
      { at: home, when: 14.9, push: 0.3 },
    ];
    this.sounds('launch', { volume: 0.7 });
    this.aim = { yaw: this.rest.yaw - 2, pitch: this.rest.pitch + 1.5, fov: this.rest.fov * 1.03, eager: 0.9 };
    yield* during(ship.fly(way), (function* (self: Orbit): Script {
      yield* wait(1.5);
      self.sounds('rocket-fly', { volume: 0.9 });
      yield* wait(1.5);
      // Now it is only a spark, on its way round the world.
      const yaw = Math.atan2(there.x, -there.z) * (180 / PI);
      const pitch = Math.asin(there.y / there.length()) * (180 / PI);
      self.aim = { yaw: yaw - 3, pitch: pitch * 0.8, fov: self.rest.fov * (self.isPortrait ? 0.72 : 0.80), eager: 0.75 };
      yield* wait(7.0);
      self.aim = null;
      self.sounds('rocket-fly', { volume: 0.55, rate: 0.85 });
    })(this));
    this.aim = null;
    yield* wait(0.3);
  }

  /** A whole day in a few seconds. The sun sets, and all the lamps go on. */
  private *earthDoes(): Script {
    const { earth } = this;
    const at = earth.root.position;
    this.sounds('planet', { volume: 0.8 });
    this.aim = { yaw: Math.atan2(at.x, -at.z) * (180 / PI) - (this.isPortrait ? 0 : 1.5), pitch: Math.asin(at.y / at.length()) * (180 / PI) - (this.isPortrait ? 3 : 1.6), fov: this.rest.fov * (this.isPortrait ? 0.62 : 0.70), eager: 0.9 };
    const from = earth.turn;
    const calm = earth.speed;
    earth.speed = 0;
    yield* over(8.4, (t) => {
      earth.turn = from + PI * 2 * t;
      this.evening = 1.55 * Math.sin(PI * Math.min(1, t)) ** 1.4;
    }, curves.smooth);
    this.evening = 0;
    earth.speed = calm;
    this.aim = null;
    yield* wait(0.5);
  }

  /** It looks at us, winks, and tells us something in its own language. */
  private *satelliteDoes(): Script {
    const { telescope } = this;
    const at = telescope.root.position;
    this.aim = { yaw: Math.atan2(at.x, -at.z) * (180 / PI) - (this.isPortrait ? 1.5 : 3.4), pitch: Math.asin(at.y / at.length()) * (180 / PI) + (this.isPortrait ? 1 : 1.2), fov: this.rest.fov * (this.isPortrait ? 0.62 : 0.62), eager: 0.95 };
    telescope.face(0.62, 0.02);
    const talk = (function* (self: Orbit): Script {
      yield* wait(0.5);
      self.sounds('robot', { volume: 0.8 });
      for (let i = 0; i < 3; i += 1) { telescope.beep(); yield* wait(0.34); }
    })(this);
    yield* all(talk, telescope.stretch(3.4), after(1.5, telescope.wink(0.36)), after(2.5, telescope.wink(0.3)));
    telescope.flash();
    this.sounds('sparkle', { volume: 0.7 });
    yield* wait(1.1);
    telescope.face(0, 0);
    this.aim = null;
    yield* wait(1.1);
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    this.telescope.update(dt, time);
    if (this.evening > 0) this.earth.update(0, this.noon.copy(SUN).applyAxisAngle(new Vector3(0, 1, 0), -this.evening), this.eye);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { telescope } = this;
    const size = telescope.root.scale.x;
    return [this.hull(width, height), this.ball('earth', this.earth, 1, width, height), this.box('satellite', telescope.root.position.clone().add(new Vector3(0, -3.6 * size, 0)), 7.6 * size, 16 * size, this.camera, width, height)];
  }
}
