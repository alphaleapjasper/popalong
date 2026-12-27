import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { JungleFilm, jungleFiles, type JungleFiles } from './JungleFilm';
import { HOURS, LOW_SHELF, SHELVES } from './jungle';
import type { Sounds } from './Shot';
import { spot } from './street';

interface Home { readonly coco: number; readonly butterfly: Vector3 }
const WIDE: Home = { coco: 0.14, butterfly: spot(0.50, 1.10, 1.47) };
const TALL: Home = { coco: 0.02, butterfly: spot(0.24, 1.15, 1.62) };

/** The first page of Coco's book. This is Coco, and Coco can change colour: green like the frog, and orange like the butterfly. */
export class HelloCoco extends JungleFilm {
  private home: Home = WIDE;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<HelloCoco> {
    const files = await jungleFiles(at, ['frog']);
    const film = new HelloCoco(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: JungleFiles, sounds: Sounds) {
    super(renderer, files, sounds, HOURS[1], { butterfly: true });
    this.leafShade(SHELVES[1], 0.26, 0.20);
    this.leafShade(LOW_SHELF, 0.22, 0.17);
    this.place();
  }

  /** Where the frog sits. */
  private get seat(): Vector3 { return this.isPortrait ? LOW_SHELF : SHELVES[1]; }

  protected sets(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { coco, frog, butterfly, home } = this;
    coco.sits(this.bough, home.coco, 1);
    frog!.stand(this.seat.clone(), 0.55);
    butterfly!.stand(home.butterfly, -0.7);
  }

  protected does(id: string): Script | null {
    return id === 'coco' ? this.shows() : id === 'frog' ? this.croaks() : id === 'butterfly' ? this.lands() : null;
  }

  /** Look what I can do! One colour after the other. */
  private *shows(): Script {
    const { coco, frog, sounds } = this;
    sounds('coco', { volume: 0.9 });
    this.sees(coco.place.add(new Vector3(0.02, 0.13, 0)), 30);
    coco.watch(this.eye);
    coco.show({ smile: 1 });
    frog!.watch(coco.head);
    yield* coco.nods(1);
    yield* all(this.becomes('pink', 1.0), coco.dances(1.5));
    yield* all(this.becomes('blue', 1.0), coco.dances(1.5));
    yield* this.becomes('own', 1.0);
    this.aim = null;
    this.settle();
  }

  /** Ribbit, says the frog, and Coco turns as green as a frog. */
  private *croaks(): Script {
    const { coco, frog, sounds } = this;
    const it = frog!;
    coco.watch(it.head);
    it.watch(this.eye);
    this.sees(it.place.clone().lerp(coco.place, 0.45).add(new Vector3(0, 0.12, 0)), 36);
    yield* it.croaks(2, () => sounds('frog', { volume: 0.8 }));
    it.watch(coco.head);
    if (coco.dress === 'green') yield* coco.turns('own', 0.8);
    yield* this.becomes('green');
    // Two of a kind.
    it.show({ smile: 1 });
    coco.show({ smile: 1 });
    sounds('boing', { volume: 0.5 });
    yield* all(it.leaps(this.seat.clone(), 0.13), coco.nods(2));
    sounds('frog', { volume: 0.6 });
    yield* it.croaks(1);
    this.aim = null;
    this.settle();
  }

  /** It flies all the way round Coco, and sits down on the tip of Coco's nose, where only somebody with eyes like that can see it. */
  private *lands(): Script {
    const { coco, frog, sounds, home } = this;
    const it = this.butterfly!;
    sounds('butterfly', { volume: 0.7 });
    const follows = every(0.04, () => { coco.watch(it.place); frog!.watch(it.place); });
    const head = coco.head.add(new Vector3(0.05, 0.06, 0));
    this.sees(head, 34);
    yield* during(it.fly([...this.loop(head, 0.30, 0.09, 6, 1.4), head.clone().add(new Vector3(0.22, 0.12, 0.10))], 0.95), follows);
    coco.watch(this.eye.clone().lerp(head, 0.35).add(new Vector3(0.3, 0, 0)));
    const nose = (): Vector3 => coco.nose.add(new Vector3(0, 0.016, 0));
    const holds = (): Script => every(0.001, () => { if (it.isResting) it.heads(nose(), Math.PI * 1.36); });
    yield* it.lands(nose, () => Math.PI * 1.36);
    coco.aims(true);
    yield* during(all(this.becomes('orange'), wait(1.7)), holds(), every(0.03, () => { coco.watch(it.place); }));
    coco.show({ smile: 1 });
    yield* during(wait(0.7), holds());
    // Atishoo! Nothing else tickles like that.
    yield* during(all(coco.nods(1), after(0.12, () => { sounds('sneeze', { volume: 0.7 }); coco.show({ open: 0.5 }); }), after(0.3, () => { it.isResting = false; it.heads(nose().add(new Vector3(0.25, 0.3, 0.1))); coco.show({ open: 0 }); })), holds());
    coco.aims(false);
    this.aim = null;
    yield* during(it.fly([home.butterfly.clone().add(new Vector3(0, 0.12, 0)), home.butterfly], 0.7, -0.7), every(0.04, () => { coco.watch(it.place); }));
    this.settle();
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, coco, frog, butterfly } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('butterfly', butterfly!.place.clone().add(new Vector3(0, -0.08, 0)), 0.16, 0.20), at('frog', frog!.place, 0.17, 0.24), at('coco', coco.place, 0.30, 0.62)];
  }
}
