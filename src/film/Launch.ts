import { Color, DirectionalLight, Mesh, PlaneGeometry, ShadowMaterial, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, wait, type Script } from '../core/script';
import { Bot } from './Bot';
import { RAD } from './Film';
import { lightOf, models, picture } from './files';
import { PadFilm, type PadFiles, type PadPlace } from './PadFilm';
import { Pip } from './Pip';
import { Plate } from './Plate';
import type { Sounds } from './Shot';

const { atan2, cos, PI, sin } = Math;
/** The same numbers are in studio/shots/launch.py. */
const PLATE = { left: -54, right: 54, bottom: -35, top: 27 };
const SKY = { left: -62, right: 62, bottom: 18, top: 88 };
const EYE = new Vector3(0, 0.95, 0);
const PAD = new Vector3(23, 25.6, -385);
/** The sun is behind them to the right, six degrees above the horizon. */
const SUN = new Vector3(sin(52 * RAD) * cos(6 * RAD), sin(6 * RAD), -cos(52 * RAD) * cos(6 * RAD));
const EVENING: PadPlace = {
  eye: EYE, pad: PAD, turn: 66 * RAD, haze: new Color(0.42, 0.30, 0.31), hazeFar: 2600, sun: SUN, sunlight: new Color(1, 0.5, 0.2), sunPower: 17, floods: [3.4, 5], glare: 1,
  smoke: { sunlight: new Color(17, 9.2, 4.6).multiplyScalar(0.34), sky: new Color(0.60, 0.56, 0.80), ground: new Color(0.42, 0.32, 0.34) },
  rest: { yaw: 0.8, top: 18.4, bottom: -20.2, across: [47, 28.5] },
};

interface Files extends PadFiles {
  readonly plate: Texture;
  readonly fire: Texture;
  readonly high: Texture;
  readonly sky: Texture;
  readonly around: Texture;
  readonly pip: GLTF;
  readonly bot: GLTF;
}

/** The first page of the space book: an astronaut, her robot, and a rocket that really takes off. */
export class Launch extends PadFilm {
  private readonly pip: Pip;
  private readonly bot: Bot;
  private readonly sun = new DirectionalLight('#ffffff', 17);

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Launch> {
    const [plate, fire, high, sky, around, smokeA, smokeB, pip, bot, rocket] = await Promise.all([
      picture(at('plate.webp')), picture(at('fire.webp')), picture(at('high.webp')), picture(at('sky.webp')), picture(at('around.webp'), false),
      picture(at('cast/smoke-a.webp')), picture(at('cast/smoke-b.webp')), models.loadAsync(at('cast/pip.glb')), models.loadAsync(at('cast/bot.glb')), models.loadAsync(at('cast/rocket.glb')),
    ]);
    const launch = new Launch(renderer, { plate, fire, high, sky, around, smokeA, smokeB, pip, bot, rocket }, sounds);
    await launch.warmUp([plate, fire, high, sky, smokeA, smokeB]);
    return launch;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, files, EVENING);
    const light = this.keep(lightOf(renderer, files.around));
    this.far.environment = this.near.environment = light.texture;
    this.plate = new Plate({ plate: files.plate, frame: PLATE, sky: { picture: files.sky, frame: SKY }, layers: [files.fire, files.high], isWet: true, eye: EYE.y }, this.mirror.texture);

    // Pip and her robot, right in front of us.
    this.sun.color.setRGB(1, 0.5, 0.2);
    this.shadowed(this.sun, new Vector3(0, 0.6, -4.2), { left: -4.2, right: 4.2, bottom: -1.6, top: 1.9 });
    this.sun.position.copy(SUN).multiplyScalar(9).add(this.sun.target.position);
    this.near.add(this.sun, this.sun.target);
    this.pip = new Pip(files.pip);
    this.pip.measure();
    this.bot = new Bot(files.bot);
    this.near.add(this.pip.root, this.bot.root);
    // Light from the sky does not reach the ground right under them, and the sun does not reach where they stand in its way.
    const shade = new Mesh(new PlaneGeometry(40, 16), new ShadowMaterial({ color: new Color(0.085, 0.095, 0.15), opacity: 0.55, depthWrite: false }));
    shade.rotation.x = -PI / 2;
    shade.position.set(0, 0.002, -4);
    shade.receiveShadow = true;
    shade.renderOrder = -2;
    this.near.add(shade);
    this.shades.push(shade);
    this.touch(() => this.pip.foot('L'), 0.17, 0.24);
    this.touch(() => this.pip.foot('R'), 0.17, 0.24);
    this.touch(() => ({ at: this.bot.place, yaw: 0, up: 0 }), 0.2, 0.24);
    this.place();
  }

  protected place(): void {
    if (this.isPortrait) { this.pip.stand(-0.6, -4.25, 0.12); this.bot.stand(0.57, -3.95, -0.24); }
    else { this.pip.stand(-0.98, -3.72, 0.22); this.bot.stand(1.2, -3.6, -0.36); }
  }

  protected watch(at: Vector3): void {
    this.pip.watch(at);
    this.bot.watch(at);
  }

  protected settle(): void {
    this.pip.watch(EYE);
    this.pip.show({ smile: 0.5, brows: 0, wide: 0, jaw: 0 });
    this.bot.watch(EYE);
  }

  protected override hush(): void {
    if (this.pip.isActing) this.pip.stop();
  }

  protected greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } {
    if (id === 'robot') return { id: 'hello', script: this.bot.wave('L', 1.2) };
    if (id === 'pip') return { id: 'wave', script: this.pip.act('wave', 1) };
    // When it is the rocket's turn, they both look round at it.
    return { id: 'look', script: this.lookRound(PAD.clone().setY(PAD.y + 45), 2.4) };
  }

  protected does(id: string): Script | null {
    return id === 'pip' ? this.pipDoes() : id === 'robot' ? this.botDoes() : id === 'rocket' ? this.lift() : null;
  }

  private *pipDoes(): Script {
    const { pip, bot } = this;
    const { position } = pip.root;
    bot.watch(new Vector3(position.x, 1.5, position.z));
    // Close enough to see her eyes. What is behind her goes out of focus.
    const closer = (from: number, to: number, soft: number, eager = 1.7): void => this.closer(position, from, to, soft, eager);
    if (pip.helmetIsOn) {
      closer(0.98, 1.92, 0.0075);
      pip.watch(EYE);
      yield* wait(0.35);
    } else {
      closer(1.02, 1.80, 0.0095);
      const smiles = after(1.55, () => closer(1.20, 1.80, 0.013, 1.9));
      yield* all(smiles, pip.putOn({ camera: EYE, rise: () => closer(0.96, 2.16, 0.0065, 2.3), click: () => { this.sounds('helmet', { volume: 0.7 }); closer(0.98, 1.92, 0.0075); } }));
    }
    yield* all(pip.thumbsUp(), after(0.4, () => bot.blink()));
    this.aim = null;
    yield* wait(0.3);
    this.settle();
  }

  private *botDoes(): Script {
    const { bot, pip } = this;
    const { x, z } = bot.place.clone();
    bot.blink();
    bot.watch(EYE);
    this.sounds('robot', { volume: 0.8 });
    yield* wait(0.35);
    const follow = (function* (): Script { for (;;) { pip.watch(bot.place.clone().setY(0.8)); yield; } })();
    // Off, out to the front, round behind Pip, and back. It leans into every bend.
    const p = pip.root.position;
    const way = this.isPortrait
      ? [[x - 0.35, z + 0.6], [p.x + 0.25, p.z + 1.0], [p.x - 0.55, p.z + 0.5], [p.x - 0.35, p.z - 1.05], [p.x + 0.65, p.z - 1.15], [x + 0.15, z - 0.75]]
      : [[x - 0.8, z + 0.55], [p.x + 0.35, p.z + 0.85], [p.x - 0.8, p.z + 0.4], [p.x - 0.75, p.z - 1.1], [p.x + 0.9, p.z - 1.5], [x - 0.1, z - 1.1], [x + 0.55, z - 0.25]];
    bot.watch(new Vector3(0, 1, -2));
    this.sounds('whirr', { volume: 0.5, delay: 0.1 });
    const drive = bot.drive([...way.map(([a, b]) => new Vector3(a, 0, b)), new Vector3(x, 0, z)], 2.5);
    for (let dt = 0; !drive.next(dt).done; dt = yield) follow.next(dt);
    yield* all(bot.face(-0.34, 0.8), after(0.1, () => { bot.watch(EYE); pip.watch(EYE); }));
    yield* bot.wave('L', 1.7);
    this.settle();
  }

  /** Lift-off. */
  private *lift(): Script {
    const { pip, bot, rocket, rest } = this;
    this.sounds('alarm', { volume: 0.35, length: 1.6 });
    this.watch(rocket.root.position.clone().setY(rocket.root.position.y + 40));
    pip.show({ smile: 0.4, brows: 0.8, wide: 0.4 });
    this.aim = { yaw: atan2(PAD.x, -PAD.z) / RAD - 3.2, pitch: 7.6, fov: rest.fov * 0.72, eager: 1.25 };
    const turn = all(pip.turnTo(PI - 0.32, 5, 0.36), bot.face(PI + 0.2, 1.2));
    yield* all(turn, after(0.45, () => { rocket.light(); this.sounds('liftoff', { volume: 1 }); }));
    yield* this.follow();
    // Back down to earth, where the smoke is still rolling.
    this.aim = { ...rest, eager: 1.15 };
    yield* wait(0.9);
    // By now it is far away. The next one waits in the smoke, and comes out as that drifts off.
    rocket.reset();
    pip.show({ smile: 1.4, brows: 0.6, wide: 0.1, jaw: 0.14 });
    yield* all(pip.turnTo(0.2, 5, 0.36), after(0.3, () => pip.watch(EYE)), after(0.2, () => bot.watch(EYE)), bot.face(-0.34, 1.2), after(0.5, bot.cheer(1.9)), after(0.85, pip.act('cheer', 1.12)));
    this.aim = null;
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    this.pip.update(dt, time);
    this.bot.update(dt, time);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const out = [this.box('pip', this.pip.root.position, this.pip.tall, 0.72, this.camera, width, height), this.box('robot', this.bot.place, this.bot.tall, 0.9, this.camera, width, height)];
    if (this.rocket.clock < 0) out.push(this.box('rocket', PAD, this.rocket.tall, 34, this.farther, width, height));
    return out;
  }
}
