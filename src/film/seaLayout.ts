import { clamp, smoothstep } from '../core/spring';
import { seaBook } from '../data/books/sea';
import type { Sunlight } from './SeaLight';

export type Depth = 1 | 2 | 3 | 4 | 5;
/** Measured from the upper left, in pixels of the photograph. */
export type Box = readonly [left: number, top: number, right: number, bottom: number];

/** Every page is one photograph of this size, and so is everything that was filmed in it. */
export const PHOTO = { width: 1920, height: 1080 } as const;
/** The same photograph with more sky and more sea floor, for upright screens. The page is in the middle of it. */
export const TALL = { width: 1280, height: 2988 } as const;

/** A small film around one animal. The photograph around it never moves. */
export interface Take {
  readonly name: string;
  readonly box: Box;
  /** How far up it goes. Long, low screens cut off some of the sky, so the camera has to look up. */
  readonly top?: number;
  /** It only adds something, like a fountain above a whale, who goes on swimming below. */
  readonly beside?: boolean;
  /** Something that happens again and again, with this many seconds of peace in between. */
  readonly pause?: number;
  /** How fast somebody moves at rest. No two crabs keep step with each other. */
  readonly pace?: number;
  /** It begins as somebody looks halfway through what they do at rest, and not at its beginning. */
  readonly isFromMiddle?: boolean;
  /** They are cut out of their film, because something moves behind them. The film shows the picture above and the outline below. */
  readonly isCutOut?: boolean;
  /** Coco is in it, whose skin can have any colour. Below the picture is how far each spot has moved, up to this many pixels of the photograph. */
  readonly far?: number;
  /** What follows at once. */
  readonly then?: Take;
  /** Everybody on the page is in it, and plays together. Nobody has a film of their own while it lasts. */
  readonly isScene?: boolean;
  /** Where the camera looks on the way: at which second, at which place of the photograph, and how close. */
  readonly path?: readonly Look[];
}

export type Look = readonly [at: number, x: number, y: number, zoom: number];

/** Something in the landscape that answers a touch: a tree full of birds, or a puddle. It is not in the story, and nobody has to find it. */
export type Extra = Omit<Swimmer, 'rest' | 'told'>;

/** Where the camera is between two looks. It sets off slowly and arrives slowly. */
export function lookAlong(path: readonly Look[], time: number): { readonly x: number; readonly y: number; readonly zoom: number } | null {
  const next = path.findIndex(([at]) => at > time);
  const [from, to] = next < 0 ? [path.at(-1), path.at(-1)] : [path[Math.max(0, next - 1)], path[next]];
  if (!from || !to) return null;
  const share = from === to ? 0 : smoothstep(from[0], to[0], time);
  const between = (i: 1 | 2 | 3): number => from[i] + (to[i] - from[i]) * share;
  return { x: between(1), y: between(2), zoom: between(3) };
}

export interface Swimmer {
  readonly id: string;
  readonly hit: Box;
  /** What they do at a tap. */
  readonly call: Take;
  /** What they do for the storyteller, if it is something else. */
  readonly told?: Take;
  /** What they do all the time. Nobody ever stands still. */
  readonly rest: Take;
}

/** Everything about a page that is a photograph: who is on it, what they do, and what the camera and the light do. */
export interface Water {
  readonly cast: readonly Swimmer[];
  readonly extras?: readonly Extra[];
  /** Whether the wind blows through the grass and the flowers of the photograph. `supple.webp` says where they are. */
  readonly hasWind?: boolean;
  /** Films that reach the top of the photograph have the colours that are seen there, and need not melt into the sky. */
  readonly isSkyMatched?: boolean;
  /** What moves by itself and belongs to nobody, such as waves on a beach. */
  readonly scenery?: readonly Take[];
  /** Who acts out which word of the story. */
  readonly told: Readonly<Record<number, readonly string[]>>;
  /** Once everybody has been found. */
  readonly finale: readonly string[];
  /** How far down the surface of the water is, in shares of the picture. Nothing bubbles above it. */
  readonly surface: number;
  /** What is in the middle between everybody, across the photograph, if that is not its own middle. Narrow screens need it. */
  readonly middle?: number;
  /** So many points of the photograph have to be seen from left to right on a phone, if that is more than usual. */
  readonly reach?: number;
  /** Whom the camera stays with, whoever is tapped. Without it, it goes to the one that was tapped. */
  readonly gaze?: string;
  /** Whether pollen drifts in the sunlight, as it does in a garden. */
  readonly hasPollen?: boolean;
  /** How the sun plays in the water, if there is any on the page. */
  readonly sun?: Sunlight;
  /** The page begins with a dive: the camera comes up from below this height, in pixels of the photograph. */
  readonly dive?: number;
}

type Where = Pick<Take, 'isScene' | 'path' | 'then' | 'isFromMiddle' | 'isCutOut' | 'far'> & { readonly restFar?: number; readonly isRestCutOut?: boolean; readonly told?: Take; readonly hit: Box; readonly box: Box; readonly rest: Box; readonly top?: number; readonly pause?: number; readonly pace?: number };

export const swimmer = (id: string, { hit, box, rest, top, pause, pace, told, isRestCutOut, restFar, ...more }: Where): Swimmer => ({
  id, hit,
  call: { name: id, box, ...(top === undefined ? {} : { top }), ...more },
  ...(told ? { told } : {}),
  rest: { name: `${id}-rest`, box: rest, ...(pause === undefined ? {} : { pause }), ...(pace === undefined ? {} : { pace }), ...(isRestCutOut ? { isCutOut: true } : {}), ...(restFar === undefined ? {} : { far: restFar }) },
});

/** The whale breathes out, up into the sky, while she goes on swimming below. */
const BLOW: Take = { name: 'whale-blow', box: [860, 0, 1340, 480], top: 30, beside: true };

export const SEA: Readonly<Record<Depth, Water>> = {
  1: {
    cast: [
      // She swims off, passes by far away, and comes back up for air.
      swimmer('whale-1', { hit: [250, 290, 1500, 700], box: [0, 220, 1920, 940], rest: [0, 220, 1920, 940], top: 30, isFromMiddle: true, then: BLOW, told: BLOW }),
      swimmer('starfish', { hit: [170, 790, 500, 1040], box: [160, 740, 608, 1060], rest: [160, 740, 608, 1060] }),
      swimmer('clam', { hit: [1490, 760, 1790, 1045], box: [1408, 584, 1856, 1064], rest: [1408, 584, 1856, 1064] }),
    ],
    told: { 7: ['whale-1'] }, // Whoosh!
    finale: ['whale-1', 'starfish', 'clam'],
    surface: 0.36,
    sun: { shafts: 0.3, from: 0.66, nets: 0.26, floor: 0.72, tint: [0.8, 0.98, 1] },
    dive: 400,
  },
  2: {
    cast: [
      swimmer('turtle-1', { hit: [180, 255, 870, 610], box: [0, 0, 1036, 720], rest: [28, 196, 956, 728], top: 60 }),
      swimmer('turtle-2', { hit: [1175, 420, 1780, 800], box: [1000, 0, 1920, 838], rest: [1036, 262, 1916, 822], top: 60, isFromMiddle: true }),
      swimmer('seahorse', { hit: [860, 610, 1110, 990], box: [816, 416, 1168, 1056], rest: [816, 576, 1168, 1056] }),
    ],
    scenery: [{ name: 'surface-2', box: [0, 0, 1920, 240] }, { name: 'grass-2', box: [0, 800, 800, 1080] }],
    told: { 5: ['turtle-1'], 6: ['turtle-2'] }, // Flip, flap
    finale: ['turtle-1', 'turtle-2'],
    surface: 0,
    sun: { shafts: 0.34, from: 0.52, nets: 0.34, floor: 0.62, tint: [0.72, 1, 0.98] },
  },
  3: {
    cast: [
      swimmer('crab-1', { hit: [240, 565, 590, 770], box: [0, 440, 640, 952], rest: [160, 536, 640, 920], pace: 0.88, isCutOut: true, isRestCutOut: true }),
      swimmer('crab-2', { hit: [600, 610, 1060, 885], box: [560, 440, 1104, 984], rest: [576, 584, 1088, 968], pace: 1.1, isCutOut: true }),
      swimmer('crab-3', { hit: [1092, 575, 1450, 780], box: [1056, 440, 1856, 888], rest: [1064, 552, 1480, 840] }),
      swimmer('chest', { hit: [1270, 240, 1800, 570], box: [1200, 40, 1880, 600], rest: [1200, 40, 1880, 600], top: 150, pause: 5 }),
    ],
    scenery: [{ name: 'waves-3', box: [0, 300, 1216, 604] }, { name: 'palm-3', box: [0, 0, 288, 304] }],
    told: { 3: ['crab-1', 'crab-3'], 4: ['crab-2'] }, // dance on
    finale: ['crab-1', 'crab-2', 'crab-3', 'chest'],
    surface: 1,
  },
  4: {
    cast: [
      swimmer('jellyfish-1', { hit: [215, 230, 510, 720], box: [0, 20, 656, 748], rest: [36, 108, 556, 748], pace: 0.92, top: 90, isCutOut: true }),
      swimmer('jellyfish-2', { hit: [600, 340, 858, 840], box: [400, 60, 1020, 872], rest: [508, 232, 948, 872], pace: 1.08, top: 110, isCutOut: true }),
      swimmer('jellyfish-3', { hit: [1036, 180, 1330, 630], box: [850, 16, 1500, 700], rest: [1004, 60, 1444, 700], top: 90, isCutOut: true }),
      swimmer('jellyfish-4', { hit: [1420, 288, 1700, 775], box: [1260, 40, 1900, 820], rest: [1372, 180, 1812, 820], pace: 0.86, top: 90, isCutOut: true }),
      swimmer('octopus', { hit: [860, 730, 1418, 1050], box: [832, 696, 1472, 1080], rest: [816, 560, 1616, 1080], isCutOut: true, isRestCutOut: true }),
    ],
    told: { 7: ['jellyfish-1', 'jellyfish-3'], 8: ['jellyfish-2', 'jellyfish-4'] }, // Wibble, wobble!
    finale: ['jellyfish-1', 'jellyfish-2', 'jellyfish-3', 'jellyfish-4'],
    surface: 0,
    sun: { shafts: 0.16, from: 0.5, nets: 0, floor: 1, tint: [0.3, 0.62, 1] },
  },
  5: {
    // The fish are small, so there is some room round each of them for a finger.
    cast: [
      swimmer('fish-1', { hit: [140, 590, 392, 790], box: [106, 196, 458, 836], rest: [82, 560, 466, 816], pace: 0.94, isCutOut: true, isRestCutOut: true }),
      swimmer('fish-2', { hit: [470, 570, 712, 770], box: [416, 196, 768, 836], rest: [402, 544, 786, 800], pace: 1.12, isCutOut: true, isRestCutOut: true }),
      swimmer('fish-3', { hit: [746, 610, 992, 820], box: [696, 196, 1048, 836], rest: [682, 584, 1066, 840], isCutOut: true, isRestCutOut: true }),
      swimmer('fish-4', { hit: [1020, 660, 1280, 860], box: [976, 232, 1328, 872], rest: [970, 632, 1354, 888], pace: 0.87, isCutOut: true, isRestCutOut: true }),
      swimmer('fish-5', { hit: [1332, 650, 1566, 850], box: [1264, 196, 1616, 836], rest: [1270, 616, 1654, 872], pace: 1.05, isCutOut: true, isRestCutOut: true }),
      swimmer('dolphin', { hit: [1290, 215, 1700, 430], box: [1088, 40, 1920, 552], rest: [1184, 208, 1888, 496], top: 60, isCutOut: true, isRestCutOut: true }),
      swimmer('pufferfish', { hit: [415, 835, 725, 1020], box: [376, 728, 824, 1080], rest: [376, 728, 824, 1080] }),
    ],
    scenery: [{ name: 'waves-5', box: [0, 240, 1920, 688] }],
    told: { 6: ['fish-1', 'fish-4'], 7: ['fish-2', 'fish-5'], 8: ['fish-3'] }, // One, two, splash!
    finale: ['fish-1', 'fish-2', 'fish-3', 'fish-4', 'fish-5', 'dolphin'],
    surface: 0.56,
    sun: { shafts: 0.24, from: 0.34, nets: 0.2, floor: 0.82, tint: [1, 0.9, 0.72] },
  },
};

export const spreadAt = (page: Depth) => seaBook.spreads[page - 1]!;

export const swimmerOf = (page: Depth, id: string): Swimmer | undefined => SEA[page].cast.find((one) => one.id === id);

/** Everything somebody can do, whether for a tap or for the storyteller. */
export const actsOf = ({ call, told }: Extra & Partial<Pick<Swimmer, 'rest' | 'told'>>): Take[] => [...(told ? [told] : []), call, ...(call.then ? [call.then] : [])];

/** The files of a page, in the order in which they are wanted. */
export function filesOf({ cast, extras = [], hasWind, scenery = [] }: Pick<Water, 'cast' | 'extras' | 'hasWind' | 'scenery'>): string[] {
  const films = [...cast.map(({ rest }) => rest), ...scenery, ...cast.flatMap(actsOf), ...extras.flatMap(actsOf)];
  return ['plate.webp', 'tall.webp', ...(hasWind ? ['supple.webp'] : []), ...new Set(films.map(({ name }) => `${name}.mp4`))];
}

export const seaFiles = (page: Depth): string[] => filesOf(SEA[page]);

/** Where to touch somebody. A fish in the air is still the fish that was tapped. */
export const whereabouts = ({ id, hit }: Swimmer, isCalling = false): Box => (isCalling && id.startsWith('fish') ? [hit[0], 300, hit[2], hit[3]] : hit);

const HIGH = 2 * Math.tan((19 * Math.PI) / 180);

/** Where the camera looks when somebody is tapped or beckons, and how close it comes: closer on a small screen. */
export function closeUp(swimmer: Swimmer, cast: readonly Swimmer[], gaze: string | undefined, upright: boolean): { readonly at: readonly [x: number, y: number]; readonly zoom: number } {
  const followed = cast.find(({ id }) => id === gaze);
  const [l, t, r, b] = (followed ?? swimmer).hit;
  const at = [(l + r) / 2, (t + b) / 2] as const;
  // So close that everybody can still be seen, and tapped.
  if (followed) return { at, zoom: upright ? 1.015 : 1.04 };
  return { at, zoom: upright ? 1.15 : 1.03 + 0.09 * (1 - (r - l) / PHOTO.width) };
}

/** The same for something small in the landscape, which would be missed from further away. */
export const closeTo = ([l, t, r, b]: Box, upright: boolean): { readonly at: readonly [x: number, y: number]; readonly zoom: number } => ({ at: [(l + r) / 2, (t + b) / 2], zoom: upright ? 1.55 : 1.3 });

/**
 * Where the photograph goes on a screen of this shape. Upright screens show more sky and more sea floor instead of cutting anybody off.
 * `middle` is the place that is wanted in the middle of the screen, as far as the photograph reaches.
 */
export function seaFraming(aspect: number, middle: number = PHOTO.width / 2, reach = 0): { width: number; height: number; left: number; top: number } {
  const upright = 1 - smoothstep(0.65, 1.56, aspect);
  // A little closer on upright screens. Never less than this, or the tall photograph would end before a long phone does.
  const closer = clamp(PHOTO.width / Math.max(reach, 1) - 1.002, 0.068, 0.118);
  const width = HIGH * Math.min(2.23, aspect * (1.002 + closer * upright));
  const height = (width * PHOTO.height) / PHOTO.width;
  // Room for the words at the bottom. The sea floor goes on below the photograph, and long screens leave out some of the sky.
  const long = smoothstep(1.78, 2.3, aspect);
  const lift = (0.075 + 0.05 * long) * (1 - upright) - 0.035 * upright;
  const spare = Math.max(0, (width - HIGH * aspect) / 2);
  const aside = clamp(width * (0.5 - middle / PHOTO.width), -spare, spare);
  return { width, height, left: aside - width / 2, top: height / 2 + HIGH * lift };
}
