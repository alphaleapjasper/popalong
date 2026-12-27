import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { Bubble } from './Party';
import { PlainsFilm, plainsFiles, type PlainsFiles } from './PlainsFilm';
import { WATCHES } from './plains';
import type { Sounds } from './Shot';
import { spot } from './street';

const { sin, cos } = Math;
interface Home { readonly lion: Vector3; readonly yaw: number; readonly mouse: Vector3 }
const WIDE: Home = { lion: spot(0.26, 2.95), yaw: -0.92, mouse: spot(-0.98, 2.36) };
const TALL: Home = { lion: spot(0.16, 3.35), yaw: -0.70, mouse: spot(-0.42, 2.10) };

/** The first page. The most dangerous nose of the whole savanna, and somebody who has not looked where he runs. */
export class LionNap extends PlainsFilm {
  private home: Home = WIDE;
  private readonly bubble = new Bubble(0.085);

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<LionNap> {
    const files = await plainsFiles(at);
    const film = new LionNap(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: PlainsFiles, sounds: Sounds) {
    super(renderer, files, sounds, WATCHES[1]);
    this.close(this.bubble.mesh);
    this.place();
  }
  protected override get isLow(): boolean { return true; }
  protected override get post(): Vector3 { return this.isPortrait ? spot(0.62, 2.55, 0) : super.post; }

  protected sets(): void {
    const { lion, yaw, mouse } = this.home = this.isPortrait ? TALL : WIDE;
    this.lion.stand(lion.x, 0, lion.z, yaw);
    this.lion.rests(true);
    this.mouse.stand(mouse, 0.55);
  }
  private get dream(): Vector3 { return this.onward(this.lion.place, this.lion.way, 2).setY(0.05); }
  protected override settle(): void { super.settle(); this.lion.watch(this.dream); }
  protected does(id: string): Script | null { return id === 'lion' ? this.snores() : id === 'mouse' ? this.runs() : id === 'meerkat' ? this.warns() : null; }

  /** Zzz. Even his snoring is a roar. */
  private *snores(): Script {
    const { lion, sounds, mouse, meerkat, bubble } = this;
    this.sees(lion.brow.add(new Vector3(-0.05, 0.02, 0)), 30);
    sounds('sun-snore', { volume: 0.9 });
    for (const one of [mouse, meerkat]) one.watch(lion.brow);
    lion.show({ smile: 1.2 });
    lion.wag(0.7, 1.8);
    yield* wait(1.3);
    // His breath makes a little storm.
    this.dust.throw(lion.front.setY(0.02), new Vector3(sin(lion.way) * 1.1, 0.35, cos(lion.way) * 1.1), 26, 0.5, 0.02);
    yield* wait(0.7);
    sounds('pop', { volume: 0.7 });
    bubble.bursts();
    yield* all(this.ducks(), mouse.cheers(1, 0.16));
    lion.wag(0.1, 1.8);
    yield* wait(0.5);
    yield* all(bubble.comes(1.3), this.peeps());
    this.aim = null;
    this.settle();
  }

  /** Up one side of his nose, over his brow, and stop. What is that? It is warm. It breathes. Oh! */
  private *runs(): Script {
    const { lion, mouse, meerkat, sounds, home, bubble } = this;
    const step = (): void => sounds('steps', { volume: 0.16 });
    sounds('mouse', { volume: 0.9 });
    yield* mouse.cheers(1, 0.09);
    const looks = every(0.05, () => { meerkat.watch(mouse.head); });
    const foot = lion.front.setY(0);
    this.sees(lion.brow.add(new Vector3(-0.12, 0.04, 0)), 32);
    bubble.bursts();
    mouse.watch(lion.nose);
    yield* during(mouse.runs([foot], 1.3, { stops: false, step }), looks);
    // Up over his nose, faster than one can say whiskers.
    const [nose, crown] = [lion.nose, lion.crown];
    yield* mouse.runs([nose.clone().add(new Vector3(0, 0.015, 0)), lion.brow.add(new Vector3(0, 0.03, 0)), crown], 0.95, { starts: false, step });
    const rides = (): Script => every(0.001, () => { mouse.root.position.copy(lion.crown); });
    yield* during(mouse.turn(this.towards(crown, this.eye), 0.25), rides());
    mouse.watch(this.eye);
    yield* during(wait(0.6), rides());
    mouse.watch(lion.nose.setY(0.1));
    mouse.show({ open: 1, smile: 0 });
    // One eye opens.
    lion.show({ cross: 0.3 });
    yield* during(lion.wakes(0.35), rides());
    // He looks up at his own brow. There is something with a tail.
    lion.watch(lion.nose.add(new Vector3(0, 0.45, 0)).add(this.onward(new Vector3(), lion.way, 0.6)));
    meerkat.hands(0.62, -0.6);
    yield* during(wait(0.75), rides());
    sounds('mouse', { volume: 0.7 });
    // Down over his back, and round him, and home.
    const back = lion.place.clone().add(new Vector3(0, 0.42, 0));
    const side = this.onward(lion.place, lion.way + 2.1, 1.0).setY(0);
    yield* during(all(
      mouse.runs([back, side, this.onward(lion.place, lion.way - 2.6, 1.35).setY(0), home.mouse.clone().add(new Vector3(-0.5, 0, -0.35)), home.mouse], 2.5, { step }),
      after(0.8, () => { lion.show({ cross: 0 }); lion.watch(this.dream); }),
      after(1.0, lion.dozes(0.9)),
    ), every(0.05, () => { meerkat.watch(mouse.head); }));
    meerkat.hands(0, 0);
    yield* mouse.turn(0.55, 0.25);
    mouse.hands(0.7, -0.5);
    yield* wait(0.5);
    lion.watch(this.dream);
    yield* bubble.comes(1.2);
    this.aim = null;
    this.settle();
  }

  /** Uh oh! */
  private *warns(): Script {
    const { lion, mouse, meerkat, sounds } = this;
    sounds('meerkat', { volume: 0.8 });
    meerkat.watch(lion.brow);
    mouse.watch(meerkat.head);
    yield* meerkat.cheers(2, 0.10);
    meerkat.show({ open: 0 });
    yield* meerkat.hushes(0.8);
    meerkat.watch(mouse.head);
    yield* meerkat.waves(3, 'R');
    mouse.watch(lion.brow);
    yield* wait(0.4);
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    this.bubble.at(this.lion.isAsleep ? this.lion.nose : this.lion.nose.setY(-5), time);
  }
  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, lion } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('mouse', this.mouse.place, 0.36, 0.30), at('meerkat', this.meerkat.place, 0.66, 0.30), at('lion', lion.place, 0.80, 1.5)];
  }
}
