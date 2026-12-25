import { Matrix4, Quaternion, Vector3, type Bone } from 'three';
import { BONES, clipOf, going, isDown, mirroredAt, mixed, moveAt, turnAt, type Clip, type ClipName, type Turn4 } from '../core/motion';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import type { Carried, Hinge } from './Carriage';

const { abs, acos, atan2, cos, hypot, max, min, sin } = Math;
const STILL = new Quaternion();
const SIDES = ['L', 'R'] as const;
const ARM = /^(arm|elbow|hand)/;
/** Seconds to slip into a gesture, and out of it. */
const INTO = 0.28;

interface Part {
  readonly name: string;
  readonly hinge: Hinge;
  /** Which of the recorded bones it is, and which part of the body it hangs from. */
  readonly index: number;
  readonly above: Part | null;
  /** How it was turned when its owner was made, from how it was in the recordings. */
  readonly made: Quaternion;
  /** How it is turned now, as seen from in front. */
  readonly now: Quaternion;
  /** How far it has shifted while they stand there. */
  readonly shifted: Quaternion;
}

interface Foot {
  readonly side: 'L' | 'R';
  readonly bones: readonly [Hinge, Hinge, Hinge];
  isDown: boolean;
  /** Where it was put down, on the page, and which way it pointed. */
  readonly at: Vector3;
  heading: number;
  /** What is left of the way back to where the recording has it. */
  readonly off: Vector3;
  much: number;
  /** How far it is through a little step to tidy itself up, from 0 to 1, or -1. */
  tidies: number;
}

const four: Turn4 = [0, 0, 0, 1];
const five: Turn4 = [0, 0, 0, 1];
const six: Turn4 = [0, 0, 0, 1];
const [one, two, three] = [new Quaternion(), new Quaternion(), new Quaternion()];
const [hip, knee, ankle, wanted, spare, axis] = Array.from({ length: 6 }, () => new Vector3()) as [Vector3, Vector3, Vector3, Vector3, Vector3, Vector3];

const differ = (to: number, from: number): number => atan2(sin(to - from), cos(to - from));

/** Moves a person the way real people moved, with feet that stay where they are put down. */
export class Person {
  private readonly parts: readonly Part[];
  private readonly feet: readonly Foot[];
  /** How long a leg is, on the model. */
  private readonly leg: number;
  /** Where in a round of two steps they are. */
  private round = 0;
  /** How much of what they do is walking, from 0 to 1. */
  private walks = 0;
  private pace = 0;
  private turning = 0;
  private readonly drift = new Vector3();
  private was: { x: number; z: number; heading: number } | null = null;
  private carried: Carried | null = null;
  private readonly inward = new Matrix4();
  private readonly outward = new Matrix4();
  private gesture: { clip: Clip; time: number; much: number; isOver: boolean; isMirrored: boolean } | null = null;
  private dip: Spring = still(0);
  private wasAloft = false;
  private hang = 0;
  private dt = 0;
  private bows = 0;
  private readonly idle: Clip;
  /** What stands on the ground beside them, and goes where the hand goes that holds it. */
  private readonly tools: readonly { readonly thing: Bone; readonly hand: Bone; readonly at: Vector3 }[];

  static for(named: ReadonlyMap<string, Hinge>, { made, holds, tools }: Readonly<Record<string, unknown>>): Person | null {
    return made && named.has('kneeL') ? new Person(named, made as Readonly<Record<string, readonly [number, number, number, number]>>, typeof holds === 'string' ? holds : '', (tools ?? {}) as Readonly<Record<string, string>>) : null;
  }

  private constructor(named: ReadonlyMap<string, Hinge>, made: Readonly<Record<string, readonly [number, number, number, number]>>, private readonly holds: string, tools: Readonly<Record<string, string>>) {
    const parts = new Map<string, Part>();
    BONES.forEach((name, index) => {
      const hinge = named.get(name);
      if (!hinge) return;
      const parent = hinge.bone.parent?.name ?? '';
      parts.set(name, { name, hinge, index, above: parts.get(parent) ?? null, made: new Quaternion(...(made[name] ?? [0, 0, 0, 1])).invert(), now: new Quaternion(), shifted: new Quaternion() });
    });
    this.parts = [...parts.values()];
    this.feet = SIDES.map((side) => ({
      side, bones: [named.get(`leg${side}`), named.get(`knee${side}`), named.get(`foot${side}`)] as unknown as Foot['bones'],
      isDown: false, at: new Vector3(), heading: 0, off: new Vector3(), much: 0, tidies: -1,
    }));
    const [, lower, foot] = (this.feet[0] as Foot).bones;
    this.leg = lower.home.length() + foot.home.length();
    this.idle = clipOf('stand');
    this.tools = Object.entries(tools).flatMap(([name, hand]) => {
      const [thing, holder] = [named.get(name), named.get(hand)];
      return thing && holder ? [{ thing: thing.bone, hand: holder.bone, at: new Vector3() }] : [];
    });
  }

  /** Plays a recorded gesture, or its mirror image. Returns how many seconds it takes. */
  play(name: ClipName, from = 0, isMirrored = false): number {
    const clip = clipOf(name);
    this.gesture = { clip, time: from * clip.seconds, much: 0, isOver: false, isMirrored };
    return clip.seconds * (1 - from);
  }

  /** Ends whatever gesture is going on. */
  rest(): void {
    if (this.gesture) this.gesture.isOver = true;
  }

  /** Whether an arm has nothing in its hand. */
  isFree(side: 'L' | 'R'): boolean {
    return !this.holds.includes(side);
  }

  update(dt: number, carried: Carried | null): void {
    this.dt = dt;
    this.carried = carried;
    if (!carried || dt <= 0) {
      this.was = null;
      for (const foot of this.feet) foot.isDown = false;
      return;
    }
    this.inward.copy(carried.inward);
    this.outward.copy(carried.outward);
    const { x, z, heading, scale } = carried;
    const { was } = this;
    this.was = { x, z, heading };
    if (!was || hypot(x - was.x, z - was.z) > scale) return;
    const long = this.leg * scale;
    this.drift.set(ease(this.drift.x, (x - was.x) / dt, 14, dt), 0, ease(this.drift.z, (z - was.z) / dt, 14, dt));
    this.turning = ease(this.turning, differ(heading, was.heading) / dt, 12, dt);
    const ahead = (this.drift.x * sin(heading) + this.drift.z * cos(heading)) / long;
    // Turning on the spot takes little steps too.
    const pace = max(hypot(this.drift.x, this.drift.z) / long, abs(this.turning) * 0.16);
    this.pace = pace;
    const goes = pace > 0.12 && carried.onFeet && !carried.aloft;
    this.walks = ease(this.walks, goes ? smoothstep(0.05, 0.75, pace) : 0, goes ? 9 : 7, dt);
    if (goes && this.walks < 0.04) this.round = this.nextUp();
    const way = going(pace);
    const stride = way.far * max(0.45, min(1, pace / 1.03));
    if (goes) this.round += ((ahead < -0.1 ? -1 : 1) * min(pace / stride, 2.1) * dt);
    if (this.wasAloft && !carried.aloft) this.dip = { at: this.dip.at, speed: 1.5 };
    this.wasAloft = carried.aloft;
    this.dip = pull(this.dip, carried.crouch * 0.4, 14, 0.55, dt);
    this.hang = ease(this.hang, carried.aloft ? 1 : 0, 14, dt);
    const { gesture } = this;
    if (gesture) {
      gesture.time += dt;
      const over = gesture.isOver || gesture.time > gesture.clip.seconds - INTO;
      gesture.much = clamp(gesture.much + (over ? -dt : dt) / INTO);
      if (over && gesture.much <= 0) this.gesture = null;
    }
  }

  /** They set off with the foot that is furthest behind. */
  private nextUp(): number {
    const [left, right] = this.feet as [Foot, Foot];
    const behind = ({ at }: Foot): number => at.x * this.drift.x + at.z * this.drift.z;
    return behind(left) < behind(right) ? 0.52 : 0.02;
  }

  get isStill(): boolean {
    return this.walks < 0.02 && !this.gesture && this.hang < 0.02 && abs(this.dip.speed) < 0.01;
  }

  /** The pose has been set. This adds how they stand, walk and wave, before the scene has its way. */
  apply(t: number, alive: number): void {
    const { parts, walks, gesture, leg, idle } = this;
    const body = parts[0]?.hinge.bone;
    if (!body) return;
    for (const { hand, at } of this.tools) this.where(hand, at);
    const way = going(this.pace);
    const small = min(1, max(0.5, this.pace / 1.03));
    const [ax, ay, az] = moveAt(way.from, this.round);
    const [bx, by, bz] = moveAt(way.to, this.round);
    const moves = [ax + (bx - ax) * way.mix, ay + (by - ay) * way.mix, az + (bz - az) * way.mix].map((q) => q * walks * small);
    const share = gesture ? gesture.time / gesture.clip.seconds : 0;
    const much = gesture ? smoothstep(0, 1, gesture.much) * (1 - walks) : 0;
    if (gesture) moveAt(gesture.clip, share).forEach((q, i) => (moves[i] = (moves[i] ?? 0) * (1 - much) + (gesture.isMirrored && i === 0 ? -q : q) * much));
    const rest = (t % idle.seconds) / idle.seconds;
    const calm = alive * (1 - walks) * (1 - much);
    moveAt(idle, rest).forEach((q, i) => (moves[i] = (moves[i] ?? 0) + q * calm));
    body.position.add(spare.set((moves[0] ?? 0) * leg, ((moves[1] ?? 0) - this.dip.at) * leg, (moves[2] ?? 0) * leg));

    for (const part of parts) {
      const { name, hinge: { bone }, index, above, made, now } = part;
      one.copy(bone.quaternion);
      const side = name.at(-1) as 'L' | 'R';
      const isHeld = ARM.test(name) && !this.isFree(side);
      const from = above ? three.copy(above.now).invert() : three.identity();
      if (walks > 0.001 && !isHeld) {
        mixed(turnAt(way.from, index, this.round, four), turnAt(way.to, index, this.round, five), way.mix, six);
        two.set(...six).multiply(made).premultiply(from);
        one.slerp(two, walks * (ARM.test(name) ? 1 : small));
      }
      if (much > 0.001 && gesture && !isHeld) one.slerp(two.set(...(gesture.isMirrored ? mirroredAt : turnAt)(gesture.clip, index, share, four)).multiply(made).premultiply(from), much);
      if (calm > 0.001) {
        // How they shift about while they stand there, on top of however that is: as much more than the part it hangs from.
        const seen = above ? above.now : STILL;
        two.set(...turnAt(idle, index, rest, four)).multiply(three.set(...turnAt(idle, index, 0, five)).invert());
        part.shifted.copy(two);
        if (above) two.multiply(three.copy(above.shifted).invert());
        two.multiply(seen).premultiply(three.copy(seen).invert());
        one.premultiply(two.slerp(STILL, 1 - calm));
      }
      bone.quaternion.copy(one);
      now.copy(above ? above.now : STILL).multiply(one);
    }
    this.lean(body);
    this.plant();
    // A staff is lifted a little with every other step, and set down again.
    const lifted = max(0, sin((this.round - 0.1) * Math.PI * 2)) * 0.035 * walks;
    for (const { thing, hand, at } of this.tools) thing.position.add(this.where(hand, spare).sub(at)).y += lifted;
  }

  /** Bends at the hips and in the back. The seat goes backwards, so that nobody falls over. */
  private lean(body: Bone): void {
    const bow = this.carried?.bow ?? 0;
    this.bows = ease(this.bows, bow, 16, this.dt);
    if (abs(this.bows) < 0.004) return;
    const back = this.parts.find(({ name }) => name === 'torso')?.hinge.bone;
    const head = this.parts.find(({ name }) => name === 'head')?.hinge.bone;
    body.quaternion.multiply(two.setFromAxisAngle(axis.set(1, 0, 0), this.bows * 0.42));
    back?.quaternion.multiply(two.setFromAxisAngle(axis.set(1, 0, 0), this.bows * 0.62));
    head?.quaternion.multiply(two.setFromAxisAngle(axis.set(1, 0, 0), this.bows * 0.12));
    body.position.z -= sin(this.bows) * 0.24 * this.leg;
    body.position.y -= (1 - cos(this.bows)) * 0.12 * this.leg;
  }

  /** Keeps every foot that is on the ground where it was put down. */
  private plant(): void {
    const { carried, dt, walks, hang, feet } = this;
    if (!carried) return;
    const way = going(this.pace);
    const clip = way.mix > 0.5 ? way.to : way.from;
    const { ground, scale, heading, x, z } = carried;
    const base = ground(x, z);
    for (const foot of feet) {
      const { bones, side, at, off } = foot;
      const [upper, lower, end] = bones;
      this.where(upper.bone, hip);
      this.where(lower.bone, knee);
      this.where(end.bone, ankle);
      wanted.copy(ankle).applyMatrix4(this.outward);
      const free = wanted.clone();
      const isDown_ = carried.onFeet && !carried.aloft && hang < 0.3 && (walks < 0.12 || isDown(clip, this.round, side));
      if (isDown_ && !foot.isDown) {
        // It comes down where it is now, on its way from where it was let go.
        at.copy(free).add(spare.copy(off).multiplyScalar(foot.much));
        foot.heading = heading;
      }
      if (isDown_) {
        const long = this.leg * scale;
        const away = hypot(at.x - free.x, at.z - free.z);
        // Nobody can stay behind for ever, and nobody stops with one foot behind the other.
        if (away > long * 0.45) at.lerp(free, 1 - Math.exp(-10 * dt));
        else if (walks < 0.12 && foot.tidies < 0 && (away > long * 0.07 || abs(differ(heading, foot.heading)) > 0.5) && feet.every(({ tidies }) => tidies < 0)) foot.tidies = 0;
        let lifted = 0;
        if (foot.tidies >= 0) {
          foot.tidies += dt / 0.36;
          at.lerp(free, 1 - Math.exp(-13 * dt * smoothstep(0, 0.4, foot.tidies)));
          lifted = sin(clamp(foot.tidies) * Math.PI) * 0.07 * long;
          if (foot.tidies >= 1) {
            foot.tidies = -1;
            foot.heading = heading;
          }
        }
        wanted.set(at.x, free.y + lifted, at.z);
        off.copy(at).sub(free).setY(0);
        foot.much = 1;
      } else {
        foot.tidies = -1;
        foot.much = ease(foot.much, 0, 9, dt);
        wanted.add(spare.copy(off).multiplyScalar(foot.much));
      }
      foot.isDown = isDown_;
      if (!carried.aloft) wanted.y += ground(wanted.x, wanted.z) - base;
      wanted.applyMatrix4(this.inward);
      this.reach(foot);
    }
  }

  /** Bends a leg so that its ankle is where it is `wanted`. The foot keeps pointing the way it did. */
  private reach({ bones }: Foot): void {
    const [upper, lower, end] = bones;
    const [a, b] = [knee.distanceTo(hip), ankle.distanceTo(knee)];
    const far = clamp(wanted.distanceTo(hip), abs(a - b) * 1.05 + 1e-5, (a + b) * 0.9985);
    const bent = acos(clamp((a * a + b * b - ankle.distanceToSquared(hip)) / (2 * a * b), -1, 1));
    const needed = acos(clamp((a * a + b * b - far * far) / (2 * a * b), -1, 1));
    this.turnOf(end.bone, three);
    // The knee opens and closes about its own hinge.
    axis.copy(knee).sub(hip).cross(spare.copy(ankle).sub(knee));
    if (axis.lengthSq() < 1e-8) axis.set(1, 0, 0);
    axis.normalize();
    this.turnOf(upper.bone, one);
    const inThigh = spare.copy(axis).applyQuaternion(one.invert());
    lower.bone.quaternion.premultiply(two.setFromAxisAngle(inThigh, bent - needed));
    // Then the whole leg swings from the hip.
    this.where(end.bone, ankle);
    const above = upper.bone.parent as Bone;
    this.turnOf(above, one).invert();
    const [from, to] = [ankle.sub(hip).normalize().applyQuaternion(one), wanted.clone().sub(hip).normalize().applyQuaternion(one)];
    upper.bone.quaternion.premultiply(two.setFromUnitVectors(from, to));
    this.turnOf(lower.bone, one).invert();
    end.bone.quaternion.copy(one.multiply(three));
  }

  private where(bone: Bone, into: Vector3): Vector3 {
    into.set(0, 0, 0);
    for (let at: Bone | null = bone; at && at.isBone; at = at.parent as Bone | null) {
      at.updateMatrix();
      into.applyMatrix4(at.matrix);
    }
    return into;
  }

  private turnOf(bone: Bone, into: Quaternion): Quaternion {
    into.identity();
    for (let at: Bone | null = bone; at && at.isBone; at = at.parent as Bone | null) into.premultiply(at.quaternion);
    return into;
  }

  /** For their owner, to turn about on the spot. */
  get unhurried(): number {
    return 0.26;
  }
}

