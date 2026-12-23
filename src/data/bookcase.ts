import { LIBRARY } from './library';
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
  /** Colour of the sky at the top of the shelf. */
  readonly sky: string;
  /** Hills, from the furthest to the nearest. */
  readonly hills: readonly string[];
  /** Turf along the front of the ledge. */
  readonly turf: string;
  /** What grows along the front of the shelf. */
  readonly flowers: readonly string[];
  /** Scenery standing among the hills: what, how far across the screen, and how tall beside a book. */
  readonly props: readonly (readonly [prop: string, x: number, size: number])[];
  /** Things in the sky: what, how far across, how far down the shelf, and how big. */
  readonly aloft: readonly (readonly [prop: string, x: number, y: number, size: number])[];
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
  readonly floor: View;
  readonly friends: readonly FriendDef[];
}

const MORNING: View = {
  sky: '#5fbdf2', hills: ['#8ad8a0', '#62c06c'], turf: '#7cc650',
  flowers: ['daisy', 'tulip'],
  props: [['tree-round', 0.02, 0.62], ['tree-round', 0.985, 0.7], ['cottage', 0.93, 0.3], ['windmill', 0.075, 0.42]],
  aloft: [['cloud', 0.2, 0.16, 0.2], ['cloud', 0.52, 0.06, 0.16], ['cloud', 0.94, 0.2, 0.22]],
};
const NOON: View = {
  sky: '#62c4f2', hills: ['#96d88a', '#70c454'], turf: '#86cc50',
  flowers: ['poppy', 'daisy'],
  props: [['tree-apple', 0.01, 0.62], ['barn', 0.95, 0.36], ['tree-round', 0.99, 0.6]],
  aloft: [['cloud', 0.32, 0.12, 0.2], ['cloud', 0.74, 0.08, 0.18]],
};
const HARVEST: View = {
  sky: '#ffdf9c', hills: ['#f4c678', '#c9c45c'], turf: '#8cc04a',
  flowers: ['lavender', 'daisy'],
  props: [['villa', 0.05, 0.36], ['tree-cypress', 0.01, 0.62], ['tree-cypress', 0.97, 0.66], ['tree-cypress', 0.935, 0.5]],
  aloft: [['cloud', 0.24, 0.14, 0.18], ['cloud', 0.66, 0.08, 0.2]],
};
const BLOSSOM: View = {
  sky: '#ffc9b8', hills: ['#f3a5a8', '#d9a07c'], turf: '#86c254',
  flowers: ['tulip', 'daisy'],
  props: [['tree-blossom', 0.015, 0.66], ['castle', 0.945, 0.4], ['tree-blossom', 0.995, 0.6]],
  aloft: [['cloud', 0.3, 0.12, 0.2], ['cloud', 0.82, 0.1, 0.18]],
};
const SUNSET: View = {
  sky: '#ff9f8a', hills: ['#c9789c', '#9a7a9c'], turf: '#8fae58',
  flowers: ['poppy'],
  props: [['tree-acacia', 0.02, 0.62], ['tree-acacia', 0.975, 0.72]],
  aloft: [['sundown', 0.5, 0.2, 0.34], ['cloud', 0.26, 0.14, 0.18], ['cloud', 0.8, 0.12, 0.2]],
};
const DUSK: View = {
  sky: '#8c6fc0', hills: ['#6d5aa8', '#54649c'], turf: '#5c8a86',
  flowers: ['bluebell'],
  props: [['tree-dusk', 0.015, 0.64], ['tree-dusk', 0.985, 0.7]],
  aloft: [['star', 0.18, 0.12, 0.05], ['star', 0.44, 0.06, 0.07], ['star', 0.7, 0.14, 0.05], ['crescent', 0.87, 0.14, 0.16]],
};
const NIGHT: View = {
  sky: '#42408a', hills: ['#3f4a92', '#37608c'], turf: '#4a7f86',
  flowers: ['bluebell', 'mushroom-glow'],
  props: [['tree-pine', 0.02, 0.66], ['tree-pine', 0.98, 0.72], ['tree-pine', 0.94, 0.5]],
  aloft: [['star', 0.1, 0.1, 0.06], ['star', 0.3, 0.06, 0.05], ['star', 0.56, 0.12, 0.07], ['star', 0.8, 0.07, 0.05]],
};
const BEDTIME: View = {
  sky: '#2c2f6e', hills: ['#333c84', '#305a80'], turf: '#3f7480',
  flowers: ['bluebell'],
  props: [['tree-pine', 0.03, 0.9], ['tree-pine', 0.96, 1.0], ['tree-pine', 0.9, 0.7], ['tree-dusk', 0.1, 0.6], ['mushroom-glow', 0.5, 0.14], ['mushroom-glow', 0.93, 0.12]],
  aloft: [['star', 0.14, 0.2, 0.07], ['star', 0.36, 0.1, 0.05], ['star', 0.48, 0.3, 0.06], ['star', 0.84, 0.16, 0.07]],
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
    ...[...views, floor].flatMap(({ props, aloft, flowers }) => [...flowers, ...[...props, ...aloft].map(([prop]) => prop)]),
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
