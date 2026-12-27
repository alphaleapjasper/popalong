import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import type { Sounds } from './Shot';
import { spot } from './street';
import { VineFilm, vineFiles, type VineFiles } from './VineFilm';
import { VIEWS } from './vineyard';

const { PI } = Math;
interface Home { readonly fox: Vector3; readonly yaw: number; readonly under: Vector3 }
const WIDE: Home = { fox: spot(-0.46, 1.85), yaw: 0.78, under: spot(0.10, 2.62) };
const TALL: Home = { fox: spot(-0.26, 2.15), yaw: 0.66, under: spot(0.10, 2.66) };

/** The second page: Fox jumps up high. Hup! The grapes are out of reach. */
export class TooHigh extends VineFilm {
  private home: Home = WIDE;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<TooHigh> {
    const files = await vineFiles(at, ['crow']);
    const film = new TooHigh(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: VineFiles, sounds: Sounds) {
    super(renderer, files, sounds, VIEWS[2], { yaw: [1.5, 1.5] });
    this.place();
  }

  protected sets(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    this.fox.stand(this.home.fox.x, 0, this.home.fox.z, this.home.yaw);
  }

  protected does(id: string): Script | null {
    return id === 'fox' ? this.leaps() : id === 'grapes' ? this.reaches() : id === 'crow' ? this.caws() : null;
  }

  private *follow(main: Script): Script {
    yield* during(main, every(0.04, () => { this.crow!.watch(this.fox.nose); }));
  }

  /** Hup! And once more, as high as a fox can. */
  private *leaps(): Script {
    const { fox, sounds, grapes, home, crow } = this;
    fox.watch(grapes.middle);
    fox.wag(0.8);
    this.sees(grapes.middle.lerp(home.under.clone().setY(0.35), 0.52), this.isPortrait ? 40 : 40);
    yield* this.follow(fox.go([home.under], 1.5));
    yield* fox.turn(PI / 2 - 0.25);
    fox.watch(grapes.middle);
    for (const [high, volume] of [[0.34, 0.8], [0.50, 1]] as const) {
      yield* wait(0.18);
      yield* this.follow(all(fox.jumps(home.under, high, fox.way, () => sounds('grapes', { volume: 0.25 })), after(0.20, () => sounds('jump', { volume })), after(0.2 + 2 * Math.sqrt((2 * high) / 9.81), () => { sounds('steps', { volume: 0.4 }); this.dust.ring(home.under.clone().setY(0.01), 0.35, 9); })));
      // The air he has moved is all that they notice.
      this.grapes.nudge(0.5, 0.2, 0.4);
    }
    fox.show({ smile: 0, open: 0.4 });
    fox.pant(0.9);
    fox.watch(grapes.middle);
    crow!.tilt(1);
    yield* wait(1.0);
    fox.show({ open: 0 });
    this.aim = null;
    yield* this.follow(fox.go([home.fox], 1.3));
    fox.watch(this.eye);
    yield* fox.turn(home.yaw);
    this.settle();
  }

  /** He stretches until there is no more fox to stretch. They swing just above his nose. */
  private *reaches(): Script {
    const { fox, sounds, grapes, home } = this;
    sounds('grapes', { volume: 0.9 });
    this.swings(1.2);
    fox.watch(grapes.middle);
    this.sees(grapes.middle.lerp(home.under.clone().setY(0.4), 0.5), 40);
    yield* this.follow(fox.go([home.under], 1.5));
    yield* fox.turn(PI / 2 - 0.25);
    fox.show({ wide: 0.8, smile: 0.4 });
    yield* this.follow(fox.rears(during(wait(2.4), every(0.04, () => fox.watch(grapes.middle)), after(0.6, fox.chews(3)), after(1.2, () => sounds('grapes', { volume: 0.4 })))));
    fox.show({ wide: 0, smile: 0 });
    this.aim = null;
    yield* fox.go([home.fox], 1.3);
    fox.watch(this.eye);
    yield* fox.turn(home.yaw);
    this.settle();
  }

  /** Caw, caw! It flies up, only to show how easy that is. */
  private *caws(): Script {
    const { fox, sounds, perch } = this;
    const crow = this.crow!;
    const way = crow.way;
    this.sees(perch.clone().add(new Vector3(-0.15, 0.26, 0)), 32);
    fox.watch(crow.place.clone().add(new Vector3(0, 0.3, 0)));
    crow.watch(fox.nose);
    yield* crow.caw(2, () => sounds('crow', { volume: 0.9 }));
    yield* wait(0.15);
    sounds('whoosh', { volume: 0.35 });
    const follows = every(0.04, () => fox.watch(crow.place.clone().add(new Vector3(0, 0.25, 0))));
    yield* during(crow.hop(perch.clone(), 0.46, way - 0.4), follows);
    crow.watch(this.eye);
    fox.show({ wide: 0.7 });
    yield* wait(0.4);
    yield* crow.hop(perch.clone(), 0.03, way);
    this.aim = null;
    this.settle();
    yield* wait(0.3);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, fox, grapes, crow } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('crow', crow!.place, 0.36, 0.34), at('grapes', grapes.tip, grapes.long, 0.24), at('fox', fox.place, 0.62, 0.62)];
  }
}
