import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import type { Sounds } from './Shot';
import { spot } from './street';
import { VineFilm, vineFiles, type VineFiles } from './VineFilm';
import { VIEWS } from './vineyard';

interface Home { readonly fox: Vector3; readonly yaw: number; readonly off: Vector3 }
const WIDE: Home = { fox: spot(-0.36, 1.85), yaw: -0.62, off: spot(-0.92, 1.95) };
const TALL: Home = { fox: spot(-0.08, 2.15), yaw: -0.55, off: spot(-0.44, 2.05) };

/** The fourth page: Fox is cross. Those grapes are sour! He never wanted them anyway. */
export class SourGrapes extends VineFilm {
  private home: Home = WIDE;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<SourGrapes> {
    const files = await vineFiles(at, ['crow']);
    const film = new SourGrapes(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: VineFiles, sounds: Sounds) {
    super(renderer, files, sounds, VIEWS[4], { yaw: [0.5, 1.0] });
    this.place();
  }

  protected sets(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    this.fox.stand(this.home.fox.x, 0, this.home.fox.z, this.home.yaw);
    this.instant(this.fox.sit());
  }

  protected override settle(): void {
    super.settle();
    this.fox.show({ smile: -0.1, cross: 0.85 });
    this.fox.wag(0.15);
  }

  protected does(id: string): Script | null {
    return id === 'fox' ? this.sulks() : id === 'grapes' ? this.sways() : id === 'crow' ? this.doubts() : null;
  }

  private get behind(): Vector3 { return this.grapes.middle; }
  /** His nose in the air, and his eyes shut. */
  private *hmph(volume = 0.9): Script {
    const { fox, sounds } = this;
    sounds('hmph', { volume });
    fox.watch(fox.place.clone().add(new Vector3(Math.sin(fox.way - 0.5) * 2, 1.9, Math.cos(fox.way - 0.5) * 2)));
    fox.show({ cross: 1, smile: 0, wide: -1.6 });
    yield* wait(0.95);
    fox.show({ wide: 0 });
  }

  /** He goes away. He really does. Only one more look. */
  private *sulks(): Script {
    const { fox, home, sounds } = this;
    const crow = this.crow!;
    yield* this.hmph();
    yield* fox.rise();
    fox.watch(home.off.clone().add(new Vector3(-2, 0.3, 0.3)));
    crow.watch(fox.nose);
    yield* during(fox.go([home.off], 0.9, { step: () => sounds('steps', { volume: 0.25 }) }), every(0.05, () => crow.watch(fox.nose)));
    yield* wait(0.35);
    // Is anybody looking?
    fox.show({ cross: 0.2, wide: 0.6 });
    fox.watch(this.eye);
    yield* wait(0.5);
    fox.watch(this.behind);
    this.sees(this.behind.lerp(fox.nose, 0.55), 40);
    yield* wait(0.9);
    fox.show({ smile: 0.6 });
    crow.tilt(1.2);
    sounds('tummy', { volume: 0.5 });
    yield* fox.rumbles(0.8);
    fox.watch(crow.beak);
    yield* wait(0.45);
    this.aim = null;
    yield* fox.go([home.fox], 1.0);
    yield* fox.turn(home.yaw);
    yield* fox.sit();
    yield* this.hmph(0.6);
    this.settle();
    yield* wait(0.2);
  }

  /** The wind goes through the vine. They look very round, and very purple. He does not look. Nearly not. */
  private *sways(): Script {
    const { fox, grapes, sounds } = this;
    sounds('breeze', { volume: 0.7 });
    sounds('grapes', { volume: 0.6 });
    this.swings(1.1);
    this.sees(grapes.middle.lerp(fox.nose, 0.4), 38);
    yield* wait(0.5);
    fox.show({ cross: 0.3, wide: 0.5 });
    fox.watch(grapes.middle);
    yield* during(wait(1.5), every(0.05, () => fox.watch(grapes.middle)), after(0.6, fox.chews(2)));
    this.crow!.watch(fox.nose);
    yield* this.hmph(0.7);
    this.aim = null;
    this.settle();
  }

  /** Really? */
  private *doubts(): Script {
    const { fox, sounds, perch, grapes } = this;
    const crow = this.crow!;
    const way = crow.way;
    this.sees(perch.clone().add(new Vector3(-0.22, 0.2, 0)), 33);
    crow.watch(fox.nose);
    for (const side of [1.3, -1.3]) { crow.tilt(side); yield* wait(0.45); }
    crow.tilt(0);
    yield* crow.caw(1, () => sounds('crow', { volume: 0.9 }));
    crow.watch(grapes.middle);
    yield* wait(0.45);
    crow.watch(fox.nose);
    crow.tilt(1.3);
    fox.watch(crow.beak);
    yield* wait(0.6);
    yield* all(this.hmph(0.8), crow.stretch());
    yield* crow.hop(perch.clone(), 0.03, way);
    this.aim = null;
    this.settle();
    yield* wait(0.2);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, fox, grapes, crow } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('crow', crow!.place, 0.36, 0.34), at('grapes', grapes.tip, grapes.long, 0.24), at('fox', fox.place, 0.62, 0.55)];
  }
}
