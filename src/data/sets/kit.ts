import type { Place } from '../../core/terrain';
import type { PropSpot, Ridge, Scatter } from '../scenery';

type Extras = Partial<Pick<PropSpot, 'turn' | 'lift' | 'tint'>>;

/** One prop: name, where it stands, how big, and anything unusual about it. */
export const put = (prop: string, x: number, z: number, size = 1, { turn = 0, lift = 0, tint }: Extras = {}): PropSpot => ({
  prop,
  at: [x, z] as Place,
  size,
  turn,
  lift,
  ...(tint ? { tint } : {}),
});

/** Anything that hangs in the air at the back. */
export const hang = (prop: string, x: number, lift: number, size = 1, z = -0.86, extras: Extras = {}): PropSpot => put(prop, x, z, size, { ...extras, lift });

export const clouds = (...spots: readonly (readonly [x: number, lift: number, size: number])[]): PropSpot[] => spots.map(([x, lift, size], i) => hang('cloud', x, lift, size, -0.9 + (i % 3) * 0.05));

export const cloudsIn = (tint: string, ...spots: readonly (readonly [x: number, lift: number, size: number])[]): PropSpot[] => clouds(...spots).map((spot) => ({ ...spot, tint }));

/** Paper stars on invisible threads. */
export const starsAcross = (count: number, low = 1.5, high = 2.5): PropSpot[] =>
  Array.from({ length: count }, (_, i) => {
    const wobble = Math.sin(i * 12.9) * 0.5 + 0.5;
    return hang('star', -0.92 + (i / Math.max(1, count - 1)) * 1.84, low + wobble * (high - low), 0.6 + ((i * 7) % 5) * 0.16, -0.94 + (i % 3) * 0.04, { turn: (i * 31) % 40 });
  });

/** The same prop in a row, evenly spaced. */
export const row = (prop: string, count: number, from: Place, to: Place, size = 1, extras: Extras = {}): PropSpot[] =>
  Array.from({ length: count }, (_, i) => {
    const t = count > 1 ? i / (count - 1) : 0;
    return put(prop, from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t, size, extras);
  });

/** Scenery along the back of the page, from one side to the other. */
export const FAR = [-0.95, -0.95, 0.95, -0.42] as const;
export const EVERYWHERE = [-0.95, -0.9, 0.95, 0.92] as const;
export const NEAR = [-0.95, 0.55, 0.95, 0.92] as const;

export const sprinkle = (prop: string, count: number, within: Scatter['within'] = EVERYWHERE, size: Scatter['size'] = [0.8, 1.2]): Scatter => ({ prop, count, within, size });

export const ridge = (z: number, height: number, colour: string, seed = 0): Ridge => ({ z, height, colour, seed });
