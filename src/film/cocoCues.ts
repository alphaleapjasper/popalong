import type { Garden } from './cocoLayout';
import { scoreOf, type Note, type Score } from './score';

type Notes = Readonly<Record<string, readonly Note[]>>;

/** What is heard in every film, and when. Timed by hand, on the film's own clock. */
const SCORE: Notes = {
  coco: [[0.05, 'coco', 0.9], [2.7, 'steps', 0.18, 1.2, 0.3]],
  frog: [[0.05, 'frog', 0.85], [0.3, 'boing', 0.3, 1.2], [0.8, 'bounce', 0.35, 1.2]],
  butterfly: [[0.05, 'butterfly', 0.85], [1.9, 'butterfly', 0.4, 1.1]],
  strawberry: [[0.05, 'strawberry', 0.85], [0.25, 'boing', 0.3, 1.1], [0.75, 'boing', 0.16, 1.3]],
  sunflower: [[0.05, 'sunflower', 0.85], [0.3, 'breeze', 0.35]],
  blueberries: [[0.05, 'blueberries', 0.85], [0.3, 'bounce', 0.3, 1.2], [0.8, 'bounce', 0.18, 1.35]],
};

/** What sounds different on one page, because something else happens there. */
const ONLY: Partial<Readonly<Record<Garden, Notes>>> = {
  3: {
    // The tongue comes out, sticks to a grape, and glides back. Then Coco chews.
    coco: [[0.05, 'coco', 0.8], [0.72, 'whoosh', 0.22, 1.5], [1.3, 'pop', 0.4, 1.2], [3.25, 'munch', 0.6, 1.1]],
    orange: [[0.05, 'orange', 0.85], [0.3, 'boing', 0.26, 0.95], [0.8, 'boing', 0.15, 1.1]],
    pear: [[0.05, 'pear', 0.85], [0.3, 'breeze', 0.3], [0.45, 'boing', 0.16, 1.2]],
    grapes: [[0.05, 'grapes', 0.85], [0.35, 'bounce', 0.24, 1.3], [0.8, 'bounce', 0.15, 1.45]],
  },
  4: {
    flamingo: [[0.05, 'flamingo', 0.85], [0.5, 'feathers', 0.45], [1.1, 'feathers', 0.35, 1.1]],
    bluebird: [[0.05, 'bluebird', 0.85], [0.35, 'feathers', 0.3, 1.5], [2.1, 'tap-light', 0.2, 1.5]],
    frog: [[0.05, 'frog', 0.85], [0.3, 'boing', 0.3, 1.2], [0.8, 'splash', 0.2, 1.5]],
  },
  5: {
    coco: [[0.05, 'coco-rainbow', 0.9], [0.3, 'sparkle', 0.4], [2.9, 'steps', 0.18, 1.2, 0.3]],
  },
};

export const scoreOn = (page: Garden): Score => scoreOf({ ...SCORE, ...ONLY[page] });
