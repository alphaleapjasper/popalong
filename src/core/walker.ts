/** Feet that are put down on the ground and stay there until it is their turn again. The body goes where the story takes it, and they keep up. */

import { backAt, between, liftAt, partOf, reachAt, wayOf, type Habit, type Pace, type Way } from './gaits';
import { clamp, ease } from './spring';

const { abs, atan2, cos, hypot, max, min, sin } = Math;

/** Where a foot belongs when its owner stands still: to the left, and towards the nose. */
export interface Footing {
  readonly left: number;
  readonly on: number;
  readonly front: boolean;
  /** Where in the round of steps it comes down: one of the beats of a way of going. */
  readonly turn?: number;
}

export interface Foot extends Footing {
  /** Where it is on the page. */
  readonly at: { x: number; y: number; z: number };
  /** Which way it points. */
  heading: number;
  /** How far it is on its way through the air, from 0 to 1, or -1 on the ground. */
  air: number;
  /** How far it has come forward out of the reach behind it: 1 as it lands, -1 as it leaves. */
  swing: number;
  /** Where in the round of steps it comes down. */
  readonly turn: number;
  readonly from: { x: number; y: number; z: number };
  hasGone: boolean;
}

/** Where the body is, and what it has been asked to do. */
export interface Course {
  readonly x: number;
  readonly z: number;
  /** Radians. 0 is towards the reader. */
  readonly heading: number;
  /** Off the ground, jumping or falling. */
  readonly aloft: boolean;
  /** How fast it is rising, in hip heights a second. */
  readonly rising: number;
  readonly pace: Pace | null;
  /** How high the ground is there. */
  readonly ground: (x: number, z: number) => number;
}

const STANDING = 0.05;
/** How far a foot may be from where it belongs before its owner shifts it, in hip heights. */
const UNTIDY = 0.13;
/** How far behind a foot may be left, in hip heights. */
const STRETCH = 0.66;

const differ = (to: number, from: number): number => atan2(sin(to - from), cos(to - from));

export class Walker {
  readonly feet: readonly Foot[];
  way: Way;
  /** How many strides it has taken. The part after the point is where it is in this one. */
  round = 0;
  /** 0 standing, 1 on the move. */
  going = 0;
  /** Hip heights a second, forwards and to the left. */
  readonly drift = { on: 0, left: 0 };
  /** Radians a second. */
  turning = 0;
  /** Where its weight is, to the left of its middle, in hip heights. */
  weight = 0;
  /** 0 on the ground, 1 well clear of it. */
  hang = 0;
  /** Called with every foot that comes down. */
  onStep: ((foot: Foot) => void) | null = null;
  private was: { x: number; z: number; heading: number } | null = null;
  private isGoing = false;
  private readonly speed = { x: 0, z: 0 };
  private readonly spread: number;

  constructor(readonly habit: Habit, readonly hips: number, footings: readonly Footing[]) {
    this.way = wayOf(habit, 0);
    this.feet = footings.map((footing) => ({
      ...footing,
      at: { x: 0, y: 0, z: 0 }, from: { x: 0, y: 0, z: 0 }, heading: 0, air: -1, swing: 0, hasGone: false,
      turn: footing.turn ?? (footing.left < 0 ? 2 : 0) + (footing.front ? 1 : 0),
    }));
    this.spread = max(...footings.map(({ left, on }) => hypot(left, on)));
  }

  /** Puts every foot where it belongs, at once. */
  stand({ x, z, heading, ground }: Course): void {
    for (const foot of this.feet) {
      this.belongs(foot, x, z, heading, foot.at);
      foot.at.y = ground(foot.at.x, foot.at.z);
      foot.heading = heading;
      foot.air = -1;
      foot.swing = 0;
      foot.hasGone = false;
    }
    this.was = { x, z, heading };
    this.speed.x = this.speed.z = this.turning = this.going = this.weight = this.hang = 0;
    this.isGoing = false;
  }

  /** Whether every foot is where it belongs, and staying there. */
  get isStill(): boolean {
    return !this.isGoing && this.going < 0.02 && this.hang < 0.02 && this.feet.every(({ air }) => air < 0);
  }

  update(dt: number, course: Course): void {
    const { was, hips, feet, speed } = this;
    const { x, z, heading, ground } = course;
    if (!was || hypot(x - was.x, z - was.z) > hips * 3) return this.stand(course);
    if (dt <= 0) return;
    speed.x = ease(speed.x, (x - was.x) / dt, 22, dt);
    speed.z = ease(speed.z, (z - was.z) / dt, 22, dt);
    this.turning = ease(this.turning, differ(heading, was.heading) / dt, 18, dt);
    this.was = { x, z, heading };
    this.drift.on = (speed.x * sin(heading) + speed.z * cos(heading)) / hips;
    this.drift.left = (speed.x * cos(heading) - speed.z * sin(heading)) / hips;

    const pace = max(hypot(speed.x, speed.z), abs(this.turning) * this.spread * 0.7) / hips;
    const goes = pace > STANDING && !course.aloft;
    this.going = ease(this.going, goes ? clamp(pace / 0.7) : 0, 9, dt);
    this.way = between(this.way, wayOf(this.habit, pace, course.pace), 1 - Math.exp(-7 * dt));
    if (goes && !this.isGoing) this.setOff();
    this.isGoing = goes;
    if (goes) this.round += dt / this.way.time;
    this.fly(dt, course);
    for (const foot of feet) this.move(foot, dt, course);

    const down = feet.filter(({ air }) => air < 0);
    const middle = down.length ? down.reduce((sum, { left }) => sum + left, 0) / down.length : 0;
    this.weight = ease(this.weight, middle / hips, 7, dt);
    // Terrain can change under a foot that has just been put down.
    for (const foot of down) if (this.hang < 0.02) foot.at.y = ground(foot.at.x, foot.at.z);
  }

  /** How the back moves now. */
  back(): ReturnType<typeof backAt> {
    const { hips, shoulders, bend } = backAt(this.way, this.round);
    const { going } = this;
    return { hips: hips * going, shoulders: shoulders * going, bend: bend * going };
  }

  private belongs({ left, on }: Footing, x: number, z: number, heading: number, into: { x: number; z: number }): void {
    into.x = x + sin(heading) * on + cos(heading) * left;
    into.z = z + cos(heading) * on - sin(heading) * left;
  }

  /** The first to move is the fore foot that is furthest behind, or a hind foot if there is no other. */
  private setOff(): void {
    const { way, feet, speed } = this;
    const front = feet.filter((foot) => foot.front);
    const behind = ({ at }: Foot): number => at.x * speed.x + at.z * speed.z;
    const [first] = [...(front.length ? front : feet)].sort((a, b) => behind(a) - behind(b));
    if (!first) return;
    this.round = Math.floor(this.round) + (way.beats[first.turn] ?? 0) + (first.front ? way.fore : way.hind);
    for (const foot of feet) foot.hasGone = foot !== first && partOf(this.round, way.beats[foot.turn] ?? 0) > (foot.front ? way.fore : way.hind);
  }

  private fly(dt: number, { aloft }: Course): void {
    const before = this.hang;
    this.hang = aloft ? ease(this.hang, 1, 16, dt) : ease(this.hang, 0, 26, dt);
    if (aloft || before < 0.02) return;
    // Back on the ground: every foot stays where it comes down.
    if (before > 0.5 && this.hang <= 0.5) for (const foot of this.feet) this.onStep?.(foot);
  }

  private move(foot: Foot, dt: number, course: Course): void {
    const { way, hips, speed, turning } = this;
    const { x, z, heading, ground } = course;
    const down = foot.front ? way.fore : way.hind;
    const where = partOf(this.round, way.beats[foot.turn] ?? 0);
    const spot = { x: 0, z: 0 };
    this.belongs(foot, x, z, heading, spot);
    if (this.hang > 0.02 && (course.aloft || foot.air >= 0)) {
      // In the air a foot goes along with the body. It is put down wherever that comes to the ground.
      foot.at.x = spot.x;
      foot.at.z = spot.z;
      foot.at.y = ground(spot.x, spot.z);
      foot.heading = heading;
      foot.air = -1;
      foot.swing = 0;
      foot.hasGone = true;
      return;
    }
    const off = hypot(foot.at.x - spot.x, foot.at.z - spot.z) / hips;
    if (foot.air < 0) {
      if (where < down) foot.hasGone = false;
      const isDue = this.isGoing ? (!foot.hasGone && where >= down && where < down + (1 - down) * 0.7) || (off > STRETCH && this.partnerIsDown(foot)) : (off > UNTIDY || abs(differ(heading, foot.heading)) > 0.4) && this.feet.every(({ air }) => air < 0);
      foot.swing = clamp(((foot.at.x - spot.x) * sin(heading) + (foot.at.z - spot.z) * cos(heading)) / (hips * 0.5), -1, 1);
      if (!isDue) return;
      foot.hasGone = true;
      foot.air = 0;
      Object.assign(foot.from, foot.at);
    }
    const lasts = this.isGoing ? (1 - down) * way.time : min(0.42 * way.time, 0.5);
    foot.air += dt / max(0.05, lasts);
    const left = max(0, 1 - foot.air) * lasts;
    // It comes down ahead of where it belongs, so that it is as far behind by the time it leaves again.
    const lead = min((down * way.time) / 2, (0.5 * hips) / max(1e-4, hypot(speed.x, speed.z))) * (this.isGoing ? 1 : 0);
    const later = heading + turning * min(0.4, left + lead);
    this.belongs(foot, x + speed.x * (left + lead), z + speed.z * (left + lead), later, spot);
    const share = reachAt(foot.air);
    foot.at.x = foot.from.x + (spot.x - foot.from.x) * share;
    foot.at.z = foot.from.z + (spot.z - foot.from.z) * share;
    const high = this.habit.lift * hips * (0.6 + 0.4 * way.brisk);
    foot.at.y = foot.from.y + (ground(spot.x, spot.z) - foot.from.y) * share + liftAt(foot.air) * high;
    foot.heading += differ(later, foot.heading) * share;
    this.belongs(foot, x, z, heading, spot);
    foot.swing = clamp(((foot.at.x - spot.x) * sin(heading) + (foot.at.z - spot.z) * cos(heading)) / (hips * 0.5), -1, 1);
    if (foot.air < 1) return;
    foot.air = -1;
    this.onStep?.(foot);
  }

  private partnerIsDown(foot: Foot): boolean {
    return this.feet.every((other) => other === foot || other.front !== foot.front || other.air < 0);
  }
}
