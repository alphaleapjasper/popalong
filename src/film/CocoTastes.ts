import { Group, Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import type { Dress } from './Coco';
import { forget, Grapes } from './Grapes';
import { JungleFilm, jungleFiles, type FruitName, type JungleFiles, type Tasty } from './JungleFilm';
import { HOOKS, HOURS } from './jungle';
import { CLOSE } from './Pip';
import type { Sounds } from './Shot';
import { spot } from './street';

type Id = 'strawberry' | 'sunflower' | 'blueberries' | 'orange' | 'pear' | 'grapes';
/** What each of them does to Coco, and which end of Coco it is near. */
const WHAT: Readonly<Record<Id, { readonly dress: Dress; readonly by: 'tongue' | 'tail' }>> = {
  strawberry: { dress: 'red', by: 'tail' }, sunflower: { dress: 'yellow', by: 'tongue' }, blueberries: { dress: 'blue', by: 'tongue' },
  orange: { dress: 'orange', by: 'tongue' }, pear: { dress: 'green', by: 'tongue' }, grapes: { dress: 'purple', by: 'tail' },
};

/** Coco between things to taste. What is before Coco is for its tongue, and what is behind for its tail: either way, Coco turns the colour of it. */
abstract class CocoTastes extends JungleFilm {
  private readonly bunch: Grapes | null = null;
  private readonly things = new Map<Id, Tasty>();

  protected constructor(renderer: WebGLRenderer, files: JungleFiles, sounds: Sounds, private readonly page_: 2 | 3) {
    super(renderer, files, sounds, HOURS[page_], {}, { top: 26, bottom: -17.5 });
    for (const [name, one] of this.fruit) this.things.set(name as Id, one);
    if (page_ === 2) {
      const { strawberry, blueberries } = HOOKS[2];
      this.fruit.get('strawberry')!.root.position.copy(strawberry);
      this.fruit.get('blueberries')!.root.position.copy(blueberries);
      this.fruit.get('sunflower')!.root.position.copy(spot(0.03, 1.72, 0.80));
    } else {
      const { orange, pear, grapes } = HOOKS[3];
      this.fruit.get('orange')!.root.position.copy(orange);
      this.fruit.get('pear')!.root.position.copy(pear);
      forget();
      const bunch = new Grapes(8, { many: 84, long: 0.18, thick: 0.0168 });
      const holder = new Group();
      holder.add(bunch.root);
      holder.position.copy(grapes);
      holder.traverse((part) => part.layers.set(CLOSE));
      this.near.add(holder);
      this.bunch = bunch;
      this.things.set('grapes', { get middle() { return bunch.middle; }, size: 1.1, nudge: (right, near = 0, round = 0) => bunch.nudge(right, near, round) });
    }
    this.place();
  }

  protected sets(): void {
    // On the second page Coco looks to the right, and on the third to the left.
    if (this.page_ === 2) this.coco.sits(this.bough, 0.02, 1);
    else this.coco.sits(this.bough, 0.02, -1);
  }

  protected override greets(id: string): ReturnType<JungleFilm['greets']> {
    const thing = this.things.get(id as Id);
    if (!thing) return super.greets(id);
    thing.nudge(0.5, 0.2);
    return { id: 'look', script: this.lookRound(thing.middle, 1.7) };
  }

  protected does(id: string): Script | null {
    return id === 'coco' ? this.wonders_() : id in WHAT ? this.tries(id as Id) : null;
  }

  /** Which one first? One eye looks at one of them, and the other eye at another. */
  private *wonders_(): Script {
    const { coco, sounds } = this;
    sounds('coco', { volume: 0.9 });
    const all_ = [...this.things.values()];
    this.sees(coco.place.add(new Vector3(0, 0.17, 0)), 36);
    for (const thing of all_) { coco.watch(thing.middle); yield* wait(0.55); }
    coco.watch(this.eye);
    coco.show({ smile: 1 });
    yield* coco.dances(1.5);
    if (coco.dress !== 'own') yield* this.becomes('own', 1.1);
    this.aim = null;
    this.settle();
  }

  private *tries(id: Id): Script {
    const { coco, sounds } = this;
    const thing = this.things.get(id)!;
    const { dress, by } = WHAT[id];
    sounds(id, { volume: 0.9 });
    coco.watch(thing.middle);
    thing.nudge(0.6, 0.4, 1);
    if (id === 'grapes') this.bunch?.nudge(0.5, 0.3, 0.8);
    this.sees(thing.middle.lerp(coco.head, by === 'tail' ? 0.35 : 0.5).add(new Vector3(0, -0.03, 0)), id === 'sunflower' ? 38 : 34);
    // It leans towards it, or away from it, so that whichever end it needs is near enough.
    yield* wait(0.35);
    if (coco.dress === dress) yield* coco.turns('own', 0.7);
    if (by === 'tongue') {
      yield* all(coco.leans(1, 0.45), wait(0.45));
      yield* this.tastes(thing, id === 'sunflower' ? 1.0 : 1.6);
      yield* all(this.becomes(dress), coco.leans(0, 0.6));
    } else {
      const looks = every(0.04, () => coco.watch(thing.middle));
      yield* during(all(this.strokes(thing), after(0.95, this.becomes(dress, 1.7, true))), looks);
    }
    // Look at me!
    coco.watch(this.eye);
    coco.show({ smile: 1 });
    this.sees(coco.place.add(new Vector3(0, 0.15, 0)).lerp(thing.middle, 0.25), 38);
    yield* coco.dances(1.3);
    this.aim = null;
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    this.bunch?.update(dt, time);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, coco } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    const down = (id: Id, half: number): Vector3 => this.things.get(id)!.middle.sub(new Vector3(0, half, 0));
    const [tall, wide] = [0.30, 0.60];
    if (this.page_ === 2) return [at('strawberry', down('strawberry', 0.09), 0.20, 0.15), at('blueberries', down('blueberries', 0.10), 0.20, 0.19), at('coco', coco.place, tall, wide), at('sunflower', down('sunflower', 0.19), 0.38, 0.38)];
    return [at('orange', down('orange', 0.08), 0.17, 0.17), at('grapes', down('grapes', 0.13), 0.28, 0.18), at('coco', coco.place, tall, wide), at('pear', down('pear', 0.10), 0.22, 0.15)];
  }
}

/** The second page: a red strawberry, a yellow sunflower and blue blueberries. What colour is Coco now? */
export class RedYellowBlue extends CocoTastes {
  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<RedYellowBlue> {
    const files = await jungleFiles(at, ['strawberry', 'sunflower', 'blueberries'] satisfies FruitName[]);
    const film = new RedYellowBlue(renderer, files, sounds, 2);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
}

/** The third page: orange, green and purple too. */
export class OrangeGreenPurple extends CocoTastes {
  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<OrangeGreenPurple> {
    const files = await jungleFiles(at, ['orange', 'pear'] satisfies FruitName[]);
    const film = new OrangeGreenPurple(renderer, files, sounds, 3);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
}
