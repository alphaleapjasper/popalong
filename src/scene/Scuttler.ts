import { Matrix4, Quaternion, Vector3, type Bone } from 'three';
import { habitOf, type Habit } from '../core/gaits';
import { clamp } from '../core/spring';
import { Walker, type Course, type Foot } from '../core/walker';
import type { Carried, Hinge } from './Carriage';

const { abs, acos, sin } = Math;

interface Leg {
  readonly foot: Foot;
  readonly upper: Bone;
  readonly lower: Bone;
  /** Where its tip is, as seen from the knee. */
  readonly tip: Vector3;
}

const [hip, knee, end, goal, spare, axis] = Array.from({ length: 6 }, () => new Vector3()) as [Vector3, Vector3, Vector3, Vector3, Vector3, Vector3];
const [one, two] = [new Quaternion(), new Quaternion()];
/** How high a tip is held over the ground, so that its point just touches it. */
const TOUCH = 0.006;

/** Where the tip of a leg is, and, if it is held up in the air there, where on the ground it belongs: to the left, and towards the nose. */
type Tip = readonly [number, number, number, number?, number?];

/** Six or eight legs that step in turn, whichever way their owner goes. */
export class Scuttler {
  readonly walker: Walker;
  private readonly legs: readonly Leg[];
  private readonly inward = new Matrix4();
  private scale = 1;
  private isPlaced = false;

  static for(named: ReadonlyMap<string, Hinge>, tips: unknown): Scuttler | null {
    const habit = habitOf('crab');
    return tips && habit ? new Scuttler(named, habit, tips as Readonly<Record<string, Tip>>) : null;
  }

  private constructor(named: ReadonlyMap<string, Hinge>, habit: Habit, tips: Readonly<Record<string, Tip>>) {
    const legs = Object.entries(tips).flatMap(([name, at]) => {
      const [upper, lower] = [named.get(`walk${name}`), named.get(`shin${name}`)];
      return upper && lower ? [{ name, upper, lower, at: new Vector3(at[0], at[1], at[2]), left: at[3] ?? at[0], on: at[4] ?? at[2] }] : [];
    });
    const body = named.get('body')?.home ?? new Vector3();
    const high = legs.reduce((sum, { upper }) => sum + upper.home.y + body.y, 0) / Math.max(1, legs.length);
    this.walker = new Walker(habit, high, legs.map(({ name, left, on }) => ({ left, on, front: false, turn: (Number(name[0]) + (name.endsWith('L') ? 0 : 1)) % 2 ? 2 : 0 })));
    this.legs = legs.map(({ upper, lower, at }, i) => ({ foot: this.walker.feet[i] as Foot, upper: upper.bone, lower: lower.bone, tip: at.clone().sub(body).sub(upper.home).sub(lower.home) }));
  }

  get unhurried(): number {
    return 0.24;
  }

  update(dt: number, carried: Carried | null): void {
    this.isPlaced = carried !== null;
    if (!carried) return;
    const { scale, ground } = carried;
    this.scale = scale;
    this.inward.copy(carried.inward);
    const course: Course = { x: carried.x / scale, z: carried.z / scale, heading: carried.heading, ground: (x, z) => ground(x * scale, z * scale) / scale, aloft: carried.aloft || !carried.onFeet, rising: 0, pace: null };
    this.walker.update(dt, course);
  }

  apply(body: Bone | undefined, t: number): void {
    if (!this.isPlaced || !body) return;
    const { walker } = this;
    body.position.y += abs(sin(walker.round * Math.PI * 2)) * 0.012 * walker.going;
    body.quaternion.multiply(two.setFromAxisAngle(axis.set(0, 0, 1), sin(walker.round * Math.PI * 2) * 0.03 * walker.going + sin(t * 0.7) * 0.006));
    if (walker.hang > 0.6) return;
    for (const { foot, upper, lower, tip } of this.legs) {
      goal.set(foot.at.x, foot.at.y, foot.at.z).multiplyScalar(this.scale).applyMatrix4(this.inward);
      goal.y += TOUCH;
      this.reach(upper, lower, tip);
    }
  }

  private reach(upper: Bone, lower: Bone, tip: Vector3): void {
    this.where(upper, hip.set(0, 0, 0));
    this.where(lower, knee.set(0, 0, 0));
    this.where(lower, end.copy(tip));
    const [a, b] = [knee.distanceTo(hip), end.distanceTo(knee)];
    const far = clamp(goal.distanceTo(hip), abs(a - b) * 1.05 + 1e-5, (a + b) * 0.995);
    const angle = (c: number): number => acos(clamp((a * a + b * b - c * c) / (2 * a * b), -1, 1));
    axis.copy(knee).sub(hip).cross(spare.copy(end).sub(knee)).normalize();
    this.turnOf(upper, one).invert();
    lower.quaternion.premultiply(two.setFromAxisAngle(axis.applyQuaternion(one), angle(end.distanceTo(hip)) - angle(far)));
    this.where(lower, end.copy(tip));
    this.turnOf(upper.parent as Bone, one).invert();
    end.sub(hip).normalize().applyQuaternion(one);
    goal.sub(hip).normalize().applyQuaternion(one);
    upper.quaternion.premultiply(two.setFromUnitVectors(end, goal));
  }

  private where(bone: Bone, at: Vector3): void {
    for (let up: Bone | null = bone; up && up.isBone; up = up.parent as Bone | null) {
      up.updateMatrix();
      at.applyMatrix4(up.matrix);
    }
  }

  private turnOf(bone: Bone, into: Quaternion): Quaternion {
    into.identity();
    for (let up: Bone | null = bone; up && up.isBone; up = up.parent as Bone | null) into.premultiply(up.quaternion);
    return into;
  }
}
