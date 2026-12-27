import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import { Flag } from './Party';
import { RaceFilm, raceFiles, type RaceFiles } from './RaceFilm';
import { POSTS, STAGES } from './racetrack';
import type { Sounds } from './Shot';
import { spot } from './street';

const { PI, sin } = Math;
interface Home { readonly hare: Vector3; readonly hareYaw: number; readonly tortoise: Vector3; readonly slowYaw: number }
const WIDE: Home = { hare: spot(-0.66, 2.38), hareYaw: 0.95, tortoise: spot(0.12, 2.10), slowYaw: 0.92 };
const TALL: Home = { hare: spot(-0.34, 2.62), hareYaw: 0.85, tortoise: spot(-0.02, 1.98), slowYaw: 0.75 };

/** The first page. Hare is fast, Tortoise is slow, and Robin has the flag. */
export class StartingLine extends RaceFilm {
  private home: Home = WIDE;
  private readonly flag = new Flag(0.15);
  private held = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<StartingLine> {
    const files = await raceFiles(at, ['robin']);
    const film = new StartingLine(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: RaceFiles, sounds: Sounds) {
    super(renderer, files, sounds, STAGES[1]);
    this.close(this.flag.root);
    this.place();
  }
  protected override get perch(): Vector3 { return this.isPortrait ? spot(0.56, 2.06, 0) : POSTS[1].clone(); }

  protected sets(): void {
    const home = this.home = this.isPortrait ? TALL : WIDE;
    this.hare.stand(home.hare.x, 0, home.hare.z, home.hareYaw);
    this.tortoise!.stand(home.tortoise, home.slowYaw);
    this.held = 0;
  }
  protected does(id: string): Script | null { return id === 'hare' ? this.shows() : id === 'tortoise' ? this.says() : id === 'robin' ? this.starts() : null; }

  /** Once round everything before anybody has said go. */
  private *shows(): Script {
    const { hare, sounds, home } = this;
    const slow = this.tortoise!;
    sounds('hare', { volume: 0.9 });
    yield* hare.hop(0.16);
    const step = (at: Vector3): void => { sounds('steps', { volume: 0.22 }); this.kicks(at, hare.way); };
    const looks = every(0.05, () => { slow.watch(hare.nose); this.robin!.watch(hare.nose); });
    hare.watch(spot(9, 3, 0.4));
    sounds('whoosh', { volume: 0.6 });
    // Off to the right, and there he is again, from the left.
    yield* during(hare.go([spot(0.7, 3.05), spot(3.2, 3.2), spot(5.4, 3.6)], 5.2, { stops: false, step }), looks);
    slow.tilt(0.8);
    slow.watch(spot(6, 3.5, 0.3));
    yield* wait(0.75);
    hare.stand(spot(-5.2, 0).x, 0, spot(0, 3.4).z, PI / 2);
    sounds('whoosh', { volume: 0.5 });
    slow.tilt(0);
    yield* during(hare.go([spot(-3.0, 3.1), spot(-1.4, 2.75), home.hare], 4.6, { starts: false, step }), every(0.05, () => { slow.watch(hare.nose); this.robin!.watch(hare.nose); }));
    this.dust.ring(hare.place.clone().setY(0.01), 0.5, 10);
    yield* hare.turn(home.hareYaw);
    hare.watch(this.eye);
    yield* hare.sit();
    hare.show({ smile: 1.3 });
    yield* wait(0.8);
    slow.show({ smile: 1 });
    yield* hare.rise();
    this.settle();
  }

  /** It puts out its head as far as it goes, and one foot after the other. Slowly. */
  private *says(): Script {
    const { sounds, hare } = this;
    const slow = this.tortoise!;
    this.sees(slow.place.clone().add(new Vector3(0.05, 0.28, 0)), 30);
    sounds('tortoise', { volume: 0.9 });
    slow.stretch(1);
    hare.watch(slow.head);
    this.robin!.watch(slow.head);
    slow.show({ smile: 1.2 });
    yield* all(slow.says(1.1), after(0.2, () => slow.tilt(0.6)));
    yield* slow.cheers(2);
    slow.tilt(0);
    // Something has moved. Better go inside.
    yield* during(hare.hop(0.10), after(0.32, () => sounds('steps', { volume: 0.4 })));
    sounds('pop', { volume: 0.35 });
    yield* slow.hides(0.7);
    hare.show({ smile: 1.3 });
    yield* wait(0.3);
    this.aim = null;
    this.settle();
  }

  /** Ready, steady... The flag goes up and comes down. */
  private *starts(): Script {
    const { sounds, hare } = this;
    const [robin, slow] = [this.robin!, this.tortoise!];
    sounds('whistle', { volume: 0.9 });
    this.watch(robin.place.clone().add(new Vector3(0, 0.25, 0)));
    robin.watch(this.eye);
    this.sees(robin.place.clone().lerp(slow.place, 0.75).add(new Vector3(-0.1, 0.22, 0)), 40);
    yield* all(hare.bow(0.5), over(0.7, (t) => { this.held = -t; }));
    this.flag.waves(1.3);
    sounds('whoosh', { volume: 0.6 });
    yield* all(robin.stretch(), over(0.35, (t) => { this.held = -1 + 2 * t; }), after(0.15, hare.hop(0.24)), after(0.2, slow.cheers(2)));
    yield* over(0.9, (t) => { this.held = Math.cos(t * PI * 3) * (1 - t); });
    this.flag.waves(0.35);
    this.held = 0;
    this.aim = null;
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    const robin = this.robin!;
    // It holds the stick across its beak.
    const beak = robin.beak;
    this.flag.root.position.copy(beak).add(new Vector3(0, -0.020, 0));
    this.flag.root.rotation.set(0.15, 0.25, -0.35 - this.held * 0.95 + 0.04 * sin(time * 1.3), 'YXZ');
    this.flag.update(dt, time);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, hare, robin } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('tortoise', this.tortoise!.place, 0.45, 0.72), at('robin', robin!.place, 0.46, 0.36), at('hare', hare.place, 0.86, 0.60)];
  }
}
