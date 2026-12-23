/** Something that chases a goal and may overshoot it, which is what makes movement look alive. */
export interface Spring {
  readonly at: number;
  readonly speed: number;
}

export const still = (at: number): Spring => ({ at, speed: 0 });

const LONGEST_STEP = 1 / 90;

/** `stiffness` is how eagerly it pulls, `damping` from 0 (wobbles for ever) to 1 (never overshoots). */
export function pull({ at, speed }: Spring, goal: number, stiffness: number, damping: number, dt: number): Spring {
  const pulls = stiffness * stiffness;
  const drag = 2 * damping * stiffness;
  let [x, v] = [at, speed];
  // Small steps, so that a slow frame cannot fling anything away.
  for (let left = dt; left > 0; left -= LONGEST_STEP) {
    const step = Math.min(left, LONGEST_STEP);
    v += (pulls * (goal - x) - drag * v) * step;
    x += v * step;
  }
  return { at: x, speed: v };
}

/** Moves a share of the way to the goal, by the same amount however often it is called. */
export const ease = (from: number, to: number, rate: number, dt: number): number => from + (to - from) * (1 - Math.exp(-rate * dt));

export const clamp = (x: number, low = 0, high = 1): number => Math.min(high, Math.max(low, x));

export function smoothstep(from: number, to: number, x: number): number {
  const t = clamp((x - from) / (to - from));
  return t * t * (3 - 2 * t);
}
