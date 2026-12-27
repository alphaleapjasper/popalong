import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { PlainsFilm, plainsFiles, type PlainsFiles } from './PlainsFilm';
import { WATCHES } from './plains';
import type { Sounds } from './Shot';
import { spot } from './street';

const { sin, cos } = Math;
interface Home { readonly lion: Vector3; readonly yaw: number; readonly mouse: Vector3; readonly way: number }
const WIDE: Home = { lion: spot(0.56, 3.35), yaw: -0.62, mouse: spot(-0.42, 2.20), way: 0.55 };
const TALL: Home = { lion: spot(0.22, 3.85), yaw: -0.42, mouse: spot(-0.26, 2.05), way: 0.45 };

/** The second page. Somebody very large says ROAR, and somebody very small says please. */
export class LionRoar extends PlainsFilm {
  private home: Home = WIDE;
  private loud = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<LionRoar> {
    const files = await plainsFiles(at);
    const film = new LionRoar(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: PlainsFiles, sounds: Sounds) {
    super(renderer, files, sounds, WATCHES[2], { yaw: [0.5, -3] });
    this.place();
  }
  protected override get post(): Vector3 { return this.isPortrait ? spot(-0.78, 2.85, 0) : super.post; }
  protected sets(): void {
    const { lion, yaw, mouse, way } = this.home = this.isPortrait ? TALL : WIDE;
    this.lion.stand(lion.x, 0, lion.z, yaw);
    this.mouse.stand(mouse, way);
    this.loud = 0;
  }
  protected does(id: string): Script | null { return id === 'lion' ? this.roars() : id === 'mouse' ? this.begs() : id === 'meerkat' ? this.squeaks() : null; }

  /** So loud that the dust gets up and leaves. */
  private *roars(): Script {
    const { lion, mouse, meerkat, sounds, home } = this;
    lion.watch(mouse.head);
    for (const one of [mouse, meerkat]) one.watch(lion.brow);
    this.sees(lion.brow.lerp(mouse.head, 0.58), 38);
    yield* wait(0.35);
    lion.watch(this.eye.clone().add(new Vector3(-0.8, -0.2, 0)));
    sounds('lion', { volume: 1 });
    const blows = every(0.05, () => {
      if (this.loud < 0.3) return;
      this.dust.throw(lion.front.setY(0.03), new Vector3(sin(lion.gaze) * 2.6, 0.5, cos(lion.gaze) * 2.6), 7, 0.9, 0.022);
    });
    mouse.hands(1, 0.2);
    mouse.show({ open: 1 });
    yield* during(all(
      lion.roars(1.7, (much) => { this.loud = much; }),
      after(0.5, this.ducks()),
      after(0.45, mouse.moves(this.onward(home.mouse, this.towards(lion.place, home.mouse), 0.16), 1.5)),
    ), blows);
    this.loud = 0;
    // And then nothing at all for a moment.
    yield* wait(0.5);
    mouse.show({ open: 0 });
    mouse.hands(0, 0);
    lion.watch(mouse.head);
    lion.tilt(0.7);
    yield* all(mouse.runs([home.mouse], 0.5), this.peeps());
    yield* mouse.turn(home.way, 0.2);
    this.aim = null;
    this.settle();
  }

  /** Please, please, please. One day I will help you! The lion has never heard anything so funny. */
  private *begs(): Script {
    const { lion, mouse, sounds, meerkat, home } = this;
    this.sees(mouse.head.lerp(lion.brow, 0.42), 35);
    sounds('mouse', { volume: 1 });
    lion.watch(mouse.head);
    meerkat.watch(mouse.head);
    yield* mouse.turn(this.towards(home.mouse, lion.place), 0.3);
    mouse.watch(lion.brow);
    // Both hands together.
    mouse.hands(0.55, -0.9);
    mouse.show({ smile: 0.2 });
    for (let i = 0; i < 3; i += 1) { mouse.show({ open: 0.7 }); yield* wait(0.16); mouse.show({ open: 0.1 }); yield* wait(0.16); }
    lion.tilt(0.8);
    yield* wait(0.5);
    yield* mouse.cheers(2, 0.10, () => sounds('steps', { volume: 0.2 }));
    // One day I will help you. Look how strong I am.
    mouse.watch(this.eye);
    yield* mouse.turn(home.way, 0.25);
    mouse.hands(1, 1);
    lion.tilt(-0.6);
    lion.show({ smile: 1.2, wide: 1 });
    yield* wait(1.0);
    this.aim = null;
    this.settle();
  }

  private *squeaks(): Script {
    const { lion, mouse, meerkat, sounds } = this;
    sounds('meerkat', { volume: 0.8 });
    meerkat.watch(lion.brow);
    lion.watch(meerkat.head);
    mouse.watch(meerkat.head);
    yield* meerkat.cheers(1, 0.12);
    lion.show({ cross: 0.8 });
    yield* wait(0.4);
    yield* this.ducks();
    yield* wait(0.6);
    lion.show({ cross: 0, wide: 0.6 });
    yield* this.peeps();
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    // The whole savanna trembles.
    this.shake = 0.16 * this.loud;
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, lion } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('mouse', this.mouse.place, 0.40, 0.32), at('meerkat', this.post, 0.66, 0.30), at('lion', lion.place, 1.15, 1.10)];
  }
}
