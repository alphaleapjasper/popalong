import { CatmullRomCurve3, CubicBezierCurve3, Group, Mesh, Vector3 } from 'three';
import type { AudioEngine } from '../audio/AudioEngine';
import type { Pace } from '../core/gaits';
import type { ClipName } from '../core/motion';
import { MOVE_SECONDS } from '../core/moves';
import { all, curves, over, wait, type Curve, type Script } from '../core/script';
import { factsOf } from '../data/toys';
import type { Actor, Part } from './Actor';
import type { Jet } from './Jet';
import { speedFor, type Sparkle, type Sparkles, type Throw } from './Sparkles';
import type { Stage } from './Stage';
import { IDLE, Toy } from './Toy';
import type { World } from './World';

const RADIANS = Math.PI / 180;
/** Little eyes need time to follow. */
const PACE = 0.86;
const { sin, cos, PI, abs, atan2, asin, hypot, min, max } = Math;

/** Degrees about each axis: nodding, turning, tipping. */
export type Turn = readonly [x: number, y: number, z: number];

/** What a character does when it is tapped. */
export interface Act {
  /** Everybody else who is needed. If one of them is busy, the act has to wait. */
  readonly with?: readonly string[];
  readonly script: (c: Cast) => Script;
}

interface Step {
  /** Length of one step, in world units. */
  readonly long: number;
  readonly lift: number;
  readonly roll: number;
  readonly pitch: number;
  /** How much it flattens each time it lands. */
  readonly give: number;
}

/** Ways to get about on the ground. */
const GAITS = {
  step: { long: 0.34, lift: 0.02, roll: 0.045, pitch: 0, give: 0 },
  waddle: { long: 0.26, lift: 0.025, roll: 0.16, pitch: 0, give: 0.02 },
  trot: { long: 0.4, lift: 0.06, roll: 0.02, pitch: 0.05, give: 0.03 },
  gallop: { long: 0.8, lift: 0.16, roll: 0, pitch: 0.17, give: 0.05 },
  hop: { long: 0.46, lift: 0.26, roll: 0, pitch: 0.08, give: 0.13 },
  /** The way a real rabbit goes: low and long, off both hind feet at once. */
  lope: { long: 0.5, lift: 0.15, roll: 0, pitch: 0, give: 0.03 },
  stomp: { long: 0.52, lift: 0.08, roll: 0.08, pitch: 0, give: 0.07 },
  sneak: { long: 0.3, lift: 0.015, roll: 0.03, pitch: 0, give: 0 },
  scuttle: { long: 0.16, lift: 0.03, roll: 0.05, pitch: 0, give: 0 },
  crawl: { long: 0.3, lift: 0, roll: 0, pitch: 0, give: 0.12 },
  roll: { long: 0.5, lift: 0.008, roll: 0.006, pitch: 0.008, give: 0 },
  glide: { long: 1, lift: 0, roll: 0, pitch: 0, give: 0 },
} as const satisfies Record<string, Step>;
export type Gait = keyof typeof GAITS;

export interface Going {
  readonly gait?: Gait;
  /** World units a second. */
  readonly speed?: number;
  /** Faces the way it is going, unless this is false. */
  readonly faces?: boolean;
  readonly backwards?: boolean;
  readonly curve?: Curve;
}

export interface Flying {
  /** Which end goes first: the nose, like a bird, or the head, like a rocket. */
  readonly lead?: 'nose' | 'head' | 'none';
  /** How much it leans into its turns. */
  readonly bank?: number;
  readonly curve?: Curve;
  /** Called every frame, for smoke and sparkles. */
  readonly along?: (t: number, dt: number) => void;
}

/** How much of the bobbing, the rocking and the leaping each kind of body keeps. */
const TOY = { lift: 1, rock: 1, leap: 1 };
const PERSON = { lift: 0, rock: 0.25, leap: 0.34 };
const BEAST = { lift: 0.4, rock: 0.45, leap: 0.7 };
/** Real legs do all of that by themselves. */
const LEGS = { lift: 0, rock: 0, leap: 0.7 };
const WALKER = { lift: 0, rock: 0, leap: 0.34 };
/** What each way of going asks of real legs, and how low it keeps the body. */
const ASKS: Readonly<Partial<Record<Gait, { readonly pace: Pace | null; readonly crouch?: number }>>> = {
  waddle: { pace: 'walk' }, trot: { pace: 'trot' }, gallop: { pace: 'gallop' }, hop: { pace: 'trot' }, lope: { pace: 'gallop' }, stomp: { pace: 'walk' }, sneak: { pace: 'walk', crouch: 0.5 }, crawl: { pace: 'walk', crouch: 0.85 },
};
/** What only makes sense in a paper world. */
const PAPER: ReadonlySet<Sparkle> = new Set<Sparkle>(['star', 'heart', 'note', 'zed', 'paper']);

const swung = (from: number, to: number, share: number): number => from + atan2(sin(to - from), cos(to - from)) * share;

/** Somebody in a scene, and everything they can be told to do. */
export class Player {
  readonly part: Part;
  readonly toy: Toy;

  constructor(readonly actor: Actor, private readonly c: Cast) {
    this.part = actor.perform();
    this.toy = actor.toy;
  }

  get id(): string {
    return this.actor.def.id;
  }

  get tall(): number {
    return this.actor.fit.height;
  }

  get wide(): number {
    return this.actor.fit.width;
  }

  /** People and animals made from real ones move like them: no hopping along, no rocking from side to side, no somersaults. */
  private get calm(): { readonly lift: number; readonly rock: number; readonly leap: number } {
    if (this.toy.legs) return this.toy.has('folk') ? WALKER : LEGS;
    if (!this.actor.isReal) return TOY;
    return this.toy.has('folk') ? PERSON : BEAST;
  }

  /** Where their feet belong. */
  get home(): Vector3 {
    const { home, lift } = this.actor;
    return new Vector3(home.x, home.y + lift, home.z);
  }

  /** Where their feet are. */
  get feet(): Vector3 {
    return this.home.add(this.part.offset);
  }

  put(at: Vector3): void {
    this.part.offset.copy(at).sub(this.home);
  }

  /** A point on them, as shares of their height: up, towards where they face, and to their left. */
  at(up = 0.5, ahead = 0, left = 0): Vector3 {
    const { heading } = this.part;
    const { tall } = this;
    return this.feet.add(new Vector3((sin(heading) * ahead + cos(heading) * left) * tall, up * tall, (cos(heading) * ahead - sin(heading) * left) * tall));
  }

  /** Where one of their parts is. `on` is a point on it, measured on the model as it was sculpted. */
  spotOf(part: string, on?: Turn): Vector3 {
    const found = this.toy.whereIs(part, on && new Vector3(...on));
    return found ? this.c.world.toPage(found) : this.at(0.5);
  }

  // --- how they stand ---------------------------------------------------------------------------

  pose(pose: 'a' | 'b'): void {
    this.toy.strike(pose);
  }

  /** Stands like this from now on, even when the scene is over. */
  keep(pose: 'a' | 'b'): void {
    this.actor.settle(pose);
  }

  /** Their legs stay still while they move. For riding, falling and being carried. */
  still(): void {
    this.part.walks = false;
  }

  look(at: Vector3 | null): void {
    this.actor.lookAt(at);
  }

  /** Sits or lies down again, as it was before it got up. */
  *settle(seconds = 0.9): Script {
    const { part, toy } = this;
    if (!toy.carriage || !part.walks) return;
    part.isUp = false;
    yield* over(seconds, () => undefined);
  }

  /** Gets up, if it was sitting or lying down. */
  *rise(): Script {
    const { toy, part } = this;
    if (!toy.carriage || toy.carriage.up > 0.9) return;
    part.isUp = true;
    yield* wait(0.34);
  }

  *turn(degrees: number, seconds = 0.4): Script {
    const from = this.part.heading;
    const to = degrees * RADIANS;
    const { legs } = this.toy;
    if (legs && this.part.walks) {
      const far = abs(atan2(sin(to - from), cos(to - from)));
      // Four feet have to come round with it. The bigger they are, the longer that takes.
      if (far > 0.35) yield* this.rise();
      seconds = max(seconds, far * legs.unhurried);
    }
    yield* over(seconds, (t) => (this.part.heading = swung(from, to, t)));
  }

  /** All the way round, on the spot. */
  *twirl(rounds = 1, seconds = 0.8): Script {
    const from = this.part.heading;
    yield* over(seconds, (t) => (this.part.heading = from + rounds * PI * 2 * t));
    this.part.heading = from;
  }

  *face(at: Vector3 | Player, seconds = 0.35): Script {
    const to = at instanceof Player ? at.feet : at;
    const from = this.feet;
    yield* this.turn(atan2(to.x - from.x, to.z - from.z) / RADIANS, seconds);
  }

  *front(seconds = 0.35): Script {
    yield* this.turn(this.actor.yaw / RADIANS, seconds);
  }

  // --- parts of the body --------------------------------------------------------------------------

  /** Bends a part this far from its usual place, in degrees. */
  *bend(part: string, to: Turn, seconds = 0.35, curve: Curve = curves.smooth): Script {
    const limb = this.toy.limb(part);
    const from = limb.turn.clone();
    const goal = new Vector3(...to).multiplyScalar(RADIANS);
    yield* over(seconds, (t) => limb.turn.lerpVectors(from, goal, t), curve);
  }

  /** Slides a part, in the model's own units. */
  *slide(part: string, to: Turn, seconds = 0.35, curve: Curve = curves.smooth): Script {
    const limb = this.toy.limb(part);
    const from = limb.shift.clone();
    const goal = new Vector3(...to);
    yield* over(seconds, (t) => limb.shift.lerpVectors(from, goal, t), curve);
  }

  *stretch(part: string, to: Turn | number, seconds = 0.35, curve: Curve = curves.smooth): Script {
    const limb = this.toy.limb(part);
    const from = limb.size.clone();
    const goal = typeof to === 'number' ? new Vector3(to, to, to) : new Vector3(...to);
    yield* over(seconds, (t) => limb.size.lerpVectors(from, goal, t), curve);
  }

  hide(part: string): void {
    this.toy.limb(part).size.setScalar(0);
  }

  show(part: string): void {
    this.toy.limb(part).size.setScalar(1);
  }

  /** Swings a part to and fro, and leaves it as it was. */
  *swing(part: string, by: Turn, beats: number, seconds: number): Script {
    const limb = this.toy.limb(part);
    const from = limb.turn.clone();
    const way = new Vector3(...by).multiplyScalar(RADIANS);
    yield* over(seconds, (t) => limb.turn.copy(from).addScaledVector(way, sin(t * beats * PI * 2) * min(1, t * 6, (1 - t) * 6)), curves.even);
    limb.turn.copy(from);
  }

  *relax(seconds = 0.35): Script {
    const now = [...this.toy.limbs.values()].map((limb) => ({ limb, turn: limb.turn.clone(), shift: limb.shift.clone(), size: limb.size.clone() }));
    yield* over(seconds, (t) => {
      for (const { limb, turn, shift, size } of now) {
        limb.turn.copy(turn).multiplyScalar(1 - t);
        limb.shift.copy(shift).multiplyScalar(1 - t);
        limb.size.copy(size).lerp(new Vector3(1, 1, 1), t);
      }
    });
  }

  /** Points a part at something in the page, for as long as the scene lasts. `axis` is the way it points at rest. */
  aim(part: string, at: Vector3, axis: Turn = [0, 0, 1]): { weight: number; readonly at: Vector3 } {
    const aim = this.toy.aims.get(part) ?? { axis: new Vector3(...axis).normalize(), at: new Vector3(), weight: 0 };
    aim.at.copy(this.c.world.toRoom(at));
    this.toy.aims.set(part, aim);
    return aim;
  }

  *nod(count = 2, seconds = 0.6, deep = 22): Script {
    yield* this.swing('head', [deep, 0, 0], count, seconds);
  }

  *shakeHead(count = 2, seconds = 0.7): Script {
    yield* this.swing('head', [0, 32, 0], count, seconds);
  }

  /** Does what a real person did, with whichever hand is free. Says whether there was one. */
  *gesture(name: ClipName, seconds = 9): Generator<void, boolean, number> {
    const { person } = this.toy;
    if (!person || !this.part.walks) return false;
    const free = (['R', 'L'] as const).find((side) => person.isFree(side));
    if (!free) return false;
    yield* wait(min(seconds, person.play(name, 0.05, free === 'L') - 0.3));
    person.rest();
    yield* wait(0.25);
    return true;
  }

  /** Waves hello with an arm or a wing. */
  *wave(seconds = 1.1, arm = this.toy.hasPart('armL') ? 'armL' : 'wingL'): Script {
    if (yield* this.gesture('wave', seconds + 1.2)) return;
    if (this.toy.carriage && arm.startsWith('arm')) return yield* this.paw(seconds);
    const way = arm.endsWith('R') ? -1 : 1;
    yield* this.bend(arm, [0, 0, 118 * way], 0.32);
    yield* this.swing(arm, [0, 0, 20], 2.5, seconds);
    yield* this.bend(arm, [0, 0, 0], 0.25);
  }

  /** An animal says hello by lifting a paw and pawing the air. */
  private *paw(seconds: number): Script {
    const raise = this.toy.carriage?.up ?? 1 ? -34 : -52;
    yield* all(this.bend('armR', [raise, 0, 0], 0.3), this.bend('elbowR', [-24, 0, 0], 0.3), this.bend('head', [-6, 0, 6], 0.3));
    yield* all(this.swing('armR', [13, 0, 0], 2, seconds), this.swing('wristR', [22, 0, 0], 2, seconds));
    yield* all(this.bend('armR', [0, 0, 0], 0.3), this.bend('elbowR', [0, 0, 0], 0.3), this.bend('head', [0, 0, 0], 0.3));
  }

  /** Both arms up in the air, bouncing. */
  *cheer(count = 3, high = 0.28): Script {
    if (yield* this.gesture('cheer', 0.9 + count * 0.5)) return;
    if (this.toy.carriage) return yield* all(this.bounce(min(2, count), high), this.swing('head', [-10, 0, 0], count, 0.9));
    const up = all(this.bend('armL', [0, 0, 125], 0.2), this.bend('armR', [0, 0, -125], 0.2));
    yield* all(up, this.bounce(count, high));
    yield* all(this.bend('armL', [0, 0, 0], 0.25), this.bend('armR', [0, 0, 0], 0.25));
  }

  /** Eats, or pecks: the head goes down and comes up again. */
  *munch(bites = 3, deep = 48, seconds = 0.32): Script {
    for (let i = 0; i < bites; i += 1) {
      yield* this.bend('head', [deep, 0, 0], seconds * 0.5, curves.in);
      yield* this.bend('head', [deep * 0.35, 0, 0], seconds * 0.5, curves.out);
    }
    yield* this.bend('head', [0, 0, 0], 0.2);
  }

  // --- the whole body -------------------------------------------------------------------------------

  /** Flattens, and wobbles back into shape. */
  *squish(amount = 0.2, seconds = 0.45): Script {
    yield* over(seconds, (t) => (this.part.squash = amount * cos(t * PI * 3) * (1 - t) ** 2 * (t < 0.06 ? t / 0.06 : 1)), curves.even);
    this.part.squash = 0;
  }

  *swell(to: number, seconds = 0.4, curve: Curve = curves.smooth): Script {
    const from = this.part.size;
    yield* over(seconds, (t) => (this.part.size = from + (to - from) * t), curve);
  }

  *lean(pitch: number, roll: number, seconds = 0.35, curve: Curve = curves.smooth): Script {
    const from = [this.part.pitch, this.part.roll] as const;
    yield* over(seconds, (t) => {
      this.part.pitch = from[0] + (pitch * RADIANS - from[0]) * t;
      this.part.roll = from[1] + (roll * RADIANS - from[1]) * t;
    }, curve);
  }

  *shiver(seconds = 0.6, power = 1): Script {
    const { x } = this.part.offset;
    yield* over(seconds, (t) => {
      this.part.offset.x = x + sin(t * seconds * 70) * 0.014 * power * sin(t * PI);
      this.part.roll = sin(t * seconds * 62) * 0.03 * power * sin(t * PI);
    }, curves.even);
    this.part.offset.x = x;
    this.part.roll = 0;
  }

  /** Rolls over the ground, like a ball. Goes round as often as its size asks for, or `turns` times. */
  *tumble(to: Vector3, { turns, speed = 1.6, high = 0.06 }: { turns?: number; speed?: number; high?: number } = {}): Script {
    const { part, actor } = this;
    const from = this.feet;
    const far = hypot(to.x - from.x, to.z - from.z);
    // What is round goes over as much ground as there is all the way round it, and not an inch more.
    // A ball stays however it ends up. Anybody else has to finish the right way up.
    const isBall = actor.def.art === 'ball';
    const exact = far / (this.tall * PI);
    const round = isBall ? exact : turns ?? max(1, Math.round(exact));
    const way = Math.sign(to.x - from.x) || 1;
    part.pivot = 0.5;
    part.walks = false;
    const clear = [from.y - actor.groundAt(from.x, from.z), to.y - actor.groundAt(to.x, to.z)] as const;
    yield* over(max(0.5, far / (speed * PACE)), (t) => {
      const at = new Vector3().lerpVectors(from, to, t);
      at.y = actor.groundAt(at.x, at.z) + clear[0] + (clear[1] - clear[0]) * t + abs(sin(t * round * PI * 2)) * high * this.tall * (isBall ? (1 - t) ** 1.5 : 1);
      this.put(at);
      part.roll = -way * round * PI * 2 * t;
      // It hops lower and lower, and rolls until the ground has slowed it down.
    }, isBall ? (t) => 1 - (1 - t) ** 1.8 : curves.smooth);
    if (isBall) actor.lie(-way * round * PI * 2);
    part.roll = part.pivot = 0;
    part.walks = true;
  }

  /** Sways from side to side, dancing. */
  *dance(beats = 4, seconds = 2, wide = 11): Script {
    yield* over(seconds, (t) => {
      const beat = t * beats * PI;
      const near = min(1, t * 8, (1 - t) * 8);
      this.part.roll = sin(beat) * wide * RADIANS * near * this.calm.rock;
      this.part.offset.y = max(this.part.offset.y * 0, abs(sin(beat)) * 0.07 * near * this.calm.lift);
      this.part.squash = cos(beat * 2) * 0.05 * near;
    }, curves.even);
    this.part.roll = this.part.squash = 0;
  }

  *bounce(count = 2, high = 0.3, seconds = 0.42): Script {
    // A bus does not hop for joy. It rocks on its springs.
    if (this.actor.chassis) return yield* this.squish(0.5, 0.5 + count * 0.2);
    for (let i = 0; i < count; i += 1) yield* this.jump({ high, seconds, quick: i > 0 });
  }

  /** The little move everybody has, whatever the story. */
  *usual(): Script {
    this.actor.tap();
    yield* wait(MOVE_SECONDS[this.actor.def.move]);
  }

  // --- getting about ----------------------------------------------------------------------------------

  /** Goes over the ground to a place. */
  *go(to: Vector3, { gait = 'step', speed = 1.2, faces = gait !== 'scuttle', backwards = false, curve = curves.smooth }: Going = {}): Script {
    const from = this.feet;
    const far = hypot(to.x - from.x, to.z - from.z);
    if (far < 0.02) return;
    const way: Step = GAITS[gait];
    const { part, actor } = this;
    const heading = atan2(to.x - from.x, to.z - from.z) + (backwards ? PI : 0);
    if (this.toy.legs && part.walks) return yield* this.walk(to, heading, far, { gait, speed, faces, backwards, curve });
    const ground = (at: Vector3): number => actor.groundAt(at.x, at.z);
    const clear = [from.y - ground(from), to.y - ground(to)] as const;
    const at = new Vector3();
    let steps = 0;
    yield* over(max(0.25, far / (speed * PACE)), (t, dt) => {
      at.lerpVectors(from, to, t);
      const near = min(1, t * 9, (1 - t) * 9);
      const beat = (t * far) / way.long;
      const phase = beat * PI;
      const big = min(1.3, 0.55 + this.tall * 0.35);
      at.y = ground(at) + clear[0] + (clear[1] - clear[0]) * t + abs(sin(phase)) * way.lift * this.calm.lift * big * near;
      this.put(at);
      if (faces) part.heading = swung(part.heading, heading, 1 - Math.exp(-11 * dt));
      if (gait === 'lope') this.leap(phase % PI, near);
      part.roll = sin(phase) * way.roll * this.calm.rock * near;
      part.pitch = sin(phase * 2) * way.pitch * this.calm.rock * near;
      part.squash = way.give ? max(0, cos(phase * 2)) * way.give * near : 0;
      if (Math.floor(beat) === steps) return;
      steps = Math.floor(beat);
      if (gait === 'stomp') this.c.thud(this.feet, 0.35);
    }, curve);
    part.roll = part.pitch = part.squash = 0;
    if (gait === 'lope') this.leap(PI / 2, 0);
  }

  /** Goes to a place on real legs: gets up, turns if it has to, and sets off the way it is facing, in a curve. */
  private *walk(to: Vector3, heading: number, far: number, { gait = 'step', speed = 1.2, faces, backwards, curve }: Going): Script {
    const { part, actor, toy } = this;
    const asks = ASKS[gait];
    yield* this.rise();
    const from = this.feet;
    const off = atan2(sin(heading - part.heading), cos(heading - part.heading));
    if (faces && (abs(off) > 1.5 || far < this.tall)) yield* this.turn((part.heading + off * (far < this.tall ? 1 : 0.55)) / RADIANS, 0.2);
    part.pace = asks?.pace ?? null;
    const [out, way] = [part.heading + (backwards ? PI : 0), heading + (backwards ? PI : 0)];
    const path = new CubicBezierCurve3(
      from, faces ? new Vector3(from.x + sin(out) * far * 0.32, from.y, from.z + cos(out) * far * 0.32) : new Vector3().lerpVectors(from, to, 1 / 3),
      new Vector3(to.x - sin(way) * far * 0.34, to.y, to.z - cos(way) * far * 0.34), to,
    );
    const ground = (at: Vector3): number => actor.groundAt(at.x, at.z);
    const clear = [from.y - ground(from), to.y - ground(to)] as const;
    let steps = 0;
    const heavy = gait === 'stomp';
    if (toy.carriage) toy.carriage.walker.onStep = heavy ? () => (steps += 1) % 2 && this.c.thud(this.feet, 0.35) : null;
    yield* over(max(0.4, path.getLength() / (speed * PACE)), (t) => {
      const at = path.getPointAt(min(1, t));
      const going = path.getTangentAt(min(1, t));
      at.y = ground(at) + clear[0] + (clear[1] - clear[0]) * t;
      this.put(at);
      if (faces) part.heading = atan2(going.x, going.z) + (backwards ? PI : 0);
      part.crouch = (asks?.crouch ?? 0) * min(1, t * 6, (1 - t) * 6);
    }, curve);
    if (toy.carriage) toy.carriage.walker.onStep = null;
    part.pace = null;
  }

  /** Hind legs push off together and reach forward to land, the body follows, and the ears come last. `phase` runs from 0 to PI in one leap. */
  private leap(phase: number, near: number): void {
    const rising = cos(phase) * near;
    this.part.walks = near === 0;
    this.part.pitch = -rising * 0.2 + near * 0.12;
    for (const [part, much] of [['legL', 0.85], ['legR', 0.85], ['armL', -0.5], ['armR', -0.5], ['head', 0.16], ['earL', cos(phase - 0.7) * 0.5], ['earR', cos(phase - 0.55) * 0.5], ['tail1', -0.4]] as const) {
      if (!this.toy.hasPart(part)) continue;
      this.toy.limb(part).turn.x = part.startsWith('ear') ? much * near : rising * much;
    }
  }

  /** Goes round through several places without stopping. */
  *tour(places: readonly Vector3[], { gait = 'step', speed = 1.2, curve = curves.smooth, backwards = false }: Going = {}, along?: (t: number, dt: number) => void): Script {
    const { part, actor, toy } = this;
    const legs = part.walks ? toy.legs : null;
    if (legs) {
      yield* this.rise();
      part.pace = ASKS[gait]?.pace ?? null;
    }
    const start = this.feet;
    const path = new CatmullRomCurve3([start, ...places], false, 'centripetal');
    const far = path.getLength();
    const way: Step = GAITS[gait];
    const last = places.at(-1) ?? start;
    // Things in the air, or on the water, keep their height above whatever is below.
    const clear = [start.y - actor.groundAt(start.x, start.z), last.y - actor.groundAt(last.x, last.z)] as const;
    let steps = 0;
    yield* over(far / (speed * PACE), (t, dt) => {
      const at = path.getPointAt(t);
      const going = path.getTangentAt(t);
      const near = min(1, t * 12, (1 - t) * 12);
      const beat = (t * far) / way.long;
      const phase = beat * PI;
      const big = min(1.3, 0.55 + this.tall * 0.35);
      at.y = actor.groundAt(at.x, at.z) + clear[0] + (clear[1] - clear[0]) * t + abs(sin(phase)) * way.lift * this.calm.lift * big * near;
      this.put(at);
      part.heading = swung(part.heading, atan2(going.x, going.z) + (backwards ? PI : 0), 1 - Math.exp(-(legs ? 3 / legs.unhurried : 10) * dt));
      part.roll = sin(phase) * way.roll * this.calm.rock * near;
      part.pitch = sin(phase * 2) * way.pitch * this.calm.rock * near;
      part.squash = way.give ? max(0, cos(phase * 2)) * way.give * near : 0;
      along?.(t, dt);
      if (Math.floor(beat) === steps) return;
      steps = Math.floor(beat);
      if (gait === 'stomp') this.c.thud(this.feet, 0.35);
    }, curve);
    part.roll = part.pitch = part.squash = 0;
    part.pace = null;
  }

  /** Drives through several places like a real vehicle: it only ever goes where it is pointing. `speeds` is how hard it goes, from 0 to 1, at each share of the way. */
  *drive(places: readonly Vector3[], seconds: number, curve: Curve = curves.smooth, along?: (t: number, dt: number) => void): Script {
    const path = new CatmullRomCurve3([this.feet, ...places], false, 'centripetal');
    const { part, actor } = this;
    yield* over(seconds, (t, dt) => {
      const at = path.getPointAt(min(1, t));
      const going = path.getTangentAt(min(1, t));
      at.y = actor.groundAt(at.x, at.z);
      this.put(at);
      part.heading = swung(part.heading, atan2(going.x, going.z), 1 - Math.exp(-12 * dt));
      along?.(t, dt);
    }, curve);
  }

  /** Back to their own place, facing the reader. */
  *goHome(how: Going = {}): Script {
    yield* this.go(this.home, how);
    yield* this.front(0.3);
  }

  /** Flies through the air along a smooth line. The first place is wherever they are now. */
  *fly(places: readonly Vector3[], seconds: number, { lead = 'nose', bank = 0.5, curve = curves.smooth, along }: Flying = {}): Script {
    const { part, toy } = this;
    const path = new CatmullRomCurve3([this.feet, ...places], false, 'centripetal');
    // A helicopter leans by itself, the way its blades pull it.
    const leaning = toy.kind('craft') === 'rotor' ? 0.25 : bank;
    const airborne = toy.airborne;
    toy.airborne = true;
    const walks = part.walks;
    part.walks = false;
    let was = part.heading;
    yield* over(seconds, (t, dt) => {
      this.put(path.getPointAt(t));
      const going = path.getTangentAt(t);
      const share = 1 - Math.exp(-9 * dt);
      // Nobody noses along at the very start and end, where they are hardly moving.
      const near = min(1, t * 6, (1 - t) * 5);
      if (lead === 'nose') {
        if (hypot(going.x, going.z) > 0.15) part.heading = swung(part.heading, atan2(going.x, going.z), share);
        const turning = dt > 0 ? atan2(sin(part.heading - was), cos(part.heading - was)) / dt : 0;
        was = part.heading;
        part.pitch += (-asin(max(-1, min(1, going.y))) * 0.75 * near - part.pitch) * share;
        part.roll += (max(-0.9, min(0.9, -turning * 0.32 * leaning)) * near - part.roll) * share;
      } else if (lead === 'head') {
        // Its top points the way it is going, and its face stays towards the reader.
        const up = new Vector3(going.x, max(0.12, going.y + 0.35), going.z).normalize().lerp(new Vector3(0, 1, 0), 1 - near).normalize();
        part.roll += (-asin(max(-1, min(1, up.x))) - part.roll) * share;
        part.pitch += (atan2(up.z, up.y) - part.pitch) * share;
      }
      along?.(t, dt);
    }, curve);
    toy.airborne = airborne;
    part.walks = walks;
    yield* this.lean(0, 0, 0.2);
  }

  /** Goes hand over hand, up or down something. */
  *climb(to: Vector3, seconds: number, rungs = 6, lean = 0): Script {
    const from = this.feet;
    this.part.walks = false;
    const [armL, armR, legL, legR] = ['armL', 'armR', 'legL', 'legR'].map((name) => this.toy.limb(name));
    // A real climber already has hold of the rungs. A toy has to lift its arms and legs to them first.
    const [up, bent, wide] = this.toy.has('folk') ? [0, 0, 0.3] : [0.7, 0.4, 0.7];
    yield* over(seconds, (t, dt) => {
      this.put(new Vector3().lerpVectors(from, to, t));
      const near = min(1, t * 8, (1 - t) * 8);
      const reach = sin(t * rungs * PI) * near;
      if (armL) armL.turn.x = (-up - reach * wide) * near;
      if (armR) armR.turn.x = (-up + reach * wide) * near;
      if (legL) legL.turn.x = (-bent + reach * wide * 0.7) * near;
      if (legR) legR.turn.x = (-bent - reach * wide * 0.7) * near;
      this.part.pitch += (lean * near - this.part.pitch) * (1 - Math.exp(-8 * dt));
      this.part.roll = reach * 0.06;
    });
    this.part.roll = 0;
    this.part.walks = true;
  }

  /** The same on real legs: they fold, push off, gather in the air, and take the landing. */
  private *leapTo(from: Vector3, to: Vector3, rise: number, seconds: number, quick: boolean): Script {
    const { part, toy, actor } = this;
    yield* this.rise();
    const deep = quick ? 0.5 : 0.75;
    // No higher than its kind can, unless it has to get up onto something.
    const most = toy.carriage ? Math.max(toy.carriage.spring * actor.fit.scale, Math.max(0, to.y - from.y) * 0.35) : rise;
    if (most < 0.01 && from.distanceTo(to) < 0.05) {
      // It can only pretend: down on its knees, and up again with a thump.
      yield* over(0.3, (t) => (part.crouch = 0.45 * t), curves.smooth);
      yield* over(0.22, (t) => (part.crouch = 0.45 - 0.55 * t), curves.out);
      yield* over(0.25, (t) => (part.crouch = -0.1 * (1 - t)));
      return;
    }
    rise = Math.min(rise, most);
    yield* over(quick ? 0.12 : 0.24, (t) => (part.crouch = deep * t), curves.out);
    yield* over(0.09, (t) => (part.crouch = deep * (1 - t) - 0.12 * t), curves.in);
    part.aloft = true;
    // Whatever goes up comes down at the same rate, however high it is.
    const far = hypot(to.x - from.x, to.z - from.z);
    yield* over(max(0.16, 2 * Math.sqrt((2 * rise) / 7.5), far / 3.4, Math.min(seconds * 0.8, 0.25 + rise)), (t) => {
      const at = new Vector3().lerpVectors(from, to, t);
      at.y += rise * 4 * t * (1 - t);
      this.put(at);
      part.crouch = 0;
    }, curves.even);
    part.aloft = false;
    yield* wait(quick ? 0.1 : 0.26);
  }

  /** Crouches, leaps and lands. */
  *jump({ to = this.feet, high = 0.6, seconds = 0.6, spin = 0, flip = 0, quick = false }: { to?: Vector3; high?: number; seconds?: number; spin?: number; flip?: number; quick?: boolean } = {}): Script {
    const { part, calm } = this;
    const from = this.feet;
    // Up onto something has to clear its edge. Anything else is only as high as a real one can jump.
    const rise = Math.max(high * calm.leap, Math.max(0, to.y - from.y) * 0.35);
    const [turns, rolls] = calm === TOY ? [spin, flip] : [0, 0];
    if (this.toy.legs && part.walks) return yield* this.leapTo(from, to, rise, seconds, quick);
    if (!quick) yield* over(0.13, (t) => (part.squash = 0.2 * t));
    const heading = part.heading;
    if (rolls) part.pivot = 0.5;
    yield* over(seconds, (t) => {
      const at = new Vector3().lerpVectors(from, to, t);
      at.y += rise * 4 * t * (1 - t);
      this.put(at);
      part.squash = 0.2 * (1 - min(1, t * 8)) - 0.13 * sin(min(1, t * 1.6) * PI);
      part.heading = heading + turns * PI * 2 * curves.smooth(t);
      part.pitch = rolls * PI * 2 * curves.smooth(t);
    }, curves.even);
    part.heading = heading;
    part.pitch = 0;
    part.pivot = 0;
    yield* this.squish(0.17, quick ? 0.12 : 0.34);
  }
}

/** Something that turns up in a scene and is gone again afterwards. */
export class Extra {
  readonly root = new Group();
  readonly toy: Toy | null = null;
  readonly tall: number;
  /** Stays on the page when the scene is over. */
  kept = false;

  constructor(world: World, readonly name: string, tall: number) {
    const model = world.extras.get(name);
    if (!model) throw new Error(`"${name}" is not among the extras of this page.`);
    const { low, high } = factsOf(name).a;
    const scale = tall / (high[1] - low[1]);
    this.tall = tall;
    const body = new Group();
    body.scale.setScalar(scale);
    body.position.y = -low[1] * scale;
    if (model.bones) {
      this.toy = new Toy(model, world.paint);
      body.add(this.toy.root);
    } else {
      const mesh = new Mesh(model.mesh.geometry, world.paint);
      mesh.castShadow = mesh.receiveShadow = true;
      body.add(mesh);
    }
    this.root.add(body);
    this.root.rotation.order = 'YXZ';
    world.bringOn(this.root);
  }

  get at(): Vector3 {
    return this.root.position;
  }

  put(at: Vector3): void {
    this.root.position.copy(at);
  }

  *appear(seconds = 0.3): Script {
    yield* over(seconds, (t) => this.root.scale.setScalar(max(0.001, t)), curves.over);
  }

  *vanish(seconds = 0.25): Script {
    yield* over(seconds, (t) => this.root.scale.setScalar(max(0.001, 1 - t)));
    this.root.visible = false;
  }

  /** Is thrown, tumbling through the air. */
  *toss(to: Vector3, high = 0.7, seconds = 0.7, tumbles = 1): Script {
    const from = this.at.clone();
    const { x, z } = this.root.rotation;
    yield* over(seconds, (t) => {
      this.root.position.lerpVectors(from, to, t);
      this.root.position.y += high * 4 * t * (1 - t);
      this.root.rotation.z = z - tumbles * PI * 2 * t;
      this.root.rotation.x = x;
    }, curves.even);
  }

  *slide(to: Vector3, seconds = 0.6, curve: Curve = curves.smooth): Script {
    const from = this.at.clone();
    yield* over(seconds, (t) => this.root.position.lerpVectors(from, to, t), curve);
  }

  remove(): void {
    this.toy?.dispose();
    this.root.removeFromParent();
  }
}

/** Everything a script can use. */
export class Cast {
  private readonly players = new Map<string, Player>();
  private readonly brought: Extra[] = [];
  private readonly jets: Jet[] = [];
  follow: string | null = null;

  constructor(
    readonly world: World,
    readonly id: string,
    /** Everybody this scene may use. */
    private readonly ids: readonly string[],
    private readonly show: Show,
  ) {}

  /** Whoever was tapped. */
  get me(): Player {
    return this.who(this.id);
  }

  who(id: string): Player {
    const known = this.players.get(id);
    if (known) return known;
    const actor = this.ids.includes(id) ? this.world.puppets.find((p) => p.def.id === id) : undefined;
    if (!actor) throw new Error(`"${id}" is not in this scene.`);
    const player = new Player(actor, this);
    this.players.set(id, player);
    return player;
  }

  get everybody(): readonly Player[] {
    return [...this.players.values()];
  }

  /** A place on the page, measured like everybody's own places. */
  spot(x: number, z: number, up = 0): Vector3 {
    return this.world.spot(x, z, up);
  }

  /** A place on the page, measured the way the scenery is: from -1 to 1 both ways. */
  mark(x: number, z: number, up = 0): Vector3 {
    const { format, terrain } = this.world;
    const [px, pz] = [x * format.pageWidth, (z * format.pageDepth) / 2];
    return new Vector3(px, terrain.height(px, pz) + up, pz);
  }

  /** The tallest anything on the page should go. */
  get sky(): number {
    return this.world.format.sceneryHeight;
  }

  /** Half the width of the open book. */
  get wide(): number {
    return this.world.format.pageWidth;
  }

  /** Remembers things between one tap and the next, for as long as the page is open. */
  get memory(): Map<string, number> {
    return this.show.memory;
  }

  /** Counts how often something has happened, starting from 0. */
  count(what: string): number {
    const before = this.memory.get(what) ?? 0;
    this.memory.set(what, before + 1);
    return before;
  }

  extra(name: string, tall: number, at: Vector3): Extra {
    const made = new Extra(this.world, name, tall);
    made.put(at);
    this.brought.push(made);
    this.show.extras.add(made);
    return made;
  }

  /** Something an earlier scene left on the page. */
  left(name: string): Extra | undefined {
    return [...this.show.extras].find((extra) => extra.name === name && extra.kept);
  }

  /** As soon as this scene is over, another one begins, with whoever was tapped in the lead. It goes by a name of its own. */
  next(name: string): void {
    this.follow = name;
  }

  /** Starts somebody else's own act, as if they had been tapped as well. */
  start(id: string): void {
    this.show.play(id);
  }

  // --- what can be seen and heard --------------------------------------------------------------------

  throw(kind: Sparkle, at: Vector3, how: Throw = {}): void {
    // Nothing made of paper flies about in a real place.
    if (PAPER.has(kind) && this.show.parts.stage.isRealPlace) return;
    this.show.parts.sparkles.emit(kind, this.world.toRoom(at), how);
  }

  /** Lets something go so that it gets from one place to another, whatever the air does to it. */
  send(kind: Sparkle, from: Vector3, to: Vector3, how: Throw = {}): void {
    const life = how.life ?? 1;
    const way = to.clone().sub(from);
    this.throw(kind, from, { gravity: 0, stray: 0.1, ...how, life: life * 1.05, way: way.setLength(speedFor(kind, way.length(), life)) });
  }

  /** Soft smoke, dust or steam. */
  puff(at: Vector3, how: Throw = {}): void {
    this.throw('puff', at, { colours: ['#ffffff', '#f1edf6'], size: 1.6, life: 1.1, count: 3, ...how });
  }

  dust(at: Vector3, count = 5): void {
    this.puff(at, { colours: ['#e9d6b0', '#f4e8cf'], count, size: 1.1, life: 0.7, way: new Vector3(0, 0.25, 0), stray: 0.7, gravity: 0.1 });
  }

  /** Water flying up. */
  splash(at: Vector3, big = 1): void {
    this.sound('splash', Math.min(0.9, 0.3 + big * 0.3), 0, 1.25 - Math.min(1.6, big) * 0.2);
    this.throw('drop', at, { colours: ['#8fe0ff', '#d8f6ff', '#5cc0f0'], count: Math.round(16 * big), way: new Vector3(0, 2.2 * Math.sqrt(big), 0.2), stray: 1.1 * Math.sqrt(big), size: 1.35, life: 0.9 });
    this.puff(at, { colours: ['#ffffff', '#dff4ff'], count: Math.round(5 * big), size: 1.2 * big, life: 0.6, way: new Vector3(0, 0.5, 0), stray: 0.7 });
  }

  hearts(at: Vector3, count = 4): void {
    this.throw('heart', at, { colours: ['#ff5d7a', '#ff93a8', '#ffc2cf'], count, way: new Vector3(0, 0.9, 0.1), stray: 0.45, size: 1.5, life: 1.5, gravity: 0.1 });
  }

  notes(at: Vector3, count = 1): void {
    this.throw('note', at, { colours: ['#ff6f59', '#ffc93c', '#4cb8e8', '#8a63d2', '#4fb35a'], count, way: new Vector3(0, 0.75, 0.15), stray: 0.45, size: 1.7, life: 1.5 });
  }

  zed(at: Vector3): void {
    this.throw('zed', at, { colours: ['#ffffff', '#dfe4ff'], way: new Vector3(0.22, 0.42, 0.1), stray: 0.08, size: 1.7, life: 2 });
  }

  bubbles(at: Vector3, count = 4): void {
    this.throw('bubble', at, { colours: ['#e6fbff', '#bfeeff'], count, way: new Vector3(0, 0.7, 0), stray: 0.3, size: 1, life: 1.6 });
  }

  stars(at: Vector3, count = 6): void {
    this.throw('star', at, { colours: ['#ffe04a', '#ffc93c', '#fff6cf'], count, way: new Vector3(0, 1.6, 0.2), stray: 1.1, size: 1.2, life: 1 });
  }

  /** Something heavy comes down. */
  thud(at: Vector3, power = 0.5): void {
    this.show.parts.stage.jolt(power);
    this.show.parts.stage.pat(this.world.toRoom(at), 0.5 + power);
    this.dust(at, 3 + Math.round(power * 5));
  }

  /** The ground shakes, but nothing lands. */
  rumble(power: number): void {
    this.show.parts.stage.jolt(power);
  }

  /** A stream of water. It is turned off when the scene is over, if nobody did it before. */
  water(from: Vector3, to: Vector3, wide = 0.05): Jet {
    const jet = this.show.parts.sparkles.jet();
    this.point(jet, from, to);
    jet.wide = wide;
    jet.on = true;
    this.jets.push(jet);
    return jet;
  }

  point(jet: Jet, from: Vector3, to: Vector3, arc = 0.16): void {
    jet.from.copy(this.world.toRoom(from));
    jet.to.copy(this.world.toRoom(to));
    jet.arc = from.distanceTo(to) * arc;
  }

  sound(name: string, volume = 0.8, delay = 0, rate = 1): void {
    this.show.sound(name, { volume, delay, rate });
  }

  /** Just the beginning of a sound: one footstep, one bite, one clap. */
  beat(name: string, volume = 0.5, rate = 1, length = 0.26): void {
    this.show.sound(name, { volume, rate, length });
  }

  /** A word in big paper letters over somebody's head. */
  shout(text: string, over_: Player): void {
    this.show.parts.shout(text, over_.actor);
  }

  /** The scene is over, or somebody has turned the page. */
  finish(): void {
    // Whoever fell asleep, or woke up, stays that way.
    if (this.me.actor.def.stays) this.me.actor.settle('b');
    for (const jet of this.jets) jet.on = false;
    for (const extra of this.brought) if (!extra.kept) this.show.drop(extra);
    for (const player of this.players.values()) if (player.part.state === 'on') player.actor.release();
  }
}

export interface ShowParts {
  readonly sparkles: Sparkles;
  readonly stage: Stage;
  readonly audio: AudioEngine;
  readonly shout: (text: string, actor: Actor) => void;
}

interface Running {
  readonly script: Script;
  readonly cast: Cast;
  readonly ids: readonly string[];
}

/** Runs the scenes on the page that is open. Several can go on at once, as long as nobody has to be in two of them. */
export class Show {
  readonly memory = new Map<string, number>();
  readonly extras = new Set<Extra>();
  private running: Running[] = [];
  private time = 0;
  /** When each sound was last made. */
  private readonly heard = new Map<string, number>();

  constructor(
    readonly world: World,
    private readonly acts: Readonly<Record<string, Act>>,
    readonly parts: ShowParts,
  ) {}

  private isBusy(id: string): boolean {
    return this.running.some(({ ids }) => ids.includes(id));
  }

  /** Starts somebody's act. Says whether they had one, and everybody in it was free. */
  play(id: string, name = id): boolean {
    const act = this.acts[name];
    const actor = this.world.puppets.find((p) => p.def.id === id);
    if (!act || !actor) return false;
    if (this.isBusy(id)) {
      // Already in the middle of something. They notice, and carry on.
      actor.beckon();
      return true;
    }
    const ids = [...new Set([id, ...(act.with ?? [])])];
    if (ids.some((each) => this.isBusy(each))) return false;
    const cast = new Cast(this.world, id, ids, this);
    for (const each of ids) cast.who(each);
    this.running.push({ script: act.script(cast), cast, ids });
    return true;
  }

  sound(name: string, how: { volume: number; rate: number; delay?: number; length?: number }): void {
    // Two splashes at the same moment are one splash.
    if (this.time - (this.heard.get(name) ?? -1) < 0.07) return;
    this.heard.set(name, this.time);
    void this.parts.audio.effect(name, how);
  }

  drop(extra: Extra): void {
    extra.remove();
    this.extras.delete(extra);
  }

  update(dt: number): void {
    this.time += dt;
    for (const { toy } of this.extras) toy?.update(dt, this.time, IDLE);
    // A script may start another one, so this goes through the ones there were at the beginning.
    for (const scene of [...this.running]) {
      if (!scene.script.next(dt).done) continue;
      scene.cast.finish();
      this.running = this.running.filter((other) => other !== scene);
      if (scene.cast.follow) this.play(scene.cast.id, scene.cast.follow);
    }
  }

  /** Whoever is worth watching just now. */
  get star(): Vector3 | null {
    const lead = this.running.at(-1)?.cast;
    return lead ? this.world.toRoom(lead.me.at(0.6)) : null;
  }

  performs(id: string): boolean {
    return this.isBusy(id);
  }

  get isPlaying(): boolean {
    return this.running.length > 0;
  }

  /** Everybody stops at once. */
  stop(): void {
    for (const { script, cast } of this.running) {
      script.return();
      cast.finish();
    }
    this.running = [];
    for (const extra of [...this.extras]) this.drop(extra);
  }
}
