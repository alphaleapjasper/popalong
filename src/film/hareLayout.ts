import { hareBook } from '../data/books/hare';
import { filesOf, swimmer, type Water } from './seaLayout';

/** The pages that are photographs. */
export type Page = 1 | 2 | 3 | 4 | 5;

export const spreadOf = (page: Page) => hareBook.spreads[page - 1]!;

/** Who is where on the photographs of The Tortoise and the Hare, and how much room their films need. All of it was measured by the tools in studio/shots/hare-plates.md. */
export const PAGES: Readonly<Record<Page, Water>> = {
  1: {
    cast: [
      swimmer('hare', { hit: [312, 345, 702, 762], box: [0, 96, 1920, 864], rest: [256, 288, 768, 800], isScene: true, path: [[0, 960, 540, 1], [0.5, 700, 560, 1.07], [1.5, 1500, 560, 1.1], [2.5, 1600, 430, 1.18], [3.2, 1450, 420, 1.28], [4.2, 880, 400, 1.28], [5, 350, 420, 1.22], [5.8, 450, 540, 1.1], [7, 500, 560, 1.06], [8.2, 960, 540, 1]] }),
      swimmer('tortoise', { hit: [940, 613, 1355, 802], box: [864, 480, 1440, 832], rest: [896, 544, 1408, 832], top: 537 }),
      swimmer('robin', { hit: [1685, 115, 1870, 425], box: [1504, 0, 1920, 448], rest: [1600, 64, 1920, 448], top: 36, then: { name: 'hare', box: [0, 96, 1920, 864], isScene: true, path: [[0, 960, 540, 1], [0.5, 700, 560, 1.07], [1.5, 1500, 560, 1.1], [2.5, 1600, 430, 1.18], [3.2, 1450, 420, 1.28], [4.2, 880, 400, 1.28], [5, 350, 420, 1.22], [5.8, 450, 540, 1.1], [7, 500, 560, 1.06], [8.2, 960, 540, 1]] } }),
    ],
    extras: [{ id: 'tree', hit: [100, 0, 800, 250], call: { name: 'tree', box: [288, 0, 928, 256] } }, { id: 'butterfly', hit: [950, 300, 1480, 560], call: { name: 'butterfly', box: [896, 192, 1536, 608] } }],
    hasWind: true,
    isSkyMatched: true,
    told: { 3: ['tortoise'], 10: ['hare'] },
    finale: ['hare'],
    surface: 1,
    hasPollen: true,
    middle: 1091,
  },
  2: {
    cast: [
      swimmer('hare', { hit: [1043, 228, 1394, 640], box: [0, 128, 1920, 896], rest: [962, 130, 1474, 738], isScene: true, path: [[0, 960, 540, 1], [0.5, 1150, 540, 1.06], [1.3, 1550, 500, 1.1], [2.6, 1000, 600, 1.05], [3.4, 1500, 560, 1.09], [4.4, 1200, 560, 1.07], [5.4, 960, 540, 1]] }),
      swimmer('tortoise', { hit: [285, 471, 622, 660], box: [198, 422, 710, 710], rest: [214, 422, 694, 710], top: 422 }),
      swimmer('hedgehog', { hit: [1548, 427, 1731, 616], box: [1480, 394, 1800, 650], rest: [1496, 394, 1784, 650], top: 403 }),
    ],
    extras: [{ id: 'frog', hit: [700, 680, 1180, 850], call: { name: 'frog', box: [640, 576, 1216, 896] } }, { id: 'butterfly', hit: [330, 200, 800, 420], call: { name: 'butterfly', box: [256, 160, 832, 480] } }],
    hasWind: true,
    told: { 1: ['hare'], 5: ['tortoise'] },
    finale: ['hare'],
    surface: 1,
    hasPollen: true,
    middle: 1008,
  },
  3: {
    cast: [
      swimmer('hare', { hit: [890, 287, 1690, 764], box: [0, 240, 1920, 1008], rest: [848, 190, 1808, 862], isScene: true, path: [[0, 760, 600, 1.03], [1, 900, 600, 1.08], [2.2, 1400, 620, 1.16], [3.4, 1380, 600, 1.14], [4.4, 900, 600, 1.05], [5, 960, 540, 1]] }),
      swimmer('ladybird', { hit: [658, 643, 807, 832], box: [512, 594, 864, 850], rest: [604, 610, 860, 866], top: 594, then: { name: 'hare', box: [0, 240, 1920, 1008], isScene: true, path: [[0, 760, 600, 1.03], [1, 900, 600, 1.08], [2.2, 1400, 620, 1.16], [3.4, 1380, 600, 1.14], [4.4, 900, 600, 1.05], [5, 960, 540, 1]] } }),
      swimmer('mole', { hit: [132, 559, 428, 790], box: [0, 493, 544, 845], rest: [72, 498, 488, 850], top: 504 }),
    ],
    extras: [{ id: 'squirrel', hit: [780, -900, 1900, 330], call: { name: 'squirrel', box: [704, 32, 1280, 384] } }],
    hasWind: true,
    told: { 0: ['hare'] },
    finale: ['hare'],
    surface: 1,
    hasPollen: true,
    middle: 911,
    gaze: 'hare',
  },
  4: {
    cast: [
      swimmer('tortoise', { hit: [568, 461, 984, 673], box: [0, 240, 1920, 1008], rest: [472, 407, 1048, 727], isScene: true, path: [[0, 780, 560, 1.04], [1.6, 1250, 540, 1.1], [3, 1550, 540, 1.08], [3.9, 960, 540, 1], [5, 350, 560, 1.06], [6.6, 760, 560, 1.06], [7.4, 960, 540, 1]] }),
      swimmer('hare', { hit: [1072, 281, 1589, 576], box: [984, 206, 1624, 622], rest: [984, 220, 1624, 636], top: 233 }),
      swimmer('mole', { hit: [128, 562, 425, 792], box: [0, 495, 544, 847], rest: [68, 501, 484, 853] }),
      swimmer('ladybird', { hit: [1623, 548, 1772, 738], box: [1600, 498, 1920, 754], rest: [1576, 515, 1832, 771], top: 498 }),
    ],
    extras: [{ id: 'deer', hit: [250, 90, 800, 300], call: { name: 'deer', box: [192, 64, 832, 320] } }],
    hasWind: true,
    told: { 6: ['tortoise'], 10: ['hare'] },
    finale: ['tortoise'],
    surface: 1,
    hasPollen: true,
    gaze: 'tortoise',
  },
  5: {
    cast: [
      swimmer('tortoise', { hit: [907, 559, 1262, 769], box: [0, 0, 1920, 960], rest: [636, 540, 1340, 924], isScene: true, path: [[0, 960, 540, 1], [1, 960, 500, 1.05], [2.4, 960, 480, 1.05], [4.3, 960, 540, 1]], top: 0 }),
      swimmer('hare', { hit: [76, 319, 493, 812], box: [0, 96, 608, 928], rest: [0, 224, 704, 896] }),
      swimmer('robin', { hit: [1688, 110, 1870, 425], box: [1504, 0, 1920, 448], rest: [1600, 64, 1920, 448], top: 36 }),
      swimmer('hedgehog', { hit: [1366, 719, 1607, 909], box: [1278, 669, 1694, 957], rest: [1310, 670, 1662, 958], top: 669 }),
      swimmer('balloons', { hit: [1249, 8, 1542, 519], box: [1156, 0, 1636, 576], rest: [1188, 0, 1604, 576], top: 2 }),
    ],
    extras: [{ id: 'tree', hit: [100, 0, 800, 250], call: { name: 'tree', box: [288, 0, 928, 256] } }],
    hasWind: true,
    isSkyMatched: true,
    told: { 0: ['tortoise'], 10: ['hedgehog'] },
    finale: ['tortoise'],
    surface: 1,
    hasPollen: true,
    reach: 1794,
    middle: 973,
    gaze: 'tortoise',
  },
};

/** The files of a page, in the order in which they are wanted. */
export const files = (page: Page): string[] => filesOf(PAGES[page]);
