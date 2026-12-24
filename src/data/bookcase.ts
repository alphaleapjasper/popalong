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
  /** The landscape behind it, photographed by studio/places/vista.py. */
  readonly vista: `vista-${string}`;
  /** Colour of the sky above the picture, and lower down. It is all there is until the picture arrives. */
  readonly sky: string;
  readonly horizon: string;
  /** Colour of the light on the books. */
  readonly light: string;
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

const MORNING: View = { vista: 'vista-morning', sky: '#4f86b4', horizon: '#d6e2e6', light: '#fff6e8' };
const NOON: View = { vista: 'vista-noon', sky: '#4a84b4', horizon: '#dbe6e8', light: '#ffffff' };
const HARVEST: View = { vista: 'vista-harvest', sky: '#8fa8b4', horizon: '#f2dcae', light: '#fff0d0' };
const BLOSSOM: View = { vista: 'vista-blossom', sky: '#a4a0b0', horizon: '#f2ccb0', light: '#ffdcc4' };
const SUNSET: View = { vista: 'vista-sunset', sky: '#8a6a80', horizon: '#f4a870', light: '#e8a07c' };
const DUSK: View = { vista: 'vista-dusk', sky: '#34335a', horizon: '#a8748a', light: '#7c6c8c' };
const NIGHT: View = { vista: 'vista-night', sky: '#111836', horizon: '#34466f', light: '#6c7ca6' };
const BEDTIME: Ground = { vista: 'vista-bedtime', sky: '#0e1532', horizon: '#32456f', light: '#7484b0', turf: '#5c7060', flowers: ['bluebell'] };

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
  const names = Object.values(DRESSINGS).flatMap(({ floor, friends }) => [...floor.flowers, ...friends.map(({ art }) => art)]);
  return [...new Set([...names, ...Object.values(PEEKERS), ...TITLE_LETTERS])];
}

/** Every landscape behind the bookcase, whatever the size of the screen. */
export const bookcaseVistas = (): string[] => [...new Set(Object.values(DRESSINGS).flatMap(({ views, floor }) => [...views, floor].map(({ vista }) => vista)))];

/** The part a character plays in its own book: what it says and how it sounds. */
export function roleOf(art: string): { readonly book: BookDef; readonly puppet: PuppetDef } | undefined {
  for (const book of LIBRARY)
    for (const { puppets } of book.spreads) {
      const puppet = puppets.find((p) => p.art === art);
      if (puppet) return { book, puppet };
    }
  return undefined;
}
