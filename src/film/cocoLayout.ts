import { cocoBook } from '../data/books/coco';
import type { ColourName } from '../data/types';
import type { Body } from './dye';
import { filesOf, swimmer, type Box, type Water } from './seaLayout';

/** What it takes to change Coco's colour on a page. */
export interface Fitting {
  /** Where Coco is in the photograph, and which way round. */
  readonly box: Box;
  readonly body: Body;
  /** The colours that can be asked for on it, by whom. */
  readonly colours: Readonly<Record<string, ColourName>>;
}

/** The file of a coat. */
export const tintFile = (colour: ColourName): string => `tint-${colour}.webp`;
export const SKIN_FILE = 'skin.webp';

/** The pages of the book. */
export type Garden = 1 | 2 | 3 | 4 | 5;

export const spreadOf = (page: Garden) => cocoBook.spreads[page - 1]!;

const coloursOn = (page: Garden): Record<string, ColourName> =>
  Object.fromEntries(spreadOf(page).puppets.flatMap(({ id, colour }) => (colour ? [[id, colour]] : [])));

export const GARDEN: Readonly<Record<Garden, Water & { readonly coco: Fitting }>> = {
  1: {
    cast: [
      swimmer('coco', { hit: [450, 300, 1412, 912], box: [380, 250, 1628, 954], rest: [380, 250, 1628, 954], far: 223, restFar: 24 }),
      swimmer('frog', { hit: [110, 390, 420, 700], box: [32, 64, 432, 704], rest: [96, 320, 432, 640], top: 190 }),
      swimmer('butterfly', { hit: [1480, 190, 1790, 430], box: [1440, 0, 1920, 640], rest: [1440, 160, 1856, 512], top: 40 }),
    ],
    told: { 2: ['coco'] }, // This is Coco.
    finale: ['coco', 'frog', 'butterfly'],
    surface: 1,
    hasPollen: true,
    gaze: 'coco', // The colour runs over Coco, not over the frog.
    coco: { box: [380, 250, 1628, 954], body: { nose: 1412, tail: 440 }, colours: coloursOn(1) },
  },
  2: {
    cast: [
      swimmer('coco', { hit: [561, 337, 1440, 890], box: [480, 256, 1536, 928], rest: [480, 256, 1536, 928], far: 87, restFar: 24 }),
      swimmer('strawberry', { hit: [266, 370, 478, 672], box: [32, 128, 544, 704], rest: [32, 128, 544, 704] }),
      swimmer('sunflower', { hit: [1206, 78, 1512, 440], box: [1184, 32, 1600, 576], rest: [1184, 32, 1600, 576], top: 60 }),
      swimmer('blueberries', { hit: [1576, 180, 1860, 512], box: [1504, 0, 1920, 576], rest: [1568, 64, 1920, 576], top: 90 }),
    ],
    told: { 1: ['strawberry'], 3: ['sunflower'], 7: ['coco'] },
    middle: 1060,
    finale: ['strawberry', 'sunflower', 'blueberries', 'coco'],
    surface: 1,
    hasPollen: true,
    gaze: 'coco',
    coco: { box: [480, 256, 1536, 928], body: { nose: 561, tail: 1440 }, colours: coloursOn(2) },
  },
  3: {
    cast: [
      // The tongue reaches the grapes, so this film is wider.
      swimmer('coco', { hit: [449, 303, 1413, 919], box: [384, 256, 1664, 960], rest: [396, 248, 1476, 968], far: 22, restFar: 24 }),
      swimmer('orange', { hit: [115, 310, 390, 590], box: [0, 0, 448, 640], rest: [0, 0, 448, 640] }),
      swimmer('pear', { hit: [1336, 125, 1522, 375], box: [1120, 0, 1696, 416], rest: [1216, 0, 1632, 416], top: 90 }),
      swimmer('grapes', { hit: [1560, 400, 1865, 935], box: [1504, 376, 1920, 992], rest: [1536, 352, 1920, 992] }),
    ],
    told: { 0: ['orange'], 1: ['pear'], 3: ['grapes'], 8: ['coco'] },
    finale: ['orange', 'pear', 'grapes', 'coco'],
    surface: 1,
    hasPollen: true,
    middle: 982,
    gaze: 'coco',
    coco: { box: [396, 248, 1476, 968], body: { nose: 1413, tail: 449 }, colours: coloursOn(3) },
  },
  4: {
    cast: [
      swimmer('coco', { hit: [558, 313, 1433, 870], box: [480, 224, 1536, 928], rest: [480, 224, 1536, 928], far: 75, restFar: 24 }),
      swimmer('flamingo', { hit: [100, 215, 440, 660], box: [0, 0, 544, 704], rest: [64, 160, 512, 704] }),
      swimmer('bluebird', { hit: [1390, 215, 1590, 385], box: [1248, 64, 1760, 448], rest: [1344, 128, 1664, 448], top: 90 }),
      swimmer('frog', { hit: [1620, 540, 1880, 690], box: [1536, 384, 1920, 768], rest: [1536, 384, 1920, 768] }),
    ],
    // The river below the branch.
    scenery: [{ name: 'waves-4', box: [0, 704, 1920, 1072] }],
    told: { 2: ['flamingo'], 5: ['bluebird'], 10: ['coco'] },
    finale: ['flamingo', 'bluebird', 'frog', 'coco'],
    surface: 1,
    hasPollen: true,
    middle: 1010,
    gaze: 'coco',
    // With Coco's reflection in the water, which changes colour as well.
    coco: { box: [480, 224, 1536, 1080], body: { nose: 558, tail: 1433 }, colours: coloursOn(4) },
  },
  5: {
    cast: [
      swimmer('coco', { hit: [448, 303, 1420, 918], box: [384, 192, 1472, 960], rest: [396, 248, 1476, 968], far: 207, restFar: 24 }),
      swimmer('strawberry', { hit: [250, 200, 415, 395], box: [0, 0, 480, 512], rest: [0, 0, 480, 512] }),
      swimmer('sunflower', { hit: [1565, 268, 1822, 535], box: [1504, 96, 1920, 576], rest: [1504, 96, 1920, 576] }),
      swimmer('frog', { hit: [150, 690, 370, 850], box: [0, 544, 448, 1056], rest: [0, 512, 448, 992] }),
      swimmer('blueberries', { hit: [1565, 720, 1800, 960], box: [1504, 544, 1920, 1056], rest: [1504, 576, 1920, 1056] }),
    ],
    told: { 0: ['strawberry'], 2: ['sunflower'], 3: ['frog'], 5: ['blueberries'], 9: ['coco'] },
    finale: ['strawberry', 'sunflower', 'frog', 'blueberries', 'coco'],
    surface: 1,
    hasPollen: true,
    middle: 1000,
    gaze: 'coco',
    coco: { box: [396, 248, 1476, 968], body: { nose: 1420, tail: 448 }, colours: coloursOn(5) },
  },
};

/** The files of a page, in the order in which they are wanted. */
export const gardenFiles = (page: Garden): string[] => [
  ...filesOf(GARDEN[page]), SKIN_FILE, ...new Set(Object.values(GARDEN[page].coco.colours).map(tintFile)),
];
