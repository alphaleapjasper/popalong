import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import { ease } from '../core/spring';
import type { Dress } from './Coco';
import { JungleFilm, jungleFiles, type FruitName, type JungleFiles } from './JungleFilm';
import { HOOKS, HOURS, JUNGLE, LOW_SHELF, SHELVES } from './jungle';
import { Rainbow } from './Rainbow';
import type { Sounds } from './Shot';
import { spot } from './street';

const THINGS: Readonly<Record<'strawberry' | 'sunflower' | 'blueberries', { readonly dress: Dress; readonly by: 'tongue' | 'tail' }>> = {
  strawberry: { dress: 'red', by: 'tail' }, sunflower: { dress: 'yellow', by: 'tongue' }, blueberries: { dress: 'blue', by: 'tongue' },
};

/** The last page: the rain is over, and there is a rainbow over the valley. Coco is one, too. */
export class RainbowCoco extends JungleFilm {
  private readonly bow: Rainbow;
  private bright = 0.55;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<RainbowCoco> {
    const files = await jungleFiles(at, ['frog', 'strawberry', 'sunflower', 'blueberries']);
    const film = new RainbowCoco(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: JungleFiles, sounds: Sounds) {
    super(renderer, files, sounds, HOURS[5]);
    this.bow = new Rainbow(JUNGLE.eye, HOURS[5].sun, [-24, 52]);
    this.near.add(this.bow.mesh);
    this.camera.far = 120;
    this.fruit.get('strawberry')!.root.position.copy(HOOKS[5].strawberry);
    this.fruit.get('blueberries')!.root.position.copy(HOOKS[5].blueberries);
    this.fruit.get('sunflower')!.root.position.copy(spot(0.06, 1.66, 0.62));
    this.leafShade(SHELVES[5], 0.26, 0.20);
    this.leafShade(LOW_SHELF, 0.22, 0.17);
    this.place();
  }

  /** Where the frog sits. */
  private get seat(): Vector3 { return this.isPortrait ? LOW_SHELF : SHELVES[5]; }

  protected sets(): void {
    this.bow.rain = this.bright = 0.55;
    this.coco.sits(this.bough, this.isPortrait ? 0.02 : 0.13, 1);
    this.coco.wears('rainbow');
    this.frog!.stand(this.seat.clone(), 0.5);
  }

  protected does(id: string): Script | null {
    return id === 'coco' ? this.shines() : id === 'frog' ? this.green() : id in THINGS ? this.takes(id as keyof typeof THINGS) : null;
  }

  /** Red, orange, yellow, green, blue and purple: one after the other, and then all of them at once. */
  private *shines(): Script {
    const { coco, sounds, frog } = this;
    sounds('coco-rainbow', { volume: 0.9 });
    this.sees(coco.place.add(new Vector3(0.02, 0.18, 0)), 36);
    coco.watch(this.eye);
    coco.show({ smile: 1 });
    frog!.watch(coco.head);
    for (const dress of ['red', 'yellow', 'green', 'blue'] as const) { yield* coco.turns(dress, 0.55); }
    this.bright = 1.15;
    // The whole valley looks.
    this.aim = null;
    sounds('sparkle', { volume: 0.6 });
    for (const one of this.fruit.values()) one.nudge(0.8, 0.4, 1.4);
    yield* all(coco.turns('rainbow', 1.5), coco.dances(2.2), after(0.4, frog!.leaps(this.seat.clone(), 0.13)));
    yield* wait(0.6);
    this.bright = 0.55;
    this.settle();
  }

  private *green(): Script {
    const { coco, sounds } = this;
    const it = this.frog!;
    coco.watch(it.head);
    this.sees(it.place.clone().lerp(coco.place, 0.45).add(new Vector3(0, 0.12, 0)), 36);
    yield* it.croaks(2, () => sounds('frog', { volume: 0.8 }));
    it.watch(coco.head);
    yield* this.becomes('green', 1.3, true);
    sounds('boing', { volume: 0.5 });
    coco.show({ smile: 1 });
    yield* all(it.leaps(this.seat.clone(), 0.13), coco.nods(2));
    yield* this.again();
  }

  private *takes(id: keyof typeof THINGS): Script {
    const { coco, sounds } = this;
    const thing = this.fruit.get(id as FruitName)!;
    const { dress, by } = THINGS[id];
    sounds(id, { volume: 0.9 });
    coco.watch(thing.middle);
    thing.nudge(0.6, 0.4, 1);
    this.sees(thing.middle.lerp(coco.head, 0.45).add(new Vector3(0, -0.03, 0)), 36);
    yield* wait(0.35);
    if (by === 'tongue') {
      yield* coco.leans(1, 0.45);
      yield* this.tastes(thing, id === 'sunflower' ? 1.0 : 1.6);
      yield* all(this.becomes(dress, 1.2), coco.leans(0, 0.6));
    } else yield* during(all(this.strokes(thing), after(0.95, this.becomes(dress, 1.4, true))), every(0.04, () => coco.watch(thing.middle)));
    yield* this.again();
  }

  /** And then it is a rainbow again. */
  private *again(): Script {
    const { coco } = this;
    coco.watch(this.eye);
    coco.show({ smile: 1 });
    this.aim = null;
    this.bright = 0.95;
    yield* all(this.becomes('rainbow', 1.3), coco.dances(1.4));
    yield* over(0.2, () => {});
    this.bright = 0.55;
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    this.bow.rain = ease(this.bow.rain, this.bright, 1.6, dt);
    this.bow.update();
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, coco, frog } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    const down = (id: FruitName, half: number): Vector3 => this.fruit.get(id)!.middle.sub(new Vector3(0, half, 0));
    return [at('frog', frog!.place, 0.17, 0.22), at('strawberry', down('strawberry', 0.09), 0.20, 0.15), at('blueberries', down('blueberries', 0.10), 0.20, 0.19), at('coco', coco.place, 0.30, 0.60), at('sunflower', down('sunflower', 0.19), 0.38, 0.38)];
  }
}
