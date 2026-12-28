import { clamp } from '../core/spring';

/**
 * How somebody goes up a ladder. A foot goes first, the hand across from it follows while that foot is still in the air, and the next foot leaves
 * as soon as the hand has hold. Every hand and every foot passes one rung. So most of the time two or three of her four hold on, and she keeps rising.
 */
const { cos, exp, floor, PI, sin } = Math;

/**
 * Worked out by `studio/shots/climb.py`: a body with the weight of a firefighter, on this ladder, that goes up with as little effort as it can.
 * When hands and feet move is what was measured on people: a foot stands for about 61% of the time. Metres, radians, and shares of a step.
 */
export const CLIMB = {
  /** How steep that ladder was. */
  steep: 1.2915,
  /** From the rung she is on to her hip joints, along the ladder, and how far those are from it. */
  high: 0.7480, off: 0.4699,
  /** How she rises faster and slower, how she comes nearer and goes away again, how far she leans towards the ladder, and how that changes. */
  rise: [-0.0805, -0.0210, -0.0112, -0.0238], sway: [0.0002, -0.0143, 0.0013, -0.0002], lean: 0.2332, nod: [-0.0043, 0.0417, 0.0032, 0.0096],
  /** How far a foot or a hand comes away from the ladder on its way, when it is furthest away, and how much later than halfway it is halfway. */
  foot: { out: 0.1893, top: 0.477, late: 0.380, toe: 0.200, heel: 0.062 }, hand: { out: 0.1300, top: 0.452, late: -0.016 },
  /** How many rungs above its foot a hand holds on. */
  above: 5,
} as const;

/** Something that repeats with every step. */
export const waves = (c: readonly number[], rung: number): number => {
  let sum = 0;
  for (let i = 0; i < c.length; i += 2) { const a = PI * (i + 2) * rung; sum += (c[i] ?? 0) * cos(a) + (c[i + 1] ?? 0) * sin(a); }
  return sum;
};

/** Starts and stops without a jerk. */
export const soft = (from: number, to: number, x: number): number => { const t = clamp((x - from) / (to - from)); return t * t * t * (t * (t * 6 - 15) + 10); };
/** Up and down again, highest at `top`. */
export const bell = (t: number, top: number): number => (t <= 0 || t >= 1 ? 0 : sin(PI * (t < top ? (0.5 * t) / top : 0.5 + (0.5 * (t - top)) / (1 - top))) ** 2);

/** When in a step each of them moves, as shares of it. `later` is by how much that shifts while she keeps going: from standing still, a hand waits for the next step. */
interface When { readonly from: number; readonly to: number; readonly later: number }
export const FOOT: When = { from: 0, to: 0.78, later: 0 };
export const HAND: When = { from: 1, to: 1.7, later: -0.35 };

/**
 * Where a hand or a foot is, in rungs, when she is `rung` rungs up. `pair` is 0 for the left hand and the right foot, and 1 for the others.
 * `t` is how far it is on its way from one rung to the next but one. `flow` is 1 while she keeps going, and 0 where she stands still.
 */
export function limbAt(rung: number, pair: 0 | 1, { from, to, later }: When, flow: number): { readonly from: number; readonly t: number } {
  const starts = from + later * flow;
  const step = 2 * floor((rung - starts - pair) / 2 + 1e-9) + pair;
  return { from: step, t: clamp((rung - step - starts) / (to - from)) };
}

/** How much of the way a foot or a hand has gone, when `t` of its time is over. */
export const along = (t: number, late: number): number => soft(0, 1, t ** exp(late));

/** How high her hips are, in rungs. */
export const hipsAt = (rung: number): number => rung + waves(CLIMB.rise, rung) - waves(CLIMB.rise, 0);

/** Over which foot her weight is: 1 is the foot of the second pair, -1 that of the first. It goes over the one that stands before the other one leaves. */
export const weightAt = (rung: number): number => sin(PI * (rung + 0.11));

/** How far she has got, in rungs, `t` seconds after she set off: she gets going, keeps her pace, and comes to rest. */
export function gone(t: number, rungs: number, pace: number, gets: number): number {
  const whole = rungs * pace + gets;
  const part = (x: number): number => { const k = clamp(x / gets); return gets * k * k * k * (1 - k / 2) + Math.max(0, x - gets); };
  const x = clamp(t, 0, whole);
  return x <= whole / 2 ? part(x) / pace : rungs - part(whole - x) / pace;
}
