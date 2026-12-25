import { clamp, ease, pull, still, type Spring } from './spring';

/** How far a body tips for each unit a second squared of speeding up, braking or cornering, and the most it ever does, in radians. */
const PITCH = { each: 0.0065, most: 0.026 };
const ROLL = { each: 0.009, most: 0.036 };
/** Springs of a heavy vehicle: slow, and not quite damped, so that it rocks once when it stops. */
const STIFF = 9.5;
const DAMPED = 0.36;
const MOST_STEER = 0.55;
/** On two wheels it is the other way round: they fall over unless they lean into a bend, as far as gravity asks for. */
const BIKE = { gravity: 6.5, most: 0.42, stiff: 6.5, damped: 0.75, steer: 0.2 };

export interface Motion {
  /** Where it is, and which way it points, in radians. 0 is towards +z. */
  readonly x: number;
  readonly z: number;
  readonly heading: number;
  /** A shove downwards, as a share of its height. */
  readonly push: number;
}

/** What a vehicle does by itself as it is driven about: its body dips, leans and rocks on its springs, and its wheels steer. */
export class Chassis {
  private was: { x: number; z: number; heading: number } | null = null;
  private speed: [number, number] = [0, 0];
  private tips: Spring = still(0);
  private leans: Spring = still(0);
  private sinks: Spring = still(0);
  /** Turn of the front wheels, in radians. */
  steer = 0;
  /** Ground covered in the last step, forwards. */
  covered = 0;

  /** `long` is the distance between its axles. */
  constructor(private readonly long: number, private readonly onTwoWheels = false) {}

  /** Nose down is above 0. */
  get pitch(): number {
    return this.tips.at;
  }

  /** Leaning to its right is above 0. */
  get roll(): number {
    return this.leans.at;
  }

  /** How far the body has sunk on its springs, as a share of its height. */
  get heave(): number {
    return this.sinks.at;
  }

  update(dt: number, { x, z, heading, push }: Motion): void {
    if (dt <= 0) return;
    const { was } = this;
    this.was = { x, z, heading };
    if (!was) return;
    const [sin, cos] = [Math.sin(heading), Math.cos(heading)];
    const [dx, dz] = [x - was.x, z - was.z];
    this.covered = dx * sin + dz * cos;
    const before = this.speed;
    this.speed = [ease(before[0], dx / dt, 16, dt), ease(before[1], dz / dt, 16, dt)];
    const [ax, az] = [(this.speed[0] - before[0]) / dt, (this.speed[1] - before[1]) / dt];
    const limit = ({ each, most }: typeof PITCH, pull_: number): number => clamp(pull_ * each, -most, most);
    this.tips = pull(this.tips, limit(PITCH, -(ax * sin + az * cos)), STIFF, DAMPED, dt);
    const sideways = ax * cos - az * sin;
    if (this.onTwoWheels) this.leans = pull(this.leans, clamp(-Math.atan(sideways / BIKE.gravity), -BIKE.most, BIKE.most), BIKE.stiff, BIKE.damped, dt);
    else this.leans = pull(this.leans, limit(ROLL, sideways), STIFF * 0.8, DAMPED, dt);
    this.sinks = pull(this.sinks, push * 0.11, STIFF * 1.25, DAMPED, dt);
    const turned = Math.atan2(Math.sin(heading - was.heading), Math.cos(heading - was.heading));
    // The wheels point along the curve it is on. Standing still, they stay where they are.
    const most = this.onTwoWheels ? BIKE.steer : MOST_STEER;
    if (Math.abs(this.covered) > 1e-4) this.steer = ease(this.steer, clamp(Math.atan((turned * this.long) / this.covered), -most, most), 9, dt);
  }
}
