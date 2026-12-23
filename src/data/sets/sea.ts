import type { SetDef } from '../scenery';
import { clouds, cloudsIn, EVERYWHERE, FAR, hang, put, ridge, row, sprinkle } from './kit';

const reef = [sprinkle('shell', 9, EVERYWHERE, [0.7, 1.1]), sprinkle('coral-tube', 6, FAR, [0.6, 1]), sprinkle('coral-branch', 6, FAR, [0.7, 1.1]), sprinkle('rock', 6, EVERYWHERE, [0.7, 1.1])];

/** From the top of the waves down to the deep, and back up to the sunset. */
export const SEA_SETS: Readonly<Record<string, SetDef>> = {
  'sea-1': {
    ground: 'sea',
    props: [
      put('lighthouse', -0.8, -0.72, 1.25), put('rocks', -0.92, -0.4, 0.9), put('rocks', -0.6, -0.82, 0.8),
      put('wave', 0.78, -0.62, 1.15), put('wave', 0.42, -0.84, 0.85), put('wave', -0.3, -0.86, 0.75), put('wave', -0.66, 0.05, 0.5), put('wave', 0.74, 0.1, 0.5),
      hang('sun-paper', 0.62, 2.15, 1.3), ...clouds([-0.42, 2.2, 1.1], [0.16, 2.35, 0.9], [0.9, 1.9, 0.85]),
    ],
    air: ['pollen'],
  },
  'sea-2': {
    ground: 'seabed',
    ridges: [ridge(-0.9, 0.7, '#5fc4d8', 2), ridge(-0.76, 0.4, '#f0c89a', 5)],
    props: [
      put('coral-arch', -0.68, -0.62, 1.25, { turn: 12 }), put('coral-arch', 0.6, -0.68, 1.1, { turn: -14 }), put('coral-fan', -0.2, -0.72, 1.3), put('coral-fan', 0.9, -0.36, 1.1), put('coral-branch', 0.24, -0.62, 1.3), put('coral-tube', -0.92, -0.3, 1.2),
      put('seaweed', -0.9, -0.74, 1.6), put('seaweed', -0.44, -0.86, 1.25), put('seaweed', 0.06, -0.9, 1.45), put('seaweed', 0.42, -0.88, 1.2), put('seaweed', 0.88, -0.78, 1.65), put('rocks', 0.88, 0.12, 0.5),
    ],
    scatter: [...reef, sprinkle('seaweed', 6, FAR, [0.5, 0.9])],
    air: ['bubbles', 'dust'],
  },
  'sea-3': {
    ground: 'sand',
    ridges: [ridge(-0.9, 0.6, '#6fcadb', 4), ridge(-0.78, 0.34, '#f2cf96', 1)],
    props: [
      put('shipwreck', 0.52, -0.7, 1.15, { turn: -10 }), put('coral-arch', -0.7, -0.6, 1.2, { turn: 16 }), put('coral-tube', -0.4, -0.64, 1.2), put('coral-fan', -0.12, -0.78, 1.2), put('coral-branch', 0.1, -0.62, 1.05),
      put('seaweed', -0.92, -0.8, 1.55), put('seaweed', -0.1, -0.92, 1.3), put('seaweed', 0.92, -0.66, 1.5), put('rocks', -0.94, 0.0, 0.5), put('rocks', 0.94, 0.2, 0.45),
    ],
    scatter: [...reef, sprinkle('shell', 12, EVERYWHERE, [0.8, 1.4])],
    air: ['bubbles', 'dust'],
  },
  'sea-4': {
    ground: 'deep',
    ridges: [ridge(-0.9, 1.0, '#2f4490', 3), ridge(-0.76, 0.5, '#3c56a8', 6)],
    props: [
      put('sea-rock', 0.44, -0.74, 1.3), put('sea-rock', -0.72, -0.8, 1.0, { turn: 40 }), put('seaweed', -0.92, -0.5, 1.7), put('seaweed', -0.42, -0.86, 1.4), put('seaweed', 0.05, -0.88, 1.6), put('seaweed', 0.92, -0.6, 1.75),
      put('coral-branch', -0.2, -0.64, 1.2, { tint: '#d8b8ff' }), put('coral-tube', 0.86, -0.26, 1.1), put('coral-fan', -0.86, -0.12, 0.9, { tint: '#ffb0e8' }), put('mushroom-glow', 0.62, 0.32, 1), put('mushroom-glow', -0.46, 0.55, 0.9), put('mushroom-glow', -0.88, 0.5, 1.1), put('mushroom-glow', 0.9, 0.55, 0.9),
    ],
    scatter: [sprinkle('rock', 8, EVERYWHERE, [0.7, 1.1]), sprinkle('mushroom-glow', 9, EVERYWHERE, [0.5, 0.9])],
    air: ['bubbles', 'fireflies'],
  },
  'sea-5': {
    ground: 'sunset-sea',
    props: [
      put('rocks-red', 0.72, -0.7, 1.35), put('rocks-red', 0.94, -0.5, 0.9), put('tree-palm', 0.62, -0.74, 1.15, { lift: 0.42 }), put('tree-palm', 0.84, -0.7, 1.0, { lift: 0.36, turn: 150 }), put('bush', 0.74, -0.56, 0.8, { lift: 0.32 }),
      put('wave', -0.6, -0.72, 0.95), put('wave', -0.1, -0.86, 0.75), put('wave', -0.84, 0.0, 0.5), put('wave', 0.82, 0.36, 0.45),
      hang('sundown', -0.4, 1.0, 1.35, -0.95), ...cloudsIn('#ffd8c4', [-0.78, 2.1, 1.15], [-0.05, 2.3, 1.0], [0.42, 1.95, 0.8], [0.92, 2.45, 0.9]), ...row('rock', 3, [-0.9, 0.7], [-0.6, 0.86], 1.1),
    ],
    air: ['pollen', 'bubbles'],
  },
};
