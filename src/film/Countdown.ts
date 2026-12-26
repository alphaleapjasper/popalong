import { CatmullRomCurve3, Color, DirectionalLight, Mesh, MeshStandardMaterial, PlaneGeometry, ShadowMaterial, TubeGeometry, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, over, wait, type Script } from '../core/script';
import { smoothstep } from '../core/spring';
import { RAD } from './Film';
import { lightOf, models, picture } from './files';
import { PadFilm, type PadFiles, type PadPlace } from './PadFilm';
import { Plate } from './Plate';
import type { Sounds } from './Shot';
import { Tube } from './Tube';

const { abs, atan2, cos, PI, sin } = Math;
/** The same numbers are in studio/shots/countdown.py. */
const PLATE = { left: -54, right: 54, bottom: -35, top: 40 };
const SKY = { left: -62, right: 62, bottom: 30, top: 88 };
const EYE = new Vector3(0, 0.95, 0);
const PAD = new Vector3(4, 25.6, -250);
/** Where the last light in the sky is. */
const DUSK = new Vector3(sin(38 * RAD), 0.05, -cos(38 * RAD));
const NIGHT: PadPlace = {
  eye: EYE, pad: PAD, turn: 66 * RAD, haze: new Color(0.030, 0.042, 0.075), hazeFar: 2600, sun: DUSK, sunlight: new Color(1, 0.42, 0.18), sunPower: 0.35, floods: [4.4, 9], glare: 0.62,
  smoke: { sunlight: new Color(0.62, 0.58, 0.52), sky: new Color(0.045, 0.062, 0.12), ground: new Color(0.05, 0.04, 0.045) },
  rest: { yaw: [0.5, 1.7], top: 28.6, bottom: -15.6, across: [44, 29] },
};
/** As in every countdown. */
const FROM = 5;

interface Files extends PadFiles {
  readonly plate: Texture;
  readonly fire: Texture;
  readonly high: Texture;
  readonly sky: Texture;
  readonly ground: Texture;
  readonly around: Texture;
  readonly tube: GLTF;
}

/** The second page of the space book: five glass tubes count down from five, and then there is no holding the rocket back. */
export class Countdown extends PadFilm {
  private readonly tubes: readonly Tube[];
  private readonly dusk = new DirectionalLight('#ffffff', 0.5);
  private readonly yard = new DirectionalLight('#ffffff', 1.1);
  /** The cable that feeds them all. */
  private readonly cable = new Mesh(new TubeGeometry(), new MeshStandardMaterial({ name: 'cable', color: new Color(0.02, 0.02, 0.021), roughness: 0.62 }));
  /** How many are lit. */
  private lit = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Countdown> {
    const [plate, fire, high, sky, ground, around, smokeA, smokeB, tube, rocket] = await Promise.all([
      picture(at('plate.webp')), picture(at('fire.webp')), picture(at('high.webp')), picture(at('sky.webp')), picture(at('ground.webp')), picture(at('around.webp'), false),
      picture(at('cast/smoke-a.webp')), picture(at('cast/smoke-b.webp')), models.loadAsync(at('tube.glb')), models.loadAsync(at('cast/rocket.glb')),
    ]);
    const film = new Countdown(renderer, { plate, fire, high, sky, ground, around, smokeA, smokeB, tube, rocket }, sounds);
    await film.warmUp([plate, fire, high, sky, ground, smokeA, smokeB]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, files, NIGHT);
    this.leaning = 0;
    const light = this.keep(lightOf(renderer, files.around));
    this.far.environment = this.near.environment = light.texture;
    this.plate = new Plate({ plate: files.plate, frame: PLATE, sky: { picture: files.sky, frame: SKY }, layers: [files.fire, files.high], ground: files.ground, lamps: FROM, foot: [0.21, 0.19], time: 'night', eye: EYE.y }, this.mirror.texture);
    this.dusk.color.setRGB(1, 0.42, 0.2);
    this.dusk.position.copy(DUSK).setY(0.25);
    // A lamp somewhere behind the reader, so that one sees what the tubes are made of.
    this.yard.color.setRGB(1, 0.72, 0.42);
    this.shadowed(this.yard, new Vector3(0, 0.3, -4), { left: -3, right: 3, bottom: -2.4, top: 2.4 }, 1024);
    this.yard.position.set(-6.5, 5, 3.5);
    this.near.add(this.dusk, this.dusk.target, this.yard, this.yard.target);
    this.tubes = Array.from({ length: FROM }, (_, i) => new Tube(files.tube, i * 2.7));
    for (const tube of this.tubes) this.near.add(tube.root);
    this.cable.castShadow = this.cable.receiveShadow = true;
    this.near.add(this.cable);
    const shade = new Mesh(new PlaneGeometry(20, 12), new ShadowMaterial({ color: new Color(0.005, 0.006, 0.012), opacity: 0.5, depthWrite: false }));
    shade.rotation.x = -PI / 2;
    shade.position.set(0, 0.002, -4);
    shade.receiveShadow = true;
    shade.renderOrder = -2;
    this.near.add(shade);
    this.shades.push(shade);
    for (const tube of this.tubes) this.touch(() => ({ at: tube.root.position, yaw: 0, up: 0 }), 0.30, 0.30, 0.9);
    this.place();
  }

  protected place(): void {
    // They stand in a gentle bow, as if the reader sat in the middle of it.
    const size = this.isPortrait ? 0.98 : 1.32;
    this.tubes.forEach((tube, i) => {
      const a = (i - 2) * (this.isPortrait ? 5.6 : 8.6) * RAD;
      const far = this.isPortrait ? 4.45 : 4.25 - 0.10 * abs(i - 2);
      tube.stand(EYE.x + sin(a + 0.5 * RAD) * far, EYE.z - cos(a) * far, -a, size);
    });
    // It lies along behind them, a little carelessly, and goes off to both sides.
    const plugs = this.tubes.map(({ root }) => new Vector3(0, 0.019 * size, -0.318 * size).applyAxisAngle(new Vector3(0, 1, 0), root.rotation.y).add(root.position));
    const [first, last] = [plugs[0] as Vector3, plugs[FROM - 1] as Vector3];
    const line = plugs.flatMap((at, i) => (i ? [new Vector3().lerpVectors(plugs[i - 1] as Vector3, at, 0.5).add(new Vector3(0, -0.007, i % 2 ? -0.075 : 0.05)), at] : [at]));
    const path = new CatmullRomCurve3([first.clone().add(new Vector3(-3.4, -0.007, -1.5)), first.clone().add(new Vector3(-1.5, -0.007, -0.25)), first.clone().add(new Vector3(-0.5, -0.007, 0.06)), ...line, last.clone().add(new Vector3(0.5, -0.007, 0.05)), last.clone().add(new Vector3(1.3, -0.007, -0.5)), last.clone().add(new Vector3(3.6, -0.007, -0.9))]);
    this.cable.geometry.dispose();
    this.cable.geometry = new TubeGeometry(path, 180, 0.0125 * size, 8);
  }

  protected watch(): void {}
  protected settle(): void {}

  protected greets(id: string): { readonly id: 'hello' | 'look'; readonly script: Script } | null {
    const tube = this.tubes[Number(id.slice(-1)) - 1];
    if (id.startsWith('light') && tube && !tube.isLit) return { id: 'hello', script: this.murmur(tube) };
    return null;
  }

  /** The gas in it glows a little, and goes out again. */
  private *murmur(tube: Tube): Script {
    tube.number = FROM - this.lit;
    for (const strong of [0.16, 0.3]) {
      tube.dim(strong);
      yield* wait(0.22);
      tube.dim(0);
      yield* wait(0.3);
    }
  }

  protected does(id: string): Script | null {
    if (id === 'rocket') return this.lift();
    const tube = this.tubes[Number(id.slice(-1)) - 1];
    if (!tube) return null;
    return tube.isLit && this.lit > 0 && tube.light > 0.6 ? this.again(tube) : this.count(tube);
  }

  /** One that is lit already runs through its numbers once more. */
  private *again(tube: Tube): Script {
    this.sounds('tap-light', { volume: 0.5 });
    yield* tube.wake(tube.number, 0.5);
  }

  private *count(tube: Tube): Script {
    const number = FROM - this.lit;
    this.lit += 1;
    this.sounds('tap-light', { volume: 0.8 });
    // The camera leans towards it.
    const { x, z } = tube.root.position;
    const yaw = atan2(x, -z) / RAD;
    this.aim = { yaw: this.rest.yaw + (yaw - this.rest.yaw) * 0.3, pitch: this.rest.pitch - 1.1, fov: this.rest.fov * 0.94, eager: 1.5 };
    yield* tube.wake(number);
    yield* wait(0.35);
    // Only the last number launches it, even when somebody taps so quickly that the one before is not finished yet.
    if (number === 1 && this.rocket.clock < 0) {
      yield* wait(0.2);
      this.start('rocket', this.lift());
    } else if (this.lit < FROM) this.aim = null;
  }

  /** Whoever is in a hurry gets the rest of the countdown all by itself. */
  private *lift(): Script {
    const { rocket, rest, tubes } = this;
    for (const tube of tubes) {
      if (tube.isLit) continue;
      const number = FROM - this.lit;
      this.lit += 1;
      this.sounds('tap-light', { volume: 0.7 });
      yield* tube.wake(number, 0.26);
      yield* wait(0.14);
    }
    this.sounds('alarm', { volume: 0.35, length: 1.6 });
    this.aim = { yaw: atan2(PAD.x, -PAD.z) / RAD, pitch: rest.pitch + 1.4, fov: rest.fov * 0.86, eager: 1.1 };
    // All five beat like a heart, faster and faster.
    for (const pause of [0.36, 0.26]) {
      for (const tube of tubes) tube.flash();
      this.sounds('click', { volume: 0.4 });
      yield* wait(pause);
    }
    rocket.light();
    this.sounds('liftoff', { volume: 1 });
    yield* all(this.follow(290), after(6.5, () => { for (const tube of tubes) tube.dim(); }));
    this.aim = { ...rest, eager: 1.05 };
    yield* wait(0.6);
    rocket.reset();
    this.lit = 0;
    yield* over(1.3, () => undefined);
    this.aim = null;
  }

  protected override canStart(id: string): boolean {
    // While the last number is being counted, the rocket is about to go by itself.
    return super.canStart(id) && !(id === 'rocket' && this.lit === FROM);
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    // Thunder shakes everything on the ground.
    this.tubes.forEach((tube, i) => {
      tube.update(dt, time);
      const lamp = this.plate?.lamps[i];
      lamp?.at.copy(tube.heart);
      const { r, g, b } = tube.lamp.color;
      lamp?.light.set(r, g, b).multiplyScalar(tube.light * 0.85);
      tube.root.rotation.z = sin(time * 71 + i * 2) * 0.004 * smoothstep(0.2, 1, this.shake);
    });
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const out = this.tubes.map((tube, i) => this.box(`light-${i + 1}`, tube.root.position, tube.tall, 0.4, this.camera, width, height));
    if (this.rocket.clock < 0) out.push(this.box('rocket', PAD, this.rocket.tall, 34, this.farther, width, height));
    return out;
  }
}
