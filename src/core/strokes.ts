/** How the animals of the sea move themselves along. */

const { PI, cos, exp, max, min, sin } = Math;
export const ROUND = PI * 2;

export interface Stroke {
  /** What does the work: a tail that beats from side to side or up and down, flippers, or a body that squeezes itself. */
  readonly kind: 'tail' | 'fluke' | 'flippers' | 'arms' | 'bell' | 'fins' | 'curl';
  /** Beats a second when it hangs in the water, and how many more for every body length a second. */
  readonly idle: number;
  readonly quick: number;
  /** How far it swings, in radians, idling and at speed. */
  readonly small: number;
  readonly large: number;
}

const STROKES = {
  fish: { kind: 'tail', idle: 0.9, quick: 1.5, small: 0.22, large: 0.62 },
  dolphin: { kind: 'fluke', idle: 0.45, quick: 1.1, small: 0.26, large: 0.85 },
  whale: { kind: 'fluke', idle: 0.16, quick: 0.9, small: 0.3, large: 0.7 },
  turtle: { kind: 'flippers', idle: 0.34, quick: 0.7, small: 0.42, large: 0.72 },
  plesiosaur: { kind: 'flippers', idle: 0.26, quick: 0.6, small: 0.3, large: 0.55 },
  octopus: { kind: 'arms', idle: 0.36, quick: 0.7, small: 0.2, large: 0.34 },
  jellyfish: { kind: 'bell', idle: 0.5, quick: 0.6, small: 0.75, large: 1 },
  puffer: { kind: 'fins', idle: 3.4, quick: 2.2, small: 0.34, large: 0.55 },
  seahorse: { kind: 'curl', idle: 0.3, quick: 0.5, small: 0.16, large: 0.24 },
} as const satisfies Record<string, Stroke>;

export const strokeOf = (name: unknown): Stroke | null => (typeof name === 'string' && name in STROKES ? STROKES[name as keyof typeof STROKES] : null);

/** How hard it works at this pace, in body lengths a second: from 0 to 1. */
export const effort = (pace: number): number => 1 - exp(-1.4 * max(0, pace));

/** How far one link of a tail is turned. A wave runs down it, and grows on the way. */
export function linkAt(round: number, link: number, links: number, much: number): number {
  const share = (link + 1) / ((links * (links + 1)) / 2);
  return much * share * sin(ROUND * round - link * (2.2 / links));
}

/** A flipper comes down fast and with force, and goes up at its leisure. */
export const flapAt = (round: number): number => {
  const a = ROUND * round;
  return sin(a + 0.45 * sin(a));
};

/** How tightly a jellyfish has drawn its bell together, from 0 to 1: all at once, and then it slowly opens. */
export function squeezeAt(round: number): number {
  const t = ((round % 1) + 1) % 1;
  return t < 0.24 ? 0.5 - 0.5 * cos((PI * t) / 0.24) : (0.5 + 0.5 * cos((PI * (t - 0.24)) / 0.76)) ** 1.6;
}

/** How far it has come up with that, from -1 to 1. It shoots up as it closes and sinks as it opens. */
export const riseAt = (round: number): number => {
  const t = ((round % 1) + 1) % 1;
  return t < 0.4 ? -1 + 2 * (0.5 - 0.5 * cos((PI * t) / 0.4)) : 1 - 2 * min(1, (t - 0.4) / 0.6);
};
