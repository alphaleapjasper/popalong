import models from './models.json';

type Triple = readonly [number, number, number];

/** What the sculptor measured when a model was made. */
export interface ToyFacts {
  readonly kind: 'toy' | 'prop';
  /** Which way it likes to stand, in degrees. */
  readonly yaw: number;
  readonly triangles: number;
  /** A real animal on all fours, which is as long as it is. */
  readonly long?: boolean;
  /** There is nothing bigger in the book, and it may take up most of the page. */
  readonly vast?: boolean;
  readonly a: { readonly low: Triple; readonly high: Triple };
  readonly b: { readonly low: Triple; readonly high: Triple };
}

const FACTS = models as unknown as Readonly<Record<string, ToyFacts>>;

export function factsOf(name: string): ToyFacts {
  const facts = FACTS[name];
  if (!facts) throw new Error(`No model named "${name}". Run "npm run models".`);
  return facts;
}

export const hasModel = (name: string): boolean => name in FACTS;

/** Nobody may be much wider than they are tall, or they would not fit beside each other. */
const WIDEST = 1.5;
/** Real animals on all fours are long, tail and all, but none may take up more than half the open book. */
const LONGEST = 3;
/** Unless it is a whale. Even that has to fit on the narrow book of an upright phone. */
const VAST = 3.6;

export interface Fit {
  readonly scale: number;
  /** Distance from the bottom of the model up to its origin, once scaled. */
  readonly foot: number;
  /** Size on the page, once scaled and turned. */
  readonly width: number;
  readonly height: number;
  /** How much taller it is when tapped. */
  readonly stretch: number;
}

/** Works out how big to make a model so that it stands `height` tall. */
export function fitToy(name: string, height: number): Fit {
  const { a, b, yaw, long, vast } = factsOf(name);
  // Moles and worms go below ground, which is where they should stay.
  const bottom = Math.max(0, a.low[1]);
  const [w, h, d] = [a.high[0] - a.low[0], a.high[1] - bottom, a.high[2] - a.low[2]];
  const turn = (yaw * Math.PI) / 180;
  const across = Math.abs(w * Math.cos(turn)) + Math.abs(d * Math.sin(turn));
  const scale = Math.min(height / h, (vast ? VAST : long ? LONGEST : height * WIDEST) / across);
  const tapped = (b.high[1] - bottom) / h;
  return { scale, foot: -bottom * scale, width: across * scale, height: h * scale, stretch: Math.max(1, tapped) };
}
