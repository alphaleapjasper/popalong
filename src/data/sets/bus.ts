import type { SetDef } from '../scenery';
import { clouds, cloudsIn, EVERYWHERE, FAR, hang, NEAR, put, ridge, row, sprinkle } from './kit';

const highStreet = { points: [[-1, 0.06], [-0.4, 0.1], [0.4, 0.1], [1, 0.06]] as const, width: 1.02 };

/** Busy roads, a building site and an airport at sunset. */
export const BUS_SETS: Readonly<Record<string, SetDef>> = {
  'bus-1': {
    ground: 'street',
    path: highStreet,
    ridges: [ridge(-0.94, 0.5, '#9ed8a2', 2)],
    props: [
      put('house-yellow', -0.86, -0.7, 1.15), put('house-blue', -0.6, -0.72, 1.12), put('house-red', -0.35, -0.7, 1.15), put('house-green', -0.1, -0.72, 1.1), put('clock-tower', 0.13, -0.72, 0.95), put('house-pink', 0.38, -0.7, 1.15), put('house-blue', 0.64, -0.72, 1.05), put('house-yellow', 0.89, -0.7, 1.12),
      put('lamppost', -0.48, -0.4, 1), put('lamppost', 0.26, -0.4, 1), put('tree-round', -0.96, -0.42, 0.6), put('tree-round', 0.96, -0.42, 0.62), hang('sun-paper', -0.6, 2.35, 1.1), ...clouds([0.4, 2.3, 1.0], [0.9, 2.1, 0.8], [-0.1, 2.45, 0.8]),
    ],
    scatter: [sprinkle('bush-flower', 6, [-0.95, -0.5, 0.95, -0.36], [0.5, 0.7]), sprinkle('daisy', 18, NEAR), sprinkle('tulip', 14, NEAR), sprinkle('grass', 36, NEAR, [0.7, 1.1])],
    air: ['pollen'],
  },
  'bus-2': {
    ground: 'grass',
    land: { brook: { points: [[-0.98, -0.34], [-0.3, -0.24], [0.3, -0.26], [0.98, -0.2]], width: 0.62 } },
    path: { points: [[-1, 0.5], [-0.3, 0.46], [0.4, 0.52], [1, 0.46]], width: 0.52 },
    ridges: [ridge(-0.94, 0.85, '#a5dba0', 3), ridge(-0.84, 0.5, '#7fc46a', 6)],
    props: [
      put('viaduct', 0, -0.62, 1.0), put('tree-round', -0.9, -0.86, 0.9), put('tree-round', 0.6, -0.88, 0.8), put('cottage', 0.2, -0.88, 0.6), put('reeds', -0.72, -0.06, 0.8), put('reeds', 0.86, 0.02, 0.8), put('rocks', -0.94, -0.12, 0.45),
      put('tree-round', 0.94, 0.16, 0.62), put('signpost', 0.62, 0.24, 0.8), ...clouds([-0.6, 2.35, 1.0], [0.3, 2.45, 0.85], [0.9, 2.3, 0.9]),
    ],
    scatter: [sprinkle('bush', 6, [-0.95, -0.05, 0.95, 0.22], [0.5, 0.75]), sprinkle('daisy', 22, EVERYWHERE), sprinkle('lily-pad', 5, [-0.9, -0.5, 0.9, 0.0], [0.5, 0.7]), sprinkle('grass', 50, EVERYWHERE, [0.7, 1.2])],
    air: ['pollen'],
  },
  'bus-3': {
    ground: 'yard',
    ridges: [ridge(-0.92, 0.6, '#9ccf7a', 1)],
    props: [
      put('brickwork', 0.52, -0.68, 1.25, { turn: -8 }), put('crane', -0.3, -0.76, 1.15, { turn: 8 }), put('sandpile', -0.76, -0.56, 1.15), put('sandpile', -0.94, -0.3, 0.7), put('sandpile', 0.02, -0.54, 0.75),
      put('cone', -0.9, 0.5, 1.2), put('cone', 0.9, 0.42, 1.2), put('cone', 0.76, 0.62, 1.1), put('cone', -0.76, 0.7, 1.1), put('cone', 0.92, -0.16, 1.1), put('rocks', 0.94, -0.42, 0.55), put('tree-round', -0.92, -0.86, 0.8), put('tree-round', 0.96, -0.88, 0.8),
      hang('sun-paper', -0.72, 2.3, 1.1), ...clouds([0.2, 2.4, 1.0], [0.84, 2.35, 0.85]),
    ],
    scatter: [sprinkle('rock', 16, EVERYWHERE, [0.5, 0.95]), sprinkle('grass', 14, FAR, [0.7, 1.1])],
    air: ['dust'],
  },
  'bus-4': {
    ground: 'street',
    path: highStreet,
    ridges: [ridge(-0.94, 0.5, '#a5d49a', 5)],
    props: [
      put('fire-station', -0.64, -0.7, 0.98, { turn: 6 }), put('tower-blue', -0.14, -0.78, 1.0), put('tower-coral', 0.08, -0.74, 1.05), put('tower-yellow', 0.3, -0.8, 1.0), put('tower-blue', 0.52, -0.76, 0.82), put('tree-round', 0.76, -0.64, 1.0), put('tree-blossom', 0.95, -0.72, 0.95),
      put('lamppost', 0.62, -0.4, 1), put('lamppost', -0.24, -0.4, 1), put('bush-flower', 0.84, -0.44, 0.8), ...clouds([-0.4, 2.4, 0.9], [0.7, 2.3, 1.0], [0.2, 2.5, 0.7]),
    ],
    scatter: [sprinkle('tulip', 16, NEAR), sprinkle('daisy', 14, NEAR), sprinkle('grass', 36, NEAR, [0.7, 1.1])],
    air: ['pollen'],
  },
  'bus-5': {
    ground: 'street',
    path: { points: [[-1, 0.2], [-0.4, 0.24], [0.4, 0.24], [1, 0.2]], width: 0.9 },
    ridges: [ridge(-0.92, 0.95, '#c98ab4', 2), ridge(-0.78, 0.55, '#a88ab8', 5)],
    props: [
      put('control-tower', 0.8, -0.66, 1.0), put('tree-round', -0.88, -0.6, 0.8), put('tree-round', -0.64, -0.74, 0.66), put('tree-cypress', 0.98, -0.66, 0.7), put('signpost', -0.4, -0.3, 0.85), ...row('lamppost', 4, [-0.86, -0.22], [0.86, -0.22], 0.62),
      hang('sundown', -0.12, 1.0, 1.2, -0.97), ...cloudsIn('#ffc8c0', [-0.8, 2.15, 1.2], [-0.2, 2.45, 1.0], [0.24, 2.0, 0.8], [0.9, 2.4, 1.1]),
    ],
    scatter: [sprinkle('poppy', 18, NEAR), sprinkle('lavender', 12, NEAR), sprinkle('bush', 5, FAR, [0.5, 0.8]), sprinkle('grass', 40, EVERYWHERE, [0.7, 1.1])],
    air: ['dust', 'pollen'],
  },
};
