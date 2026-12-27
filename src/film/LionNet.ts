import { Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, wait, type Script } from '../core/script';
import { Net } from './Net';
import { PlainsFilm, plainsFiles, type PlainsFiles } from './PlainsFilm';
import { WATCHES } from './plains';
import type { Sounds } from './Shot';
import { spot } from './street';

const { min, sin } = Math;
interface Home { readonly lion: Vector3; readonly yaw: number; readonly mouse: Vector3; readonly way: number }
const WIDE: Home = { lion: spot(0.38, 3.20), yaw: -0.72, mouse: spot(-0.66, 2.20), way: 0.45 };
const TALL: Home = { lion: spot(0.16, 3.55), yaw: -0.55, mouse: spot(-0.34, 2.02), way: 0.35 };

/** The fourth page. Nobody is so strong that a net does not hold him. But nobody is so small that he has no teeth. */
export class LionNet extends PlainsFilm {
  private home: Home = WIDE;
  private readonly net = new Net();
  /** How many of its ropes the mouse has bitten through. After the third one the net is only a heap of string. */
  private bites = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<LionNet> {
    const files = await plainsFiles(at);
    const film = new LionNet(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: PlainsFiles, sounds: Sounds) {
    super(renderer, files, sounds, WATCHES[4], { yaw: [0.5, -2] });
    this.close(this.net.ropes, this.net.knots);
    this.place();
  }
  protected override get isLow(): boolean { return this.bites < 3; }
  protected override get post(): Vector3 { return this.isPortrait ? spot(-0.80, 2.85, 0) : super.post; }
  protected sets(): void {
    const { lion, yaw, mouse, way } = this.home = this.isPortrait ? TALL : WIDE;
    this.lion.stand(lion.x, 0, lion.z, yaw);
    this.lion.rests();
    this.mouse.stand(mouse, way);
    this.bites = 0;
    this.drops();
  }
  /** It falls on him before anybody looks, and has come to rest when the page is there. */
  private drops(): void {
    const { lion, net } = this;
    lion.watch(this.eye);
    for (let i = 0; i < 30; i += 1) lion.update(1 / 30, i / 30);
    net.under([...lion.lumps()]);
    net.hang(this.onward(lion.place, lion.way, 0.22), 1.15);
    for (let i = 0; i < 110; i += 1) net.update(1 / 60);
  }
  protected override settle(): void { super.settle(); if (this.bites < 3) this.lion.show({ smile: -0.3, wide: 0.5 }); else this.lion.show({ smile: 1.2 }); }
  protected does(id: string): Script | null { return id === 'lion' ? (this.bites < 3 ? this.pulls() : this.thanks()) : id === 'mouse' ? (this.bites < 3 ? this.nibbles() : this.climbs()) : id === 'meerkat' ? this.hurries() : null; }

  /** Help! He pulls and he shakes, and the net only gets tighter. */
  private *pulls(): Script {
    const { lion, net, sounds, mouse, meerkat } = this;
    this.sees(lion.brow.add(new Vector3(-0.05, -0.05, 0)), 34);
    sounds('lion-sad', { volume: 0.9 });
    for (const one of [mouse, meerkat]) one.watch(lion.brow);
    lion.show({ open: 0.6, wide: 0.8, smile: -0.4 });
    yield* during(lion.struggles(1.7), every(0.11, (i) => net.push(new Vector3(0.0035 * (i % 2 ? 1 : -1), 0.004, 0.0015))));
    lion.show({ open: 0 });
    yield* lion.lies(0.5);
    lion.watch(mouse.head);
    yield* wait(0.8);
    this.aim = null;
    this.settle();
  }

  /** Nibble, nibble, nibble. Snap! */
  private *nibbles(): Script {
    const { lion, net, mouse, meerkat, sounds, home } = this;
    const step = (): void => sounds('steps', { volume: 0.16 });
    this.bites += 1;
    const turn = this.bites;
    // Where the rope is nearest to him: at a paw, at a cheek, and at the other cheek.
    const want = lion.front.add(this.onward(new Vector3(), lion.way + Math.PI / 2, [-0.30, 0.05, 0.28][turn - 1]!)).setY(0.24);
    const knot = net.nearest(want);
    const at = net.where(knot);
    const stand = at.clone().lerp(home.mouse, min(1, 0.20 / at.distanceTo(home.mouse))).setY(0);
    this.sees(at.clone().setY(0.36), 28);
    lion.watch(mouse.head);
    meerkat.watch(mouse.head);
    yield* mouse.runs([stand], 1.3, { step });
    yield* mouse.turn(this.towards(stand, at), 0.2);
    mouse.watch(at);
    // It pulls the rope to its mouth, and then it works.
    mouse.hands(0.55, -0.85);
    yield* wait(0.2);
    const bite = every(0.02, () => { const p = mouse.mouth; net.hold(knot, p); });
    sounds('nibble', { volume: 1 });
    yield* during(all(mouse.chews(1.7), every_(0.16, 10, () => this.dust.throw(mouse.mouth, new Vector3(0, 0.25, 0.1), 3, 0.35, 0.006))), bite);
    net.hold(knot, null);
    sounds('pop', { volume: 0.8 });
    net.cut(knot);
    net.split([3, 10, 7][turn - 1]!, 13);
    net.push(new Vector3(0, 0.012, 0));
    mouse.hands(0, 0);
    if (turn === 3) yield* this.frees();
    else { lion.show({ smile: 0.4, wide: 0.8 }); yield* mouse.cheers(1, 0.10); yield* mouse.runs([home.mouse], 1.3, { step }); yield* mouse.turn(home.way, 0.2); }
    this.aim = null;
    this.settle();
  }

  /** Up he gets, and the net slides off him as if it had never been there. */
  private *frees(): Script {
    const { lion, net, mouse, meerkat, sounds, home } = this;
    for (let i = 0; i < net.across; i += 2) net.split(i, 13);
    this.aim = null;
    yield* all(
      mouse.runs([home.mouse], 1.6),
      after(0.35, during(lion.rise(), every(0.05, () => net.push(new Vector3(0, 0.001, 0))))),
    );
    sounds('lion', { volume: 0.8 });
    yield* all(lion.shake(0.9), mouse.cheers(3, 0.12), meerkat.cheers(3, 0.12), during(wait(0.9), every(0.06, () => net.push(new Vector3(0.004 * sin(performance.now()), 0.004, 0.004)))));
    lion.watch(mouse.head);
    yield* mouse.turn(home.way, 0.2);
    yield* wait(0.6);
  }

  /** Down with his great head, to somebody who is as large as his nose. */
  private *thanks(): Script {
    const { lion, mouse, meerkat, sounds } = this;
    lion.watch(mouse.head);
    mouse.watch(lion.brow);
    this.sees(mouse.head.lerp(lion.brow, 0.5), 36);
    yield* lion.bow(1.0);
    sounds('mouse', { volume: 0.8 });
    yield* all(mouse.nods(2), meerkat.cheers(2, 0.1));
    this.aim = null;
    this.settle();
  }
  private *climbs(): Script {
    const { lion, mouse, sounds } = this;
    sounds('mouse', { volume: 1 });
    lion.watch(mouse.head);
    yield* mouse.cheers(3, 0.14, () => sounds('steps', { volume: 0.2 }));
    sounds('lion-laugh', { volume: 0.7 });
    yield* lion.laughs(1.2);
    this.settle();
  }

  /** Hurry! */
  private *hurries(): Script {
    const { lion, mouse, meerkat, sounds } = this;
    sounds('meerkat', { volume: 0.9 });
    meerkat.watch(mouse.head);
    mouse.watch(meerkat.head);
    lion.watch(meerkat.head);
    yield* meerkat.cheers(2, 0.10);
    meerkat.watch(lion.brow);
    yield* meerkat.waves(3, 'R');
    mouse.watch(lion.brow);
    yield* wait(0.4);
    this.settle();
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    this.net.under([...this.lion.lumps()]);
    if (this.isBusy) this.net.wake();
    this.net.update(dt);
  }
  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, lion } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('mouse', this.mouse.place, 0.40, 0.32), at('meerkat', this.meerkat.place, 0.66, 0.30), at('lion', lion.place, this.bites < 3 ? 0.85 : 1.15, 1.3)];
  }
}
function* every_(seconds: number, times: number, run: () => void): Script { for (let i = 0; i < times; i += 1) { run(); yield* wait(seconds); } }
