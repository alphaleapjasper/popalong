import type { SetDef } from '../scenery';
import { clouds, cloudsIn, EVERYWHERE, FAR, hang, NEAR, put, ridge, row, sprinkle } from './kit';

const undergrowth = [sprinkle('fern', 10, FAR, [0.7, 1.1]), sprinkle('monstera', 7, FAR, [0.7, 1.05]), sprinkle('grass', 46, EVERYWHERE, [0.7, 1.3])];

/** Coco's jungle. */
export const COCO_SETS: Readonly<Record<string, SetDef>> = {
  'coco-1': {
    ground: 'jungle',
    ridges: [ridge(-0.9, 0.7, '#8fd6a8', 2), ridge(-0.76, 0.42, '#5cb872', 5)],
    props: [
      put('tree-jungle', -0.78, -0.62, 1.15), put('tree-jungle', 0.8, -0.66, 1.1, { turn: 120 }), put('tree-palm', -0.36, -0.82, 1.0), put('tree-palm', 0.34, -0.82, 1.1, { turn: 160 }),
      put('monstera', -0.94, -0.12, 1.3), put('monstera', 0.94, -0.08, 1.25), put('fern', -0.5, -0.38, 1.2), put('fern', 0.46, -0.4, 1.2), put('log', 0.0, -0.4, 1.2, { turn: 8 }),
      put('mushroom', -0.86, 0.36, 1.1), put('mushroom', 0.84, 0.42, 1.2), ...clouds([-0.1, 2.2, 1.0], [0.5, 2.35, 0.8]),
    ],
    scatter: undergrowth,
    air: ['pollen', 'petals'],
  },
  'coco-2': {
    ground: 'grass',
    path: { points: [[-0.6, -0.5], [-0.3, -0.05], [-0.28, 0.4], [-0.5, 1]], width: 0.34 },
    ridges: [ridge(-0.9, 0.7, '#9ed79a', 1), ridge(-0.76, 0.4, '#79c26a', 4)],
    props: [
      put('greenhouse', -0.64, -0.66, 1.15, { turn: 12 }), put('rosebush', 0.02, -0.66, 1.05), put('rosebush', 0.42, -0.72, 1.15), put('rosebush', 0.76, -0.64, 1.1), put('tree-round', 0.24, -0.9, 0.95), put('tree-blossom', 0.92, -0.82, 1.0),
      ...row('fence-picket', 5, [0.1, -0.42], [0.92, -0.36], 1), put('flowerpot', -0.92, -0.26, 1.4), put('flowerpot', -0.8, -0.2, 1.1), put('flowerpot', -0.3, -0.42, 1.2),
      hang('sun-paper', 0.62, 2.3, 1.1), ...clouds([-0.8, 2.2, 1.0], [-0.12, 2.35, 0.9]),
    ],
    scatter: [sprinkle('tulip', 20, EVERYWHERE), sprinkle('daisy', 16, EVERYWHERE), sprinkle('lavender', 8, FAR), sprinkle('grass', 46, EVERYWHERE, [0.7, 1.2])],
    air: ['pollen', 'petals'],
  },
  'coco-3': {
    ground: 'meadow',
    ridges: [ridge(-0.9, 0.75, '#f6cf6a', 3), ridge(-0.74, 0.42, '#a4cf5a', 6)],
    props: [
      put('tree-apple', -0.72, -0.62, 1.4), put('tree-apple', 0.1, -0.78, 1.15), put('tree-apple', 0.56, -0.66, 1.25, { turn: 90 }), put('tree-apple', 0.94, -0.74, 1.0), put('tree-apple', -0.32, -0.86, 0.9),
      ...row('fence', 4, [-0.92, -0.26], [-0.3, -0.32], 1), put('haybale', 0.86, -0.24, 1), put('log', -0.92, 0.3, 0.9, { turn: 60 }),
      hang('sun-paper', -0.36, 2.35, 1.2), ...cloudsIn('#fff0cc', [0.34, 2.3, 1.0], [-0.86, 2.4, 0.8]),
    ],
    scatter: [sprinkle('poppy', 14, EVERYWHERE), sprinkle('daisy', 14, EVERYWHERE), sprinkle('bush-flower', 5, FAR), sprinkle('grass', 50, EVERYWHERE, [0.7, 1.2])],
    air: ['pollen', 'leaves'],
  },
  'coco-4': {
    ground: 'jungle',
    land: { brook: { points: [[0.05, -0.62], [0.02, -0.3], [-0.12, 0.0], [0.22, 0.26], [0.95, 0.34]], width: 0.44 } },
    ridges: [ridge(-0.92, 0.8, '#7fd0b0', 2)],
    props: [
      put('waterfall', 0.03, -0.76, 1.3), put('tree-palm', -0.78, -0.68, 1.3), put('tree-jungle', 0.8, -0.7, 1.05), put('tree-palm', 0.46, -0.84, 1.1, { turn: 170 }), put('tree-palm', -0.46, -0.86, 1.0),
      put('monstera', -0.94, -0.2, 1.3), put('monstera', 0.92, -0.16, 1.3), put('fern', -0.34, -0.4, 1.1), put('fern', 0.36, -0.4, 1.1), put('rocks', -0.24, -0.36, 0.4), put('rock', 0.3, 0.02, 1.1), put('rock', -0.3, 0.2, 1),
      put('reeds', 0.5, 0.1, 0.7), put('reeds', 0.88, 0.14, 0.65), ...clouds([-0.4, 2.35, 0.9], [0.64, 2.4, 0.8]),
    ],
    scatter: [sprinkle('lily-pad', 4, [0.1, 0.1, 0.95, 0.5], [0.5, 0.7]), ...undergrowth],
    air: ['pollen', 'mist'],
  },
  'coco-5': {
    ground: 'jungle',
    ridges: [ridge(-0.9, 0.6, '#8fcff0', 4), ridge(-0.76, 0.4, '#6cc47a', 2)],
    props: [
      hang('rainbow', 0, 0.55, 1.12, -0.82), put('tree-palm', -0.84, -0.6, 1.15), put('tree-palm', 0.84, -0.62, 1.15, { turn: 160 }), put('tree-jungle', -0.98, -0.88, 0.85), put('tree-jungle', 0.98, -0.88, 0.85),
      put('monstera', -0.92, -0.08, 1.2), put('monstera', 0.92, -0.06, 1.2), put('fern', -0.44, -0.44, 1.1), put('fern', 0.42, -0.44, 1.1), put('mushroom', -0.2, -0.36, 1.3), put('mushroom', 0.24, -0.38, 1.1), ...clouds([-0.42, 2.45, 0.7], [0.46, 2.45, 0.7]),
    ],
    scatter: [...undergrowth, sprinkle('tulip', 14, EVERYWHERE), sprinkle('daisy', 12, NEAR)],
    air: ['petals', 'pollen'],
  },
};
