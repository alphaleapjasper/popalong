import type { Page } from './hareLayout';
import { scoreOf, type Note, type Score } from './score';

/** What is heard in every film, and when, on the film's own clock. The moments were measured in the films. */
const SCORE: Readonly<Record<Page, Readonly<Record<string, readonly Note[]>>>> = {
  1: {
    hare: [[0.05, 'hare', 0.85], [0.55, 'zoom', 0.75], [0.75, 'paws', 0.5, 1.3], [1.9, 'whoosh', 0.25, 1.3], [2.9, 'paws', 0.35, 1.4], [3.9, 'breeze', 0.25, 1.3], [4.5, 'paws', 0.35, 1.4], [6.1, 'paws', 0.6, 1.2], [6.7, 'slide', 0.35, 1.3], [7, 'feathers', 0.25, 1.4]],
    tortoise: [[0.05, 'tortoise', 0.85]],
    robin: [[0.05, 'whistle', 0.85], [0.21, 'feathers', 0.3, 1.5], [3.04, 'tap-light', 0.2, 1.5]],
    tree: [[0.1, 'feathers', 0.6], [0.4, 'bluebird', 0.5]],
    butterfly: [[0.05, 'butterfly', 0.7]],
  },
  2: {
    hare: [[0.05, 'zoom', 0.8], [0.5, 'paws', 0.5, 1.2], [0.9, 'whoosh', 0.35, 1.2], [3.5, 'paws', 0.5, 1.2], [3.9, 'slide', 0.3, 1.3]],
    tortoise: [[0.05, 'steps', 0.85]],
    hedgehog: [[0.05, 'cheer', 0.85], [0.67, 'snuffle', 0.5]],
    frog: [[0.25, 'frog-soft', 0.6], [1.9, 'splash', 0.2, 1.4]],
    butterfly: [[0.05, 'butterfly', 0.7]],
  },
  3: {
    hare: [[0.05, 'sun-snore', 0.7], [0.3, 'butterfly', 0.5], [3.1, 'sneeze', 0.9], [3.5, 'breeze', 0.4], [4.2, 'sun-snore', 0.5]],
    ladybird: [[0.05, 'butterfly', 0.85], [0.42, 'feathers', 0.3, 1.5], [3.04, 'tap-light', 0.2, 1.5]],
    mole: [[0.05, 'mole', 0.85], [0.12, 'snuffle', 0.5]],
    squirrel: [[0.15, 'squirrel', 0.7]],
  },
  4: {
    tortoise: [[0.05, 'steps', 0.8], [1.6, 'sun-snore', 0.45], [2.2, 'steps', 0.6], [4.6, 'steps', 0.6]],
    hare: [[0.05, 'sun-snore', 0.85]],
    mole: [[0.05, 'mole', 0.85], [0.12, 'snuffle', 0.5]],
    ladybird: [[0.05, 'butterfly', 0.85], [0.29, 'feathers', 0.3, 1.5], [3.04, 'tap-light', 0.2, 1.5]],
    deer: [[0.3, 'deer', 0.5]],
  },
  5: {
    tortoise: [[0.05, 'cheer', 0.85], [0.2, 'breeze', 0.5], [0.5, 'feathers', 0.4], [2.9, 'clap', 0.5]],
    hare: [[0.05, 'clap', 0.85], [0.25, 'boing', 0.3, 1.2], [1.46, 'bounce', 0.35, 1.2]],
    robin: [[0.05, 'whistle', 0.85], [0.46, 'feathers', 0.3, 1.5], [3.04, 'tap-light', 0.2, 1.5]],
    hedgehog: [[0.05, 'cheer', 0.85], [0.17, 'snuffle', 0.5]],
    balloons: [[0.05, 'pop-balloon', 0.85], [0.12, 'whoosh', 0.25, 1.2]],
    tree: [[0.1, 'feathers', 0.6], [0.4, 'bluebird', 0.5]],
  },
};

export const scoreOn = (page: Page): Score => scoreOf(SCORE[page]);
