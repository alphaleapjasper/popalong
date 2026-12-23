import type { SetDef } from '../scenery';
import { clouds, cloudsIn, EVERYWHERE, FAR, hang, NEAR, put, ridge, row, sprinkle, starsAcross } from './kit';

const ancient = [sprinkle('fern', 9, FAR, [0.6, 0.95]), sprinkle('fern', 5, [-0.95, 0.7, 0.95, 0.92], [0.35, 0.5]), sprinkle('grass', 50, EVERYWHERE, [0.8, 1.4]), sprinkle('rock', 6, EVERYWHERE, [0.7, 1.2])];
const DINO: Readonly<Record<string, SetDef>> = {
  'dino-1': {
    ground: 'dino',
    land: { brook: { points: [[0.72, -0.6], [0.4, -0.36], [0.0, -0.26], [-0.98, -0.2]], width: 0.42 } },
    ridges: [ridge(-0.94, 0.7, '#8fc8c0', 1)],
    props: [put('mountain', -0.1, -0.92, 1.2), put('waterfall', 0.74, -0.76, 1.1, { turn: -14 }), put('tree-palm', -0.78, -0.64, 1.2), put('tree-fern', -0.46, -0.8, 1.0), put('tree-fern', 0.24, -0.82, 0.9), put('monstera', -0.95, -0.42, 1.1), put('monstera', 0.96, -0.3, 1.1), put('rocks', 0.5, -0.4, 0.5), ...clouds([-0.6, 2.4, 1.0], [0.3, 2.5, 0.9])],
    scatter: ancient,
    air: ['pollen'],
  },
  'dino-2': {
    ground: 'dino',
    land: { ponds: [{ at: [-0.72, -0.34], size: [0.72, 0.3] }] },
    ridges: [ridge(-0.92, 0.8, '#9ccf98', 3), ridge(-0.78, 0.44, '#6cb85c', 6)],
    props: [put('waterfall', -0.82, -0.74, 0.95), put('tree-fern', -0.4, -0.68, 1.15), put('tree-fern', 0.12, -0.72, 1.05), put('tree-fern', 0.42, -0.84, 0.85), put('tree-fern', 0.72, -0.66, 1.2), put('tree-fern', 0.98, -0.82, 0.95), put('monstera', 0.94, -0.06, 1.2), put('rocks', -0.42, -0.24, 0.4), ...clouds([-0.5, 2.5, 0.9], [0.5, 2.6, 0.9])],
    scatter: ancient,
    air: ['pollen', 'leaves'],
  },
  'dino-3': {
    ground: 'dino',
    land: { brook: { points: [[0.3, -0.98], [0.2, -0.62], [-0.2, -0.38], [0.2, -0.16], [0.98, -0.12]], width: 0.44 } },
    ridges: [ridge(-0.94, 0.8, '#b8b0dc', 2)],
    props: [put('mountain', -0.42, -0.92, 1.05, { tint: '#ffd8c0' }), put('rocks-red', 0.78, -0.62, 1.35), put('rocks-red', 0.96, -0.36, 0.8), put('rocks-red', -0.86, -0.62, 1.0), put('tree-palm', -0.66, -0.76, 1.05), put('tree-palm', 0.48, -0.84, 0.95, { turn: 160 }), put('rock', 0.0, -0.1, 1.3), ...cloudsIn('#fff0dc', [-0.7, 2.4, 1.0], [0.1, 2.5, 1.0], [0.8, 2.3, 0.8])],
    scatter: ancient,
    air: ['dust'],
  },
  'dino-4': {
    ground: 'sea',
    props: [put('cliff-white', -0.76, -0.66, 1.3, { turn: 10 }), put('cliff-white', 0.84, -0.74, 1.15, { turn: -14 }), put('tree-palm', -0.82, -0.7, 0.75, { lift: 1.42 }), put('tree-fern', -0.6, -0.72, 0.5, { lift: 1.5 }), put('tree-palm', 0.82, -0.78, 0.7, { lift: 1.2, turn: 170 }), put('wave', 0.16, -0.76, 0.9), put('wave', -0.2, -0.88, 0.7), put('wave', 0.8, 0.5, 0.45), put('wave', -0.1, 0.6, 0.42), put('rocks', -0.62, 0.36, 0.8), put('rocks', -0.36, 0.56, 0.55), ...clouds([-0.3, 2.45, 1.1], [0.3, 2.3, 1.0])],
    air: ['pollen'],
  },
  'dino-5': {
    ground: 'night',
    ridges: [ridge(-0.92, 0.9, '#5d50a8', 1), ridge(-0.78, 0.5, '#4a62a0', 4)],
    props: [put('tree-fern', -0.86, -0.62, 1.15, { tint: '#b8b8f0' }), put('tree-palm', -0.5, -0.78, 1.0, { tint: '#b8b8f0' }), put('tree-fern', 0.14, -0.84, 0.95, { tint: '#b8b8f0' }), put('tree-palm', 0.94, -0.72, 1.05, { tint: '#b8b8f0' }), put('monstera', -0.95, -0.04, 1.1, { tint: '#b8b8f0' }), hang('crescent', -0.14, 2.35, 0.9), ...starsAcross(14, 1.8, 2.7), ...cloudsIn('#9a8ce0', [-0.64, 2.4, 0.9], [0.36, 2.45, 0.8])],
    scatter: [sprinkle('fern', 8, FAR, [0.55, 0.9]), sprinkle('mushroom-glow', 8, EVERYWHERE), sprinkle('grass-night', 56, EVERYWHERE, [0.8, 1.4])],
    air: ['fireflies', 'stars'],
  },
};

const town = { points: [[-1, 0.1], [-0.4, 0.14], [0.4, 0.14], [1, 0.1]] as const, width: 1.0 };
const FIRE: Readonly<Record<string, SetDef>> = {
  'fire-1': {
    ground: 'boards',
    land: { rise: 0, bumps: 0 },
    props: [put('garage', 0.38, -0.86, 1.15), put('lockers', -0.72, -0.8, 1.05, { turn: 8 }), hang('firepole-ring', -0.3, 2.45, 0.9, 0.02), put('window-day', -0.26, -0.88, 0.85, { lift: 0.75 }), ...row('cone', 2, [0.92, -0.4], [0.92, -0.1], 1.2), put('flowerpot', -0.94, -0.46, 1.6), put('blocks', 0.86, 0.52, 0.8)],
    air: ['dust'],
  },
  'fire-2': {
    ground: 'street',
    path: town,
    ridges: [ridge(-0.94, 0.5, '#a5d8a0', 2)],
    props: [put('house-green', -0.88, -0.72, 1.1), put('house-red', -0.64, -0.72, 1.15), put('house-blue', -0.4, -0.74, 1.1), put('house-yellow', -0.12, -0.72, 1.15), put('house-pink', 0.16, -0.72, 1.12), put('house-green', 0.42, -0.74, 1.12), put('house-blue', 0.68, -0.72, 1.1), put('house-red', 0.92, -0.72, 1.12), put('tree-round', -0.26, -0.42, 0.6), put('tree-round', 0.3, -0.42, 0.62), put('tree-round', 0.96, -0.4, 0.6), put('lamppost', -0.76, -0.38, 1), put('lamppost', 0.56, -0.38, 1), ...clouds([-0.6, 2.4, 1.0], [0.1, 2.5, 0.9])],
    scatter: [sprinkle('daisy', 18, NEAR), sprinkle('tulip', 12, NEAR), sprinkle('grass', 34, NEAR, [0.7, 1.1])],
    air: ['pollen'],
  },
  'fire-3': {
    ground: 'yard',
    ridges: [ridge(-0.92, 0.55, '#9ed090', 3)],
    props: [put('fire-station', 0.06, -0.7, 1.2), put('tree-round', -0.86, -0.62, 1.15), put('tree-round', 0.9, -0.66, 1.1), put('tree-round', -0.6, -0.84, 0.8), ...row('cone', 3, [0.78, 0.0], [0.94, 0.4], 1.1), put('lamppost', -0.52, -0.36, 1.05), put('bush-flower', -0.92, -0.2, 0.9), put('bush-flower', 0.78, -0.34, 0.8), ...clouds([-0.6, 2.4, 1.0], [0.4, 2.6, 0.9])],
    scatter: [sprinkle('grass', 16, FAR, [0.7, 1.1]), sprinkle('daisy', 8, FAR)],
    air: ['pollen'],
  },
  'fire-4': {
    ground: 'grass',
    path: { points: [[1, 0.2], [0.4, 0.26], [-0.1, 0.4], [-0.5, 1]], width: 0.72 },
    ridges: [ridge(-0.92, 0.6, '#a2d8a0', 1), ridge(-0.8, 0.36, '#7cc468', 4)],
    props: [put('tree-oak', -0.66, -0.5, 0.96), put('cottage', 0.14, -0.72, 0.9), put('house-yellow', 0.46, -0.76, 0.9), put('cottage', 0.8, -0.7, 0.95, { turn: -10 }), put('tree-round', 0.98, -0.86, 0.85), ...row('fence-picket', 5, [0.06, -0.4], [0.9, -0.36], 1), ...clouds([-0.1, 2.45, 0.9], [0.6, 2.4, 1.0])],
    scatter: [sprinkle('tulip', 12, EVERYWHERE), sprinkle('daisy', 18, EVERYWHERE), sprinkle('grass', 50, EVERYWHERE, [0.7, 1.2])],
    air: ['pollen', 'leaves'],
  },
  'fire-5': {
    ground: 'cobbles',
    ridges: [ridge(-0.94, 0.7, '#d08ab0', 2)],
    props: [put('house-yellow', -0.86, -0.72, 1.12, { turn: 8 }), put('house-pink', -0.58, -0.8, 1.05), put('fountain', -0.02, -0.62, 0.85), put('house-red', 0.52, -0.82, 1.05), put('house-blue', 0.86, -0.74, 1.1, { turn: -8 }), put('clock-tower', 0.22, -0.9, 0.85), put('lamppost', -0.4, -0.38, 1.1), put('lamppost', 0.34, -0.38, 1.1), put('tree-round', -0.3, -0.88, 0.8), hang('bunting', -0.5, 1.5, 1.05, -0.5), hang('bunting', 0.5, 1.5, 1.05, -0.5), put('flowerpot', -0.96, -0.28, 1.5), put('flowerpot', 0.96, -0.36, 1.5), ...cloudsIn('#ffc4b8', [-0.5, 2.5, 1.0], [0.6, 2.5, 1.0])],
    air: ['fireflies', 'petals'],
  },
};

const heavens = [...starsAcross(14, 1.2, 2.7)];
const SPACE: Readonly<Record<string, SetDef>> = {
  'space-1': {
    ground: 'yard',
    ridges: [ridge(-0.92, 0.8, '#c89ab8', 2), ridge(-0.8, 0.4, '#a8b088', 5)],
    props: [put('gantry', 0.62, -0.46, 1.15), put('gas-dome', -0.5, -0.66, 1.15), put('gas-dome', -0.78, -0.6, 1.3), put('gas-dome', -0.24, -0.76, 0.85), put('control-tower', -0.02, -0.82, 0.85), put('tree-round', -0.96, -0.86, 0.7), put('cone', 0.92, 0.1, 1.1), put('cone', 0.04, -0.2, 1.1), ...cloudsIn('#ffd8d0', [-0.6, 2.3, 1.1], [0.1, 2.5, 0.9], [0.92, 2.2, 0.9])],
    scatter: [sprinkle('grass', 18, FAR, [0.7, 1.1]), sprinkle('rock', 8, EVERYWHERE, [0.5, 0.8])],
    air: ['dust'],
  },
  'space-2': {
    ground: 'yard',
    ridges: [ridge(-0.92, 0.8, '#7a66b8', 1), ridge(-0.8, 0.42, '#6a6aa8', 4)],
    props: [put('gantry', 0.26, -0.5, 1.25), put('gas-dome', -0.6, -0.66, 1.2), put('gas-dome', -0.86, -0.56, 1.0), put('control-tower', 0.74, -0.76, 0.95), put('lamppost', -0.4, -0.4, 1.2), put('lamppost', 0.94, -0.36, 1.2), ...starsAcross(9, 2.0, 2.7), ...cloudsIn('#c8a8f0', [-0.5, 2.3, 1.0], [0.6, 2.45, 0.9])],
    scatter: [sprinkle('rock', 8, FAR, [0.5, 0.8])],
    air: ['stars', 'embers'],
  },
  'space-3': {
    ground: 'space',
    land: { rise: 0, bumps: 0 },
    props: [hang('galaxy', -0.72, 1.75, 1.0, -0.8), hang('comet', 0.84, 2.35, 0.95), hang('comet', -0.1, 2.3, 0.6), hang('planet-violet', 0.04, 1.5, 0.75, -0.9), hang('planet-pink', -0.95, 0.75, 0.7, -0.6), hang('planet-teal', 0.95, 0.65, 0.55, -0.4), ...heavens, put('rocks-moon', -0.84, 0.36, 0.7, { lift: 0.35, turn: 40 }), put('rocks-moon', 0.9, 0.3, 0.55, { lift: 0.5, turn: 120 }), put('rocks-moon', -0.1, -0.5, 0.6, { lift: 0.4 })],
    air: ['stars', 'dust'],
  },
  'space-4': {
    ground: 'moon',
    ridges: [ridge(-0.92, 0.7, '#a4a6bc', 3), ridge(-0.78, 0.42, '#b6b8ca', 1)],
    props: [put('crater', -0.36, -0.36, 1.2), put('crater', 0.56, -0.42, 0.95), put('crater', 0.16, 0.62, 1.0), put('crater', 0.86, 0.6, 0.75), put('crater', -0.86, -0.1, 0.7), put('rocks-moon', -0.82, -0.6, 1.8), put('rocks-moon', 0.86, -0.6, 1.9), put('rocks-moon', 0.12, -0.74, 1.4), hang('planet-teal', -0.5, 2.0, 1.2, -0.92), hang('planet-pink', 0.62, 2.3, 0.7, -0.92), hang('comet', 0.1, 2.5, 0.7), ...heavens],
    scatter: [sprinkle('rocks-moon', 14, EVERYWHERE, [0.35, 0.75])],
    air: ['stars', 'dust'],
  },
  'space-5': {
    ground: 'nebula',
    land: { rise: 0, bumps: 0 },
    props: [hang('comet', -0.12, 2.35, 0.95), hang('comet', 0.84, 2.0, 0.65), hang('planet-pink', 0.92, 0.9, 1.0, -0.5), hang('planet-violet', -0.94, 0.7, 0.85, -0.5), hang('planet-teal', 0.06, 1.35, 0.7, -0.86), hang('galaxy', 0.1, 2.0, 0.75, -0.96), ...heavens, put('rocks-moon', -0.6, 0.3, 0.6, { lift: 0.4, turn: 30 }), put('rocks-moon', 0.4, -0.3, 0.6, { lift: 0.45, turn: 80 })],
    air: ['stars', 'fireflies'],
  },
};

const garden = [sprinkle('daisy', 16, EVERYWHERE), sprinkle('tulip', 16, EVERYWHERE), sprinkle('grass', 50, EVERYWHERE, [0.7, 1.2])];
const SEED: Readonly<Record<string, SetDef>> = {
  'seed-1': {
    ground: 'soil',
    props: [put('roots', -0.42, -0.72, 1.1, { turn: 5 }), put('roots', 0.44, -0.72, 1.1, { turn: -5 }), ...row('tulip', 5, [-0.86, -0.72], [-0.1, -0.7], 1.8, { lift: 0.98 }), ...row('daisy', 5, [0.08, -0.7], [0.84, -0.72], 1.9, { lift: 0.98 }), ...row('poppy', 4, [-0.72, -0.8], [0.7, -0.8], 1.6, { lift: 0.98 }), ...row('grass', 14, [-0.9, -0.74], [0.9, -0.74], 1.5, { lift: 0.96 }), put('rocks', -0.92, -0.2, 0.55), put('rocks', 0.92, -0.16, 0.6), ...clouds([-0.4, 2.35, 1.0], [0.4, 2.45, 0.9])],
    scatter: [sprinkle('rock', 24, EVERYWHERE, [0.4, 1.0])],
    air: ['dust'],
  },
  'seed-2': {
    ground: 'rainy',
    land: { ponds: [{ at: [0.6, 0.36], size: [0.62, 0.32] }] },
    ridges: [ridge(-0.92, 0.7, '#8fb4b4', 2), ridge(-0.78, 0.42, '#74aa80', 5)],
    props: [put('shed', -0.68, -0.64, 1.15, { turn: 10 }), put('tree-round', -0.98, -0.82, 0.95), put('tree-round', 0.86, -0.68, 1.1), put('rosebush', -0.16, -0.7, 0.9), put('rosebush', 0.46, -0.74, 0.9), put('flowerpot', -0.36, -0.42, 1.3), put('reeds', 0.88, 0.14, 0.7), ...cloudsIn('#b4c2d4', [-0.7, 2.3, 1.2], [-0.2, 2.5, 1.1], [0.72, 2.45, 1.2])],
    scatter: garden,
    air: ['rain', 'mist'],
  },
  'seed-3': {
    ground: 'grass',
    path: { points: [[-0.66, -0.44], [-0.5, 0.0], [-0.62, 0.5], [-0.5, 1]], width: 0.32 },
    ridges: [ridge(-0.92, 0.7, '#a4dca0', 1), ridge(-0.78, 0.42, '#80c868', 4)],
    props: [put('shed', -0.74, -0.66, 1.1, { turn: 10 }), put('tree-blossom', -0.36, -0.76, 1.0), put('tree-round', 0.88, -0.7, 1.1), ...row('fence-picket', 5, [0.04, -0.46], [0.86, -0.42], 1), put('rosebush', 0.14, -0.7, 0.8), put('flowerpot', -0.42, -0.42, 1.3), put('flowerpot', -0.96, -0.36, 1.4), ...clouds([-0.6, 2.45, 1.0], [0.0, 2.4, 0.8])],
    scatter: [...garden, sprinkle('lavender', 10, EVERYWHERE)],
    air: ['pollen', 'petals'],
  },
  'seed-4': {
    ground: 'grass',
    path: { points: [[-0.1, -0.7], [-0.2, -0.2], [0.3, 0.3], [0.2, 1]], width: 0.34 },
    ridges: [ridge(-0.92, 0.7, '#a0d8b0', 3), ridge(-0.78, 0.4, '#7cc468', 6)],
    props: [put('greenhouse', 0.68, -0.66, 1.15, { turn: -10 }), put('beanpoles', -0.68, -0.62, 1.2), put('beanpoles', -0.34, -0.72, 1.05), ...row('cabbage', 5, [-0.92, -0.26], [-0.44, -0.26], 1.5), ...row('cabbage', 4, [0.5, -0.24], [0.92, -0.2], 1.4), put('tree-round', -0.98, -0.84, 0.95), put('tree-apple', 0.98, -0.86, 0.95), put('flowerpot', 0.34, -0.46, 1.3), ...clouds([-0.5, 2.4, 1.0], [0.3, 2.5, 0.9])],
    scatter: garden,
    air: ['pollen'],
  },
  'seed-5': {
    ground: 'meadow',
    ridges: [ridge(-0.92, 0.8, '#f4cc6c', 2), ridge(-0.78, 0.46, '#b0cc58', 5)],
    props: [put('tree-round', -0.94, -0.76, 1.0), put('cottage', 0.84, -0.78, 0.85, { turn: -10 }), ...row('fence', 3, [-0.92, -0.26], [-0.42, -0.3], 1), put('haybale', 0.92, -0.3, 1.1), hang('sun-paper', -0.5, 2.3, 1.4), ...cloudsIn('#fff0c8', [0.0, 2.5, 1.0], [0.66, 2.35, 1.0])],
    scatter: [...garden, sprinkle('poppy', 14, EVERYWHERE)],
    air: ['pollen', 'dust'],
  },
};

const FEEL: Readonly<Record<string, SetDef>> = {
  'feel-1': {
    ground: 'grass',
    ridges: [ridge(-0.92, 0.6, '#a2dca8', 1), ridge(-0.8, 0.36, '#7cc868', 4)],
    props: [put('slide', -0.62, -0.62, 1.15, { turn: 8 }), put('swing', 0.42, -0.66, 1.25, { turn: -6 }), put('tree-round', -0.96, -0.8, 1.05), put('tree-round', 0.92, -0.7, 1.15), ...row('fence-picket', 4, [-0.1, -0.86], [0.7, -0.88], 1), hang('bunting', -0.3, 1.75, 1.1, -0.8), hang('bunting', 0.46, 1.8, 1.05, -0.8), put('blocks', 0.86, 0.2, 0.9), ...clouds([-0.4, 2.5, 1.0], [0.6, 2.55, 0.9])],
    scatter: [...garden, sprinkle('poppy', 10, EVERYWHERE)],
    air: ['pollen', 'petals'],
  },
  'feel-2': {
    ground: 'cobbles',
    land: { rise: 0 },
    ridges: [ridge(-0.94, 0.42, '#7fb4cc', 3)],
    props: [put('ice-cream-cart', -0.72, -0.5, 1.15, { turn: 10 }), put('house-pink', -0.36, -0.82, 0.8), put('house-blue', -0.14, -0.84, 0.75), put('house-yellow', 0.08, -0.82, 0.78), put('lighthouse', 0.84, -0.8, 0.85), ...row('railing', 5, [-0.1, -0.46], [0.9, -0.42], 1.05), put('lamppost', 0.28, -0.42, 1.3), put('lamppost', -0.96, -0.3, 1.2), ...cloudsIn('#b8c8d8', [-0.6, 2.35, 1.2], [0.0, 2.5, 1.1], [0.94, 2.4, 1.0])],
    air: ['rain'],
  },
  'feel-3': {
    ground: 'boards',
    land: { rise: 0, bumps: 0 },
    props: [put('window-day', 0, -0.86, 1.25), put('bookshelf', -0.72, -0.76, 1.15, { turn: 10 }), put('bookshelf', 0.72, -0.76, 1.15, { turn: -10 }), put('cushions', -0.32, -0.5, 1.1), put('cushions', 0.86, -0.28, 0.85, { turn: -20 }), put('blocks', 0.28, -0.42, 1.1), put('blocks', -0.9, 0.06, 1.0, { turn: 30 }), put('flowerpot', 0.98, -0.62, 1.7), hang('bunting', -0.44, 2.1, 1.0, -0.72), hang('bunting', 0.44, 2.1, 1.0, -0.72)],
    air: ['dust'],
  },
  'feel-4': {
    ground: 'carpet',
    land: { rise: 0, bumps: 0 },
    props: [put('bed', -0.34, -0.6, 1.2, { turn: 4 }), put('window-night', 0.42, -0.88, 1.2), put('bedside', -0.92, -0.62, 1.15), put('bookshelf', 0.94, -0.72, 0.95, { turn: -18 }), put('blocks', 0.88, 0.5, 0.8), put('cushions', -0.86, 0.1, 0.75, { turn: 20 }), hang('bunting', -0.4, 2.1, 1.1, -0.86), ...starsAcross(8, 2.1, 2.7)],
    air: ['stars'],
  },
  'feel-5': {
    ground: 'meadow',
    land: { rise: 0.24 },
    ridges: [ridge(-0.92, 0.6, '#a8dcc0', 2), ridge(-0.8, 0.4, '#8cd070', 5)],
    props: [put('tree-oak', -0.6, -0.68, 0.92), hang('rainbow', 0.44, 0.5, 0.88, -0.84), put('tree-round', 0.96, -0.76, 0.85), put('bush-flower', 0.12, -0.52, 1), put('bush-flower', 0.86, -0.34, 0.95), put('log', -0.92, -0.16, 0.9, { turn: 30 }), ...clouds([-0.86, 2.45, 0.9], [0.9, 2.3, 0.8])],
    scatter: [...garden, sprinkle('poppy', 12, EVERYWHERE)],
    air: ['petals', 'pollen'],
  },
};

/** The books that find things out. */
export const FINDING_OUT_SETS: Readonly<Record<string, SetDef>> = { ...DINO, ...FIRE, ...SPACE, ...SEED, ...FEEL };
