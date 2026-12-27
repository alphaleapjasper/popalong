import { Mesh, MeshBasicMaterial, PlaneGeometry, Vector3, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { BLUEBIRD, Crow } from './Crow';
import { models } from './files';
import { Flamingo } from './Flamingo';
import { JungleFilm, jungleFiles, type JungleFiles } from './JungleFilm';
import { HOOKS, HOURS, LOW_SHELF, SHELVES } from './jungle';
import { CLOSE } from './Pip';
import type { Sounds } from './Shot';
import { spot } from './street';

/** How high the river stands, and where its bed is. */
const [LEVEL, BED] = [-0.17, -0.27];
interface Home { readonly coco: number; readonly flamingo: Vector3; readonly yaw: number }
const WIDE: Home = { coco: 0.0, flamingo: spot(-1.24, 2.74, BED), yaw: 0.62 };
const TALL: Home = { coco: -0.03, flamingo: spot(-0.80, 3.40, BED), yaw: 0.50 };
/** The bird is made as large as a crow. This is how small it is. */
const SMALL = 0.66;

/** The fourth page, beside a river. Who is pink? Who is blue? Coco wants to match with everybody. */
export class CocoMatches extends JungleFilm {
  private home: Home = WIDE;
  private readonly flamingo: Flamingo;
  private readonly bird: Crow;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<CocoMatches> {
    const [files, flamingo, bird] = await Promise.all([jungleFiles(at, ['frog']), models.loadAsync(at('cast/flamingo.glb')), models.loadAsync(at('cast/bluebird.glb'))]);
    const film = new CocoMatches(renderer, files, flamingo, bird, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: JungleFiles, flamingo: GLTF, bird: GLTF, sounds: Sounds) {
    super(renderer, files, sounds, HOURS[4], { water: LEVEL });
    this.flamingo = new Flamingo(flamingo, 1.7);
    this.bird = new Crow(bird, BLUEBIRD);
    this.bird.root.scale.setScalar(SMALL);
    this.near.add(this.flamingo.root, this.bird.root);
    this.bird.root.traverse((part) => part.layers.set(CLOSE));
    // Nobody sees legs that are under water.
    const water = new Mesh(new PlaneGeometry(9, 5), new MeshBasicMaterial({ colorWrite: false }));
    water.rotation.x = -Math.PI / 2;
    water.position.copy(spot(0, 4, LEVEL));
    water.renderOrder = -3;
    this.near.add(water);
    this.shades.push(water);
    this.leafShade(SHELVES[4], 0.26, 0.20);
    this.leafShade(LOW_SHELF, 0.22, 0.17);
    this.place();
  }

  /** Where the frog sits. */
  private get seat(): Vector3 { return this.isPortrait ? LOW_SHELF : SHELVES[4]; }

  protected sets(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { coco, frog, flamingo, bird, home } = this;
    coco.sits(this.bough, home.coco, -1);
    frog!.stand(this.seat.clone(), -0.45);
    flamingo.stand(home.flamingo, home.yaw);
    bird.stand(HOOKS[4].bluebird.clone(), -0.65);
  }
  protected override watch(at: Vector3): void {
    super.watch(at);
    this.flamingo?.watch(at);
    this.bird?.watch(at);
  }

  protected override greets(id: string): ReturnType<JungleFilm['greets']> {
    const at = id === 'flamingo' ? this.flamingo.head : id === 'bluebird' ? this.bird.place.clone() : null;
    return at ? { id: 'look', script: this.lookRound(at, 1.8) } : super.greets(id);
  }

  protected does(id: string): Script | null {
    return id === 'coco' ? this.asks() : id === 'flamingo' ? this.pink() : id === 'bluebird' ? this.blue() : id === 'frog' ? this.green() : null;
  }

  /** Pink? Blue? Green? Coco looks at everybody, and everybody looks at Coco. */
  private *asks(): Script {
    const { coco, sounds, flamingo, bird, frog } = this;
    sounds('coco', { volume: 0.9 });
    const at = coco.head;
    flamingo.watch(at);
    bird.watch(at);
    frog!.watch(at);
    this.sees(coco.place.add(new Vector3(0, 0.18, 0)), 38);
    for (const [place, dress] of [[flamingo.head, 'pink'], [bird.place.clone(), 'blue'], [frog!.head, 'green']] as const) { coco.watch(place); yield* during(this.becomes(dress, 0.9), wait(0.3)); yield* wait(0.25); }
    coco.watch(this.eye);
    coco.show({ smile: 1 });
    yield* all(coco.dances(1.5), after(0.3, () => sounds('sparkle', { volume: 0.4 })));
    this.aim = null;
    this.settle();
  }

  /** It looks for breakfast, and dances. Coco dances as well, and is as pink as breakfast. */
  private *pink(): Script {
    const { coco, sounds, flamingo } = this;
    sounds('flamingo', { volume: 0.9 });
    coco.watch(flamingo.head);
    this.sees(flamingo.head.lerp(coco.head, 0.35).add(new Vector3(0, -0.22, 0)), 40, 1.3, 0.001);
    const splash = (at: Vector3): void => { sounds('splash', { volume: 0.35 }); void at; };
    yield* during(all(flamingo.drinks(LEVEL, splash), after(1.4, this.becomes('pink'))), every(0.05, () => coco.watch(flamingo.head)));
    flamingo.watch(coco.head);
    yield* wait(0.25);
    coco.show({ smile: 1 });
    yield* all(flamingo.dances(6, () => sounds('splash', { volume: 0.18 })), after(0.2, coco.dances(1.7)));
    this.aim = null;
    this.settle();
  }

  /** It comes over and sits down on Coco's head, to see whether they have the same colour. */
  private *blue(): Script {
    const { coco, sounds, bird } = this;
    const perch = HOOKS[4].bluebird.clone();
    sounds('bluebird', { volume: 0.9 });
    coco.watch(bird.place);
    this.sees(perch.clone().lerp(coco.head, 0.5), 38);
    yield* during(bird.caw(2), every(0.04, () => coco.watch(bird.place)));
    // Down on its back, right behind its head.
    const seat = (): Vector3 => coco.back.add(new Vector3(0, -0.004, 0));
    const follows = every(0.02, () => coco.watch(bird.place.clone().add(new Vector3(0, 0.08, 0))));
    yield* during(bird.hop(seat(), 0.10, -1.1), follows);
    sounds('tap-light', { volume: 0.4 });
    const rides = (): Script => every(0.001, () => { bird.place.copy(seat()); });
    yield* during(all(this.becomes('blue', 1.6), after(0.2, () => { bird.watch(coco.nose); })), rides());
    coco.watch(this.eye);
    coco.show({ smile: 1 });
    bird.watch(this.eye);
    sounds('bluebird', { volume: 0.7 });
    yield* during(all(coco.dances(1.6), bird.caw(2)), rides());
    yield* bird.hop(perch, 0.14, -0.65);
    this.aim = null;
    this.settle();
  }

  private *green(): Script {
    const { coco, sounds, bird, flamingo } = this;
    const it = this.frog!;
    coco.watch(it.head);
    bird.watch(it.head);
    flamingo.watch(it.head);
    this.sees(it.place.clone().lerp(coco.place, 0.4).add(new Vector3(0, 0.14, 0)), 36);
    yield* it.croaks(2, () => sounds('frog', { volume: 0.8 }));
    it.watch(coco.head);
    if (coco.dress === 'green') yield* coco.turns('own', 0.7);
    yield* this.becomes('green', 1.5, true);
    sounds('boing', { volume: 0.5 });
    it.show({ smile: 1 });
    coco.show({ smile: 1 });
    yield* all(it.leaps(this.seat.clone(), 0.12), coco.nods(2));
    this.aim = null;
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    this.flamingo.update(dt, time);
    this.bird.update(dt, time);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, coco, frog, flamingo, bird } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('frog', frog!.place, 0.17, 0.22), at('bluebird', bird.place, 0.24, 0.20), at('coco', coco.place, 0.30, 0.60), at('flamingo', flamingo.place.clone().setY(0.6), 1.25, 0.6)];
  }
}
