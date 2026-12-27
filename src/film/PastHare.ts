import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { Ladybird } from './Ladybird';
import { DEEP } from './Nap';
import { Bubble } from './Party';
import { RaceFilm, raceFiles, type RaceFiles } from './RaceFilm';
import { along, MOUNDS, onward, STAGES, STONES } from './racetrack';
import type { Sounds } from './Shot';
import { spot } from './street';

const { cos, sin } = Math;
const HERE = STAGES[4];
interface Home { readonly hare: Vector3; readonly yaw: number; readonly slow: readonly [number, number] }
const WIDE: Home = { hare: spot(0.70, 2.50), yaw: -0.85, slow: [-0.30, -0.18] };
const TALL: Home = { hare: spot(0.36, 2.62), yaw: -0.70, slow: [-0.24, -0.10] };

/** The fourth page. Shhh! Step, step, step, and there he goes, past the one who was so sure. */
export class PastHare extends RaceFilm {
  private home: Home = WIDE;
  private readonly ladybird = new Ladybird(3.2);
  private readonly bubble = new Bubble(0.060);

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<PastHare> {
    const files = await raceFiles(at, ['mole']);
    const film = new PastHare(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: RaceFiles, sounds: Sounds) {
    super(renderer, files, sounds, HERE, { yaw: [0.5, -6], across: [60, 44] });
    this.close(this.ladybird.root, this.bubble.mesh);
    this.touch(() => ({ at: this.ladybird.place, yaw: this.ladybird.way, up: Math.max(0.002, this.ladybird.place.y - this.seat.y), ground: this.seat.y }), 0.030, 0.036);
    this.place();
  }
  private get hill(): Vector3 { return MOUNDS[4].clone().setY(DEEP.out); }
  /** Where the ladybird sits. */
  private get seat(): Vector3 { return this.isPortrait ? spot(0.10, 1.50, 0.004) : STONES[4].clone(); }
  private to([far, left]: readonly [number, number]): Vector3 { return along(HERE, far, left); }
  private get dream(): Vector3 { const { place, way } = this.hare; return place.clone().add(new Vector3(sin(way), 0.10, cos(way))); }

  protected sets(): void {
    const { hare, yaw, slow } = this.home = this.isPortrait ? TALL : WIDE;
    this.hare.stand(hare.x, 0, hare.z, yaw);
    this.hare.dozes();
    this.tortoise!.stand(this.to(slow), onward(HERE, slow[0]) - 0.12);
    this.mole!.stand(this.hill, this.towards(this.hill, this.eye) - 0.10);
    this.ladybird.stand(this.seat, -0.7);
  }
  protected override settle(): void { super.settle(); this.hare.watch(this.dream); }
  protected does(id: string): Script | null { return id === 'tortoise' ? this.passes() : id === 'hare' ? this.snores() : id === 'mole' ? this.hushes() : id === 'ladybird' ? this.rides() : null; }

  private readonly step = (at: Vector3): void => { this.sounds('steps', { volume: 0.5 }); this.dust.throw(at.clone().setY(0.006), new Vector3(0, 0.16, 0), 2, 0.12, 0.010); };

  /** He walks past, and he does not stop. When he is there, everybody holds their breath. */
  private *passes(): Script {
    const { hare, home: { slow: [far, left] } } = this;
    const [slow, mole] = [this.tortoise!, this.mole!];
    const out = this.isPortrait ? 1.35 : 1.95;
    const looks = (): Script => every(0.06, () => { mole.watch(slow.head); });
    slow.watch(hare.brow);
    slow.show({ smile: 1.1 });
    yield* during(all(
      slow.walks([this.to([far + 0.7, left]), this.to([out, left])], 0.36, this.step),
      after(1.6, () => slow.watch(this.to([4, 0]).setY(0.25))),
      // Did somebody say something?
      after(1.2, hare.dreams(1.4)),
      after(0.9, mole.hushes(1.6)),
    ), looks());
    const from = this.isPortrait ? -1.45 : -2.05;
    slow.stand(this.to([from, left]), onward(HERE, from));
    slow.watch(this.eye);
    yield* during(slow.walks([this.to([(from + far) / 2, left]), this.to([far, left])], 0.38, this.step), looks());
    yield* slow.turn(onward(HERE, far) - 0.12, 0.4);
    this.settle();
  }

  /** Zzz. He turns one ear, and he smiles, because he wins in his dream. */
  private *snores(): Script {
    const { hare, sounds, bubble } = this;
    this.sees(hare.brow.add(new Vector3(-0.12, 0.02, 0)), 28);
    sounds('sun-snore', { volume: 0.8 });
    this.tortoise!.watch(hare.brow);
    this.mole!.watch(hare.brow);
    hare.show({ smile: 1.4 });
    yield* hare.dreams(2.4);
    sounds('pop', { volume: 0.6 });
    bubble.bursts();
    // Everybody stands still.
    yield* all(hare.starts(), this.tortoise!.hides(0.9), this.mole!.moves(this.hill.setY(DEEP.in), 0.2));
    yield* hare.settles();
    yield* all(bubble.comes(1), this.mole!.moves(this.hill, 0.6));
    this.aim = null;
    this.settle();
  }

  /** Shhh! */
  private *hushes(): Script {
    const { sounds } = this;
    const mole = this.mole!;
    this.sees(mole.head.add(new Vector3(0.10, 0.02, 0)), 28);
    sounds('mole', { volume: 0.6 });
    this.tortoise!.watch(mole.head);
    yield* mole.hushes(1.4);
    mole.watch(this.hare.brow);
    mole.tilt(0.5);
    yield* wait(0.7);
    mole.watch(this.tortoise!.head);
    mole.tilt(0);
    yield* all(mole.waves(3), after(0.4, this.tortoise!.says(0.7)));
    this.aim = null;
    this.settle();
  }

  /** The best way to see a race is from the roof of the one who wins it. */
  private *rides(): Script {
    const { sounds, ladybird, home: { slow: [far, left] } } = this;
    const slow = this.tortoise!;
    sounds('butterfly', { volume: 0.7 });
    const roof = (): Vector3 => slow.on(0, 0.245, 0);
    const looks = (): Script => every(0.05, () => { slow.watch(ladybird.place); this.mole!.watch(ladybird.place); });
    yield* ladybird.thinks();
    this.sees(slow.place.clone().add(new Vector3(0.12, 0.26, 0)), 32);
    const top = roof();
    yield* during(ladybird.flies([top.clone().add(new Vector3(0.40, 0.18, 0.25)), top.clone().add(new Vector3(0.05, 0.16, 0.05)), top], 1.8, slow.way), looks());
    const rides = (): Script => every(0.001, () => ladybird.stand(roof(), slow.way));
    slow.watch(this.eye);
    slow.show({ glad: 1, smile: 1.2 });
    yield* during(slow.walks([this.to([far + 0.42, left])], 0.30, this.step), rides());
    yield* during(wait(0.3), rides());
    yield* during(slow.walks([this.to([far, left])], 0.30, this.step, true), rides());
    slow.show({ glad: 0 });
    this.aim = null;
    const { seat } = this;
    yield* during(ladybird.flies([seat.clone().lerp(roof(), 0.4).setY(0.62), seat.clone().add(new Vector3(0, 0.16, 0)), seat], 1.8, -0.7), looks());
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
    return [at('ladybird', this.ladybird.place.clone().add(new Vector3(0, -0.04, 0)), 0.14, 0.18), at('tortoise', this.tortoise!.place, 0.42, 0.66), at('mole', MOUNDS[4], 0.42, 0.40), at('hare', hare.place, 0.50, 0.80)];
  }
}
