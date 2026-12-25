import { clamp, ease, pull, still, type Spring } from './spring';

const { cos, hypot, sin } = Math;

/** What keeps a thing up decides how it leans: blades that have to tip to go anywhere, wings that bank, a hull on the waves, or a bag of gas with its load hanging below. */
export type CraftKind = 'rotor' | 'wing' | 'hull' | 'bag';

interface Manner {
  /** Radians of nose down for every unit a second of speed, and for every unit a second squared of speeding up. */
  readonly cruise: number;
  readonly thrust: number;
  /** Radians of leaning into a turn, for every unit a second squared sideways. Below 0 it leans out. */
  readonly bank: number;
  readonly most: number;
  /** How quickly it answers, and how soon it stops rocking. */
  readonly stiff: number;
  readonly damped: number;
  /** How far the waves or the wind rock it, in radians, and lift it, as a share of its height. */
  readonly rocks: number;
  readonly lifts: number;
  readonly slow: number;
}

const MANNERS: Readonly<Record<CraftKind, Manner>> = {
  rotor: { cruise: 0.05, thrust: 0.05, bank: 0.06, most: 0.38, stiff: 5, damped: 0.6, rocks: 0.018, lifts: 0.012, slow: 1.3 },
  wing: { cruise: 0, thrust: -0.012, bank: 0.02, most: 0.5, stiff: 5, damped: 0.7, rocks: 0.012, lifts: 0.006, slow: 1.7 },
  hull: { cruise: -0.02, thrust: -0.03, bank: -0.05, most: 0.24, stiff: 3.2, damped: 0.16, rocks: 0.055, lifts: 0.03, slow: 1 },
  bag: { cruise: 0, thrust: -0.05, bank: -0.05, most: 0.22, stiff: 2.3, damped: 0.13, rocks: 0.016, lifts: 0, slow: 0.6 },
};

/** Something that hangs in the air or lies on the water, and has weight. */
export class Craft {
  private was: { x: number; z: number; heading: number } | null = null;
  private speed: [number, number] = [0, 0];
  private tips: Spring = still(0);
  private leans: Spring = still(0);
  private sways = 0;
  readonly steer = 0;
  private readonly manner: Manner;

  constructor(kind: CraftKind) {
    this.manner = MANNERS[kind];
  }

  /** Nose down is above 0. */
  get pitch(): number {
    const { rocks, slow } = this.manner;
    return this.tips.at + rocks * 0.7 * (sin(this.sways * 1.17 * slow) + 0.5 * sin(this.sways * 1.93 * slow + 1));
  }

  /** Leaning to its right is above 0. */
  get roll(): number {
    const { rocks, slow } = this.manner;
    return this.leans.at + rocks * (sin(this.sways * 0.89 * slow + 2) + 0.4 * sin(this.sways * 1.61 * slow));
  }

  /** How far it has gone down, as a share of its height. */
  get heave(): number {
    const { lifts, slow } = this.manner;
    return lifts * (sin(this.sways * 1.31 * slow + 0.7) + 0.35 * sin(this.sways * 2.3 * slow));
  }

  update(dt: number, { x, z, heading }: { readonly x: number; readonly z: number; readonly heading: number }, alive = 1): void {
    if (dt <= 0) return;
    const { was, manner } = this;
    this.was = { x, z, heading };
    this.sways += dt * alive;
    if (!was || hypot(x - was.x, z - was.z) > 1) return;
    const before = this.speed;
    this.speed = [ease(before[0], (x - was.x) / dt, 9, dt), ease(before[1], (z - was.z) / dt, 9, dt)];
    const [ax, az] = [(this.speed[0] - before[0]) / dt, (this.speed[1] - before[1]) / dt];
    const ahead = this.speed[0] * sin(heading) + this.speed[1] * cos(heading);
    const forwards = ax * sin(heading) + az * cos(heading);
    // To its left is above 0. That is what a turn to the left does as well.
    const sideways = clamp(ax * cos(heading) - az * sin(heading), -9, 9);
    const { most } = manner;
    this.tips = pull(this.tips, clamp(ahead * manner.cruise + forwards * manner.thrust, -most, most), manner.stiff, manner.damped, dt);
    this.leans = pull(this.leans, clamp(-sideways * manner.bank, -most, most), manner.stiff, manner.damped, dt);
  }
}
