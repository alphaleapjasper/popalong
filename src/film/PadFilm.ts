import { AmbientLight, Color, DirectionalLight, Mesh, ShaderMaterial, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { type Script } from '../core/script';
import { ease, smoothstep } from '../core/spring';
import { Film, RAD, type Rest } from './Film';
import { Rocket } from './Rocket';
import type { Sounds } from './Shot';
import { Smoke, type SmokeLight } from './Smoke';

const { atan2, exp, max, sin } = Math;

/** A rocket on its pad, and the evening round it. */
export interface PadPlace {
  readonly eye: Vector3;
  readonly pad: Vector3;
  /** How the rocket is turned. */
  readonly turn: number;
  readonly haze: Color;
  readonly hazeFar: number;
  /** Which way the sun is, or the last light in the sky. */
  readonly sun: Vector3;
  readonly sunlight: Color;
  readonly sunPower: number;
  /** How strongly the lamps round the pad shine on the rocket. */
  readonly floods: readonly [number, number];
  readonly smoke: Pick<SmokeLight, 'sunlight' | 'sky' | 'ground'>;
  readonly rest: Rest;
  /** How bright the fire is on people, compared with the evening. */
  readonly glare: number;
}

export interface PadFiles {
  readonly rocket: GLTF;
  readonly smokeA: Texture;
  readonly smokeB: Texture;
}

/** Any page where a rocket stands on its pad, and really takes off. The first two layers of the plate are the light of its fire: near the ground, and high above it. */
export abstract class PadFilm extends Film {
  protected readonly rocket: Rocket;
  protected readonly smoke: Smoke;
  protected readonly blaze = new DirectionalLight('#ffffff', 0);
  protected readonly bounce = new AmbientLight('#ff8a3a', 0);
  private readonly farSun = new DirectionalLight('#ffffff', 17);
  /** The lamps round the pad shine on the rocket for as long as it stands there. */
  private readonly floods = [new DirectionalLight('#fff7ee', 0), new DirectionalLight('#fff3e2', 0)] as const;
  private readonly firelight = new Color();

  protected constructor(renderer: WebGLRenderer, sounds: Sounds, files: PadFiles, protected readonly at: PadPlace) {
    super(renderer, sounds, at.eye, at.rest);
    const [haze, distance] = [{ value: at.haze }, { value: at.hazeFar }];
    this.farSun.color.copy(at.sunlight);
    this.farSun.intensity = at.sunPower;
    this.farSun.position.copy(at.sun).multiplyScalar(1000);
    this.floods[0].position.set(-0.55, 0.16, 1);
    this.floods[1].position.set(1, 0.1, 0.55);
    this.far.add(this.farSun, this.farSun.target, ...this.floods.flatMap((l) => [l, l.target]));
    this.rocket = new Rocket(files.rocket, at.pad, at.turn, haze, distance);
    this.far.add(this.rocket.root);
    this.smoke = new Smoke(files.smokeA, files.smokeB, { sun: at.sun, ...at.smoke, fire: this.rocket.fire, firelight: this.firelight }, haze, distance);
    this.smoke.floor = 0;
    this.far.add(this.smoke.mesh);
    this.rocket.root.traverse((o) => (o.renderOrder = o instanceof Mesh && o.material instanceof ShaderMaterial ? 1 : 0));
    this.smoke.mesh.renderOrder = 2;
    this.blaze.color.setRGB(1, 0.5, 0.17);
    this.near.add(this.blaze, this.blaze.target, this.bounce);
  }

  protected override get mustFollow(): boolean {
    return this.rocket.isAway;
  }

  protected override isSolo(id: string): boolean {
    return id === 'rocket';
  }

  protected override canStart(id: string): boolean {
    return id !== 'rocket' || this.rocket.clock < 0;
  }

  /** The camera follows it until it is out of sight, and everybody else looks after it as well. */
  protected *follow(until = 590): Script {
    const { rocket, rest, eye } = this;
    const { pad } = this.at;
    const bearing = atan2(pad.x - eye.x, -(pad.z - eye.z)) / RAD;
    // Until the boosters light, there is only thunder. Then it goes, all at once.
    while (!rocket.isAway) yield;
    this.flash = this.calm ? 0 : 0.16;
    const [low, wide] = [this.aim?.pitch ?? rest.pitch, (this.aim?.fov ?? rest.fov) / rest.fov];
    for (let t = 0; rocket.height < until && t < 11.2; ) {
      const dt: number = yield;
      t += dt;
      const { x, y, z } = rocket.heart;
      const up = atan2(y - eye.y, Math.hypot(x - eye.x, z - eye.z)) / RAD;
      const across = atan2(x - eye.x, -(z - eye.z)) / RAD;
      // The camera lets it get ahead a little, like somebody who cannot believe their eyes.
      const high = smoothstep(20, 260, rocket.height);
      this.aim = { yaw: bearing + this.leaning * (1 - high) + (across - bearing) * 0.95, pitch: max(low, up - 0.5 - 2.6 * high), fov: rest.fov * (wide - 0.10 * smoothstep(0, 60, rocket.height) - 0.16 * smoothstep(200, 700, rocket.height)), eager: 3 };
      this.watch(rocket.heart);
    }
  }

  /** How far beside the rocket the camera looks before it takes off. */
  protected leaning = -3.2;

  protected live(dt: number, time: number): void {
    const { rocket, smoke, at } = this;
    rocket.update(dt, time, smoke, this.farther);
    smoke.update(dt, this.farther);
    // Fire flickers, and so does everything it shines on.
    const flicker = 0.93 + 0.05 * sin(time * 47) + 0.04 * sin(time * 71 + 1) + 0.03 * sin(time * 113);
    const blaze = rocket.blaze * flicker;
    const { height } = rocket;
    const [low, high] = [blaze * exp(-height / 95), blaze * (1 - exp(-height / 95)) / (1 + (height / 420) ** 2)];
    if (this.plate) [this.plate.shares[0], this.plate.shares[1]] = [low, high];
    this.firelight.setRGB(1, 0.5, 0.17).multiplyScalar(blaze * 20);
    this.blaze.position.copy(rocket.fire);
    this.blaze.target.position.set(0, 1, -4.5);
    this.blaze.intensity = 26 * at.glare * (low + high * 1.1);
    this.floods[0].intensity = at.floods[0] * exp(-height / 60);
    this.floods[1].intensity = at.floods[1] * exp(-height / 60);
    this.bounce.intensity = 1.1 * at.glare * (low + high * 0.6);
    this.shake = ease(this.shake, blaze * (0.4 + 0.6 * exp(-height / 300)), 4, dt);
  }
}
