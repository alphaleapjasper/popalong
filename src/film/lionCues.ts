import type { Page } from './lionLayout';
import { scoreOf, type Note, type Score } from './score';

/** What is heard in every film, and when, on the film's own clock. The moments were measured in the films. */
const SCORE: Readonly<Record<Page, Readonly<Record<string, readonly Note[]>>>> = {
  1: {
    lion: [[0.05, 'sun-snore', 0.85]],
    mouse: [[0.05, 'mouse', 0.85], [0.25, 'boing', 0.3, 1.2], [1.46, 'bounce', 0.35, 1.2]],
    meerkat: [[0.05, 'meerkat', 0.85]],
  },
  2: {
    lion: [[0.05, 'lion', 0.85]],
    mouse: [[0.05, 'mouse', 0.85], [0.42, 'boing', 0.3, 1.2], [1.75, 'bounce', 0.35, 1.2]],
    meerkat: [[0.05, 'meerkat', 0.85]],
  },
  3: {
    lion: [[0.05, 'lion-laugh', 0.85]],
    mouse: [[0.05, 'mouse', 0.85], [0.17, 'boing', 0.3, 1.2], [1.5, 'bounce', 0.35, 1.2]],
    meerkat: [[0.05, 'meerkat', 0.85]],
  },
  4: {
    lion: [[0.05, 'lion-sad', 0.85]],
    mouse: [[0.05, 'nibble', 0.85]],
    meerkat: [[0.05, 'meerkat', 0.85]],
  },
  5: {
    friends: [[0.05, 'lion', 0.85]],
    meerkat: [[0.05, 'cheer', 0.85]],
    butterfly: [[0.05, 'butterfly', 0.85]],
    bird: [[0.05, 'bluebird', 0.85], [0.29, 'feathers', 0.3, 1.5], [3.04, 'tap-light', 0.2, 1.5]],
  },
};

export const scoreOn = (page: Page): Score => scoreOf(SCORE[page]);
