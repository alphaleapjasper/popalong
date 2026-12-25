import { Euler, Matrix4, Quaternion, Vector3, type Bone } from 'three';
import { bobAt, habitOf, isTwoLegged, leapAt, type Habit, type Pace } from '../core/gaits';
import { foreLeg, hindLeg, type Leg, type Side } from '../core/legs';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import { Walker, type Course, type Foot } from '../core/walker';

const { abs, atan2, hypot, max, min, sin, sqrt, PI } = Math;
const X = new Vector3(1, 0, 0);
const Y = new Vector3(0, 1, 0);
const Z = new Vector3(0, 0, 1);

export interface Hinge {
  readonly bone: Bone;
  /** Where it hangs from the one above, at rest. */
  readonly home: Vector3;
}

/** Where a body is on the page, and what it is asked to do there. */
export interface Carried {
  /** Turns a place on the page into one on the model, and back. */
  readonly inward: Matrix4;
  readonly outward: Matrix4;
  /** How big the model is on the page. */
  readonly scale: number;
  readonly x: number;
  readonly z: number;
  readonly heading: number;
  readonly ground: (x: number, z: number) => number;
  readonly aloft: boolean;
  /** World units a second. */
  readonly rising: number;
  readonly pace: Pace | null;
  /** 0 standing tall, 1 with its belly to the ground. */
  readonly crouch: number;
  /** For people: how far they bend forwards, in radians. */
  readonly bow?: number;
  /** Whether it stands on its own feet. If not, it is carried, or rides, or lies there. */
  readonly onFeet: boolean;
}

interface Limb {
  readonly foot: Foot;
  readonly from: string;
  readonly bones: readonly [Hinge, Hinge, Hinge | null];
  readonly toe: Hinge;
  readonly blade: string | null;
  readonly leg: Leg;
  /** How far the foot is to the left of where the leg starts. */
  readonly across: number;
  /** How high the joint above the toes is when they are flat on the ground. */
  readonly sole: number;
  readonly isFront: boolean;
}

const euler = new Euler();
const spare = new Vector3();
const goal = new Vector3();
const [turn, held, whole] = [new Quaternion(), new Quaternion(), new Quaternion()];

/** How steep it stands on its hind legs, in radians. */
const REARED = 0.8;

/** The parts of a leg, from the top. A leg can do without the third. */
const PARTS = {
  front: [['arm', 'legF'], ['elbow', 'kneeF'], ['wrist'], ['paw']],
  hind: [['leg', 'legB'], ['knee', 'kneeB'], ['hock'], ['toe']],
} as const;

/** What carries a real animal over the ground: four legs that bend, a back, and a head that stays level. */
export class Carriage {
  readonly walker: Walker;
  /** 0 is how it rests, 1 is up on its feet. */
  up = 0;
  private readonly limbs: readonly Limb[];
  /** How high its hips are, on the model. */
  private readonly hips: number;
  private readonly length: number;
  private dip: Spring = still(0);
  private short = 0;
  private wasAloft = false;
  private isOnFeet = true;
  private readonly tail: { yaw: Spring; pitch: Spring }[];
  private ears: Spring = still(0);
  private lastRise = 0;
  /** Up on its hind legs, from 0 to 1. */
  private rears: Spring = still(0);
  /** How high it is in its leap, in hip heights. */
  private leapt = 0;
  /** How far to the side its feet are, in hip heights. */
  private readonly aside: number;
  /** How far its hips are behind the middle of its body, on the model. */
  private readonly behind: number;
  /** How each part it hangs its legs from is turned and where it is, on the model. */
  private readonly frames = new Map<string, Matrix4>();
  private readonly inward = new Matrix4();
  private scale = 1;
  /** Whether it is anywhere at all, rather than on its way out of the page. */
  private isPlaced = false;
  private readonly facing = new Quaternion();
  private dt = 0;

  /** Only for models with the bones for it. `turns` bends a part about the lines of the model, whatever its pose. */
  static for(named: ReadonlyMap<string, Hinge>, habit: unknown, turns: (name: string, by: Quaternion) => void): Carriage | null {
    const known = habitOf(habit);
    return known && named.has('hips') ? new Carriage(named, known, turns) : null;
  }

  private constructor(private readonly named: ReadonlyMap<string, Hinge>, readonly habit: Habit, private readonly turns: (name: string, by: Quaternion) => void) {
    const limbs: Omit<Limb, 'foot'>[] = [];
    for (const side of ['L', 'R'] as const) {
      for (const [end, parts] of Object.entries(PARTS)) {
        const [upper, lower, last, toe] = parts.map((names) => names.map((name) => named.get(name + side)).find(Boolean) ?? null);
        if (!upper || !lower || !toe) continue;
        const down = ({ home }: Hinge): Side => ({ up: home.y, on: home.z });
        const isFront = end === 'front';
        limbs.push({
          from: isFront ? (named.has(`blade${side}`) ? `blade${side}` : 'torso') : 'hips',
          bones: [upper, lower, last ?? null],
          toe,
          blade: isFront && named.has(`blade${side}`) ? `blade${side}` : null,
          leg: last ? [down(lower), down(last), down(toe)] : [down(lower), down(toe), { up: 0, on: 0 }],
          across: lower.home.x + (last?.home.x ?? 0) + toe.home.x,
          sole: this.placeOf(toe).y,
          isFront,
        });
      }
    }
    const hind = limbs.find(({ isFront }) => !isFront) ?? limbs[0];
    this.hips = hind ? this.placeOf(hind.bones[0]).y : 0.5;
    this.behind = hind ? max(0, -this.placeOf(hind.bones[0]).z) : 0;
    const ends = limbs.map(({ toe }) => this.placeOf(toe));
    this.length = max(0.1, max(...ends.map(({ z }) => z)) - min(...ends.map(({ z }) => z)));
    // Some were scanned in the middle of a step. Standing still, the feet of a pair are side by side.
    const footings = ends.map(({ x, z }, i) => {
      const twin = ends.find((_, j) => j !== i && limbs[j]?.isFront === limbs[i]?.isFront) ?? new Vector3(-x, 0, z);
      return { left: x, on: (z + twin.z) / 2, front: limbs[i]?.isFront ?? false };
    });
    this.walker = new Walker(habit, this.hips, footings);
    this.aside = max(0.05, ...footings.map(({ left }) => abs(left) / this.hips));
    this.limbs = limbs.map((limb, i) => ({ ...limb, foot: this.walker.feet[i] as Foot }));
    this.tail = Array.from({ length: 8 }, (_, i) => `tail${i + 1}`).filter((name) => named.has(name)).map(() => ({ yaw: still(0), pitch: still(0) }));
  }

  /** Where a joint is on the model, before anything is bent. */
  private placeOf({ bone, home }: Hinge): Vector3 {
    const at = home.clone();
    for (let up = bone.parent as Bone | null; up && this.named.has(up.name); up = up.parent as Bone | null) at.add(this.named.get(up.name)?.home ?? at);
    return at;
  }

  /** Follows the body to where it is now, and works out where its feet go. */
  update(dt: number, carried: Carried | null): void {
    const { walker } = this;
    this.dt = dt;
    this.isPlaced = carried !== null;
    if (!carried) return;
    const { scale, ground } = carried;
    this.scale = scale;
    this.inward.copy(carried.inward);
    // Without its size, which would spoil it.
    carried.inward.decompose(spare, this.facing, goal);
    const course: Course = {
      x: carried.x / scale, z: carried.z / scale, heading: carried.heading, ground: (x, z) => ground(x * scale, z * scale) / scale,
      aloft: carried.aloft || !carried.onFeet, rising: carried.rising / (this.hips * scale), pace: carried.pace,
    };
    if (this.up <= 0) this.sitDown(course, carried.outward);
    walker.update(dt, course);
    this.isOnFeet = carried.onFeet;
    if (this.wasAloft && !carried.aloft) this.dip = { at: this.dip.at, speed: clamp(-course.rising * 0.55, 0, 2.2) };
    this.wasAloft = carried.aloft;
    this.lastRise = course.rising;
    this.dip = pull(this.dip, carried.crouch * 0.42, 15, 0.52, dt);
  }

  /** While it rests, its feet are wherever its pose has put them. */
  private sitDown(course: Course, outward: Matrix4): void {
    this.walker.stand(course);
    for (const { toe, foot } of this.limbs) {
      const at = this.inModel(toe.bone, spare).applyMatrix4(outward).divideScalar(this.scale);
      foot.at.x = at.x;
      foot.at.z = at.z;
      foot.at.y = course.ground(at.x, at.z);
    }
  }

  private inModel(bone: Bone, into: Vector3): Vector3 {
    into.set(0, 0, 0);
    for (let at: Bone | null = bone; at && at.isBone; at = at.parent as Bone | null) {
      at.updateMatrix();
      into.applyMatrix4(at.matrix);
    }
    return into;
  }

  /** How high it can jump, in lengths of the model. */
  get spring(): number {
    return this.habit.spring * this.hips;
  }

  /** Seconds that one radian of turning on the spot takes it. A mouse whips round, an elephant does not. */
  get unhurried(): number {
    return sqrt(this.habit.hip / 9.81) * 1.1;
  }

  /** Whether anything about it is still moving. */
  get isStill(): boolean {
    return this.walker.isStill && abs(this.dip.speed) < 0.01;
  }

  /** Turns a part about the lines of the model, whatever way it is pointing itself. */
  private bend(name: string, x: number, y: number, z: number): void {
    this.turns(name, turn.setFromEuler(euler.set(x, y, z)));
  }

  /** Bends the back and the legs. The pose has been set, and the scene has yet to have its way. `tapped` is how pleased it is, from 0 to 1. */
  apply(t: number, alive: number, tapped: number, lifted = 0): void {
    const { up, walker, hips, habit, named } = this;
    this.rears = pull(this.rears, lifted * up, 9, 0.7, this.dt);
    const rearing = clamp(this.rears.at, 0, 1.1) * (isTwoLegged(habit) || habit.leaps ? 0 : 1);
    const { going, turning, weight, hang } = walker;
    const back = walker.back();
    const body = named.get('body')?.bone;
    if (!body) return;
    if (up > 0 && up < 1) this.clear(body);
    const rise = (back.hips + back.shoulders) / 2;
    const idle = (1 - going) * alive;
    const shift = sin(t * 0.61) * 0.012 * idle;
    const drop = this.dip.at + this.short + (habit.low ?? 0);
    const leap = leapAt(walker.way, walker.round);
    const stride = clamp(walker.drift.on * walker.way.time, -4, 4);
    this.leapt = leap.up * going;
    body.position.y += (rise - drop + back.bend * 0.05 + this.leapt) * hips * up;
    body.position.z += leap.ahead * stride * going * hips * up;
    // On two legs all its weight goes from one foot to the other. On four it hardly shifts.
    const onLeft = habit.waddle === undefined ? 0 : Math.cos(PI * 2 * (walker.round - walker.way.hind / 2)) * going;
    body.position.x += (onLeft * this.aside * 0.55 + weight * 0.24 * going * (onLeft ? 0 : 1) + shift) * hips * up;
    const pitch = -atan2((back.shoulders - back.hips) * hips, this.length) + hang * clamp(-this.lastRise * 0.09, -0.3, 0.34);
    const feet = this.limbs.map(({ foot }) => foot);
    const ahead = (front: boolean): number => {
      const [l, r] = [feet.find((f) => f.front === front && f.left > 0), feet.find((f) => f.front === front && f.left <= 0)];
      return ((l?.swing ?? 0) - (r?.swing ?? 0)) / 2;
    };
    const [behind, before] = [ahead(false) * going, ahead(true) * going];
    const lean = clamp(turning * min(1, hypot(walker.drift.on, walker.drift.left)) * 0.05, -0.16, 0.16);
    const over = onLeft * (habit.waddle ?? 0);
    // Its hips stay where they are and the rest of it goes up.
    const steep = rearing * REARED;
    body.position.y += sin(steep) * this.behind - rearing * 0.08 * hips;
    body.position.z -= (1 - Math.cos(steep)) * this.behind - rearing * 0.05 * hips;
    // It goes up nose first, and comes down nose first.
    this.bend('body', -steep + (pitch + this.leapt * 0.34 * Math.cos(PI * 2 * walker.round)) * up, 0, (-lean - over - weight * 0.05 * going - shift * 0.3) * up);
    const round = clamp(turning * 0.09, -0.3, 0.3);
    if (isTwoLegged(habit) || habit.leaps) {
      this.strut(pitch, over, behind);
      this.stand();
      this.trail(t, alive, tapped, behind);
      return;
    }
    this.bend('hips', (-back.bend * 0.62 - hang * clamp(this.lastRise * 0.05, -0.2, 0.2)) * up, (-behind * habit.sway - round) * up, behind * 0.03 * up);
    this.bend('torso', back.bend * 0.5 * up, (before * habit.sway * -0.7 + round) * up, 0);
    // Its head stays level and looks where it is going, whatever the back is up to.
    const level = -(pitch + back.bend * 0.5) * up + steep * 0.9;
    const nod = habit.nod * going * Math.cos(walker.round * PI * 4 - 0.6) * up;
    this.bend('neck', level * 0.45 + nod, round * 0.6 * up, 0);
    this.bend(named.has('nape') ? 'nape' : 'head', level * 0.45 - nod * 0.5, round * 0.5 * up, 0);

    for (const { blade, foot } of this.limbs) {
      const plate = blade ? named.get(blade)?.bone : null;
      if (!plate) continue;
      this.bend(blade as string, -foot.swing * 0.2 * going * up, 0, 0);
      plate.position.y += (foot.air < 0 ? 1 : -1) * habit.blades * hips * going * up;
    }
    this.stand();
    this.trail(t, alive, tapped, behind);
  }

  /** A body on two legs swings its hips, and its head stays level and waits for it. */
  private strut(pitch: number, over: number, behind: number): void {
    const { walker, habit, named, up, hips } = this;
    const { going, turning } = walker;
    this.bend('hips', 0, -behind * habit.sway * up, 0);
    // The tail of a dinosaur keeps its balance. A bird is stiff.
    this.bend('torso', 0, (clamp(turning * 0.05, -0.15, 0.15) + behind * habit.sway * 0.4) * up, 0);
    const neck = named.get('neck');
    if (!neck) return;
    const above = named.get('nape') ?? named.get('head');
    const long = max(0.05, above ? above.home.length() * (named.has('nape') ? 2 : 1) : 0.2);
    const reach = habit.bob ? clamp((bobAt(walker.round) * habit.bob * hips * clamp(abs(walker.drift.on) * 0.8) * going) / long, -0.6, 0.6) : 0;
    const round = clamp(turning * 0.08, -0.3, 0.3);
    // The neck leans out and the head turns back by as much, so that it looks straight ahead all the while.
    this.bend('neck', (reach - pitch * 0.5 + this.leapt * 0.08) * up, round * 0.5 * up, over * 0.5 * up);
    if (named.has('nape')) this.bend('nape', -reach * 0.4 * up, 0, 0);
    this.bend('head', (-reach * (named.has('nape') ? 0.6 : 1) - pitch * 0.5 - this.leapt * 0.08) * up, round * 0.5 * up, over * 0.5 * up);
  }

  /** On the way up, no paw and no hock goes through the ground. */
  private clear(body: Bone): void {
    let low = 0;
    for (const { bones, toe, sole } of this.limbs) {
      low = min(low, this.inModel(toe.bone, spare).y - sole);
      if (bones[2]) low = min(low, this.inModel(bones[2].bone, spare).y - sole);
    }
    body.position.y -= low;
  }

  /** What it holds in its paws goes along in its mouth: `at` is where that is, on the model as it stands. */
  hold(name: string, at: Vector3): void {
    const { up, named } = this;
    const [thing, head] = [named.get(name)?.bone, named.get('head')];
    if (!thing || !head || up <= 0) return;
    this.inModel(head.bone, spare);
    held.identity();
    for (let bone: Bone | null = head.bone; bone && bone.isBone; bone = bone.parent as Bone | null) held.premultiply(bone.quaternion);
    goal.copy(at).sub(this.placeOf(head)).applyQuaternion(held).add(spare);
    thing.position.lerp(goal, smoothstep(0, 0.7, up));
    thing.quaternion.slerp(held, up);
  }

  /** Every foot goes where the walker wants it, and the joints above it follow. */
  private stand(): void {
    const { up, hips, habit } = this;
    const { hang, going, way } = this.walker;
    const fold = habit.fold * (0.5 + 0.5 * way.brisk);
    const all = this.isPlaced ? smoothstep(0, 0.55, up) : 0;
    const free = 1 - smoothstep(0.1, 0.7, this.rears.at);
    this.frames.clear();
    let short = 0;
    if (all <= 0) {
      this.short = 0;
      return;
    }
    for (const { foot, from, bones, toe, leg, across, sole, isFront } of this.limbs) {
      const much = isFront ? all * free : all;
      const frame = this.frameOf(from);
      const [first, second, third] = bones;
      held.setFromRotationMatrix(frame);
      goal.set(foot.at.x, foot.at.y, foot.at.z).multiplyScalar(this.scale).applyMatrix4(this.inward);
      goal.y += sole;
      // What leaps takes its feet along. The hind ones are the last to leave the ground, and trail behind.
      if (foot.air >= 0 && this.leapt > 0) {
        goal.y += this.leapt * hips * (isFront ? 0.8 : 0.2 + 0.75 * smoothstep(0.1, 0.8, foot.air));
        if (!isFront) goal.z -= sin(PI * clamp(foot.air / 0.75)) * hips * 0.42 * min(1, this.leapt * 2);
      }
      if (hang > 0.01) this.tuck(isFront, hang);
      // As seen from where the leg starts.
      goal.sub(spare.copy(first.bone.position).applyMatrix4(frame)).applyQuaternion(whole.copy(held).invert());
      const down = sqrt(max(1e-6, goal.x * goal.x + goal.y * goal.y - across * across));
      const out = atan2(goal.x, -goal.y) - atan2(across, down);
      const inAir = foot.air >= 0 ? foot.air : 0;
      const folded = foot.air >= 0 ? sin(PI * inAir ** 0.72) * fold : hang * fold * 0.5;
      const push = foot.air < 0 ? smoothstep(-0.25, -1, foot.swing) * going : 0;
      const side = { up: -down, on: goal.z };
      const bend = isFront && third
        ? foreLeg(leg, side, -foot.swing * 0.16 + push * 0.42 + folded * (0.4 + 0.6 * smoothstep(1, 0.55, inAir)) - smoothstep(0.7, 1, inAir) * 0.12)
        : hindLeg(leg, side, folded * 0.36);
      const far = hypot(side.up, side.on);
      const reach = leg.reduce((sum, part) => sum + hypot(part.up, part.on), 0) * (isFront ? 0.965 : 0.975);
      if (foot.air < 0 && much > 0.5 && far > reach && abs(side.on) < reach) short = max(short, (down - sqrt(max(0, reach * reach - side.on * side.on))) / hips);
      // Outwards first, then backwards: every joint below only opens and closes.
      turn.setFromAxisAngle(Z, out).multiply(whole.setFromAxisAngle(X, bend[0]));
      first.bone.quaternion.slerp(turn, much);
      second.bone.quaternion.slerp(turn.setFromAxisAngle(X, bend[1] - bend[0]), much);
      if (third) third.bone.quaternion.slerp(turn.setFromAxisAngle(X, bend[2] - bend[1]), much);
      // The sole lies flat on the page, and hangs from the leg in between.
      held.multiply(turn.setFromAxisAngle(Z, out)).multiply(whole.setFromAxisAngle(X, third ? bend[2] : bend[1])).invert();
      const loose = foot.air >= 0 ? sin(PI * inAir ** 0.8) : hang;
      const flat = whole.copy(this.facing).multiply(turn.setFromAxisAngle(Y, foot.heading)).multiply(turn.setFromAxisAngle(X, loose * 0.75 - smoothstep(0.72, 1, inAir) * 0.2));
      toe.bone.quaternion.slerp(held.multiply(flat), much);
    }
    // It keeps just low enough for its legs to reach the ground, and does not bob up and down for it.
    this.short = short > 0 ? ease(this.short, min(0.16, this.short + short), 9, this.dt) : ease(this.short, 0, 0.7, this.dt);
  }

  /** In the air its legs gather and reach by how it is flying: hind legs trail on the way up, and fore legs reach for the ground on the way down. */
  private tuck(isFront: boolean, hang: number): void {
    const { hips, lastRise, isOnFeet, habit } = this;
    if (isTwoLegged(habit) || habit.leaps) {
      // A bird in the air folds its legs away under its tail.
      goal.y += hips * hang * 0.5;
      goal.z -= hips * hang * 0.55;
      return;
    }
    if (!isOnFeet) return;
    const up = clamp(lastRise * 0.35 + 0.5);
    goal.y += hips * hang * (isFront ? 0.08 + 0.24 * up : 0.24 - 0.16 * up);
    goal.z += hips * hang * (isFront ? 0.22 - 0.1 * up : 0.24 - 0.62 * up);
  }

  private frameOf(name: string): Matrix4 {
    const known = this.frames.get(name);
    if (known) return known;
    const { bone } = this.named.get(name) as Hinge;
    bone.updateMatrix();
    const above = bone.parent as Bone | null;
    const frame = above && this.named.has(above.name) ? this.frameOf(above.name).clone().multiply(bone.matrix) : bone.matrix.clone();
    this.frames.set(name, frame);
    return frame;
  }

  /** The tail and the ears come after everything else. */
  private trail(t: number, alive: number, tapped: number, behind: number): void {
    const { walker, tail, dt, up } = this;
    const { going, turning } = walker;
    const wag = sin(t * (2.2 + 8 * tapped)) * (0.1 + 0.36 * tapped) * alive * (1 - going * 0.6);
    let yaw = wag + clamp(-turning * 0.12, -0.5, 0.5) + behind * 0.16 * up;
    let pitch = clamp(walker.drift.on * 0.012, 0, 0.3) * up + clamp(this.dip.speed * 0.14, -0.3, 0.3);
    // However many joints it has, it swings as far, and every one a little later than the one before.
    const share = min(1, 2.4 / max(1, tail.length));
    tail.forEach((link, i) => {
      link.yaw = pull(link.yaw, yaw, (11 - i * 1.4 * share) / share ** 0.5, 0.34, dt);
      link.pitch = pull(link.pitch, pitch, (12 - i * 1.4 * share) / share ** 0.5, 0.32, dt);
      this.bend(`tail${i + 1}`, link.pitch.at * share, link.yaw.at * (i ? 0.8 : 1) * share, 0);
      yaw = link.yaw.at;
      pitch = link.pitch.at * 0.6 ** share;
    });
    const back = walker.back();
    this.ears = pull(this.ears, clamp((back.shoulders * 4 + this.dip.speed * 0.2) * up, -0.4, 0.4), 16, 0.28, dt);
    for (const side of ['L', 'R']) this.bend(`ear${side}`, -this.ears.at, 0, 0);
  }
}
