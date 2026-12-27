import { Vector3, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { Butterfly } from './Butterfly';
import { BLUEBIRD, Crow } from './Crow';
import { models } from './files';
import { PlainsFilm, plainsFiles, type PlainsFiles } from './PlainsFilm';
import { WATCHES } from './plains';
import type { Sounds } from './Shot';
import { spot } from './street';

interface Home { readonly lion: Vector3; readonly yaw: number; readonly bird: Vector3; readonly butterfly: Vector3 }
const WIDE: Home = { lion: spot(-0.02, 3.35), yaw: 0.10, bird: spot(0.94, 2.25), butterfly: spot(1.02, 2.70, 1.22) };
const TALL: Home = { lion: spot(0.02, 3.70), yaw: 0.08, bird: spot(0.52, 2.05), butterfly: spot(0.52, 2.70, 1.55) };

/** The last page. Little friends can be great friends, and the best place of all is between his ears. */
export class BestFriends extends PlainsFilm {
  private home: Home = WIDE;
  private readonly butterfly = new Butterfly(0.13);
  private readonly bird: Crow;
  private rides = true;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<BestFriends> {
    const [files, bird] = await Promise.all([plainsFiles(at), models.loadAsync(at('cast/bluebird.glb'))]);
    const film = new BestFriends(renderer, files, bird, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: PlainsFiles, bird: GLTF, sounds: Sounds) {
    super(renderer, files, sounds, WATCHES[5], { yaw: [0.5, -1] });
    this.bird = new Crow(bird, BLUEBIRD);
    this.bird.root.scale.setScalar(0.72);
    this.close(this.bird.root, this.butterfly.root);
    this.touch(() => ({ at: this.bird.place, yaw: this.bird.way, up: this.bird.place.y }), 0.06, 0.08);
    this.place();
  }
  protected override get post(): Vector3 { return this.isPortrait ? spot(-0.72, 2.75, 0) : super.post; }
  protected sets(): void {
    const { lion, yaw, bird, butterfly } = this.home = this.isPortrait ? TALL : WIDE;
    this.lion.stand(lion.x, 0, lion.z, yaw);
    this.lion.sits();
    this.lion.update(1 / 60, 0);
    this.lion.root.updateMatrixWorld(true);
    this.mouse.stand(this.lion.crown, yaw);
    this.rides = true;
    this.bird.stand(bird, -0.75);
    this.butterfly.stand(butterfly, -0.7);
  }
  protected override watch(at: Vector3): void { super.watch(at); this.bird.watch(at); }
  protected override settle(): void { super.settle(); this.lion.show({ smile: 1.1 }); this.bird.tilt(0); }
  protected override greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null {
    const at = id === 'butterfly' ? this.butterfly.place : id === 'bird' ? this.bird.place.clone().add(new Vector3(0, 0.12, 0)) : null;
    return at ? { id: 'look', script: this.notices(at.clone()) } : super.greets(id);
  }
  protected does(id: string): Script | null { return id === 'friends' ? this.roars() : id === 'meerkat' ? this.cheers() : id === 'butterfly' ? this.tickles() : id === 'bird' ? this.sings() : null; }

  /** ROAR! says the one. Squeak! says the other, and it is nearly as loud. */
  private *roars(): Script {
    const { lion, mouse, meerkat, bird, sounds } = this;
    this.sees(lion.brow.add(new Vector3(0, 0.02, 0)), 36);
    for (const one of [meerkat, bird]) one.watch(lion.brow);
    sounds('lion', { volume: 0.95 });
    yield* all(lion.roars(1.3, (much) => { this.shake = 0.05 * much; }), after(0.4, this.ducks()));
    lion.watch(mouse.head.add(new Vector3(0, 0.6, 0.4)));
    yield* wait(0.35);
    // Now you!
    mouse.watch(this.eye);
    mouse.hands(1, 0.8);
    mouse.show({ open: 1 });
    sounds('mouse', { volume: 1 });
    yield* all(mouse.cheers(2, 0.12), this.peeps());
    lion.watch(this.eye);
    yield* lion.laughs(1.2);
    this.aim = null;
    this.settle();
  }

  private *cheers(): Script {
    const { mouse, meerkat, lion, sounds } = this;
    sounds('cheer', { volume: 0.8 });
    for (const one of [lion, mouse]) one.watch(meerkat.head);
    yield* all(meerkat.cheers(3, 0.13), after(0.3, mouse.cheers(2, 0.10)));
    yield* meerkat.waves(3);
    this.settle();
  }

  /** Flutter, flutter, right on the tip of the greatest nose there is. Ah... ah... */
  private *tickles(): Script {
    const { lion, mouse, meerkat, butterfly: it, sounds, home } = this;
    sounds('butterfly', { volume: 0.8 });
    const follows = (): Script => every(0.04, () => { for (const one of [lion, mouse, meerkat, this.bird]) one.watch(it.place); });
    this.sees(lion.brow, 32);
    const near = lion.nose;
    yield* during(it.fly([home.butterfly.clone().lerp(near, 0.5).add(new Vector3(0.1, 0.18, 0.15)), near.clone().add(new Vector3(0.05, 0.16, 0.10))], 0.85), follows());
    const nose = (): Vector3 => lion.nose.add(new Vector3(0, 0.014, 0));
    yield* during(it.lands(nose, () => 0.4), follows());
    const holds = (): Script => every(0.001, () => { if (it.isResting) it.heads(nose(), 0.4); });
    lion.watch(near.clone().add(new Vector3(0, 0, 0.35)));
    lion.show({ cross: 0.2, wide: 0.7, smile: 0.6 });
    yield* during(wait(0.9), holds());
    // Ah... ah...
    lion.show({ open: 0.5 });
    yield* during(all(lion.gasps(0.8), wait(0.8)), holds());
    sounds('sneeze', { volume: 0.8 });
    it.isResting = false;
    it.heads(near.clone().add(new Vector3(0.45, 0.25, 0.5)));
    lion.show({ open: 0.8, cross: 0.6 });
    this.shake = 0.08;
    mouse.show({ open: 1 });
    yield* all(lion.bow(0.45), mouse.cheers(1, 0.18));
    this.shake = 0;
    lion.show({ open: 0, cross: 0, smile: 1.3 });
    this.aim = null;
    yield* during(it.fly([home.butterfly.clone().add(new Vector3(0, 0.12, 0)), home.butterfly], 0.7, -0.7), follows());
    this.settle();
  }

  /** Tweet! And up on his back, where one has the best view of the evening. */
  private *sings(): Script {
    const { lion, mouse, meerkat, bird, sounds, home } = this;
    const says = (): void => sounds('bluebird', { volume: 0.8 });
    for (const one of [lion, mouse, meerkat]) one.watch(bird.place.clone().add(new Vector3(0, 0.12, 0)));
    yield* bird.caw(2, says);
    yield* bird.stretch();
    // Once up and once down again, with its feet together.
    yield* bird.hop(home.bird.clone().add(new Vector3(-0.22, 0, 0.05)), 0.12, -1.1);
    yield* bird.hop(home.bird, 0.12, -0.75);
    bird.watch(lion.brow);
    mouse.hands(1, 0.7, 'L');
    yield* bird.caw(1, says);
    mouse.hands(0, 0);
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    // It holds on with both hands. Wherever his head goes, it goes too.
    if (this.rides) { this.mouse.root.position.copy(this.lion.crown); this.mouse.turned(this.lion.gaze); }
    this.bird.update(dt, time);
    this.butterfly.update(dt, time);
  }
  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, lion } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('butterfly', this.butterfly.place.clone().add(new Vector3(0, -0.10, 0)), 0.22, 0.26), at('bird', this.bird.place, 0.30, 0.28), at('meerkat', this.meerkat.place, 0.66, 0.30), at('friends', lion.place, 1.55, 0.95)];
  }
}
