import { LIBRARY } from './library';
import type { BookDef, PuppetDef } from './types';

/** Painted scenery behind one shelf, veiled so that the books in front stand out. */
export interface Backdrop {
  readonly scene: string;
  readonly veil: string;
  /** 0 shows the painting as it is, 1 hides it. */
  readonly strength: number;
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
  readonly backdrops: readonly Backdrop[];
  readonly floor: Backdrop;
  readonly friends: readonly FriendDef[];
}

const veiled = (scene: string, veil: string, strength: number): Backdrop => ({ scene, veil, strength });

const HILLS = veiled('wind-1', '#e4f3ea', 0.34);
const VILLAGE = veiled('wolf-2', '#e2f2ee', 0.4);
const ORCHARD = veiled('wind-4', '#fff0c4', 0.4);
const SUNFLOWERS = veiled('seed-5', '#ffe9b8', 0.42);
const VINES = veiled('grapes-3', '#ffe2b4', 0.4);
const SUNSET = veiled('hare-4', '#ffd6cc', 0.36);
const DUSK = veiled('wolf-4', '#8a6fb8', 0.34);
const NIGHT = veiled('dino-5', '#3f3a78', 0.3);
const BEDTIME = veiled('night-2', '#2c2a5c', 0.12);

const DRESSINGS: Readonly<Record<number, Dressing>> = {
  5: {
    backdrops: [HILLS, SUNSET, NIGHT],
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
    backdrops: [HILLS, ORCHARD, SUNSET, DUSK, NIGHT],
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
    backdrops: [HILLS, VILLAGE, ORCHARD, SUNFLOWERS, VINES, SUNSET, DUSK, NIGHT],
    floor: BEDTIME,
    friends: [
      { art: 'sun-awake', on: 'sky', x: 0.13, y: 1.02, size: 0.34 },
      { art: 'wind-friend', on: 'sky', x: 0.86, y: 1.06, size: 0.24 },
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

/** Every picture the bookcase needs, whatever the size of the screen. */
export function bookcaseArt(): string[] {
  return Object.entries(DRESSINGS).flatMap(([columns, { backdrops, floor, friends }]) => [
    ...[...backdrops, floor].map(({ scene }) => backdropArt(scene, Number(columns))),
    ...friends.flatMap(({ art }) => [`${art}-a`, `${art}-b`]),
  ]);
}

/** Wide screens show a whole painting at once, so they need the large one. */
export const backdropArt = (scene: string, columns: number): string =>
  columns >= 5 ? `scene-${scene}-back` : `view-${scene}`;

/** The part a character plays in its own book: what it says and how it sounds. */
export function roleOf(art: string): { readonly book: BookDef; readonly puppet: PuppetDef } | undefined {
  for (const book of LIBRARY)
    for (const { puppets } of book.spreads) {
      const puppet = puppets.find((p) => p.art === art);
      if (puppet) return { book, puppet };
    }
  return undefined;
}
