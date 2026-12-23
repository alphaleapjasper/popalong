import type { SetDef } from '../scenery';
import { clouds, cloudsIn, EVERYWHERE, FAR, hang, NEAR, put, ridge, row, sprinkle, starsAcross } from './kit';

const lane = { points: [[0.35, -0.7], [0.12, -0.3], [-0.12, 0.1], [0.1, 0.55], [0.42, 1]] as const, width: 0.42 };

/** The farm, from the dark before dawn to a bright morning. */
export const SUN_SETS: Readonly<Record<string, SetDef>> = {
  'sun-1': {
    ground: 'dusk',
    path: lane,
    ridges: [ridge(-0.9, 0.85, '#41588f', 1), ridge(-0.72, 0.5, '#4d6f8f', 4)],
    props: [
      put('barn', 0.52, -0.62, 1.05, { turn: -14 }), put('silo', 0.82, -0.7, 1.05),
      put('tree-round', -0.82, -0.62, 1.2), put('tree-round', -0.5, -0.76, 0.85), put('tree-round', 0.22, -0.8, 0.7),
      ...row('fence', 3, [-0.9, -0.2], [-0.42, -0.24], 1, { turn: 4 }),
      put('haybale', 0.86, -0.22, 1.1, { turn: 50 }), put('haybale', 0.9, 0.02, 0.9, { turn: 20 }),
      hang('crescent', -0.42, 2.25, 0.85, -0.9, { turn: 10 }), ...starsAcross(12, 1.7, 2.6), ...cloudsIn('#9fb0ea', [-0.72, 1.85, 0.8], [0.62, 2.2, 0.75]),
    ],
    scatter: [sprinkle('bush', 7, FAR), sprinkle('daisy', 16, EVERYWHERE), sprinkle('grass-night', 60, EVERYWHERE, [0.7, 1.3])],
    air: ['fireflies', 'stars'],
  },
  'sun-2': {
    ground: 'dusk',
    path: { points: [[-0.6, -0.55], [-0.3, -0.1], [0.2, 0.2], [0.3, 0.6], [0.05, 1]], width: 0.36 },
    ridges: [ridge(-0.9, 0.8, '#6a62ac', 3), ridge(-0.74, 0.46, '#5d7f9a', 6)],
    props: [
      put('coop', -0.62, -0.52, 1.18, { turn: 14 }),
      put('tree-round', -0.9, -0.78, 1.05), put('tree-round', 0.1, -0.76, 0.9), put('tree-round', 0.9, -0.66, 1.1),
      ...row('fence', 3, [0.36, -0.28], [0.86, -0.22], 1, { turn: -4 }),
      put('haybale', -0.9, -0.1, 0.9, { turn: 70 }), put('flowerpot', -0.32, -0.44, 1.1), put('cabbage', 0.82, 0.12, 1.2), put('cabbage', 0.9, 0.28, 1),
      hang('crescent', -0.28, 2.25, 0.6, -0.9), ...starsAcross(8, 1.8, 2.6), ...cloudsIn('#d6b2e8', [-0.75, 2.15, 0.85], [0.1, 1.75, 0.7], [0.88, 2.35, 0.7]),
    ],
    scatter: [sprinkle('bush', 7, FAR), sprinkle('poppy', 12, EVERYWHERE), sprinkle('grass', 60, EVERYWHERE, [0.7, 1.3])],
    air: ['fireflies'],
  },
  'sun-3': {
    ground: 'grass',
    land: { ponds: [{ at: [-0.12, 0.42], size: [0.52, 0.3] }] },
    ridges: [ridge(-0.9, 0.8, '#f0a6a0', 2), ridge(-0.74, 0.5, '#a8c878', 5)],
    props: [
      put('windmill', 0.68, -0.66, 1.25, { turn: -10 }), put('windmill-sails', 0.655, -0.46, 0.95, { turn: -10, lift: 1.44 }),
      put('tree-blossom', -0.86, -0.7, 1.05), put('tree-round', 0.24, -0.76, 0.85), put('tree-round', -0.22, -0.82, 0.7),
      ...row('fence', 3, [-0.88, -0.24], [-0.4, -0.3], 1, { turn: 4 }),
      put('reeds', -0.34, 0.3, 0.75), put('reeds', 0.09, 0.27, 0.65), put('rock', -0.32, 0.6, 1), put('rock', 0.1, 0.62, 0.8),
      ...cloudsIn('#ffe0dc', [-0.62, 2.2, 1], [0.12, 1.95, 0.8], [0.32, 2.5, 0.7]),
    ],
    scatter: [sprinkle('lily-pad', 4, [-0.3, 0.2, 0.06, 0.62], [0.55, 0.8]), sprinkle('bush-flower', 6, FAR), sprinkle('daisy', 22, EVERYWHERE), sprinkle('grass', 60, EVERYWHERE, [0.7, 1.3])],
    air: ['pollen'],
  },
  'sun-4': {
    ground: 'meadow',
    path: { points: [[0.6, -0.4], [0.35, 0.0], [0.45, 0.4], [0.25, 1]], width: 0.38 },
    ridges: [ridge(-0.9, 0.82, '#f2a566', 4), ridge(-0.74, 0.48, '#9cc45c', 1)],
    props: [
      put('barn', 0.62, -0.68, 0.95, { turn: -16 }), put('tree-apple', -0.82, -0.6, 1.2), put('tree-apple', -0.48, -0.74, 0.85), put('cottage', 0.12, -0.78, 0.72),
      put('haybale', 0.32, -0.42, 1.1, { turn: 30 }), put('haybale', 0.42, -0.36, 0.85, { turn: 80 }), put('haybale', 0.9, -0.32, 1.1, { turn: -20 }),
      ...row('fence', 3, [-0.9, -0.16], [-0.42, -0.2], 1, { turn: 4 }),
      ...cloudsIn('#ffe3c0', [-0.66, 2.35, 0.95], [0.52, 2.3, 0.9], [-0.3, 1.9, 0.6]),
    ],
    scatter: [sprinkle('bush-flower', 6, FAR), sprinkle('poppy', 20, EVERYWHERE), sprinkle('daisy', 10, NEAR), sprinkle('grass', 60, EVERYWHERE, [0.7, 1.3])],
    air: ['pollen', 'dust'],
  },
  'sun-5': {
    ground: 'meadow',
    path: lane,
    ridges: [ridge(-0.9, 0.85, '#8fd08a', 2), ridge(-0.74, 0.5, '#74bf55', 5)],
    props: [
      put('barn', 0.5, -0.66, 1.05, { turn: -12 }), put('silo', 0.8, -0.74, 1), put('tree-round', 0.94, -0.6, 1.05), put('tree-apple', -0.88, -0.66, 1.1), put('tree-round', -0.6, -0.8, 0.8),
      hang('bunting', -0.48, 1.32, 1.12, -0.5, { turn: 4 }), hang('bunting', 0.42, 1.5, 1.05, -0.42, { turn: -4 }),
      ...row('fence-picket', 4, [-0.92, -0.26], [-0.3, -0.36], 1, { turn: 6 }),
      put('haybale', 0.92, -0.12, 1.1, { turn: 40 }), put('haybale', 0.8, -0.24, 0.9, { turn: -10 }),
      ...clouds([-0.82, 2.25, 0.9], [0.12, 2.3, 0.85], [0.75, 2.45, 1]),
    ],
    scatter: [sprinkle('bush-flower', 7, FAR), sprinkle('daisy', 20, EVERYWHERE), sprinkle('poppy', 14, EVERYWHERE), sprinkle('tulip', 10, NEAR), sprinkle('grass', 60, EVERYWHERE, [0.7, 1.3])],
    air: ['pollen', 'petals'],
  },
};
