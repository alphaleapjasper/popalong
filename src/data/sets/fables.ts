import type { SetDef } from '../scenery';
import { clouds, cloudsIn, EVERYWHERE, FAR, hang, NEAR, put, ridge, row, sprinkle, starsAcross } from './kit';

const meadow = [sprinkle('daisy', 20, EVERYWHERE), sprinkle('poppy', 12, EVERYWHERE), sprinkle('grass', 54, EVERYWHERE, [0.7, 1.3])];
const track = { points: [[-1, 0.36], [-0.45, 0.24], [0.1, 0.34], [0.6, 0.26], [1, 0.4]] as const, width: 0.56 };

const HARE: Readonly<Record<string, SetDef>> = {
  'hare-1': {
    ground: 'grass',
    path: track,
    ridges: [ridge(-0.9, 0.7, '#a2d9a0', 2), ridge(-0.76, 0.42, '#7cc26a', 5)],
    props: [
      put('cottage', -0.76, -0.62, 1.15, { turn: 12 }), put('cottage', -0.38, -0.78, 0.8), put('cottage', 0.8, -0.66, 1.05, { turn: -14 }), put('tree-round', -0.98, -0.8, 1.0), put('tree-round', 0.42, -0.84, 0.95), put('tree-cypress', 0.58, -0.76, 0.9), put('tree-cypress', 0.98, -0.82, 0.85),
      hang('bunting', 0.06, 1.35, 1.0, -0.5), ...row('fence-picket', 3, [-0.94, -0.3], [-0.56, -0.32], 1), ...row('fence-picket', 3, [0.56, -0.32], [0.94, -0.28], 1), ...clouds([-0.6, 2.3, 1.0], [0.16, 2.4, 0.9], [0.8, 2.3, 0.9]),
    ],
    scatter: [sprinkle('bush-flower', 6, FAR), ...meadow],
    air: ['pollen'],
  },
  'hare-2': {
    ground: 'meadow',
    path: track,
    land: { rise: 0.2 },
    ridges: [ridge(-0.9, 0.95, '#a8dca0', 4), ridge(-0.74, 0.6, '#86ca6c', 1)],
    props: [
      put('tree-round', -0.78, -0.6, 1.1), put('tree-round', 0.36, -0.72, 0.85), put('tree-round', 0.84, -0.62, 1.15), put('tree-round', -0.24, -0.82, 0.7), put('signpost', -0.86, 0.02, 1), put('rock', 0.9, 0.1, 1.3), put('log', 0.16, -0.32, 1.0, { turn: -12 }), ...clouds([-0.44, 2.35, 1.1], [0.2, 2.2, 0.8], [0.82, 2.45, 1.0]),
    ],
    scatter: [sprinkle('bush', 6, FAR, [0.6, 0.9]), ...meadow],
    air: ['pollen'],
  },
  'hare-3': {
    ground: 'grass',
    path: { points: [[-1, 0.86], [-0.4, 0.62], [-0.3, 0.1], [-0.7, -0.3], [-0.5, -0.7]], width: 0.4 },
    ridges: [ridge(-0.9, 0.7, '#e4c878', 1), ridge(-0.76, 0.4, '#a8c65c', 4)],
    props: [put('tree-oak', 0.56, -0.56, 1.02), put('tree-round', -0.82, -0.74, 0.85), put('tree-round', -0.3, -0.84, 0.7), put('mushroom', 0.86, 0.02, 1.3), put('mushroom', 0.92, 0.18, 0.9), put('rock', 0.02, 0.12, 1.2), put('signpost', -0.12, -0.36, 0.95), ...cloudsIn('#fff0d0', [-0.6, 2.3, 1.1], [-0.1, 2.45, 0.8])],
    scatter: [sprinkle('lavender', 8, EVERYWHERE), ...meadow],
    air: ['pollen', 'leaves'],
  },
  'hare-4': {
    ground: 'autumn',
    land: { brook: { points: [[0.24, -0.98], [0.2, -0.62], [0.34, -0.36], [0.98, -0.3]], width: 0.4 } },
    path: { points: [[-1, 0.5], [-0.4, 0.44], [0.2, 0.5], [0.7, 0.42], [1, 0.5]], width: 0.5 },
    ridges: [ridge(-0.92, 1.0, '#e08a8a', 2), ridge(-0.8, 0.55, '#c49a62', 5)],
    props: [
      put('bridge', 0.24, -0.56, 0.95, { turn: 8 }), put('castle', 0.74, -0.84, 1.1, { turn: -8 }), put('tree-round', -0.84, -0.58, 1.15), put('tree-cypress', -0.52, -0.74, 0.95), put('tree-cypress', -0.4, -0.8, 0.8), put('tree-round', 0.95, -0.5, 0.9), put('rocks', -0.2, -0.5, 0.5), put('rocks', 0.6, -0.42, 0.45), ...cloudsIn('#ffc8c0', [-0.62, 2.35, 1.1], [0.0, 2.1, 0.9], [0.5, 2.5, 0.9]),
    ],
    scatter: [sprinkle('lavender', 12, EVERYWHERE), ...meadow],
    air: ['leaves', 'dust'],
  },
  'hare-5': {
    ground: 'grass',
    path: { points: [[-0.02, -0.5], [0, 0.0], [0.0, 0.4], [0.05, 1]], width: 0.7 },
    ridges: [ridge(-0.9, 0.6, '#a2d9a0', 3), ridge(-0.76, 0.4, '#7cc26a', 6)],
    props: [
      put('race-arch', 0, -0.5, 1.15), put('tent-red', -0.78, -0.6, 1.05), put('tent-yellow', 0.76, -0.62, 1.05), put('tent-yellow', -0.46, -0.78, 0.8), put('tent-red', 0.46, -0.8, 0.8), put('tree-round', -0.98, -0.84, 0.95), put('tree-round', 0.98, -0.84, 0.95),
      hang('bunting', -0.6, 1.5, 1.0, -0.46), hang('bunting', 0.6, 1.5, 1.0, -0.46), ...row('fence-picket', 3, [-0.94, -0.16], [-0.6, -0.2], 0.95), ...row('fence-picket', 3, [0.6, -0.2], [0.94, -0.16], 0.95), ...clouds([-0.4, 2.45, 0.9], [0.8, 2.4, 0.9]),
    ],
    scatter: meadow,
    air: ['petals', 'pollen'],
  },
};

/** Grapes hang from the frame, so every page here that has them has the frame too. */
const GRAPES: Readonly<Record<string, SetDef>> = {
  'grapes-1': {
    ground: 'grass',
    ridges: [ridge(-0.92, 0.7, '#a8d8a0', 1), ridge(-0.82, 0.42, '#88c068', 4)],
    props: [
      put('pergola', 0.36, -0.4, 1.02), put('villa', -0.74, -0.68, 1.15, { turn: 12 }), put('tree-cypress', -0.98, -0.8, 1.0), put('tree-cypress', -0.4, -0.84, 0.9), ...row('vine-row', 3, [-0.2, -0.86], [0.6, -0.86], 0.9), ...row('vine-row', 3, [-0.1, -0.68], [0.76, -0.68], 0.9),
      put('fence', -0.9, -0.22, 1), put('flowerpot', -0.44, -0.42, 1.3), ...clouds([-0.4, 2.4, 1.0], [0.2, 2.6, 0.8]),
    ],
    scatter: [sprinkle('lavender', 12, EVERYWHERE), ...meadow],
    air: ['pollen'],
  },
  'grapes-2': {
    ground: 'meadow',
    ridges: [ridge(-0.92, 0.8, '#a2d8a8', 3), ridge(-0.8, 0.46, '#7fc46a', 6)],
    props: [put('pergola', 0.06, -0.4, 1.06), put('villa', 0.82, -0.74, 0.9, { turn: -12 }), put('tree-round', -0.86, -0.7, 1.0), put('tree-cypress', 0.6, -0.86, 0.9), put('rosebush', -0.62, -0.42, 0.7), put('rosebush', 0.74, -0.4, 0.7), ...clouds([-0.7, 2.5, 1.0], [0.4, 2.65, 0.8])],
    scatter: [sprinkle('tulip', 16, EVERYWHERE), sprinkle('lavender', 10, EVERYWHERE), ...meadow],
    air: ['pollen', 'petals'],
  },
  'grapes-3': {
    ground: 'autumn',
    path: { points: [[0.0, -0.8], [0.05, -0.3], [-0.05, 0.3], [0.1, 1]], width: 0.44 },
    ridges: [ridge(-0.92, 0.8, '#f0b878', 2), ridge(-0.82, 0.44, '#c4ac54', 5)],
    props: [put('pergola', 0.28, -0.4, 1.04), put('tree-apple', -0.86, -0.64, 1.05), ...row('vine-row', 3, [-0.7, -0.84], [-0.1, -0.84], 0.9), put('tree-cypress', 0.98, -0.8, 0.95), put('fence', -0.8, -0.22, 1), put('fence', -0.48, -0.26, 1), put('haybale', 0.9, -0.12, 1), ...cloudsIn('#ffe2c0', [-0.5, 2.35, 1.1], [0.1, 2.6, 0.9])],
    scatter: [sprinkle('lavender', 12, EVERYWHERE), ...meadow],
    air: ['leaves', 'dust'],
  },
  'grapes-4': {
    ground: 'rainy',
    ridges: [ridge(-0.92, 0.8, '#8aa6a4', 4), ridge(-0.82, 0.46, '#7fa584', 1)],
    props: [put('pergola', 0.36, -0.4, 1.04), ...row('vine-row', 4, [-0.86, -0.84], [-0.1, -0.84], 0.95), ...row('vine-row', 3, [-0.8, -0.62], [-0.3, -0.62], 0.95), put('villa', 0.92, -0.86, 0.7), put('tree-cypress', -0.98, -0.6, 0.95), put('rocks', -0.9, -0.12, 0.5), ...cloudsIn('#b8c4d4', [-0.76, 2.25, 1.3], [-0.24, 2.5, 1.2], [0.3, 2.62, 1.1], [0.86, 2.3, 1.2])],
    scatter: [sprinkle('lavender', 8, EVERYWHERE), sprinkle('grass', 60, EVERYWHERE, [0.7, 1.3])],
    air: ['leaves'],
  },
  'grapes-5': {
    ground: 'autumn',
    ridges: [ridge(-0.92, 0.8, '#d88a9a', 1), ridge(-0.82, 0.46, '#c49a5c', 4)],
    props: [put('pergola', 0.24, -0.4, 1.06), put('tree-apple', -0.86, -0.66, 1.05), ...row('vine-row', 3, [-0.6, -0.84], [0.0, -0.84], 0.95), put('lamppost', -0.52, -0.36, 1.0), put('lamppost', 0.86, -0.3, 1.0), put('villa', 0.84, -0.8, 0.85, { turn: -10 }), hang('bunting', -0.58, 1.4, 0.9, -0.42), ...cloudsIn('#ffc4b4', [-0.4, 2.45, 1.0], [0.6, 2.65, 0.9])],
    scatter: [sprinkle('tulip', 12, NEAR), sprinkle('lavender', 10, EVERYWHERE), ...meadow],
    air: ['fireflies', 'dust'],
  },
};

const WOLF: Readonly<Record<string, SetDef>> = {
  'wolf-1': {
    ground: 'meadow',
    land: { rise: 0.24 },
    ridges: [ridge(-0.84, 0.5, '#8fce78', 3)],
    props: [put('mountain', -0.5, -0.88, 1.15), put('mountain', 0.52, -0.9, 1.3), put('mountain', 0.02, -0.94, 1.0), put('church', 0.2, -0.7, 0.6), put('tree-pine', -0.88, -0.6, 1.0), put('tree-pine', -0.68, -0.72, 0.8), put('tree-pine', 0.84, -0.6, 1.05), put('tree-pine', 0.96, -0.74, 0.8), put('fence', 0.8, -0.2, 1), put('fence', 0.5, -0.24, 1), put('rock', -0.9, 0.1, 1.4), ...clouds([-0.7, 2.4, 1.0], [0.1, 2.5, 0.9], [0.8, 2.45, 0.9])],
    scatter: [sprinkle('bluebell', 12, EVERYWHERE), ...meadow],
    air: ['pollen'],
  },
  'wolf-2': {
    ground: 'grass',
    path: { points: [[0.7, -0.86], [0.3, -0.5], [0.45, 0.0], [0.1, 0.5], [0.2, 1]], width: 0.38 },
    ridges: [ridge(-0.92, 0.9, '#a2d8a8', 2), ridge(-0.78, 0.5, '#80c46c', 5)],
    props: [put('villa', -0.72, -0.62, 0.95, { turn: 10 }), put('cottage', -0.36, -0.76, 0.8), put('villa', 0.02, -0.8, 0.75), put('church', 0.5, -0.72, 0.85), put('tree-round', 0.9, -0.62, 1.05), put('tree-round', -0.96, -0.8, 0.9), put('tree-cypress', 0.24, -0.86, 0.85), ...row('fence', 2, [-0.92, -0.24], [-0.64, -0.26], 1), ...clouds([-0.5, 2.4, 1.0], [0.3, 2.45, 0.9], [0.9, 2.3, 0.8])],
    scatter: [sprinkle('bush-flower', 5, FAR), ...meadow],
    air: ['pollen'],
  },
  'wolf-3': {
    ground: 'autumn',
    land: { rise: 0.22 },
    path: { points: [[-0.2, -0.8], [0.12, -0.3], [-0.12, 0.3], [0.1, 1]], width: 0.36 },
    ridges: [ridge(-0.92, 0.9, '#f0b470', 1), ridge(-0.78, 0.5, '#c0b454', 4)],
    props: [put('tree-oak', -0.86, -0.72, 0.62), put('tree-round', 0.36, -0.74, 0.9), put('tree-round', 0.9, -0.66, 1.05), put('tree-cypress', -0.4, -0.84, 0.8), ...row('fence', 3, [0.44, -0.24], [0.96, -0.2], 1), put('haybale', -0.92, -0.14, 1.1), put('haybale', -0.8, -0.04, 0.9), ...cloudsIn('#ffe0b8', [-0.5, 2.35, 1.1], [0.1, 2.5, 0.9], [0.7, 2.35, 1.0])],
    scatter: meadow,
    air: ['dust', 'leaves'],
  },
  'wolf-4': {
    ground: 'dusk',
    ridges: [ridge(-0.92, 0.9, '#7a66b4', 3), ridge(-0.78, 0.5, '#5c669c', 6)],
    props: [put('tree-pine', -0.92, -0.62, 1.2), put('tree-pine', -0.7, -0.78, 1.0), put('tree-pine', -0.42, -0.82, 1.15), put('tree-pine', -0.12, -0.86, 0.95), put('tree-pine', 0.22, -0.82, 1.1), put('tree-pine', 0.74, -0.84, 1.15), put('tree-pine', 0.96, -0.62, 1.3), put('rocks', 0.86, -0.3, 0.6, { tint: '#c0b8e8' }), put('fence', -0.86, 0.02, 1), hang('crescent', 0.42, 2.35, 0.9), ...starsAcross(10, 1.9, 2.7), ...cloudsIn('#a894e0', [-0.6, 2.4, 1.0], [0.0, 2.2, 0.8])],
    scatter: [sprinkle('lavender', 20, EVERYWHERE), sprinkle('bluebell', 14, EVERYWHERE), sprinkle('grass-night', 50, EVERYWHERE, [0.7, 1.3])],
    air: ['fireflies', 'mist'],
  },
  'wolf-5': {
    ground: 'cobbles',
    ridges: [ridge(-0.92, 0.8, '#d88a98', 2)],
    props: [put('cottage', -0.8, -0.66, 1.1, { turn: 10 }), put('house-red', -0.4, -0.78, 0.95), put('church', 0.06, -0.76, 1.0), put('house-yellow', 0.46, -0.76, 0.95), put('cottage', 0.82, -0.64, 1.1, { turn: -12 }), put('tree-blossom', -0.97, -0.42, 0.85), put('tree-blossom', 0.97, -0.4, 0.9), put('lamppost', -0.36, -0.36, 1.1), put('lamppost', 0.4, -0.38, 1.1), put('flowerpot', -0.62, -0.36, 1.4), put('flowerpot', 0.62, -0.34, 1.4), put('flowerpot', 0.12, -0.44, 1.2), ...cloudsIn('#ffc4c0', [-0.6, 2.4, 1.1], [0.1, 2.55, 0.9], [0.7, 2.4, 1.0])],
    scatter: [sprinkle('bush-flower', 5, [-0.95, -0.4, 0.95, 0.1], [0.5, 0.7]), sprinkle('daisy', 10, NEAR), sprinkle('grass', 12, NEAR, [0.7, 1.0])],
    air: ['petals', 'fireflies'],
  },
};

const dryGrass = [sprinkle('grass-tall', 46, EVERYWHERE, [0.7, 1.2]), sprinkle('rock', 8, EVERYWHERE, [0.7, 1.2])];
const LION: Readonly<Record<string, SetDef>> = {
  'lion-1': {
    ground: 'savannah',
    ridges: [ridge(-0.92, 0.7, '#a8b8dc', 2), ridge(-0.78, 0.36, '#e8c66a', 5)],
    props: [put('tree-acacia', -0.72, -0.62, 1.4), put('tree-acacia', -0.3, -0.8, 0.85), put('tree-acacia', 0.9, -0.78, 0.9), put('rocks-red', 0.62, -0.66, 0.9), put('rocks-red', -0.94, -0.2, 0.55), hang('sun-paper', 0.3, 2.2, 1.3), ...clouds([-0.4, 2.45, 1.0], [0.76, 2.35, 1.0])],
    scatter: dryGrass,
    air: ['dust'],
  },
  'lion-2': {
    ground: 'savannah',
    ridges: [ridge(-0.92, 0.8, '#d8a87c', 3), ridge(-0.8, 0.4, '#e4bc5e', 1)],
    props: [put('den', 0.12, -0.68, 1.12), put('tree-acacia', -0.8, -0.62, 1.3), put('tree-acacia', 0.86, -0.68, 1.2, { turn: 90 }), put('rocks-red', -0.46, -0.44, 0.6), put('rocks-red', 0.94, 0.0, 0.5), ...clouds([-0.5, 2.45, 1.0], [0.4, 2.4, 0.9])],
    scatter: dryGrass,
    air: ['dust'],
  },
  'lion-3': {
    ground: 'savannah',
    land: { ponds: [{ at: [0.36, -0.34], size: [0.95, 0.34] }] },
    ridges: [ridge(-0.92, 0.8, '#9cb0dc', 1), ridge(-0.8, 0.4, '#dcb85c', 4)],
    props: [put('tree-acacia', -0.8, -0.64, 1.35), put('tree-acacia', 0.92, -0.74, 1.0), put('tree-acacia', 0.12, -0.84, 0.7), put('reeds', 0.02, -0.28, 0.8), put('reeds', 0.7, -0.3, 0.85), put('rocks', 0.5, -0.12, 0.4), put('rocks-red', -0.42, -0.6, 0.7), ...clouds([-0.3, 2.4, 1.1], [0.36, 2.25, 0.9], [0.86, 2.45, 0.9])],
    scatter: [sprinkle('lily-pad', 4, [0.1, -0.5, 0.62, -0.18], [0.6, 0.8]), ...dryGrass],
    air: ['dust'],
  },
  'lion-4': {
    ground: 'jungle',
    ridges: [ridge(-0.92, 0.8, '#7fd0b8', 2), ridge(-0.78, 0.44, '#52b07a', 5)],
    props: [put('tree-jungle', -0.8, -0.64, 1.15), put('tree-jungle', 0.78, -0.68, 1.12, { turn: 80 }), put('tree-palm', -0.34, -0.82, 1.1), put('tree-palm', 0.3, -0.84, 1.15, { turn: 170 }), put('monstera', -0.95, -0.08, 1.2), put('monstera', 0.94, -0.04, 1.25), put('fern', -0.46, -0.42, 1.2), put('fern', 0.5, -0.44, 1.2), ...clouds([0.0, 2.35, 1.0])],
    scatter: [sprinkle('fern', 9, FAR, [0.7, 1.1]), sprinkle('mushroom', 5, EVERYWHERE), sprinkle('grass', 46, EVERYWHERE, [0.7, 1.2])],
    air: ['pollen', 'leaves'],
  },
  'lion-5': {
    ground: 'savannah',
    ridges: [ridge(-0.92, 0.9, '#c06a90', 4), ridge(-0.78, 0.46, '#d88a5c', 1)],
    props: [put('tree-acacia', -0.78, -0.62, 1.45), put('tree-acacia', 0.84, -0.72, 1.05), put('tree-acacia', 0.42, -0.84, 0.7), put('rocks-red', 0.94, -0.3, 0.6), put('rocks-red', -0.3, -0.62, 0.5), hang('sundown', 0.12, 1.05, 1.7, -0.97), ...cloudsIn('#ffb4a8', [-0.5, 2.4, 1.2], [0.4, 2.45, 1.0], [0.9, 2.2, 0.9])],
    scatter: [...dryGrass, sprinkle('poppy', 12, EVERYWHERE)],
    air: ['dust', 'fireflies'],
  },
};

const WIND: Readonly<Record<string, SetDef>> = {
  'wind-1': {
    ground: 'grass',
    land: { rise: 0.22 },
    path: { points: [[0.3, -0.9], [-0.1, -0.5], [0.2, -0.05], [-0.3, 0.4], [-0.1, 1]], width: 0.42 },
    ridges: [ridge(-0.92, 0.9, '#a2d8b4', 1), ridge(-0.78, 0.5, '#80c66c', 4)],
    props: [put('cottage', 0.72, -0.6, 0.85, { turn: -12 }), put('cottage', -0.62, -0.74, 0.7), put('tree-round', -0.88, -0.58, 1.05), put('tree-pine', 0.42, -0.8, 0.9), put('tree-pine', 0.95, -0.76, 1.0), put('tree-pine', -0.34, -0.84, 0.8), ...row('fence', 2, [0.6, -0.16], [0.9, -0.14], 1), put('signpost', -0.5, -0.1, 1), ...clouds([-0.2, 2.5, 0.8], [0.12, 2.3, 0.7])],
    scatter: meadow,
    air: ['pollen'],
  },
  'wind-2': {
    ground: 'rainy',
    path: { points: [[0.9, -0.6], [0.3, -0.1], [-0.2, 0.36], [-0.9, 0.5]], width: 0.4 },
    ridges: [ridge(-0.92, 0.8, '#94b8bc', 3), ridge(-0.78, 0.46, '#7cae88', 6)],
    props: [put('tree-bent', -0.6, -0.56, 1.35), put('tree-bent', 0.02, -0.7, 1.0), put('tree-bent', 0.34, -0.76, 0.85), put('tree-bent', 0.94, -0.6, 1.2), put('fence', -0.9, -0.1, 1, { turn: 12 }), put('rocks', 0.8, -0.18, 0.5), ...cloudsIn('#d4dfec', [-0.72, 2.35, 1.2], [-0.1, 2.5, 1.0], [0.9, 2.5, 0.9])],
    scatter: [sprinkle('daisy', 14, EVERYWHERE), sprinkle('grass', 70, EVERYWHERE, [0.8, 1.5])],
    air: ['leaves'],
  },
  'wind-3': {
    ground: 'rainy',
    ridges: [ridge(-0.92, 0.9, '#5f7ca8', 2), ridge(-0.78, 0.5, '#547a88', 5)],
    props: [put('tree-bent', -0.62, -0.54, 1.5, { tint: '#b8cce0' }), put('tree-bent', -0.04, -0.72, 1.1, { tint: '#b8cce0' }), put('tree-bent', 0.9, -0.58, 1.3, { tint: '#b8cce0' }), put('tree-bent', 0.46, -0.8, 0.9, { tint: '#b8cce0' }), put('rocks', -0.92, 0.0, 0.55), put('rocks', 0.88, 0.0, 0.5), put('signpost', 0.2, -0.32, 1, { turn: 14 }), ...cloudsIn('#9fb0d0', [-0.8, 2.25, 1.4], [-0.3, 2.45, 1.3], [0.1, 2.6, 1.1], [0.9, 2.45, 1.3])],
    scatter: [sprinkle('grass', 80, EVERYWHERE, [0.8, 1.6])],
    air: ['leaves', 'rain'],
  },
  'wind-4': {
    ground: 'meadow',
    ridges: [ridge(-0.92, 0.8, '#a8d8c0', 1), ridge(-0.78, 0.5, '#8cce64', 4)],
    props: [put('tree-apple', 0.78, -0.62, 1.25), put('tree-blossom', 0.4, -0.76, 0.95), put('tree-apple', -0.9, -0.7, 1.0), put('tree-blossom', 0.08, -0.84, 0.8), put('tree-blossom', 0.98, -0.84, 0.9), ...row('fence', 3, [0.44, -0.26], [0.94, -0.2], 1), put('bush-flower', -0.5, -0.5, 1), ...cloudsIn('#fff4d8', [0.3, 2.45, 1.0], [0.84, 2.3, 0.9])],
    scatter: [sprinkle('tulip', 16, EVERYWHERE), ...meadow],
    air: ['pollen', 'petals'],
  },
  'wind-5': {
    ground: 'meadow',
    land: { ponds: [{ at: [0.1, -0.42], size: [1.05, 0.34] }] },
    ridges: [ridge(-0.92, 0.8, '#a4cdf0', 2), ridge(-0.82, 0.4, '#8ccc78', 5)],
    props: [put('tree-blossom', -0.8, -0.58, 1.35), put('tree-blossom', 0.84, -0.6, 1.3), put('tree-blossom', 0.52, -0.84, 0.8), put('reeds', -0.3, -0.36, 0.9), put('reeds', 0.5, -0.38, 0.9), put('rocks', 0.32, -0.16, 0.4), put('bush-flower', -0.92, -0.08, 0.9), put('bush-flower', 0.92, -0.06, 0.9), ...clouds([-0.14, 2.5, 0.9], [0.3, 2.3, 0.7])],
    scatter: [sprinkle('lily-pad', 7, [-0.2, -0.58, 0.42, -0.26], [0.6, 0.9]), sprinkle('tulip', 16, EVERYWHERE), ...meadow],
    air: ['petals', 'pollen'],
  },
};

/** The five old stories. */
export const FABLE_SETS: Readonly<Record<string, SetDef>> = { ...HARE, ...GRAPES, ...WOLF, ...LION, ...WIND };
