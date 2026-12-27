import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import type { Sounds } from './Shot';
import { spot } from './street';
import { VineFilm, vineFiles, type VineFiles } from './VineFilm';
import { VIEWS } from './vineyard';

interface Home { readonly fox: Vector3; readonly yaw: number; readonly bee: Vector3 }
const WIDE: Home = { fox: spot(-0.36, 1.62), yaw: 0.80, bee: spot(0.60, 1.25, 0.70) };
const TALL: Home = { fox: spot(-0.16, 2.05), yaw: 0.62, bee: spot(0.27, 1.25, 0.72) };

/** The first page of the fox and the grapes. Fox is hungry. High up on a vine, he sees purple grapes. */
export class HungryFox extends VineFilm {
  private home: Home = WIDE;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<HungryFox> {
    const files = await vineFiles(at, ['bee']);
    const film = new HungryFox(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: VineFiles, sounds: Sounds) {
    super(renderer, files, sounds, VIEWS[1]);
    this.place();
  }

  protected sets(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { fox, home, bee } = this;
    fox.stand(home.fox.x, 0, home.fox.z, home.yaw);
    bee?.stand(home.bee, -0.9);
    if (bee) bee.haste = 0.6;
  }

  protected does(id: string): Script | null {
    return id === 'fox' ? this.longs() : id === 'grapes' ? this.dangles() : id === 'bee' ? this.buzzes() : null;
  }

  /** His belly says it first. Then he smells them, and stands up as tall as he can. */
  private *longs(): Script {
    const { fox, sounds, grapes } = this;
    sounds('tummy', { volume: 0.9 });
    fox.watch(fox.place.clone().add(new Vector3(0.1, 0.1, 0.1)));
    fox.show({ wide: 0.6, smile: 0 });
    yield* fox.rumbles(1.0);
    fox.watch(grapes.middle);
    fox.show({ smile: 1, wide: 0.8 });
    this.sees(grapes.middle.lerp(fox.place.clone().setY(0.45), 0.55), 41);
    yield* fox.turn(this.towards(fox.place, grapes.middle));
    fox.wag(1);
    yield* fox.rears(during(wait(2.3), after(0.5, fox.chews(5)), after(0.55, () => sounds('munch', { volume: 0.35 }))));
    fox.wag(0.4);
    // Only air.
    fox.show({ smile: 0, wide: 0, cross: 0 });
    fox.tilt(1);
    fox.watch(this.eye);
    this.aim = null;
    yield* fox.turn(this.home.yaw);
    yield* wait(0.6);
    this.settle();
  }

  /** They swing to and fro, and his nose goes with them. */
  private *dangles(): Script {
    const { fox, sounds, grapes, bee } = this;
    sounds('grapes', { volume: 0.9 });
    this.swings(1.5);
    this.sees(grapes.middle.lerp(fox.nose, 0.4), 38);
    fox.show({ smile: 0.9, wide: 0.9 });
    fox.wag(0.9);
    yield* during(wait(3.0), every(0.04, () => fox.watch(grapes.middle)), after(0.8, fox.chews(6)), after(0.2, () => { if (bee) bee.heads(this.home.bee.clone().add(new Vector3(0.1, 0.12, 0.1))); }));
    this.aim = null;
    bee?.heads(this.home.bee, -0.9);
    this.settle();
  }

  /** Round the grapes, round the fox, and down on the one place where nobody can look at it. */
  private *buzzes(): Script {
    const { fox, sounds, grapes, home } = this;
    const bee = this.bee!;
    sounds('bee', { volume: 0.9 });
    const follows = every(0.04, () => fox.watch(bee.place));
    yield* during(all(bee.fly(this.loop(grapes.middle.add(new Vector3(0, 0, 0.08)), 0.26, 0.10, 6, 1.2), 1.5, 0), after(1.6, () => sounds('bee', { volume: 0.6 }))), follows);
    const nose = fox.nose;
    this.sees(nose.clone().add(new Vector3(0, -0.05, 0)), this.isPortrait ? 20 : 25, 1.5, 0.006);
    yield* during(bee.fly([...this.loop(nose.clone().add(new Vector3(0, 0.12, -0.1)), 0.26, 0.05, 5, 1), nose.clone().add(new Vector3(0, 0.12, 0.10))], 1.3, 0), every(0.04, () => fox.watch(bee.place)));
    // There.
    bee.haste = 0.3;
    fox.watch(this.eye);
    yield* wait(0.25);
    bee.isResting = true;
    const sits = every(0.01, () => { bee.heads(fox.nose.add(new Vector3(0, 0.026, 0)), fox.way + 1.9); });
    fox.show({ wide: 1, smile: 0 });
    yield* during(wait(1.2), sits, every(0.03, () => fox.watch(fox.nose.add(new Vector3(0, 0.03, 0.02).applyAxisAngle(new Vector3(0, 1, 0), fox.way)))));
    yield* during(fox.sneezes(() => { sounds('sneeze', { volume: 0.9 }); bee.isResting = false; bee.haste = 2.4; bee.heads(bee.place.clone().add(new Vector3(0.25, 0.30, 0.35))); }), every(0.01, () => { if (bee.isResting) bee.heads(fox.nose.add(new Vector3(0, 0.026, 0))); }));
    this.aim = null;
    fox.watch(bee.place);
    yield* bee.fly([home.bee], 1.2, 0, -0.9);
    this.settle();
    yield* wait(0.2);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, fox, grapes } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('bee', this.bee!.place.clone().setY(this.bee!.place.y - 0.07), 0.14, 0.16), at('grapes', grapes.tip, grapes.long, 0.24), at('fox', fox.place, 0.62, 0.62)];
  }
}
