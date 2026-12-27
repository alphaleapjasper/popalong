import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { PlainsFilm, plainsFiles, type PlainsFiles } from './PlainsFilm';
import { WATCHES } from './plains';
import type { Sounds } from './Shot';
import { spot } from './street';

interface Home { readonly lion: Vector3; readonly yaw: number; readonly mouse: Vector3; readonly way: number }
const WIDE: Home = { lion: spot(-0.50, 3.30), yaw: 0.42, mouse: spot(0.42, 2.20), way: -0.45 };
const TALL: Home = { lion: spot(-0.18, 3.65), yaw: 0.30, mouse: spot(0.30, 2.05), way: -0.40 };

/** The third page. Ha ha ha! Off you go, little one. */
export class LionLaugh extends PlainsFilm {
  private home: Home = WIDE;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<LionLaugh> {
    const files = await plainsFiles(at);
    const film = new LionLaugh(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: PlainsFiles, sounds: Sounds) {
    super(renderer, files, sounds, WATCHES[3], { yaw: [0.5, 3] });
    this.place();
  }
  protected override get post(): Vector3 { return this.isPortrait ? spot(0.74, 2.80, 0) : super.post; }
  protected sets(): void {
    const { lion, yaw, mouse, way } = this.home = this.isPortrait ? TALL : WIDE;
    this.lion.stand(lion.x, 0, lion.z, yaw);
    this.lion.sits();
    this.mouse.stand(mouse, way);
  }
  protected override settle(): void { super.settle(); this.lion.show({ smile: 1 }); }
  protected does(id: string): Script | null { return id === 'lion' ? this.laughs() : id === 'mouse' ? this.leaves() : id === 'meerkat' ? this.sighs() : null; }

  /** You? Help me? Ha ha ha ha! It is so funny that he has to begin again from the beginning. */
  private *laughs(): Script {
    const { lion, mouse, meerkat, sounds } = this;
    this.sees(lion.brow.lerp(mouse.head, 0.25), 36);
    for (const one of [mouse, meerkat]) one.watch(lion.brow);
    lion.watch(mouse.head);
    yield* wait(0.3);
    sounds('lion-laugh', { volume: 1 });
    yield* all(lion.laughs(2.2), after(0.6, mouse.cheers(2, 0.09)));
    lion.watch(this.eye);
    yield* wait(0.35);
    yield* all(lion.laughs(1.0), after(0.2, meerkat.cheers(2, 0.10)));
    lion.watch(mouse.head);
    mouse.tilt(0.6);
    yield* wait(0.5);
    this.aim = null;
    this.settle();
  }

  /** Thank you! Bye-bye! And off, as fast as anybody that small can run. */
  private *leaves(): Script {
    const { lion, mouse, meerkat, sounds, home } = this;
    const step = (at: Vector3): void => { sounds('steps', { volume: 0.16 }); this.dust.throw(at.clone().setY(0.008), new Vector3(0, 0.45, 0), 4, 0.3, 0.012); };
    sounds('mouse', { volume: 1 });
    lion.watch(mouse.head);
    meerkat.watch(mouse.head);
    yield* mouse.waves(3);
    const looks = (): Script => every(0.05, () => { lion.watch(mouse.head); meerkat.watch(mouse.head); });
    yield* during(mouse.runs([home.mouse.clone().add(new Vector3(0.7, 0, 0.12)), spot(3.0, 2.3)], 2.7, { stops: false, step }), looks());
    lion.tilt(0.5);
    yield* wait(0.6);
    lion.tilt(0);
    // Oh. He has forgotten something. A bow.
    mouse.stand(spot(-3.0, 2.0), Math.PI / 2);
    yield* during(mouse.runs([spot(-1.3, 2.0), home.mouse], 2.5, { starts: false, step }), looks());
    yield* mouse.turn(this.towards(home.mouse, lion.place), 0.2);
    mouse.watch(lion.brow);
    mouse.hands(0.4, -0.8);
    yield* wait(0.25);
    yield* mouse.nods(2);
    lion.show({ smile: 1.4 });
    yield* wait(0.3);
    yield* mouse.turn(home.way, 0.2);
    this.settle();
  }

  /** Phew! */
  private *sighs(): Script {
    const { lion, mouse, meerkat, sounds } = this;
    sounds('meerkat', { volume: 0.8 });
    mouse.watch(meerkat.head);
    lion.watch(meerkat.head);
    // One hand over its brow.
    meerkat.hands(1.1, -0.9, 'R');
    meerkat.show({ open: 0.6 });
    yield* wait(0.8);
    meerkat.hands(0, 0);
    meerkat.show({ open: 0 });
    yield* meerkat.nods(1);
    yield* all(meerkat.waves(3), after(0.2, mouse.waves(3)));
    this.settle();
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, lion } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('mouse', this.mouse.place, 0.40, 0.32), at('meerkat', this.meerkat.place, 0.66, 0.30), at('lion', lion.place, 1.20, 0.90)];
  }
}
