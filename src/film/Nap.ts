import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import { Ladybird } from './Ladybird';
import { Bubble } from './Party';
import { RaceFilm, raceFiles, type RaceFiles } from './RaceFilm';
import { MOUNDS, STAGES, STONES } from './racetrack';
import type { Sounds } from './Shot';
import { spot } from './street';

const { sin } = Math;
interface Home { readonly hare: Vector3; readonly yaw: number }
const WIDE: Home = { hare: spot(0.36, 2.20), yaw: -0.95 };
const TALL: Home = { hare: spot(0.20, 2.45), yaw: -0.70 };
/** How deep the mole is in its hill, when it looks out and when it does not. */
export const DEEP = { out: -0.012, in: -0.34 } as const;

/** The third page. Only a short nap. He is so far ahead! */
export class Nap extends RaceFilm {
  private readonly ladybird = new Ladybird(3.2);
  private readonly bubble = new Bubble(0.060);

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Nap> {
    const files = await raceFiles(at, ['mole'], false);
    const film = new Nap(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: RaceFiles, sounds: Sounds) {
    super(renderer, files, sounds, STAGES[3], { yaw: [0.5, -8], across: [60, 42] });
    this.close(this.ladybird.root, this.bubble.mesh);
    this.touch(() => ({ at: this.ladybird.place, yaw: this.ladybird.way, up: Math.max(0.002, this.ladybird.place.y - STONES[3].y), ground: STONES[3].y }), 0.030, 0.036);
    this.place();
  }
  private get hill(): Vector3 { return MOUNDS[3].clone().setY(DEEP.out); }

  protected sets(): void {
    const { hare, yaw } = this.isPortrait ? TALL : WIDE;
    this.hare.stand(hare.x, 0, hare.z, yaw);
    this.hare.rests();
    this.mole!.root.visible = true;
    this.mole!.stand(this.hill, this.towards(this.hill, this.eye) - 0.15);
    this.ladybird.stand(STONES[3].clone(), 0.6);
  }
  protected override settle(): void { super.settle(); this.hare.watch(this.hare.place.clone().add(new Vector3(sin(this.hare.way), 0.10, Math.cos(this.hare.way)))); }
  protected does(id: string): Script | null { return id === 'hare' ? this.dreams() : id === 'ladybird' ? this.lands() : id === 'mole' ? this.pops() : null; }

  /** He dreams of the cup. The bubble grows and grows, and goes plop. What was that? Nothing. Good night. */
  private *dreams(): Script {
    const { hare, sounds, bubble } = this;
    this.sees(hare.brow.add(new Vector3(-0.05, 0.02, 0)), 28);
    sounds('sun-snore', { volume: 0.8 });
    hare.show({ smile: 1.2 });
    yield* hare.dreams(2.2);
    yield* wait(0.4);
    sounds('pop', { volume: 0.7 });
    bubble.bursts();
    hare.watch(this.eye);
    yield* hare.starts();
    this.mole!.watch(hare.brow);
    yield* wait(0.5);
    hare.watch(spot(-3, 3, 0.4));
    yield* wait(0.5);
    hare.watch(hare.place.clone().add(new Vector3(sin(hare.way), 0.10, Math.cos(hare.way))));
    yield* hare.settles();
    yield* bubble.comes(1.2);
    this.aim = null;
    this.settle();
  }

  /** A nose is a good place to sit in the sun. It goes up, and it goes down. */
  private *lands(): Script {
    const { hare, sounds, ladybird, bubble } = this;
    const nose = (): Vector3 => hare.nose.add(new Vector3(0, 0.012, 0));
    sounds('butterfly', { volume: 0.7 });
    const looks = every(0.05, () => this.mole!.watch(ladybird.place));
    yield* ladybird.thinks();
    this.sees(hare.brow.add(new Vector3(-0.05, 0, 0)), 27);
    bubble.bursts();
    const n = nose();
    yield* during(ladybird.flies([n.clone().add(new Vector3(-0.30, 0.22, 0.30)), n.clone().add(new Vector3(0.12, 0.26, 0.12)), n], 1.9, 0.3), looks);
    const holds = (): Script => every(0.001, () => ladybird.stand(nose(), ladybird.way));
    yield* during(wait(0.7), holds());
    // One eye. Two eyes. They look at each other.
    hare.watch(n);
    yield* during(over(0.3, (t) => { hare.show({ wide: 0.6 * t, cross: 0.25 * t }); }), holds());
    hare.tilt(0.5);
    yield* during(wait(0.6), holds());
    sounds('sneeze', { volume: 0.75 });
    yield* all(
      hare.starts(),
      after(0.10, ladybird.flies([n.clone().add(new Vector3(-0.35, 0.34, 0.25)), STONES[3].clone().add(new Vector3(-0.12, 0.30, 0)), STONES[3].clone()], 1.8, 0.6)),
    );
    hare.tilt(0);
    hare.show({ cross: 0, wide: 0 });
    yield* hare.settles();
    yield* bubble.comes(1.1);
    this.aim = null;
    this.settle();
  }

  /** Down, and up again: peekaboo! With earth all over the place. */
  private *pops(): Script {
    const { sounds } = this;
    const mole = this.mole!;
    const [up, low] = [this.hill, this.hill.setY(DEEP.in)];
    const earth = (much: number): void => this.dust.throw(MOUNDS[3].clone().setY(0.14), new Vector3(0, 1.5, 0.15), much, 0.9, 0.012);
    mole.hands(0.62, -0.75);
    yield* wait(0.25);
    yield* mole.moves(low, 0.35);
    mole.root.visible = false;
    yield* wait(0.55);
    earth(10);
    yield* wait(0.3);
    sounds('mole', { volume: 0.9 });
    earth(46);
    mole.root.visible = true;
    mole.hands(1, 0.1);
    yield* mole.moves(up.clone().add(new Vector3(0, 0.07, 0)), 0.16);
    yield* all(mole.moves(up, 0.22), mole.waves(4));
    mole.show({ smile: 1.2, open: 0.4 });
    mole.watch(this.hare.brow);
    yield* wait(0.5);
    // Pst!
    yield* mole.hushes(0.7);
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    this.ladybird.update(dt, time);
    this.bubble.at(this.hare.isAsleep ? this.hare.nose : this.hare.nose.setY(-5), time);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, hare } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('ladybird', this.ladybird.place.clone().add(new Vector3(0, -0.04, 0)), 0.14, 0.18), at('mole', MOUNDS[3], 0.42, 0.40), at('hare', hare.place, 0.50, 0.80)];
  }
}
