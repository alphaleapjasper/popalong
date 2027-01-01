import { lionBook } from '../data/books/lion';
import { filesOf, swimmer, type Water } from './seaLayout';

/** The pages that are photographs. */
export type Page = 1 | 2 | 3 | 4 | 5;

export const spreadOf = (page: Page) => lionBook.spreads[page - 1]!;

/** Who is where on the photographs of The Lion and the Mouse, and how much room their films need. All of it was measured by the tools in studio/shots/lion-plates.md. */
export const PAGES: Readonly<Record<Page, Water>> = {
  1: {
    cast: [
      swimmer('lion', { hit: [60, 399, 1185, 773], box: [0, 305, 1248, 817], rest: [0, 314, 1248, 858] }),
      swimmer('mouse', { hit: [1341, 587, 1584, 776], box: [1238, 419, 1686, 867], rest: [1286, 538, 1638, 826] }),
      swimmer('meerkat', { hit: [1716, 425, 1870, 725], box: [1664, 336, 1920, 784], rest: [1664, 351, 1920, 799] }),
    ],
    told: { 1: ['lion'], 6: ['mouse'] },
    finale: ['lion', 'mouse', 'meerkat'],
    surface: 1,
    hasPollen: true,
    reach: 1810,
    gaze: 'lion',
  },
  2: {
    cast: [
      swimmer('lion', { hit: [1195, 131, 1847, 726], box: [1024, 0, 1920, 800], rest: [1056, 0, 1920, 864] }),
      swimmer('mouse', { hit: [602, 586, 841, 828], box: [498, 333, 946, 973], rest: [450, 531, 994, 979], top: 392 }),
      swimmer('meerkat', { hit: [82, 319, 312, 779], box: [0, 194, 384, 834], rest: [0, 213, 384, 885] }),
    ],
    told: { 6: ['mouse'] },
    finale: ['meerkat', 'mouse', 'lion'],
    surface: 1,
    hasPollen: true,
    reach: 1765,
    gaze: 'lion',
  },
  3: {
    cast: [
      swimmer('lion', { hit: [118, 209, 844, 804], box: [0, 46, 960, 878], rest: [0, 74, 960, 938] }),
      swimmer('mouse', { hit: [1098, 640, 1466, 830], box: [946, 436, 1618, 948], rest: [1010, 591, 1554, 879] }),
      swimmer('meerkat', { hit: [1643, 434, 1860, 852], box: [1568, 325, 1920, 901], rest: [1568, 339, 1920, 947] }),
    ],
    told: { 0: ['lion'], 5: ['mouse'] },
    finale: ['lion', 'mouse', 'meerkat'],
    surface: 1,
    hasPollen: true,
    reach: 1742,
    middle: 989,
    gaze: 'lion',
  },
  4: {
    cast: [
      swimmer('lion', { hit: [900, 264, 1823, 777], box: [864, 130, 1920, 834], rest: [864, 152, 1920, 888], top: 215 }),
      swimmer('mouse', { hit: [600, 586, 860, 820], box: [524, 520, 876, 872], rest: [434, 431, 882, 879] }),
      swimmer('meerkat', { hit: [72, 317, 312, 772], box: [0, 190, 384, 830], rest: [0, 224, 384, 864] }),
    ],
    told: { 2: ['lion'] },
    finale: ['meerkat', 'mouse', 'lion'],
    surface: 1,
    hasPollen: true,
    reach: 1751,
    gaze: 'lion',
  },
  5: {
    cast: [
      swimmer('friends', { hit: [690, 237, 1549, 861], box: [609, 220, 1569, 956], rest: [620, 220, 1580, 988] }),
      swimmer('meerkat', { hit: [85, 316, 320, 778], box: [0, 192, 384, 832], rest: [0, 211, 384, 883] }),
      swimmer('butterfly', { hit: [1522, 70, 1739, 260], box: [1376, 0, 1920, 256], rest: [1470, 22, 1790, 278], top: 0 }),
      swimmer('bird', { hit: [1686, 645, 1881, 835], box: [1568, 466, 1920, 914], rest: [1632, 596, 1920, 884], top: 496 }),
    ],
    told: { 7: ['friends'] },
    finale: ['meerkat', 'friends', 'butterfly', 'bird'],
    surface: 1,
    hasPollen: true,
    reach: 1796,
    middle: 983,
    gaze: 'friends',
  },
};

/** The files of a page, in the order in which they are wanted. */
export const files = (page: Page): string[] => filesOf(PAGES[page]);
