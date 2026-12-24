import { LIBRARY } from './library';
import type { SetDef } from './scenery';
import type { BookDef, BookId, PuppetDef } from './types';

/** Who peeks over the top of each book. */
export const PEEKERS: Readonly<Record<BookId, string>> = {
  sun: 'rooster',
  sea: 'whale',
  coco: 'coco-rainbow',
  bus: 'bear-scooter',
  night: 'owl',
  hare: 'tortoise-win',
  grapes: 'fox-happy',
  wolf: 'lamb',
  lion: 'mouse-plead',
  wind: 'sun-awake',
  dino: 'trex',
  fire: 'dalmatian',
  space: 'robot',
  seed: 'bee',
  feel: 'elephant-happy',
};

/** The letters of the title, in order. */
export const TITLE_LETTERS: readonly string[] = Array.from({ length: 8 }, (_, i) => `title-${i}`);

/** The view behind one shelf, at one time of day. */
export interface View {
  /** Colour of the sky at the top of the shelf, and down by the hills. */
  readonly sky: string;
  readonly horizon: string;
  /** What the hills are made of. */
  readonly land: SetDef['ground'];
  /** Colour of the light on them. */
  readonly light: string;
  /** Scenery standing among the hills: what, how far across the screen, and how tall beside a book. */
  readonly props: readonly (readonly [prop: string, x: number, size: number])[];
  /** Things in the sky: what, how far across, how far down the shelf, and how big. */
  readonly aloft: readonly (readonly [prop: string, x: number, y: number, size: number])[];
}

/** The very bottom, where there are no more books and everybody is asleep. */
export interface Ground extends View {
  /** Colour of the grass along the front. */
  readonly turf: string;
  readonly flowers: readonly string[];
}

/** A character that lives on the bookcase. */
export interface FriendDef {
  readonly art: string;
  /** Share of the way across the screen. */
  readonly x: number;
  /** Height, as a share of the height of a book. */
  readonly size: number;
  readonly on: number | 'sky' | 'floor';
  /** In the sky: share of the way down it. On the floor: share of the way up it. */
  readonly y?: number;
  readonly flip?: boolean;
}

export interface Dressing {
  /** One for each shelf, top to bottom. The day goes by on the way down. */
  readonly views: readonly View[];
  readonly floor: Ground;
  readonly friends: readonly FriendDef[];
}

const MORNING: View = {
  sky: '#4f86b4', horizon: '#d6e2e6', land: 'meadow', light: '#fff6e8',
  props: [['tree-round', 0.02, 0.62], ['tree-round', 0.985, 0.7], ['cottage', 0.93, 0.3], ['windmill', 0.075, 0.42]],
  aloft: [['cloud', 0.2, 0.16, 0.2], ['cloud', 0.52, 0.06, 0.16], ['cloud', 0.94, 0.2, 0.22]],
};
const NOON: View = {
  sky: '#4a84b4', horizon: '#dbe6e8', land: 'meadow', light: '#ffffff',
  props: [['tree-apple', 0.01, 0.62], ['barn', 0.95, 0.36], ['tree-round', 0.99, 0.6]],
  aloft: [['cloud', 0.32, 0.12, 0.2], ['cloud', 0.74, 0.08, 0.18]],
};
const HARVEST: View = {
  sky: '#8fa8b4', horizon: '#f2dcae', land: 'savannah', light: '#fff0d0',
  props: [['villa', 0.05, 0.36], ['tree-cypress', 0.01, 0.62], ['tree-cypress', 0.97, 0.66], ['tree-cypress', 0.935, 0.5]],
  aloft: [['cloud', 0.24, 0.14, 0.18], ['cloud', 0.66, 0.08, 0.2]],
};
const BLOSSOM: View = {
  sky: '#a4a0b0', horizon: '#f2ccb0', land: 'meadow', light: '#ffdcc4',
  props: [['tree-blossom', 0.015, 0.66], ['castle', 0.945, 0.4], ['tree-blossom', 0.995, 0.6]],
  aloft: [['cloud', 0.3, 0.12, 0.2], ['cloud', 0.82, 0.1, 0.18]],
};
const SUNSET: View = {
  sky: '#8a6a80', horizon: '#f4a870', land: 'savannah', light: '#e8a07c',
  props: [['tree-acacia', 0.02, 0.62], ['tree-acacia', 0.975, 0.72]],
  aloft: [['sundown', 0.5, 0.2, 0.34], ['cloud', 0.26, 0.14, 0.18], ['cloud', 0.8, 0.12, 0.2]],
};
const DUSK: View = {
  sky: '#34335a', horizon: '#a8748a', land: 'meadow', light: '#7c6c8c',
  props: [['tree-dusk', 0.015, 0.64], ['tree-dusk', 0.985, 0.7]],
  aloft: [['star', 0.09, 0.06, 0.013], ['star', 0.71, 0.18, 0.016], ['star', 0.33, 0.14, 0.01], ['star', 0.94, 0.1, 0.02], ['star', 0.56, 0.07, 0.02], ['star', 0.18, 0.19, 0.013], ['star', 0.80, 0.15, 0.01], ['star', 0.42, 0.11, 0.01], ['crescent', 0.87, 0.14, 0.16]],
};
const NIGHT: View = {
  sky: '#111836', horizon: '#34466f', land: 'meadow', light: '#6c7ca6',
  props: [['tree-pine', 0.02, 0.66], ['tree-pine', 0.98, 0.72], ['tree-pine', 0.94, 0.5]],
  aloft: [['star', 0.09, 0.07, 0.01], ['star', 0.71, 0.22, 0.02], ['star', 0.33, 0.17, 0.024], ['star', 0.94, 0.12, 0.016], ['star', 0.56, 0.07, 0.01], ['star', 0.18, 0.22, 0.013], ['star', 0.80, 0.18, 0.024], ['star', 0.42, 0.13, 0.024], ['star', 0.03, 0.08, 0.016], ['star', 0.65, 0.23, 0.016], ['star', 0.27, 0.18, 0.013], ['star', 0.89, 0.13, 0.01], ['star', 0.51, 0.08, 0.016], ['star', 0.12, 0.03, 0.013]],
};
const BEDTIME: Ground = {
  sky: '#0e1532', horizon: '#32456f', land: 'meadow', light: '#7484b0', turf: '#5c7060',
  flowers: ['bluebell'],
  props: [['tree-pine', 0.03, 0.9], ['tree-pine', 0.96, 1.0], ['tree-pine', 0.9, 0.7], ['tree-dusk', 0.1, 0.6], ['mushroom-glow', 0.5, 0.14], ['mushroom-glow', 0.93, 0.12]],
  aloft: [['star', 0.09, 0.14, 0.01], ['star', 0.71, 0.56, 0.016], ['star', 0.33, 0.42, 0.016], ['star', 0.94, 0.29, 0.013], ['star', 0.56, 0.15, 0.013], ['star', 0.18, 0.57, 0.016], ['star', 0.80, 0.43, 0.016], ['star', 0.42, 0.3, 0.016], ['star', 0.03, 0.16, 0.01], ['star', 0.65, 0.58, 0.024], ['star', 0.27, 0.44, 0.016], ['star', 0.89, 0.31, 0.02], ['star', 0.51, 0.17, 0.024], ['star', 0.12, 0.04, 0.013], ['star', 0.74, 0.45, 0.013], ['star', 0.36, 0.32, 0.013], ['star', 0.98, 0.18, 0.02], ['star', 0.60, 0.05, 0.016], ['star', 0.21, 0.46, 0.01], ['star', 0.83, 0.33, 0.024]],
};

const DRESSINGS: Readonly<Record<number, Dressing>> = {
  5: {
    views: [MORNING, SUNSET, NIGHT],
    floor: BEDTIME,
    friends: [
      { art: 'sun-awake', on: 'sky', x: 0.13, y: 0.52, size: 0.66 },
      { art: 'balloon', on: 'sky', x: 0.27, y: 0.4, size: 0.4 },
      { art: 'wind-friend', on: 'sky', x: 0.77, y: 0.42, size: 0.4 },
      { art: 'bluebird', on: 'sky', x: 0.885, y: 0.86, size: 0.27, flip: true },
      { art: 'chick', on: 0, x: 0.044, size: 0.32 },
      { art: 'snail', on: 0, x: 0.956, size: 0.28, flip: true },
      { art: 'hedgehog-cheer', on: 1, x: 0.044, size: 0.32 },
      { art: 'squirrel', on: 1, x: 0.956, size: 0.34, flip: true },
      { art: 'baby-rex', on: 2, x: 0.044, size: 0.38 },
      { art: 'robot', on: 2, x: 0.957, size: 0.38 },
      { art: 'moon', on: 'floor', x: 0.62, y: 0.66, size: 0.42 },
      { art: 'bear', on: 'floor', x: 0.16, y: 0.08, size: 0.62 },
      { art: 'rabbit', on: 'floor', x: 0.28, y: 0.04, size: 0.4 },
      { art: 'frog-sleepy', on: 'floor', x: 0.73, y: 0.04, size: 0.4 },
      { art: 'fox', on: 'floor', x: 0.86, y: 0.08, size: 0.52 },
    ],
  },
  3: {
    views: [MORNING, HARVEST, SUNSET, DUSK, NIGHT],
    floor: BEDTIME,
    friends: [
      { art: 'sun-awake', on: 'sky', x: 0.12, y: 0.86, size: 0.5 },
      { art: 'wind-friend', on: 'sky', x: 0.86, y: 0.86, size: 0.32 },
      { art: 'chick', on: 0, x: 0.05, size: 0.2 },
      { art: 'snail', on: 1, x: 0.95, size: 0.19, flip: true },
      { art: 'hedgehog-cheer', on: 2, x: 0.05, size: 0.21 },
      { art: 'squirrel', on: 3, x: 0.95, size: 0.21, flip: true },
      { art: 'baby-rex', on: 4, x: 0.05, size: 0.23 },
      { art: 'moon', on: 'floor', x: 0.66, y: 0.66, size: 0.34 },
      { art: 'bear', on: 'floor', x: 0.14, y: 0.08, size: 0.5 },
      { art: 'rabbit', on: 'floor', x: 0.3, y: 0.04, size: 0.32 },
      { art: 'fox', on: 'floor', x: 0.86, y: 0.08, size: 0.42 },
    ],
  },
  2: {
    views: [MORNING, NOON, HARVEST, HARVEST, BLOSSOM, SUNSET, DUSK, NIGHT],
    floor: BEDTIME,
    friends: [
      { art: 'sun-awake', on: 'sky', x: 0.1, y: 1.24, size: 0.25 },
      { art: 'wind-friend', on: 'sky', x: 0.88, y: 1.32, size: 0.2 },
      { art: 'lion-sleep', on: 7, x: 0.735, size: 0.52 },
      { art: 'moon', on: 'floor', x: 0.7, y: 0.62, size: 0.34 },
      { art: 'bear', on: 'floor', x: 0.17, y: 0.06, size: 0.52 },
      { art: 'rabbit', on: 'floor', x: 0.4, y: 0.03, size: 0.34 },
      { art: 'fox', on: 'floor', x: 0.84, y: 0.06, size: 0.42 },
    ],
  },
};

export function dressingFor(columns: number): Dressing {
  const dressing = DRESSINGS[columns];
  if (!dressing) throw new Error(`The bookcase has no scenery for ${columns} columns.`);
  return dressing;
}

/** Every model the bookcase needs, whatever the size of the screen. */
export function bookcaseModels(): string[] {
  const names = Object.values(DRESSINGS).flatMap(({ views, floor, friends }) => [
    ...floor.flowers,
    ...[...views, floor].flatMap(({ props, aloft }) => [...props, ...aloft].map(([prop]) => prop)),
    ...friends.map(({ art }) => art),
  ]);
  return [...new Set([...names, ...Object.values(PEEKERS), ...TITLE_LETTERS])];
}

/** The part a character plays in its own book: what it says and how it sounds. */
export function roleOf(art: string): { readonly book: BookDef; readonly puppet: PuppetDef } | undefined {
  for (const book of LIBRARY)
    for (const { puppets } of book.spreads) {
      const puppet = puppets.find((p) => p.art === art);
      if (puppet) return { book, puppet };
    }
  return undefined;
}
