/** How real animals get about on four feet: which foot goes when, how long it stays down, and what the back does meanwhile. */

import { clamp, smoothstep } from './spring';

const { PI, cos, max, min, sqrt } = Math;
const ROUND = PI * 2;
const GRAVITY = 9.81;

/** What sets one kind of animal apart from another. */
export interface Habit {
  /** How high its hips are in real life, in metres. It is why a mouse scurries and an elephant strolls. */
  readonly hip: number;
  /** When it walks, how long after a hind foot the fore foot on the same side comes down, as a share of a stride. */
  readonly lag: number;
  /** What it does in a hurry. `amble` is a walk that never leaves the ground, `bound` goes off both hind feet at once. */
  readonly hurry: 'trot' | 'amble' | 'bound';
  readonly flatOut: 'gallop' | 'amble' | 'bound' | 'trot';
  /** How far its back bends when it gallops, in radians. */
  readonly flex: number;
  /** How much its head nods with every step, in radians. */
  readonly nod: number;
  /** How high it picks up its feet, as a share of its hips. */
  readonly lift: number;
  /** How much it folds its wrists and its hocks while they are in the air, in radians. */
  readonly fold: number;
  /** How much its shoulder blades slide, as a share of its hips. */
  readonly blades: number;
  /** How far it swings its hips from side to side, in radians. */
  readonly sway: number;
  /** For those that go on two legs: how far they lean over the foot they stand on, in radians, and how far the head darts forwards and waits for the body, in hip heights. */
  readonly waddle?: number;
  readonly bob?: number;
  /** For those that go in leaps, however slowly: how far and how high, in hip heights. */
  readonly leaps?: { readonly far: number; readonly high: number };
  /** How high it can jump, in hip heights. A cow hardly leaves the ground, and an elephant never does. */
  readonly spring: number;
  /** How low it keeps itself, as a share of its hips. */
  readonly low?: number;
  /** How much it rocks to and fro with every step, like a leaf in the wind: from 0 to 1. */
  readonly rocks?: number;
}

const HABITS = {
  dog: { hip: 0.46, spring: 1.0, lag: 0.23, hurry: 'trot', flatOut: 'gallop', flex: 0.34, nod: 0.035, lift: 0.15, fold: 1.15, blades: 0.02, sway: 0.07 },
  wolf: { hip: 0.72, spring: 1.1, lag: 0.23, hurry: 'trot', flatOut: 'gallop', flex: 0.32, nod: 0.03, lift: 0.14, fold: 1.1, blades: 0.025, sway: 0.06 },
  fox: { hip: 0.36, spring: 1.2, lag: 0.23, hurry: 'trot', flatOut: 'gallop', flex: 0.36, nod: 0.02, lift: 0.14, fold: 1.1, blades: 0.02, sway: 0.06 },
  cat: { hip: 0.27, spring: 1.7, lag: 0.22, hurry: 'trot', flatOut: 'gallop', flex: 0.46, nod: 0.008, lift: 0.13, fold: 1.0, blades: 0.045, sway: 0.09 },
  lion: { hip: 0.95, spring: 1.0, lag: 0.22, hurry: 'trot', flatOut: 'gallop', flex: 0.38, nod: 0.03, lift: 0.12, fold: 0.95, blades: 0.05, sway: 0.08 },
  bear: { hip: 0.8, spring: 0.35, lag: 0.2, hurry: 'amble', flatOut: 'gallop', flex: 0.22, nod: 0.05, lift: 0.12, fold: 0.7, blades: 0.03, sway: 0.1 },
  horse: { hip: 1.35, spring: 0.8, lag: 0.25, hurry: 'trot', flatOut: 'gallop', flex: 0.1, nod: 0.07, lift: 0.14, fold: 1.05, blades: 0.015, sway: 0.05 },
  cow: { hip: 1.25, spring: 0.3, lag: 0.22, hurry: 'trot', flatOut: 'gallop', flex: 0.07, nod: 0.06, lift: 0.12, fold: 1.0, blades: 0.02, sway: 0.06 },
  deer: { hip: 0.75, spring: 1.4, lag: 0.25, hurry: 'trot', flatOut: 'gallop', flex: 0.2, nod: 0.06, lift: 0.16, fold: 1.15, blades: 0.015, sway: 0.04 },
  sheep: { hip: 0.6, spring: 0.8, lag: 0.24, hurry: 'trot', flatOut: 'gallop', flex: 0.14, nod: 0.05, lift: 0.14, fold: 1.1, blades: 0.015, sway: 0.05 },
  pig: { hip: 0.55, spring: 0.35, lag: 0.24, hurry: 'trot', flatOut: 'gallop', flex: 0.1, nod: 0.045, lift: 0.12, fold: 0.95, blades: 0.01, sway: 0.07 },
  elephant: { hip: 1.7, spring: 0, lag: 0.17, hurry: 'amble', flatOut: 'amble', flex: 0, nod: 0.045, lift: 0.08, fold: 0.5, blades: 0.02, sway: 0.05 },
  giant: { hip: 3.4, spring: 0, lag: 0.2, hurry: 'amble', flatOut: 'amble', flex: 0, nod: 0.02, lift: 0.1, fold: 0.6, blades: 0.01, sway: 0.05 },
  raccoon: { hip: 0.22, spring: 0.8, lag: 0.2, hurry: 'trot', flatOut: 'bound', flex: 0.36, nod: 0.03, lift: 0.13, fold: 0.85, blades: 0.03, sway: 0.11 },
  dinosaur: { hip: 2, spring: 0.06, lag: 0.2, hurry: 'amble', flatOut: 'amble', flex: 0.03, nod: 0.035, lift: 0.1, fold: 0.7, blades: 0.015, sway: 0.08 },
  hare: { hip: 0.26, spring: 1.5, lag: 0.3, hurry: 'bound', flatOut: 'bound', flex: 0.5, nod: 0.02, lift: 0.18, fold: 0.9, blades: 0.02, sway: 0.03 },
  mouse: { hip: 0.055, spring: 1.8, lag: 0.3, hurry: 'trot', flatOut: 'bound', flex: 0.36, nod: 0.01, lift: 0.2, fold: 0.8, blades: 0.02, sway: 0.08 },
  meerkat: { hip: 0.15, spring: 1.2, lag: 0.24, hurry: 'trot', flatOut: 'gallop', flex: 0.4, nod: 0.015, lift: 0.16, fold: 0.9, blades: 0, sway: 0.08 },
  squirrel: { hip: 0.1, spring: 2.4, lag: 0.3, hurry: 'bound', flatOut: 'bound', flex: 0.5, nod: 0.01, lift: 0.2, fold: 0.8, blades: 0.02, sway: 0.06 },
  hen: { hip: 0.26, spring: 0.9, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.3, fold: 0.9, blades: 0, sway: 0.03, waddle: 0.05, bob: 0.22 },
  duck: { hip: 0.16, spring: 0.7, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.3, fold: 0.7, blades: 0, sway: 0.14, waddle: 0.11, bob: 0.1 },
  crow: { hip: 0.18, spring: 1.2, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.26, fold: 0.8, blades: 0, sway: 0.08, waddle: 0.1, bob: 0.2 },
  flamingo: { hip: 0.75, spring: 0.5, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.22, fold: 1.0, blades: 0, sway: 0.03, waddle: 0.02, bob: 0.1 },
  penguin: { hip: 0.12, spring: 0.45, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.2, fold: 0.4, blades: 0, sway: 0.16, waddle: 0.17 },
  rex: { hip: 2.9, spring: 0.1, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0.02, lift: 0.16, fold: 0.8, blades: 0, sway: 0.05, waddle: 0.05, bob: 0.03 },
  duckbill: { hip: 1.7, spring: 0.2, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.18, fold: 0.9, blades: 0, sway: 0.07, waddle: 0.04, bob: 0.05 },
  chameleon: { hip: 0.13, spring: 0.08, lag: 0.46, hurry: 'amble', flatOut: 'amble', flex: 0, nod: 0, lift: 0.26, fold: 0.5, blades: 0, sway: 0.12, rocks: 0.28 },
  crab: { hip: 0.05, spring: 0.4, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.3, fold: 0, blades: 0, sway: 0, waddle: 0 },
  songbird: { hip: 0.05, spring: 3, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.1, fold: 0.6, blades: 0, sway: 0, leaps: { far: 2.4, high: 0.7 } },
  frog: { hip: 0.05, spring: 3.2, lag: 0, hurry: 'trot', flatOut: 'trot', flex: 0, nod: 0, lift: 0.1, fold: 0.5, blades: 0, sway: 0, leaps: { far: 2.8, high: 0.8 }, low: 0.26 },
  tortoise: { hip: 0.16, spring: 0, lag: 0.44, hurry: 'amble', flatOut: 'amble', flex: 0, nod: 0.03, lift: 0.16, fold: 0.3, blades: 0, sway: 0.03 },
} as const satisfies Record<string, Habit>;
export type HabitName = keyof typeof HABITS;

export const habitOf = (name: unknown): Habit | null => (typeof name === 'string' && name in HABITS ? HABITS[name as HabitName] : null);

export type Pace = 'walk' | 'trot' | 'gallop';

/** One way of going, at one speed. */
export interface Way {
  /** Seconds from one footfall to the next of the same foot. */
  readonly time: number;
  /** The share of that time for which a hind foot and a fore foot are on the ground. */
  readonly hind: number;
  readonly fore: number;
  /** When each foot comes down, as a share of a stride: left hind, left fore, right hind, right fore. */
  readonly beats: readonly [number, number, number, number];
  /** How far the back sinks and rises twice in every stride, as a share of the hips. Above 0 it is highest over a straight leg, as in a walk; below 0 it is lowest there, as in a run. */
  readonly vault: number;
  /** How far the two ends of it rise in turn, as a share of the hips. */
  readonly rock: number;
  /** How far the back bends, in radians. */
  readonly flex: number;
  /** How high it leaps, in hip heights, and how much of the way it covers in the air, from 0 to 1. */
  readonly leap: number;
  readonly surge: number;
  /** How briskly it goes, from 0 to 1. A stroll hardly lifts the feet, a run folds them right up. */
  readonly brisk: number;
}

/** Birds, and the dinosaurs that went like them. */
export const isTwoLegged = ({ waddle }: Habit): boolean => waddle !== undefined;

const mix = (a: number, b: number, t: number): number => a + (b - a) * t;

/** The way an animal goes at `speed`, in hip heights a second. `asked` is what the story calls for; it does as it is told as far as its body lets it. */
export function wayOf(habit: Habit, speed: number, asked: Pace | null = null): Way {
  const beat = sqrt(habit.hip / GRAVITY);
  // Animals of every size change from one way of going to the next at the same Froude number.
  const froude = (speed * beat) ** 2;
  const pace: Pace = asked ?? (froude < 0.4 ? 'walk' : froude < 2.6 ? 'trot' : 'gallop');
  const kind = pace === 'walk' ? 'walk' : pace === 'trot' ? habit.hurry : habit.flatOut;
  // The longer the legs, the longer the stride: Alexander's rule, which holds for mice and for elephants. A walk is a little shorter.
  const wanted = ((kind === 'walk' || kind === 'amble' ? 1.95 : 2.3) * max(0.02, froude) ** 0.3) / max(0.01, speed);
  const within = (least: number, most: number): number => clamp(wanted, least * beat, most * beat);
  const quick = clamp(froude);
  const brisk = smoothstep(0.08, 1.4, froude);
  const { leaps } = habit;
  if (leaps) {
    // It sits, springs, and sits again. The faster it has to go the longer every leap is, and the less it sits.
    const time = clamp(leaps.far / max(0.01, speed), 0.24, 0.72);
    const both = habit.lag === 0 && habit.fold > 0.55 ? 0 : 0.42;
    return { time, hind: 0.5, fore: 0.5, beats: [0, both ? -both * 0.12 : 0, 0.02, both ? -both * 0.12 + 0.02 : 0.02], vault: 0, rock: 0, flex: 0, leap: leaps.high * min(1.2, 0.5 + 0.5 * ((speed * time) / leaps.far)), surge: 1, brisk: 0.4 };
  }
  if (isTwoLegged(habit)) {
    const runs = kind !== 'walk';
    const down = runs ? mix(0.48, 0.34, smoothstep(0.4, 2.5, froude)) : mix(0.66, 0.58, quick);
    return { time: runs ? within(1.9, 2.7) : within(2.4, 4), hind: down, fore: down, beats: [0, 0, 0.5, 0.5], vault: runs ? -0.04 : 0.022, rock: 0, flex: 0, leap: 0, surge: 0, brisk };
  }
  if (kind === 'walk') {
    const down = mix(0.68, 0.58, quick);
    return { time: within(2.5, 4.4), hind: down, fore: down, beats: [0, habit.lag, 0.5, 0.5 + habit.lag], vault: 0.018, rock: 0, flex: 0, leap: 0, surge: habit.rocks ?? 0, brisk };
  }
  if (kind === 'amble') {
    const down = mix(0.62, 0.52, quick);
    return { time: within(2, 3.4), hind: down, fore: down, beats: [0, habit.lag, 0.5, 0.5 + habit.lag], vault: 0.012, rock: 0, flex: 0, leap: 0, surge: 0, brisk };
  }
  if (kind === 'trot') {
    const down = mix(0.5, 0.38, smoothstep(0.3, 2, froude));
    return { time: within(1.75, 2.5), hind: down, fore: down, beats: [0, 0.5, 0.5, 1], vault: -0.035, rock: 0, flex: 0, leap: 0, surge: 0, brisk };
  }
  const hard = smoothstep(0.5, 4, froude);
  if (kind === 'bound') return { time: within(1.7, 2.7), hind: mix(0.42, 0.26, hard), fore: mix(0.34, 0.22, hard), beats: [0, 0.46, 0.04, 0.55], vault: 0, rock: mix(0.13, 0.16, hard), flex: habit.flex, leap: 0, surge: 0.55 * (1 - hard), brisk };
  return { time: within(1.65, 2.5), hind: mix(0.4, 0.25, hard), fore: mix(0.38, 0.23, hard), beats: [0, 0.56, 0.12, 0.44], vault: 0, rock: mix(0.05, 0.085, hard), flex: habit.flex * mix(0.55, 1, hard), leap: 0, surge: 0, brisk };
}

/** Part of the way from one way of going to another. */
export function between(a: Way, b: Way, t: number): Way {
  const near = (from: number, to: number): number => {
    const d = to - from - Math.round(to - from);
    return from + d * t;
  };
  const beats = a.beats.map((from, i) => near(from, b.beats[i] ?? from)) as unknown as Way['beats'];
  return { time: mix(a.time, b.time, t), hind: mix(a.hind, b.hind, t), fore: mix(a.fore, b.fore, t), beats, vault: mix(a.vault, b.vault, t), rock: mix(a.rock, b.rock, t), flex: mix(a.flex, b.flex, t), leap: mix(a.leap, b.leap, t), surge: mix(a.surge, b.surge, t), brisk: mix(a.brisk, b.brisk, t) };
}

/** Where in its own round a foot is: from 0, when it comes down, to 1. */
export const partOf = (round: number, beat: number): number => (((round - beat) % 1) + 1) % 1;

/** How the back moves at this point of a stride: the rise of the hips and of the shoulders, in hip heights, and how far the back is bent, in radians. Above 0 it is arched, with the hind feet reaching forwards. */
export function backAt(way: Way, round: number): { readonly hips: number; readonly shoulders: number; readonly bend: number } {
  const [lh, lf, rh, rf] = way.beats;
  const end = (one: number, two: number, down: number): number => {
    const middle = round - one - down / 2;
    // The two feet of a bounding animal come down as one.
    const both = round - (one + two - (two - one > 0.5 ? 1 : 0)) / 2 - down / 2;
    return way.vault * cos(ROUND * 2 * middle) - way.rock * cos(ROUND * both);
  };
  return { hips: end(lh, rh, way.hind), shoulders: end(lf, rf, way.fore), bend: way.flex * cos(ROUND * (round - lh + 0.06)) };
}

/** For those that leap: how high they are at this point, and how far ahead of a body that would go evenly, as a share of a stride. */
export function leapAt({ hind, leap, surge }: Way, round: number): { readonly up: number; readonly ahead: number } {
  const at = partOf(round, 0);
  if (at < hind) return { up: 0, ahead: surge * (hind / 2 - at) };
  const air = (at - hind) / (1 - hind);
  return { up: leap * 4 * air * (1 - air), ahead: surge * (mix(hind / 2, 1 + hind / 2, air) - at) };
}

/** How far the head of a walking bird is ahead of where it belongs, from -1 to 1. With every step it darts forwards, and then waits for the body. */
export function bobAt(round: number): number {
  const at = partOf(round * 2, 0.12);
  return at < 0.62 ? 1 - (2 * at) / 0.62 : -1 + 2 * smoothstep(0.62, 1, at);
}

/** How high a foot is on its way forward, from 0 to 1. It comes up fast, and is put down gently. */
export const liftAt = (air: number): number => Math.sin(PI * min(1, max(0, air)) ** 0.78);

/** How far along a foot is on its way forward. It leaves the ground and comes back to it without sliding. */
export const reachAt = (air: number): number => {
  const t = clamp(air);
  return t - Math.sin(ROUND * t) / ROUND;
};
