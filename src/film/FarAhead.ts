import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { Dandelion } from './Dandelion';
import { RaceFilm, raceFiles, type RaceFiles } from './RaceFilm';
import { along, onward, STAGES, STONES } from './racetrack';
import type { Sounds } from './Shot';
import { spot } from './street';

const HERE = STAGES[2];
/** How far along the path they are, and how far to its left. */
interface Home { readonly hare: readonly [number, number]; readonly slow: readonly [number, number] }
const WIDE: Home = { hare: [3.6, -0.30], slow: [1.55, -0.50] };
const TALL: Home = { hare: [4.3, -0.15], slow: [2.05, -0.52] };
/** They look a little to the side, so that one sees who they are. */
const ASIDE = -0.70;

/** The second page. Zoom, and there is only dust. Step, step, step. */
export class FarAhead extends RaceFilm {
  private home: Home = WIDE;
  private readonly flower = new Dandelion();

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<FarAhead> {
    const files = await raceFiles(at, ['hedgehog']);
    const film = new FarAhead(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: RaceFiles, sounds: Sounds) {
    super(renderer, files, sounds, HERE);
    this.close(this.flower.root);
    this.place();
  }
  /** Where the tortoise goes, and what grows there. */
  private get by(): Vector3 { const { slow: [far, left] } = this.home; return this.to(far, left).add(this.side(0.32)); }
  private get ate(): Vector3 { const { slow: [far, left] } = this.home; return this.to(far, left).add(this.side(0.32 + 0.50)); }
  private side(much: number): Vector3 { const way = onward(HERE, this.home.slow[0]) + ASIDE; return new Vector3(Math.sin(way), 0, Math.cos(way)).multiplyScalar(much); }
  private to(far: number, left: number): Vector3 { return along(HERE, far, left, 0); }

  protected sets(): void {
    const { hare, slow } = this.home = this.isPortrait ? TALL : WIDE;
    const at = this.to(...hare);
    this.hare.stand(at.x, 0, at.z, onward(HERE, hare[0]) + ASIDE);
    this.tortoise!.stand(this.to(...slow), onward(HERE, slow[0]) + ASIDE);
    const seat = this.isPortrait ? spot(0.34, 1.62, 0.006) : STONES[2].clone();
    this.hedgehog!.stand(seat, this.towards(seat, this.eye) - 0.55);
    this.flower.root.position.copy(this.ate);
  }
  protected does(id: string): Script | null { return id === 'hare' ? this.zooms() : id === 'tortoise' ? this.steps() : id === 'hedgehog' ? this.cheers() : null; }

  /** Away, all the way round, and past again. There is nobody who is as fast as he is, and he wants everybody to see it. */
  private *zooms(): Script {
    const { hare, sounds, home } = this;
    const [slow, small] = [this.tortoise!, this.hedgehog!];
    const step = (at: Vector3): void => { sounds('steps', { volume: 0.18 }); this.kicks(at, hare.way); };
    const looks = every(0.05, () => { slow.watch(hare.nose); small.watch(hare.nose); });
    hare.watch(this.to(14, 0).setY(0.4));
    sounds('zoom', { volume: 0.8 });
    yield* hare.bow(0.35);
    this.dust.ring(hare.place.clone().setY(0.01), 0.6, 9);
    yield* during(hare.go([this.to(7, 0), this.to(11, 0.1), this.to(17, 0)], 6.4, { stops: false, step }), looks);
    hare.stand(0, -30, 0, 0);
    small.tilt(0.7);
    slow.tilt(-0.5);
    yield* wait(0.5);
    this.settle();
    const from = this.to(-2.4, 0.30);
    hare.stand(from.x, 0, from.z, onward(HERE, -2.4));
    sounds('whoosh', { volume: 0.7 });
    // Past the tortoise, so close that it draws in its head.
    yield* all(
      during(hare.go([this.to(-0.4, 0.34), this.to(1.4, 0.36), this.to(3.0, 0.30), this.to(...home.hare)], 5.4, { starts: false, step }), every(0.05, () => { slow.watch(hare.nose); small.watch(hare.nose); })),
      after(0.45, slow.hides(0.35)),
      after(0.55, small.waves(3)),
    );
    this.dust.ring(hare.place.clone().setY(0.01), 0.5, 10);
    yield* hare.turn(onward(HERE, home.hare[0]) + ASIDE);
    hare.watch(this.eye);
    yield* hare.sit();
    hare.show({ smile: 1.3 });
    yield* wait(0.7);
    yield* hare.rise();
    this.settle();
  }

  /** Step, step, step. Oh, a dandelion! Back again. A race makes one hungry. */
  private *steps(): Script {
    const { sounds, flower, home: { slow: [far, left] } } = this;
    const slow = this.tortoise!;
    const step = (at: Vector3): void => { sounds('steps', { volume: 0.55 }); this.dust.throw(at.clone().setY(0.006), new Vector3(0, 0.18, 0), 2, 0.12, 0.010); };
    this.sees(slow.place.clone().lerp(flower.top, 0.5).add(new Vector3(0, 0.16, 0)), 30);
    slow.watch(this.to(far + 5, 0).setY(0.3));
    this.hedgehog!.watch(slow.head);
    yield* slow.walks([this.by], 0.24, step);
    slow.watch(flower.top);
    slow.tilt(0.6);
    slow.show({ glad: 1, smile: 1.2 });
    yield* wait(0.5);
    slow.tilt(0);
    slow.stretch(0.6);
    slow.bend(1);
    yield* wait(0.45);
    slow.show({ open: 1 });
    yield* wait(0.35);
    sounds('munch', { volume: 0.8 });
    flower.eaten();
    slow.show({ open: 0 });
    slow.stretch(0.2);
    slow.bend(0);
    slow.watch(this.eye);
    yield* slow.says(1.5);
    yield* all(slow.walks([this.to(far, left)], 0.26, step, true), flower.grows(1.4));
    this.aim = null;
    this.settle();
  }

  /** Hooray for the tortoise, and hooray for the hare. */
  private *cheers(): Script {
    const { sounds } = this;
    const [slow, small] = [this.tortoise!, this.hedgehog!];
    sounds('cheer', { volume: 0.7 });
    small.show({ smile: 1.2, open: 0.6 });
    slow.watch(small.head);
    this.hare.watch(small.head);
    yield* small.cheers(3, 0.11, () => sounds('steps', { volume: 0.25 }));
    small.watch(slow.head);
    yield* all(small.waves(3), after(0.3, slow.cheers(2)));
    this.settle();
  }

  protected override live(dt: number, time: number): void { super.live(dt, time); this.flower.update(dt, time); }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, hare } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('hedgehog', this.hedgehog!.place, 0.36, 0.34), at('tortoise', this.tortoise!.place, 0.45, 0.72), at('hare', hare.place, 0.86, 0.66)];
  }
}
