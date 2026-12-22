import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** How a sunflower grows. Tapped plants stay grown. */
export const seedBook: BookDef = {
  id: 'seed',
  title: 'The Little Seed',
  titleLines: ['The Little', 'Seed'],
  lesson: 'finding-out',
  cover: 'cover-seed',
  ground: 'ground-seed',
  music: 'music-coco',
  titleVoice: 'title-seed',
  theme: { board: '#8a5a2e', letters: ['#ffd23f', '#a8e08a', '#fff6df', '#ff9a4d'], table: '#e8c95a' },
  spreads: [
    {
      text: 'A little seed sleeps in the soil. Shhh! Can you wake it?',
      voice: 'seed-1',
      scenery: 'seed-1',
      mood: MOODS.soil,
      puppets: [
        { id: 'seed', art: 'seed', name: 'Little seed', x: -0.06, z: 0.6, h: 1.15, stays: true, move: 'grow', sound: 'small-yawn', word: 'Good morning!', say: 'name-seed' },
        { id: 'worm', art: 'worm', name: 'Worm', x: 0.56, z: 0.7, h: 0.9, move: 'wiggle', sound: 'worm', word: 'Wiggle!', say: 'name-worm' },
        { id: 'mole', art: 'mole', name: 'Mole', x: -0.64, z: 0.5, h: 1.0, move: 'grow', sound: 'mole', word: 'Hello!' },
      ],
    },
    {
      text: 'Down comes the rain. Pitter, patter! The seed drinks and grows roots.',
      voice: 'seed-2',
      scenery: 'seed-2',
      mood: MOODS.rainy,
      puppets: [
        { id: 'cloud', art: 'rain-cloud', name: 'Rain cloud', x: 0.24, z: 0.08, h: 1.05, lift: 1.2, move: 'swim', sound: 'rain', word: 'Pitter, patter!', say: 'name-rain' },
        { id: 'seed', art: 'seed-root', name: 'Seed with roots', x: -0.24, z: 0.56, h: 1.35, stays: true, move: 'grow', sound: 'drink', word: 'Slurp!', say: 'name-roots' },
        { id: 'duck', art: 'puddle-duck', name: 'Duckling in a puddle', x: 0.6, z: 0.76, h: 0.95, move: 'hop', sound: 'duck', word: 'Splash!' },
      ],
    },
    {
      text: 'Out comes the sun. Pop! Up comes a little green shoot.',
      voice: 'seed-3',
      scenery: 'seed-3',
      mood: MOODS.spring,
      puppets: [
        { id: 'sun', art: 'sun-awake', name: 'Happy sun', x: 0.44, z: 0.06, h: 1.4, lift: 1.05, move: 'wiggle', sound: 'sun-hello', word: 'Grow, grow!', say: 'name-sun' },
        { id: 'sprout', art: 'sprout', name: 'Green shoot', x: -0.12, z: 0.6, h: 1.2, stays: true, move: 'grow', sound: 'pop', word: 'Pop!', say: 'name-sprout' },
        { id: 'bee', art: 'bee', name: 'Bee', x: -0.62, z: 0.66, h: 0.7, lift: 0.5, move: 'fly', sound: 'bee', word: 'Bzzz!' },
      ],
    },
    {
      text: 'It grows and grows. Taller than a snail! Taller than you!',
      voice: 'seed-4',
      scenery: 'seed-4',
      mood: MOODS.summer,
      puppets: [
        { id: 'plant', art: 'sunflower-bud', name: 'Growing sunflower', x: 0.1, z: 0.4, h: 1.15, stays: true, move: 'grow', sound: 'grow-up', word: 'Taller!', say: 'name-stem' },
        { id: 'gardener', art: 'gardener', name: 'Girl with a watering can', x: -0.5, z: 0.56, h: 1.4, move: 'wiggle', sound: 'pour', word: 'Drink up!', say: 'name-water' },
        { id: 'snail', art: 'snail', name: 'Snail', x: 0.6, z: 0.82, h: 0.72, move: 'wiggle', sound: 'snail', word: 'So tall!' },
      ],
    },
    {
      text: 'A big yellow flower! And inside, new seeds for next year.',
      voice: 'seed-5',
      scenery: 'seed-5',
      mood: MOODS.harvest,
      puppets: [
        { id: 'sunflower', art: 'sunflower', name: 'Yellow sunflower', x: 0.18, z: 0.34, h: 2.15, move: 'wiggle', sound: 'sunflower', word: 'Ta-da!', say: 'name-flower' },
        { id: 'gardener', art: 'gardener-seeds', name: 'Girl with seeds', x: -0.46, z: 0.58, h: 1.4, move: 'hop', sound: 'seeds', word: 'New seeds!', say: 'name-seeds' },
        { id: 'bee', art: 'bee', name: 'Bee', x: 0.62, z: 0.5, h: 0.7, lift: 0.75, flip: true, move: 'fly', sound: 'bee', word: 'Bzzz!' },
        { id: 'bird', art: 'bluebird', name: 'Blue bird', x: 0.66, z: 0.82, h: 0.75, flip: true, move: 'hop', sound: 'bluebird', word: 'Tweet!' },
      ],
    },
  ],
};
