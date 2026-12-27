import { Group, Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import { Balloons, cup, Flag } from './Party';
import { RaceFilm, raceFiles, type RaceFiles } from './RaceFilm';
import { POSTS, STAGES } from './racetrack';
import type { Sounds } from './Shot';
import { spot } from './street';

const { PI, sin } = Math;
interface Home { readonly slow: Vector3; readonly hare: Vector3; readonly hareYaw: number; readonly small: Vector3; readonly knot: Vector3 }
const WIDE: Home = { slow: spot(0.02, 2.02), hare: spot(-0.80, 2.42), hareYaw: 0.75, small: spot(0.64, 1.72), knot: spot(0.34, 2.95, 0.16) };
const TALL: Home = { slow: spot(0.0, 2.10), hare: spot(-0.40, 2.86), hareYaw: 0.55, small: spot(0.40, 1.62), knot: spot(0.12, 3.05, 0.34) };

/** The last page. Slow and steady gets you there. Hooray! */
export class Winner extends RaceFilm {
  private home: Home = WIDE;
  private readonly flag = new Flag(0.15);
  private readonly cup = new Group();
  private readonly balloons = new Balloons(WIDE.knot.clone());
  private held = 0;
  private lifted = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Winner> {
    const files = await raceFiles(at, ['robin', 'hedgehog']);
    const film = new Winner(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: RaceFiles, sounds: Sounds) {
    super(renderer, files, sounds, STAGES[5]);
    this.cup.add(cup(0.17));
    this.close(this.flag.root, this.cup, this.balloons.root);
    this.place();
  }
  protected override get perch(): Vector3 { return this.isPortrait ? spot(0.60, 2.30, 0) : POSTS[5].clone(); }

  protected sets(): void {
    const { slow, hare, hareYaw, small, knot } = this.home = this.isPortrait ? TALL : WIDE;
    this.tortoise!.stand(slow, 0.55);
    this.hare.stand(hare.x, 0, hare.z, hareYaw);
    this.hedgehog!.stand(small, this.towards(small, this.eye) - 0.35);
    this.balloons.moves(knot);
    this.held = this.lifted = 0;
  }
  protected override settle(): void { super.settle(); this.hare.pant(0.8); this.tortoise!.show({ glad: 0.4, smile: 1 }); this.tortoise!.stretch(0.5); }
  protected does(id: string): Script | null { return id === 'tortoise' ? this.wins() : id === 'hare' ? this.claps() : id === 'robin' ? this.waves() : id === 'hedgehog' ? this.cheers() : id === 'balloons' ? this.bangs() : null; }

  /** I did it! */
  private *wins(): Script {
    const { sounds, hare, balloons } = this;
    const [slow, small] = [this.tortoise!, this.hedgehog!];
    sounds('cheer', { volume: 0.9 });
    slow.show({ glad: 1, smile: 1.3 });
    slow.stretch(1);
    for (const one of [hare, this.robin!, small]) one.watch(slow.head);
    balloons.confetti(slow.place.clone().add(new Vector3(-0.45, 0.65, 0)), 38);
    balloons.confetti(slow.place.clone().add(new Vector3(0.50, 0.70, 0)), 38);
    yield* all(
      slow.cheers(4),
      over(2.0, (t) => { this.lifted = Math.abs(sin(PI * 4 * t)) * (1 - 0.4 * t); }, (t) => t),
      small.cheers(3, 0.10),
      after(0.3, hare.hop(0.16)),
    );
    this.lifted = 0;
    slow.watch(this.cup.position.clone());
    yield* wait(0.8);
    this.settle();
  }

  /** He puffs and puffs. Then he sits down, and gives the other one what is due to him: a deep bow. */
  private *claps(): Script {
    const { sounds, hare } = this;
    const slow = this.tortoise!;
    this.sees(hare.place.clone().lerp(slow.place, 0.45).add(new Vector3(0, 0.36, 0)), 38);
    yield* hare.puffs(1.3);
    hare.pant(0);
    hare.watch(slow.head);
    slow.watch(hare.nose);
    yield* hare.turn(this.towards(hare.place, slow.place) - 0.15);
    sounds('clap', { volume: 0.9 });
    hare.show({ smile: 1.2 });
    yield* hare.bow(0.9);
    yield* all(slow.says(0.8), slow.cheers(2));
    // Next time, no nap.
    hare.watch(this.eye);
    yield* hare.hop(0.13);
    yield* hare.turn(this.home.hareYaw);
    this.aim = null;
    this.settle();
  }

  private *waves(): Script {
    const { sounds } = this;
    const robin = this.robin!;
    sounds('whistle', { volume: 0.9 });
    this.watch(robin.place.clone().add(new Vector3(0, 0.2, 0)));
    robin.watch(this.eye);
    this.flag.waves(1.3);
    yield* all(over(2.0, (t) => { this.held = sin(t * PI * 6) * sin(PI * t); }, (t) => t), after(0.2, robin.stretch()), after(0.9, robin.stretch()));
    this.held = 0;
    this.flag.waves(0.35);
    robin.watch(this.tortoise!.head);
    yield* wait(0.5);
    this.settle();
  }

  private *cheers(): Script {
    const { sounds, balloons } = this;
    const small = this.hedgehog!;
    sounds('cheer', { volume: 0.7 });
    small.show({ smile: 1.2, open: 0.6 });
    this.tortoise!.watch(small.head);
    yield* small.cheers(3, 0.12);
    balloons.confetti(small.head.add(new Vector3(0, 0.18, 0)), 30);
    yield* small.waves(3);
    this.settle();
  }

  /** The hare gives it a push, and then: pop! */
  private *bangs(): Script {
    const { sounds, balloons, hare } = this;
    const [slow, small] = [this.tortoise!, this.hedgehog!];
    const looks = (): Script => every(0.06, () => { for (const one of [hare, slow, small]) one.watch(balloons.middle); });
    balloons.nudge(0.5);
    yield* during(wait(0.7), looks());
    yield* during(all(
      balloons.pops(() => sounds('pop-balloon', { volume: 0.7 })),
      after(0.28, slow.hides(0.4)),
      after(0.26, hare.hop(0.14)),
    ), looks());
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    const [robin, slow] = [this.robin!, this.tortoise!];
    this.flag.root.position.copy(robin.beak).add(new Vector3(0, -0.020, 0));
    this.flag.root.rotation.set(0.15, 0.25, -0.35 - this.held * 0.7 + 0.04 * sin(time * 1.3), 'YXZ');
    this.flag.update(dt, time);
    this.balloons.update(dt, time);
    // He wears the cup on his roof, where everybody can see it.
    const roof = slow.on(0, 0.250, -0.01);
    this.cup.position.copy(roof).add(new Vector3(0, 0.05 * this.lifted, 0));
    this.cup.rotation.set(0.02 * sin(time * 2), slow.way, 0.10 * this.lifted * sin(time * 21), 'YXZ');
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, hare, robin, balloons } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('hedgehog', this.hedgehog!.place, 0.36, 0.34), at('tortoise', this.tortoise!.place, 0.58, 0.66), at('robin', robin!.place, 0.46, 0.36), at('hare', hare.place, 0.86, 0.60), at('balloons', balloons.middle.add(new Vector3(0, -0.32, 0)), 0.62, 0.62)];
  }
}
