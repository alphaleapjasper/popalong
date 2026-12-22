import type { Move } from '../data/types';

/** How a puppet is posed at one instant. Distances are fractions of the puppet's height, except `x`. */
export interface Pose {
  /** Sideways travel: 1 is half the open book. */
  readonly x: number;
  readonly y: number;
  /** Lean in the plane of the paper, radians. */
  readonly tilt: number;
  /** Turn about the upright axis, radians. */
  readonly spin: number;
  readonly scaleX: number;
  readonly scaleY: number;
  /** Curl of the paper towards the reader. */
  readonly bend: number;
  /** 0 stands up, 1 lies flat on the page. */
  readonly fold: number;
}

export const REST: Pose = { x: 0, y: 0, tilt: 0, spin: 0, scaleX: 1, scaleY: 1, bend: 0, fold: 0 };

export const MOVE_SECONDS: Record<Move, number> = {
  hop: 1.0,
  wiggle: 1.0,
  spin: 1.1,
  drive: 2.4,
  fly: 2.0,
  grow: 1.1,
  snuggle: 1.5,
  swim: 2.0,
  stomp: 1.3,
  plod: 2.4,
  swing: 1.6,
  slide: 1.5,
  moonhop: 2.2,
  launch: 2.4,
};

const { sin, cos, PI, abs, max, min } = Math;
const TAU = PI * 2;
const smooth = (t: number): number => t * t * (3 - 2 * t);
const arch = (t: number): number => 4 * t * (1 - t);
/** Rises and falls to zero at both ends, so every move joins its rest pose without a jump. */
const envelope = (t: number): number => sin(PI * t);

function hop(t: number): Partial<Pose> {
  // Crouch, big jump, small jump, settle.
  const bounces = [
    { from: 0.12, to: 0.58, height: 0.42 },
    { from: 0.6, to: 0.86, height: 0.14 },
  ];
  const active = bounces.find((b) => t >= b.from && t < b.to);
  if (active) {
    const local = (t - active.from) / (active.to - active.from);
    const stretch = 0.12 * cos(PI * 2 * local) * (active.height / 0.42);
    return { y: active.height * arch(local), scaleY: 1 + stretch, scaleX: 1 - stretch * 0.6, bend: 0.22 * sin(TAU * local) };
  }
  const crouch = t < 0.12 ? sin((t / 0.12) * PI) : t < 0.6 ? 0.5 : sin(((1 - t) / 0.14) * PI) * 0.4;
  return { scaleY: 1 - 0.14 * crouch, scaleX: 1 + 0.1 * crouch };
}

function drive(t: number): Partial<Pose> {
  const edge = 1.12;
  const leaving = t < 0.5;
  const x = leaving ? edge * smooth(t / 0.5) ** 1.3 : -edge * smooth((1 - t) / 0.5) ** 1.3;
  const fold = smooth(max(0, min(1, (abs(x) - 0.82) / (edge - 0.86))));
  return { x, fold, y: 0.03 * abs(sin(t * PI * 14)) * envelope(t), tilt: -0.05 * envelope(t) * cos(t * PI * 2) };
}

/** Three heavy steps that shake the page. */
function stomp(t: number): Partial<Pose> {
  const step = (t * 3) % 1;
  const side = Math.floor(t * 3) % 2 ? 1 : -1;
  const fade = min(1, (1 - t) * 6);
  const landing = step > 0.7 ? sin(((step - 0.7) / 0.3) * PI) : 0;
  return {
    y: 0.1 * arch(min(1, step / 0.7)) * (step < 0.7 ? 1 : 0),
    tilt: 0.09 * side * sin(PI * step) * fade,
    scaleY: 1 - 0.1 * landing,
    scaleX: 1 + 0.07 * landing,
  };
}

/** Trembles on the pad, climbs out of the picture, then a fresh rocket pops up in its place. */
function launch(t: number): Partial<Pose> {
  if (t < 0.28) return { tilt: 0.025 * sin(t * 180) * envelope(t / 0.28), scaleY: 1 - 0.06 * envelope(t / 0.28) };
  if (t < 0.78) return { y: 3 * ((t - 0.28) / 0.5) ** 2, scaleY: 1.05 };
  return { fold: 1 - smooth((t - 0.78) / 0.22) };
}

/** Up the pole in a hurry, then a long slide down. */
function slide(t: number): Partial<Pose> {
  const y = t < 0.3 ? 0.42 * smooth(t / 0.3) : 0.42 * (1 - min(1, (t - 0.3) / 0.5) ** 2);
  const bump = t > 0.8 ? sin(((t - 0.8) / 0.2) * PI) : 0;
  return { y, scaleY: 1 - 0.12 * bump, scaleX: 1 + 0.08 * bump, tilt: 0.04 * sin(t * TAU * 3) * envelope(t) };
}

const RECIPES: Record<Move, (t: number) => Partial<Pose>> = {
  hop,
  drive,
  stomp,
  launch,
  slide,
  plod: (t) => ({
    x: 0.22 * sin(t * PI) ** 2,
    y: 0.035 * abs(sin(t * PI * 6)) * envelope(t) ** 0.3,
    tilt: 0.06 * sin(t * PI * 6) * envelope(t) ** 0.3,
  }),
  swing: (t) => ({ tilt: 0.3 * sin(t * TAU * 2) * (1 - t) * envelope(t) ** 0.3 }),
  moonhop: (t) => ({
    y: 0.95 * arch(t),
    x: 0.1 * sin(t * TAU) * envelope(t) ** 0.4,
    tilt: 0.2 * sin(t * TAU) * envelope(t),
    scaleY: 1 + 0.05 * envelope(t),
  }),
  wiggle: (t) => ({
    tilt: 0.2 * sin(t * TAU * 3) * (1 - t) * envelope(t) ** 0.4,
    bend: 0.3 * sin(t * TAU * 2) * envelope(t),
    scaleY: 1 + 0.08 * envelope(t),
  }),
  spin: (t) => ({ spin: t < 1 ? TAU * smooth(t) * (t > 0 ? 1 : 0) : 0, y: 0.26 * arch(t), scaleY: 1 + 0.06 * envelope(t) }),
  fly: (t) => ({
    x: 0.34 * sin(t * TAU) * envelope(t) ** 0.3,
    y: 0.5 * envelope(t) * (1 + 0.25 * sin(t * TAU * 2)),
    tilt: -0.28 * sin(t * TAU) * envelope(t) ** 0.5,
    bend: 0.28 * sin(t * TAU * 5) * envelope(t),
  }),
  grow: (t) => {
    const swell = envelope(t) ** 0.6 * (1 + 0.22 * sin(t * TAU * 2.5) * (1 - t));
    return { scaleX: 1 + 0.3 * swell, scaleY: 1 + 0.3 * swell, bend: 0.16 * envelope(t) };
  },
  snuggle: (t) => ({
    scaleY: 1 - 0.1 * envelope(t),
    scaleX: 1 + 0.05 * envelope(t),
    tilt: 0.07 * sin(t * TAU) * envelope(t),
    bend: 0.18 * envelope(t),
  }),
  swim: (t) => ({
    x: 0.13 * sin(t * TAU) * envelope(t) ** 0.4,
    y: 0.2 * envelope(t) * (1 + 0.5 * sin(t * TAU * 1.5)),
    tilt: 0.16 * sin(t * TAU * 2) * envelope(t),
    bend: 0.36 * sin(t * TAU * 2.5) * envelope(t),
  }),
};

/** The pose of a move at `t`, from 0 (just tapped) to 1 (back at rest). */
export function poseAt(move: Move, t: number): Pose {
  if (t <= 0 || t >= 1) return REST;
  return { ...REST, ...RECIPES[move](t) };
}
