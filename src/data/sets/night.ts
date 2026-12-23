import type { SetDef } from '../scenery';
import { cloudsIn, EVERYWHERE, FAR, hang, put, ridge, sprinkle, starsAcross } from './kit';

const floorOfTheWood = [sprinkle('bluebell', 18, EVERYWHERE, [0.8, 1.2]), sprinkle('mushroom-glow', 7, EVERYWHERE, [0.7, 1.1]), sprinkle('grass-night', 56, EVERYWHERE, [0.7, 1.3])];

/** The forest gets darker with every page. */
export const NIGHT_SETS: Readonly<Record<string, SetDef>> = {
  'night-1': {
    ground: 'dusk',
    path: { points: [[0.0, -0.6], [0.1, -0.1], [-0.12, 0.4], [0.1, 1]], width: 0.38 },
    ridges: [ridge(-0.9, 0.9, '#7d68b8', 1), ridge(-0.74, 0.5, '#5f5a9c', 4)],
    props: [
      put('tree-dusk', -0.84, -0.6, 1.4), put('tree-dusk', -0.4, -0.78, 1.05), put('tree-dusk', 0.14, -0.84, 0.9), put('tree-dusk', 0.88, -0.66, 1.3), put('tree-dusk', 0.6, -0.86, 0.9), put('log', -0.62, -0.3, 1.2, { turn: 14 }), put('mushroom-glow', 0.86, -0.12, 1.3), put('mushroom-glow', -0.9, 0.3, 1.2),
      ...starsAcross(10, 1.9, 2.7), ...cloudsIn('#a890e0', [-0.3, 2.3, 0.9], [0.12, 1.9, 0.7]),
    ],
    scatter: floorOfTheWood,
    air: ['fireflies', 'stars'],
  },
  'night-2': {
    ground: 'dusk',
    path: { points: [[0.38, -0.46], [0.3, -0.1], [0.12, 0.3], [0.28, 1]], width: 0.34 },
    ridges: [ridge(-0.9, 0.8, '#6a62b8', 3), ridge(-0.76, 0.42, '#54609c', 6)],
    props: [
      put('hill-house', 0.46, -0.68, 1.05, { turn: -4 }), put('tree-pine', -0.86, -0.62, 1.25), put('tree-pine', -0.6, -0.8, 1.0), put('tree-pine', -0.34, -0.7, 0.8), put('tree-pine', 0.95, -0.76, 1.1), put('tree-dusk', -0.04, -0.86, 0.85), put('mushroom', -0.82, 0.18, 1.3), put('mushroom-glow', 0.88, 0.0, 1.2), put('lamppost', 0.02, -0.42, 0.8),
      hang('crescent', -0.24, 2.3, 0.9), ...starsAcross(11, 1.9, 2.7), ...cloudsIn('#a498e8', [-0.7, 2.3, 0.9], [0.72, 2.4, 0.8]),
    ],
    scatter: floorOfTheWood,
    air: ['fireflies', 'stars'],
  },
  'night-3': {
    ground: 'night',
    ridges: [ridge(-0.9, 0.9, '#4a58a8', 2), ridge(-0.76, 0.46, '#416a9c', 5)],
    props: [
      put('cave', -0.02, -0.68, 1.15), put('tree-pine', -0.88, -0.58, 1.3), put('tree-pine', -0.66, -0.8, 1.05), put('tree-pine', 0.72, -0.76, 1.1), put('tree-pine', 0.94, -0.56, 1.25), put('rocks', -0.52, -0.42, 0.6, { tint: '#b8c4f0' }), put('rocks', 0.56, -0.4, 0.55, { tint: '#b8c4f0' }), put('mushroom-glow', 0.88, 0.2, 1.3), put('mushroom-glow', -0.88, 0.16, 1.2),
      hang('crescent', 0.58, 2.35, 0.85), ...starsAcross(12, 1.9, 2.7), ...cloudsIn('#8f9ce0', [-0.5, 2.35, 0.9], [0.16, 2.45, 0.7]),
    ],
    scatter: floorOfTheWood,
    air: ['fireflies', 'stars'],
  },
  'night-4': {
    ground: 'night',
    land: { ponds: [{ at: [-0.12, -0.12], size: [0.95, 0.36] }] },
    ridges: [ridge(-0.9, 0.7, '#3f4f9c', 4), ridge(-0.78, 0.36, '#37608c', 1)],
    props: [
      put('tree-willow', -0.82, -0.6, 1.25), put('tree-willow', 0.86, -0.64, 1.15), put('reeds', -0.5, -0.3, 1.0), put('reeds', 0.26, -0.28, 0.95), put('reeds', -0.52, 0.06, 0.8), put('rocks', 0.3, 0.06, 0.4, { tint: '#b8c4f0' }), put('rocks', -0.6, -0.12, 0.45, { tint: '#b8c4f0' }), put('mushroom-glow', 0.8, 0.3, 1.2),
      ...starsAcross(14, 1.7, 2.7), ...cloudsIn('#8290d8', [-0.2, 2.2, 0.9], [0.36, 2.4, 0.9]),
    ],
    scatter: [sprinkle('lily-pad', 9, [-0.45, -0.35, 0.25, 0.14], [0.6, 0.9]), ...floorOfTheWood],
    air: ['fireflies', 'stars', 'mist'],
  },
  'night-5': {
    ground: 'night',
    ridges: [ridge(-0.9, 0.95, '#37448c', 1), ridge(-0.74, 0.55, '#305a86', 4)],
    props: [
      put('tree-pine', -0.9, -0.66, 1.35), put('tree-pine', -0.64, -0.82, 1.1), put('tree-pine', -0.34, -0.76, 0.9), put('tree-pine', 0.1, -0.84, 1.0), put('tree-pine', 0.72, -0.8, 1.05), put('tree-pine', 0.95, -0.6, 1.35), put('log', 0.36, -0.36, 1.1, { turn: -8 }), put('mushroom-glow', -0.9, 0.0, 1.3), put('mushroom-glow', 0.9, 0.28, 1.2),
      ...starsAcross(18, 1.6, 2.8), ...cloudsIn('#7482cc', [-0.6, 2.2, 0.9], [0.0, 2.5, 0.8]),
    ],
    scatter: [sprinkle('fern', 6, FAR, [0.6, 0.9]), ...floorOfTheWood],
    air: ['fireflies', 'stars'],
  },
};
