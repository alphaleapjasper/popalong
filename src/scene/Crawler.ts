import { Quaternion, Vector3, type Bone } from 'three';
import { clamp, ease, smoothstep } from '../core/spring';
import { Trail } from '../core/trail';
import type { Carried, Hinge } from './Carriage';

const { PI, atan2, cos, exp, hypot, max, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const turn = new Quaternion();
const size = new Vector3();

/** Pulls to every unit it covers. */
const PULLS = 1.5;
/** How far behind its middle the back of its foot bends, where that ends, and where its tail does. */
const BEND = [0.2, 0.8, 1.2] as const;
const MOST_BENT = 0.85;

/** A snail. It has one foot, which never leaves the ground: the head goes first, the shell is hauled after it, and the tail comes the way the rest has gone. */
export class Crawler {
  private readonly trail = new Trail(BEND[2] + 0.3);
  private round = 0;
  private going = 0;
  private ahead = 0;
  private readonly behind: [number, number] = [0, 0];
  private was: { x: number; z: number; heading: number } | null = null;

  static for(named: ReadonlyMap<string, Hinge>, crawls: unknown): Crawler | null {
    return crawls ? new Crawler(named) : null;
  }

  private constructor(private readonly named: ReadonlyMap<string, Hinge>) {}

  /** Seconds that one radian takes it. */
  get unhurried(): number {
    return 1.05;
  }

  update(dt: number, carried: Carried | null): void {
    if (!carried || dt <= 0) return;
    const { scale, heading } = carried;
    const [x, z] = [carried.x / scale, carried.z / scale];
    const { was } = this;
    this.was = { x, z, heading };
    if (!was || hypot(x - was.x, z - was.z) > 1) {
      this.trail.start(x, z, heading);
      return;
    }
    const far = hypot(x - was.x, z - was.z);
    const turned = atan2(sin(heading - was.heading), cos(heading - was.heading));
    this.round += far * PULLS;
    this.trail.add(x, z, heading);
    this.going = ease(this.going, clamp((far / dt) * 5), 5, dt);
    // The head is already on its way round while the rest is still going straight on.
    this.ahead = ease(this.ahead, clamp((turned / dt) * 0.55, -0.6, 0.6), 4, dt);
    const [near, back, end] = BEND.map((d) => this.trail.at(d)) as [{ x: number; z: number }, { x: number; z: number }, { x: number; z: number }];
    const off = (a: { x: number; z: number }, b: { x: number; z: number }, from: number): number => {
      const way = atan2(a.x - b.x, a.z - b.z) - from;
      return clamp(atan2(sin(way), cos(way)), -MOST_BENT, MOST_BENT);
    };
    const first = off(near, back, heading);
    this.behind[0] = ease(this.behind[0], first, 9, dt);
    this.behind[1] = ease(this.behind[1], off(back, end, heading + first), 9, dt);
  }

  /** `tapped` is 1 just after somebody has touched it. */
  apply(t: number, alive: number, tapped: number): void {
    const { going } = this;
    const pull = this.round * PI * 2;
    this.twist('trail1', Y, this.behind[0]);
    this.twist('trail2', Y, this.behind[1]);
    // Reach, and haul. Standing still, it feels about with its head up.
    const neck = this.bone('neck');
    if (neck) neck.scale.z *= 1 + 0.075 * sin(pull) * going + 0.02 * sin(t * 0.6) * alive * (1 - going);
    this.twist('neck', Y, this.ahead * 0.55 + sin(t * 0.43) * 0.09 * alive * (1 - 0.6 * going));
    this.twist('neck', X, (-0.05 - 0.035 * sin(t * 0.57 + 1)) * alive * (1 - going));
    this.twist('head', Y, this.ahead * 0.6 + sin(t * 0.71 + 2) * 0.12 * alive);
    this.twist('head', X, 0.04 * sin(pull + 1.2) * going);
    const shell = this.bone('shell');
    if (shell) {
      // It is heavy: late, and rocking a little every time it is pulled.
      shell.position.z += 0.045 * sin(pull - 1.9) * going;
      this.twist('shell', X, 0.035 * sin(pull - 2.6) * going);
      this.twist('shell', Z, 0.045 * sin(pull / 2) * going + 0.008 * sin(t * 0.8) * alive);
      this.twist('shell', Y, -this.ahead * 0.35);
    }
    for (const [side, sign, late] of [['L', 1, 0], ['R', -1, 2.4]] as const) {
      const stalk = this.bone(`ear${side}`);
      if (!stalk) continue;
      this.twist(`ear${side}`, X, (sin(t * 0.9 + late) * 0.13 + sin(t * 0.37 + late * 2) * 0.1) * alive);
      this.twist(`ear${side}`, Z, (sin(t * 0.66 + late * 1.7) * 0.15 + sign * -0.04) * alive);
      // Whatever it bumps into, it draws in its eyes, and puts them out again slowly. Now and then it does that for no reason.
      const since = (t + late * 2.1) % 9.5;
      const shy = max(smoothstep(0, 0.25, since) * exp(-max(0, since - 0.25) * 1.1) * 0.55 * alive, tapped * 0.75);
      const out = 1 - shy + 0.03 * sin(t * 1.3 + late) * alive;
      stalk.scale.multiply(size.set(0.6 + 0.4 * out, out, 0.6 + 0.4 * out));
    }
  }

  private bone(name: string): Bone | undefined {
    return this.named.get(name)?.bone;
  }

  private twist(name: string, axis: Vector3, by: number): void {
    this.bone(name)?.quaternion.multiply(turn.setFromAxisAngle(axis, by));
  }
}
