/** How the joints of a leg have to bend for its foot to be somewhere. Everything is seen from the side: `up`, and `on` towards the nose. */

const { acos, atan2, cos, hypot, max, min, sin } = Math;

export interface Side {
  readonly up: number;
  readonly on: number;
}

/** The three long bones of a leg as it was made: thigh, shin and the bone down to the toes; or upper arm, forearm and hand. The last may have no length. */
export type Leg = readonly [Side, Side, Side];

/** How far each bone is turned from there, in radians. Above 0 is backwards. */
export type Bend = readonly [number, number, number];

const angle = ({ up, on }: Side): number => atan2(on, up);
const long = ({ up, on }: Side): number => hypot(up, on);
const turned = ({ up, on }: Side, by: number): Side => ({ up: up * cos(by) - on * sin(by), on: up * sin(by) + on * cos(by) });
const plus = (a: Side, b: Side): Side => ({ up: a.up + b.up, on: a.on + b.on });
const near = (a: number): number => atan2(sin(a), cos(a));

/** Bends two bones so that together they reach to `goal`, with the joint between them on the side it was made on. */
function reach(first: Side, second: Side, goal: Side, slack: number): readonly [number, number] {
  const [a, b] = [long(first), long(second)];
  const made = near(angle(second) - angle(first));
  // A leg is never quite straight, and never folds flat.
  const far = min((a + b) * slack, max(Math.abs(a - b) * 1.06 + 1e-4, long(goal)));
  const between = acos(min(1, max(-1, (far * far - a * a - b * b) / (2 * a * b)))) * (made < 0 ? -1 : 1);
  const whole = plus(turned(first, -angle(first)), { up: b * cos(between), on: b * sin(between) });
  const start = near(angle(goal) - angle(whole) - angle(first));
  return [start, near(start + angle(first) + between - angle(second))];
}

/** A hind leg: thigh and hock always lie about parallel, as they do in everything that walks on its toes. `fold` closes the hock some more. */
export function hindLeg([thigh, shin, hock]: Leg, foot: Side, fold = 0, slack = 0.992): Bend {
  const [a, b] = reach(plus(thigh, turned(hock, fold)), shin, foot, slack);
  return [a, b, a + fold];
}

/** A fore leg: the hand is held at `tilt`, and the shoulder and the elbow do the rest. */
export function foreLeg([upper, lower, hand]: Leg, foot: Side, tilt = 0, slack = 0.992): Bend {
  const end = turned(hand, tilt);
  const [a, b] = reach(upper, lower, { up: foot.up - end.up, on: foot.on - end.on }, slack);
  return [a, b, tilt];
}

/** Where the foot is with the leg bent like this. */
export const footOf = (leg: Leg, bend: Bend): Side => plus(plus(turned(leg[0], bend[0]), turned(leg[1], bend[1])), turned(leg[2], bend[2]));

/** How long a leg is at the most. */
export const lengthOf = (leg: Leg): number => long(leg[0]) + long(leg[1]) + long(leg[2]);
