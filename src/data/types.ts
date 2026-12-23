export const BOOK_IDS = [
  'sun', 'sea', 'coco', 'bus', 'night',
  'hare', 'grapes', 'wolf', 'lion', 'wind',
  'dino', 'fire', 'space', 'seed', 'feel',
] as const;
export type BookId = (typeof BOOK_IDS)[number];

/** How a paper puppet moves when it is tapped. */
export const MOVES = [
  'hop',
  'wiggle',
  'spin',
  'drive',
  'fly',
  'grow',
  'snuggle',
  'swim',
  'stomp',
  'plod',
  'swing',
  'slide',
  'moonhop',
  'launch',
] as const;
export type Move = (typeof MOVES)[number];

/** What a tap means in a given book, beyond the puppet's own move and sound. */
export type Lesson = 'sounds' | 'counting' | 'countdown' | 'colours' | 'vehicles' | 'bedtime' | 'story' | 'finding-out';

export const COLOUR_NAMES = [
  'red',
  'yellow',
  'blue',
  'orange',
  'green',
  'purple',
  'pink',
  'rainbow',
] as const;
export type ColourName = (typeof COLOUR_NAMES)[number];

/** The paint used to print each colour's own name. */
export const COLOUR_INKS: Record<ColourName, readonly string[]> = {
  red: ['#e2342c'],
  yellow: ['#f7b500'],
  blue: ['#347ad6'],
  orange: ['#f48024'],
  green: ['#4a9f40'],
  purple: ['#8c52be'],
  pink: ['#f2709f'],
  rainbow: ['#e2342c', '#f48024', '#f7b500', '#4a9f40', '#347ad6', '#8c52be', '#f2709f'],
};

export interface PuppetDef {
  /** Unique within its spread. */
  readonly id: string;
  /** Sprite base name; the art pipeline emits `<art>-a` (resting) and `<art>-b` (tapped). */
  readonly art: string;
  /** Spoken to assistive tech, e.g. "Rooster". */
  readonly name: string;
  /** Across the open spread: -1 is the left edge, 1 is the right edge. */
  readonly x: number;
  /** Depth on the page: 0 is the scenery, 1 is the reader's edge. */
  readonly z: number;
  /** Standing height in world units. */
  readonly h: number;
  /** Height above the page for things in the sky or water, held up by a paper strip. */
  readonly lift?: number;
  /** Glued straight to the scenery, so it needs no paper strip to hold it up. */
  readonly glued?: boolean;
  readonly flip?: boolean;
  readonly move: Move;
  readonly sound: string;
  /** Cut-paper word that bursts out on tap. */
  readonly word: string;
  /** Voice clip to speak after the sound, such as a dinosaur's name. */
  readonly say?: string;
  /** Counting books: this puppet is one of the things to count. */
  readonly counts?: boolean;
  /** Colour books: the colour Coco turns when this is tapped. */
  readonly colour?: ColourName;
  /** Stays in its tapped pose (used for falling asleep). */
  readonly stays?: boolean;
  /** Starts in the tapped pose. */
  readonly startsTapped?: boolean;
}

export interface LightMood {
  /** Backdrop colour behind the book. */
  readonly room: string;
  readonly sky: string;
  readonly ground: string;
  readonly key: string;
  readonly ambient: number;
  readonly keyPower: number;
}

export interface SpreadDef {
  readonly text: string;
  /** The page read aloud. Leave it out until there is a recording, and the page is silent. */
  readonly voice?: string;
  /** Two-layer scenery sprite base: `<scenery>-back` and `<scenery>-mid`. */
  readonly scenery: string;
  readonly mood: LightMood;
  /** Light the spread moves towards as the child finds everything. */
  readonly moodAfter?: LightMood;
  readonly puppets: readonly PuppetDef[];
}

export interface BookDef {
  readonly id: BookId;
  readonly title: string;
  /** Cover lettering, one entry per line. */
  readonly titleLines: readonly string[];
  readonly lesson: Lesson;
  readonly cover: string;
  readonly ground: string;
  readonly music: string;
  /** The title read aloud, once there is a recording. */
  readonly titleVoice?: string;
  readonly theme: {
    readonly board: string;
    readonly letters: readonly string[];
    readonly table: string;
  };
  readonly spreads: readonly SpreadDef[];
}
