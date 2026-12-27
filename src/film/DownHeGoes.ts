import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import type { Sounds } from './Shot';
import { spot } from './street';
import { VineFilm, vineFiles, type VineFiles } from './VineFilm';
import { VIEWS } from './vineyard';

const { PI } = Math;
/** Where he sits and waits, where his run begins, where he takes off, and where he comes down. */
interface Home { readonly fox: Vector3; readonly yaw: number; readonly begin: Vector3; readonly off: Vector3; readonly down: Vector3; readonly grape: Vector3 }
const WIDE: Home = { fox: spot(-0.46, 1.66), yaw: 0.70, begin: spot(-1.40, 2.62), off: spot(-0.36, 2.56), down: spot(0.06, 2.50), grape: spot(0.46, 1.86) };
const TALL: Home = { fox: spot(-0.22, 2.05), yaw: 0.62, begin: spot(-0.84, 2.80), off: spot(-0.32, 2.64), down: spot(0.02, 2.54), grape: spot(0.30, 1.9) };

/** The third page: Fox runs and jumps. Boing! Oh no, down he goes. Bump! */
export class DownHeGoes extends VineFilm {
  private home: Home = WIDE;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<DownHeGoes> {
    const files = await vineFiles(at, ['crow']);
    const film = new DownHeGoes(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: VineFiles, sounds: Sounds) {
    super(renderer, files, sounds, VIEWS[3], { yaw: [0.5, 1.5] });
    this.place();
  }

  protected sets(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    this.fox.stand(this.home.fox.x, 0, this.home.fox.z, this.home.yaw);
  }

  protected does(id: string): Script | null {
    return id === 'fox' ? this.tries() : id === 'grapes' ? this.misses() : id === 'crow' ? this.laughs() : null;
  }

  /** A long run, a great leap, and then his belly. The crow has not laughed so much for a week. */
  private *tries(): Script {
    const { fox, sounds, grapes, home } = this;
    const crow = this.crow!;
    const both = every(0.04, () => crow.watch(fox.nose));
    fox.watch(grapes.middle);
    fox.show({ cross: 0.4, smile: 0 });
    yield* during(fox.go([home.begin], 1.8), both);
    fox.watch(grapes.middle);
    yield* fox.turn(PI / 2 + 0.05);
    this.sees(grapes.middle.lerp(home.down.clone().setY(0.2), 0.55), this.isPortrait ? 42 : 42);
    // He gets ready: his back legs want to go already.
    yield* fox.bow(0.45);
    fox.wag(0.6);
    yield* during(fox.go([home.off], 3.4, { stops: false, step: (at) => { sounds('steps', { volume: 0.3 }); this.dust.throw(at.clone().setY(0.01), new Vector3(-0.5, 0.5, 0), 5, 0.3, 0.02); } }), every(0.04, () => crow.watch(fox.nose)));
    sounds('jump', { volume: 0.9 });
    sounds('boing', { volume: 0.5 });
    yield* during(this.soars(), every(0.04, () => crow.watch(fox.nose)));
    // Bump!
    sounds('bump', { volume: 1 });
    this.shake = 0.5;
    this.dust.ring(fox.place.clone().setY(0.01), 0.9, 26);
    this.leaves.shed(grapes.root.position.clone(), 6);
    fox.show({ wide: 1, smile: 0, open: 0.3 });
    fox.wag(0);
    yield* all(fox.flops(0.16), after(0.1, () => { this.shake = 0; }));
    fox.show({ wide: -0.6, open: 0, cross: 0.6 });
    fox.watch(this.eye);
    this.sees(fox.nose.add(new Vector3(0.05, 0.06, 0)), this.isPortrait ? 34 : 31, 1.3, 0.003);
    // All of it goes round and round.
    yield* all(crow.laugh(6, (i) => { if (i % 4 === 0) sounds('crow', { volume: 0.7 }); }), this.dizzy());
    crow.watch(fox.nose);
    yield* fox.getsUp();
    yield* fox.shake(0.7);
    fox.show({ smile: 0, wide: 0, cross: 0.3 });
    this.aim = null;
    yield* during(fox.go([home.fox], 1.3), every(0.04, () => crow.watch(fox.nose)));
    fox.watch(this.eye);
    yield* fox.turn(home.yaw);
    this.settle();
  }

  private *dizzy(): Script {
    const { fox } = this;
    for (let i = 0; i < 4; i += 1) {
      fox.tilt(i % 2 ? -1.1 : 1.1);
      fox.watch(this.eye.clone().add(new Vector3(i % 2 ? 0.7 : -0.7, 0.5, 0)));
      yield* wait(0.36);
    }
    fox.tilt(0);
    fox.watch(this.eye);
  }

  private *soars(): Script {
    const { fox, home, grapes } = this;
    const [from, to] = [fox.place.clone(), home.down];
    fox.show({ open: 1, cross: 0 });
    fox.watch(grapes.middle);
    yield* during(fox.flight(from, to, 0.46), after(0.36, () => { fox.show({ open: 0 }); this.grapes.nudge(0.9, 0.3, 0.8); this.sounds('grapes', { volume: 0.3 }); }));
  }

  /** One comes down by itself, and it lands on his head. The crow finds that it is a very good grape. */
  private *misses(): Script {
    const { fox, sounds, grapes, home, loose, perch } = this;
    const crow = this.crow!;
    sounds('grapes', { volume: 0.9 });
    this.swings(1.4);
    fox.watch(grapes.middle);
    fox.show({ wide: 0.7, smile: 0.6 });
    yield* wait(0.7);
    const from = grapes.loses();
    this.sees(home.grape.clone().setY(0.42), this.isPortrait ? 44 : 38);
    yield* during(this.drops(home.grape, from, () => sounds('pop', { volume: 0.5 })), every(0.03, () => { fox.watch(loose.position); crow.watch(loose.position); }));
    crow.watch(home.grape);
    const way = this.towards(perch, home.grape);
    const beside = home.grape.clone().add(new Vector3(0.115, 0, -0.10));
    yield* crow.hop(beside, 0.10, this.towards(beside, home.grape));
    sounds('steps', { volume: 0.3 });
    yield* during(crow.pecks(1), after(0.24, () => { sounds('munch', { volume: 0.5 }); loose.visible = false; }), every(0.04, () => fox.watch(crow.place)));
    // Down it goes.
    crow.watch(this.eye.clone().setY(3));
    fox.show({ wide: 0.3, smile: 0, open: 0.4 });
    yield* wait(0.45);
    crow.watch(this.eye);
    this.aim = null;
    sounds('whoosh', { volume: 0.3 });
    yield* crow.hop(perch, 0.16, way * 0 + this.towards(perch, this.eye) - 0.55);
    sounds('crow', { volume: 0.6 });
    yield* crow.caw(1);
    grapes.whole();
    this.settle();
  }

  /** Ha ha! */
  private *laughs(): Script {
    const { fox, sounds, perch } = this;
    const crow = this.crow!;
    this.sees(perch.clone().add(new Vector3(-0.2, 0.2, 0)), 31);
    crow.watch(fox.nose);
    fox.watch(crow.beak);
    yield* wait(0.2);
    yield* during(crow.laugh(8, (i) => { if (i % 4 === 0) sounds('crow', { volume: 0.9 }); }), after(0.5, () => { fox.show({ cross: 1, smile: 0 }); }));
    yield* crow.stretch();
    fox.watch(this.eye);
    yield* wait(0.5);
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
