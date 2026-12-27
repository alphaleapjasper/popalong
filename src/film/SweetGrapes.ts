import { Quaternion, Vector3, type WebGLRenderer } from 'three';
import type { PickTarget } from '../core/pick';
import { after, all, during, every, over, wait, type Script } from '../core/script';
import type { Sounds } from './Shot';
import { spot } from './street';
import { VineFilm, vineFiles, type VineFiles } from './VineFilm';
import { hook, onArm, VIEWS } from './vineyard';

const { PI, sin } = Math;
interface Home { readonly fox: Vector3; readonly yaw: number; readonly under: Vector3; readonly bee: Vector3; readonly away: Vector3 }
const WIDE: Home = { fox: spot(0.44, 1.66), yaw: -0.62, under: spot(0.75, 2.74), bee: spot(0.86, 1.55, 0.74), away: spot(2.6, 3.4) };
const TALL: Home = { fox: spot(0.24, 1.98), yaw: -0.55, under: spot(0.75, 2.74), bee: spot(-0.30, 1.35, 0.80), away: spot(1.9, 3.3) };
/** Where the squirrel sits on its branch. */
const SITS = 0.545;

/** The last page: but the grapes were sweet! Next time, Fox, ask a friend to help. */
export class SweetGrapes extends VineFilm {
  private home: Home = WIDE;
  /** Whoever has the bunch between his teeth. */
  private carried = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<SweetGrapes> {
    const files = await vineFiles(at, ['bee', 'crow', 'squirrel']);
    const film = new SweetGrapes(renderer, files, sounds);
    await film.warmUp([files.plate, files.water]);
    return film;
  }
  private constructor(renderer: WebGLRenderer, files: VineFiles, sounds: Sounds) {
    super(renderer, files, sounds, VIEWS[5], { yaw: [1.0, 0.5] });
    this.place();
  }

  protected sets(): void {
    this.home = this.isPortrait ? TALL : WIDE;
    const { fox, home, bee, squirrel } = this;
    this.carried = 0;
    this.hangs();
    fox.stand(home.fox.x, 0, home.fox.z, home.yaw);
    this.instant(fox.sit());
    squirrel!.stand(this.seat, this.towards(this.seat, this.eye) + 0.35);
    bee?.stand(home.bee, -0.8);
    if (bee) bee.haste = 0.6;
  }
  private hangs(): void {
    this.grapes.root.position.copy(hook(this.view_));
    this.grapes.root.quaternion.identity();
    this.grapes.whole();
  }

  protected override settle(): void {
    super.settle();
    this.fox.show({ smile: 1 });
    this.fox.wag(0.7);
  }

  private get seat(): Vector3 { return onArm(this.view_, SITS); }

  protected does(id: string): Script | null {
    return id === 'squirrel' ? this.gives() : id === 'fox' ? this.eats() : id === 'crow' ? this.shares() : id === 'bee' ? this.dances() : null;
  }

  /** Everybody looks at the bunch, or at the one who has it. */
  private stare(at: () => Vector3): Script {
    return every(0.04, () => { const a = at(); this.fox.watch(a); this.crow!.watch(a); });
  }

  /** It picks one, and throws it to somebody. */
  private *picks(to: () => Vector3, high = 0.10, seconds = 0.52, opens?: () => void): Script {
    const { grapes, sounds, loose } = this;
    const squirrel = this.squirrel!;
    const face = squirrel.way;
    yield* squirrel.turn(this.towards(squirrel.place, grapes.middle) - 0.25);
    const near = grapes.middle.lerp(squirrel.grip, 0.42);
    squirrel.watch(near);
    squirrel.holds(near, 0.010);
    yield* wait(0.28);
    grapes.loses();
    this.grapes.nudge(-0.35, 0.1, 0.5);
    sounds('grapes', { volume: 0.4 });
    loose.visible = true;
    const holds = (): Script => every(0.001, () => { loose.position.copy(squirrel.grip); });
    squirrel.holds(null);
    squirrel.watch(to());
    yield* during(squirrel.turn(face), holds());
    yield* during(wait(0.22), every(0.001, () => { loose.position.copy(squirrel.grip); }));
    opens?.();
    // Here you are!
    const out = squirrel.grip.add(to().sub(squirrel.place).setY(0).normalize().multiplyScalar(0.05)).add(new Vector3(0, 0.03, 0));
    squirrel.holds(out, 0.012);
    yield* during(wait(0.10), every(0.001, () => { loose.position.copy(squirrel.grip); }));
    yield* all(this.tosses(squirrel.grip, to, high, seconds), after(0.12, () => squirrel.holds(null)));
  }

  /** Mm! And one more. */
  private *eats(): Script {
    const { fox, sounds } = this;
    const squirrel = this.squirrel!;
    fox.watch(squirrel.grip);
    fox.tilt(0.8);
    fox.show({ wide: 0.7, smile: 1 });
    this.sees(fox.nose.lerp(squirrel.place, 0.5), 38);
    sounds('squirrel', { volume: 0.7 });
    yield* squirrel.flicks(2);
    for (let i = 0; i < 2; i += 1) {
      fox.tilt(0);
      yield* during(this.picks(() => fox.mouth, 0.09, 0.55, () => fox.show({ open: 1 })), this.stare(() => (this.loose.visible ? this.loose.position.clone() : squirrel.grip)));
      sounds('munch', { volume: 0.8 });
      fox.show({ wide: -1.2, smile: 1.2 });
      fox.watch(this.eye);
      fox.wag(1);
      yield* fox.chews(4);
    }
    this.aim = null;
    squirrel.watch(fox.nose);
    // That is a thank you.
    yield* fox.rise();
    fox.watch(squirrel.place);
    yield* fox.bow(0.6);
    yield* fox.sit();
    this.grapes.whole();
    this.settle();
    yield* wait(0.2);
  }

  /** Here you are! All of it, this time. */
  private *gives(): Script {
    const { fox, sounds, grapes, home } = this;
    const [squirrel, crow] = [this.squirrel!, this.crow!];
    const face = squirrel.way;
    sounds('squirrel', { volume: 0.9 });
    fox.watch(squirrel.place);
    this.sees(grapes.middle.lerp(fox.nose, 0.45), 40);
    yield* squirrel.flicks(3);
    yield* fox.rise();
    yield* all(this.gnaws(), during((function* (): Script { yield* fox.go([home.under], 1.0); yield* fox.turn(-PI / 2 + 0.35); })(), every(0.05, () => crow.watch(fox.nose))));
    fox.watch(grapes.middle);
    fox.show({ open: 0.9, wide: 0.9, smile: 1 });
    // Snap!
    sounds('pop', { volume: 0.7 });
    const from = grapes.root.position.clone();
    this.leaves.shed(from, 3);
    squirrel.holds(null);
    squirrel.show({ smile: 1 });
    const reach = from.y - fox.mouth.y;
    yield* during(over(Math.sqrt((2 * reach) / 9.81), (t) => { const m = fox.mouth; grapes.root.position.set(from.x + (m.x - from.x) * t, from.y + (m.y - from.y) * t * t, from.z + (m.z - from.z) * t); }, (t) => t), this.stare(() => grapes.middle));
    fox.show({ open: 0 });
    sounds('grapes', { volume: 0.9 });
    grapes.nudge(-1.8, 0.8, 1.5);
    this.carried = 1;
    fox.wag(1);
    fox.watch(this.eye);
    yield* wait(0.5);
    yield* all(fox.bow(0.35), after(0.1, () => sounds('cheer', { volume: 0.5 })), crow.stretch());
    // He shows it to everybody, and then he has something to do behind the vine.
    this.aim = null;
    yield* during(fox.go([spot(0.95, 2.35), home.away], 1.5), every(0.05, () => { crow.watch(fox.nose); squirrel.watch(fox.nose); fox.watch(home.away.clone().setY(0.5)); }));
    this.carried = 0;
    sounds('munch', { volume: 0.8 });
    this.sees(this.crow!.place.clone().lerp(squirrel.place, 0.45), this.isPortrait ? 26 : 25, 2.4);
    yield* all(squirrel.turn(face), this.nibbles());
    // There are always more of them.
    this.hangs();
    fox.show({ smile: 1.3 });
    this.aim = null;
    yield* fox.go([spot(0.95, 2.4), home.fox], 1.7);
    fox.watch(this.eye);
    yield* fox.turn(home.yaw);
    yield* fox.sit();
    yield* fox.chews(2);
    this.settle();
  }

  private *nibbles(): Script {
    const crow = this.crow!;
    crow.watch(this.eye);
    yield* wait(0.2);
    yield* crow.caw(1, () => this.sounds('crow', { volume: 0.6 }));
    yield* wait(0.3);
  }

  /** It holds on to the stalk, and bites it through. */
  private *gnaws(): Script {
    const { grapes, sounds } = this;
    const squirrel = this.squirrel!;
    yield* squirrel.turn(this.towards(squirrel.place, grapes.root.position) - 0.1);
    const stalk = grapes.root.position.clone().lerp(squirrel.place.clone().setY(grapes.root.position.y), 0.35).setY(squirrel.place.y + 0.245);
    squirrel.holds(stalk, 0.010);
    squirrel.watch(stalk);
    squirrel.bend(0.28);
    sounds('nibble', { volume: 0.8 });
    yield* during(squirrel.munch(1.7), every(0.12, (i) => { grapes.nudge(0.25 * (i % 2 ? 1 : -1), 0.1, 0.2); }));
    squirrel.bend(0);
  }

  /** Share? Of course. */
  private *shares(): Script {
    const { fox, sounds } = this;
    const [crow, squirrel] = [this.crow!, this.squirrel!];
    this.sees(crow.place.clone().add(new Vector3(0.1, 0.2, 0)).lerp(squirrel.place, 0.42), this.isPortrait ? 32 : 36);
    fox.watch(crow.beak);
    crow.watch(squirrel.place);
    crow.tilt(1);
    yield* crow.caw(2, () => sounds('crow', { volume: 0.8 }));
    crow.tilt(0);
    yield* during(this.picks(() => crow.beak, 0.14, 0.58, () => crow.opens(1)), every(0.04, () => { crow.watch(this.loose.visible ? this.loose.position : squirrel.place); fox.watch(squirrel.grip); }));
    crow.opens(0);
    sounds('munch', { volume: 0.6 });
    crow.watch(this.eye.clone().setY(4));
    yield* wait(0.5);
    crow.watch(this.eye);
    yield* crow.stretch();
    this.aim = null;
    this.grapes.whole();
    this.settle();
    yield* wait(0.2);
  }

  /** Round everybody, one after the other. */
  private *dances(): Script {
    const { fox, sounds, home, grapes } = this;
    const [bee, crow, squirrel] = [this.bee!, this.crow!, this.squirrel!];
    sounds('bee', { volume: 0.9 });
    const line = [...this.loop(grapes.middle.add(new Vector3(0, 0, 0.12)), 0.22, 0.08, 4, 0.8), squirrel.place.clone().add(new Vector3(0, 0.38, 0.14)), crow.place.clone().add(new Vector3(0, 0.46, 0.10)), crow.place.clone().add(new Vector3(0.28, 0.24, 0.22)), fox.nose.add(new Vector3(-0.2, 0.05, 0.2)), fox.nose.add(new Vector3(0.05, 0.26, 0.05))];
    yield* during(all(bee.fly(line, 1.45, 0), after(2.0, () => sounds('bee', { volume: 0.6 }))), every(0.04, () => { for (const who of [fox, crow, squirrel]) who.watch(bee.place); }));
    fox.show({ smile: 1.2, wide: 0.4 });
    fox.wag(1);
    yield* during(bee.fly([home.bee], 1.1, 0, -0.8), every(0.04, () => fox.watch(bee.place)));
    this.settle();
    yield* wait(0.2);
  }

  protected override live(dt: number, time: number): void {
    super.live(dt, time);
    if (!this.carried) return;
    // It hangs from his mouth, and turns with him.
    this.grapes.root.position.copy(this.fox.mouth).add(new Vector3(sin(this.fox.way) * 0.02, 0.01, Math.cos(this.fox.way) * 0.02));
    this.grapes.root.quaternion.copy(new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), this.fox.way));
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { camera, fox, crow, squirrel, bee } = this;
    const at = (id: string, low: Vector3, tall: number, wide: number): PickTarget => this.box(id, low, tall, wide, camera, width, height);
    return [at('bee', bee!.place.clone().setY(bee!.place.y - 0.07), 0.14, 0.16), at('squirrel', squirrel!.place, 0.32, 0.26), at('crow', crow!.place, 0.36, 0.34), at('fox', fox.place, 0.62, 0.55)];
  }
}
