import { clamp } from '../core/spring';

/**
 * How somebody goes up a ladder. One hand lets go first, and takes hold of the next rung but one. Then the foot across from it follows. Only
 * when both are where they belong does she put her weight on that foot, and push herself up. So three of her four always hold on.
 */
const { floor, PI, sin } = Math;

/** Starts and stops without a jerk. */
export const soft = (from: number, to: number, x: number): number => { const t = clamp((x - from) / (to - from)); return t * t * t * (t * (t * 6 - 15) + 10); };
/** Up and down again, highest at `top`. */
export const bell = (t: number, top: number): number => (t <= 0 || t >= 1 ? 0 : sin(PI * (t < top ? (0.5 * t) / top : 0.5 + (0.5 * (t - top)) / (1 - top))) ** 1.6);

/** When in a step each of them moves, as shares of it. While she keeps going, the next hand lets go before she is all the way up. */
export const HAND = { from: 0, to: 0.36, early: 0.16 } as const;
export const FOOT = { from: 0.17, to: 0.60, early: 0.03 } as const;

/**
 * Where a hand or a foot is, in rungs, when she is `rung` rungs up. `pair` is 0 for the left hand and the right foot, and 1 for the others.
 * `t` is how far it is on its way from one rung to the next but one. `flow` is 1 while she keeps going, and 0 where she stands still.
 */
export function limbAt(rung: number, pair: 0 | 1, { from, to, early }: { readonly from: number; readonly to: number; readonly early: number }, flow: number): { readonly from: number; readonly t: number } {
  const starts = from - early * flow;
  const step = 2 * floor((rung - starts - pair) / 2 + 1e-9) + pair;
  return { from: step, t: clamp((rung - step - starts) / (to - starts)) };
}

/** How high her hips are, in rungs. They wait while her foot is in the air, and go up when it stands. */
export function hipsAt(rung: number, flow: number): number {
  const p = rung - floor(rung);
  const alone = 0.85 * soft(0.32, 1, p) + 0.15 * soft(0, 1, p);
  const going = p - (0.72 / (2 * PI)) * (sin(2 * PI * (p - 0.30)) + sin(2 * PI * 0.30));
  return floor(rung) + alone + (going - alone) * flow;
}

/** Over which foot her weight is: 1 is the foot of the first pair, -1 that of the other. While one of them is in the air it is over the other one. */
export function weightAt(rung: number): number {
  const i = floor(rung);
  const moves = ((i % 2) + 2) % 2 === 0 ? 1 : -1;
  return -moves + 2 * moves * soft(0.46, 0.84, rung - i);
}
