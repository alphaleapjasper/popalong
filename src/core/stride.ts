/** How real bodies get about: legs that bend, and feet that stay where they are put down. */

const { sin, max, min, abs, PI } = Math;

/** How the three parts of a leg are turned, in radians. Above 0 is backwards. */
export interface Step {
  readonly upper: number;
  readonly lower: number;
  readonly foot: number;
}

/** How far a body gets with every step, as a share of its height. The faster it goes, the further it reaches. `pace` is in body heights a second. */
export const stepLength = (pace: number, onTwoLegs: boolean): number => (onTwoLegs ? 0.36 + 0.17 * min(2, pace) : 0.5 + 0.2 * min(3, pace));

/** Steps a second, so that the feet cover just as much ground as the body does. */
export const stepsPerSecond = (pace: number, onTwoLegs: boolean): number => pace / stepLength(pace, onTwoLegs);

/** How far a leg swings either way, for a step of this length. */
export const spreadOf = (step: number): number => min(0.62, 0.92 * step);

/**
 * One leg on its way. It is on the ground while `phase` runs from -PI/2 to PI/2, going backwards, and comes forward through the
 * air for the rest of the round, with its knee bent so that the toes clear the ground.
 */
export function stepAt(phase: number, spread: number): Step {
  const upper = spread * sin(phase);
  const lifted = max(0, -Math.cos(phase + 0.42));
  const lower = 0.05 + spread * (2.1 * lifted + 0.16 * max(0, Math.cos(phase)));
  // The sole stays level while it is on the ground, and trails while it is in the air.
  const foot = -(upper + lower) * (1 - lifted) * 0.85 + lifted * 0.18;
  return { upper, lower, foot };
}

/** An arm swings against the leg on its own side, and its elbow closes on the way forward. */
export function armAt(phase: number, spread: number): { readonly upper: number; readonly lower: number } {
  const upper = -0.72 * spread * sin(phase);
  return { upper, lower: -(0.12 + spread * (0.5 + 0.55 * max(0, sin(phase)))) };
}

/** How much lower the hips are with the legs apart than with them together, as a share of the length of a leg. */
export const dipAt = (phase: number, spread: number): number => 1 - Math.cos(spread * abs(sin(phase)));

export const HALF_ROUND = PI;
