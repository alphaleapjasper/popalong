export const BOOK_IDS = [
  'sun', 'sea', 'coco', 'bus', 'night',
  'hare', 'grapes', 'wolf', 'lion', 'wind',
  'dino', 'fire', 'space', 'seed', 'feel',
] as const;
export type BookId = (typeof BOOK_IDS)[number];

/** How a character moves when it is tapped. */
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
  /** Name of the model, sculpted in `studio/cast`. */
  readonly art: string;
  /** Spoken to assistive tech, e.g. "Rooster". */
  readonly name: string;
  /** Across the open spread: -1 is the left edge, 1 is the right edge. */
  readonly x: number;
  /** Depth on the page: 0 is the scenery, 1 is the reader's edge. */
  readonly z: number;
  /** Standing height in world units. */
  readonly h: number;
  /** Height above the page for things in the sky or water. */
  readonly lift?: number;
  /** Fixed to the scenery, so it does not bob about in the air. */
  readonly glued?: boolean;
  /** A model they sit on, which stays behind when they leave. */
  readonly perch?: string;
  readonly flip?: boolean;
  readonly move: Move;
  readonly sound: string;
  /** Word that bursts out on tap. */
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
  /** The sky along the horizon, which is also what is behind the book. */
  readonly room: string;
  /** The sky overhead. */
  readonly sky: string;
  /** Light bounced off the ground. */
  readonly ground: string;
  /** The sun, or the moon. */
  readonly key: string;
  /** How strong the light of the sky is, and of the sun. */
  readonly ambient: number;
  readonly keyPower: number;
}

export interface SpreadDef {
  readonly text: string;
  /** The page read aloud. Leave it out until there is a recording, and the page is silent. */
  readonly voice?: string;
  /** Which design in `src/data/sets` stands behind the characters. */
  readonly scenery: string;
  readonly mood: LightMood;
  /** Light the spread moves towards as the child finds everything. */
  readonly moodAfter?: LightMood;
  readonly puppets: readonly PuppetDef[];
  /** Models that only turn up in the middle of a scene (see `src/acts`). */
  readonly extras?: readonly string[];
}

export interface BookDef {
  readonly id: BookId;
  readonly title: string;
  /** Cover lettering, one entry per line. */
  readonly titleLines: readonly string[];
  readonly lesson: Lesson;
  readonly cover: string;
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
