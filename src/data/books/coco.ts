import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Colours. Coco the chameleon turns the colour of whatever was tapped last. */
export const cocoBook: BookDef = {
  id: 'coco',
  title: 'What Colour Is Coco?',
  titleLines: ['What Colour', 'Is Coco?'],
  lesson: 'colours',
  cover: 'cover-coco',
  ground: 'ground-coco',
  music: 'music-coco',
  titleVoice: 'title-coco',
  theme: {
    board: '#4f9d4a',
    letters: ['#ffd23f', '#ff6f59', '#fff6df', '#7fd6f0'],
    table: '#7cbf6a',
  },
  spreads: [
    {
      text: 'This is Coco. Coco can change colour. Tap and see!',
      voice: 'coco-1',
      scenery: 'coco-1',
      mood: MOODS.jungleMorning,
      puppets: [
        { id: 'coco', art: 'coco', name: 'Coco the chameleon', x: 0, z: 0.56, h: 1.5, move: 'wiggle', sound: 'coco', word: 'Hello!' },
        { id: 'frog', art: 'frog-green', name: 'Green frog', x: -0.64, z: 0.7, h: 1.0, move: 'hop', sound: 'frog', word: 'Green!', colour: 'green' },
        { id: 'butterfly', art: 'butterfly', name: 'Orange butterfly', x: 0.6, z: 0.36, h: 0.95, lift: 0.85, move: 'fly', sound: 'butterfly', word: 'Orange!', colour: 'orange' },
      ],
    },
    {
      text: 'Red strawberry. Yellow sunflower. What colour is Coco now?',
      voice: 'coco-2',
      scenery: 'coco-2',
      mood: MOODS.jungleGarden,
      puppets: [
        { id: 'coco', art: 'coco', name: 'Coco the chameleon', x: 0.02, z: 0.72, h: 1.35, move: 'wiggle', sound: 'coco', word: 'Hello!' },
        { id: 'strawberry', art: 'strawberry', name: 'Red strawberry', x: -0.64, z: 0.52, h: 1.2, move: 'hop', sound: 'strawberry', word: 'Red!', colour: 'red' },
        { id: 'sunflower', art: 'sunflower', name: 'Yellow sunflower', x: 0.36, z: 0.26, h: 1.95, move: 'wiggle', sound: 'sunflower', word: 'Yellow!', colour: 'yellow' },
        { id: 'blueberries', art: 'blueberries', name: 'Blue blueberries', x: 0.7, z: 0.64, h: 1.0, move: 'hop', sound: 'blueberries', word: 'Blue!', colour: 'blue' },
      ],
    },
    {
      text: 'Orange, green and purple too. Coco wants to taste them all!',
      voice: 'coco-3',
      scenery: 'coco-3',
      mood: MOODS.jungleFruit,
      puppets: [
        { id: 'coco', art: 'coco', name: 'Coco the chameleon', x: -0.08, z: 0.74, h: 1.35, flip: true, move: 'wiggle', sound: 'coco', word: 'Yum!' },
        { id: 'orange', art: 'orange', name: 'Orange', x: -0.66, z: 0.5, h: 1.1, move: 'spin', sound: 'orange', word: 'Orange!', colour: 'orange' },
        { id: 'pear', art: 'pear', name: 'Green pear', x: 0.24, z: 0.34, h: 1.4, move: 'hop', sound: 'pear', word: 'Green!', colour: 'green' },
        { id: 'grapes', art: 'grapes', name: 'Purple grapes', x: 0.68, z: 0.58, h: 1.25, move: 'wiggle', sound: 'grapes', word: 'Purple!', colour: 'purple' },
      ],
    },
    {
      text: 'Who is pink? Who is blue? Coco wants to match with you!',
      voice: 'coco-4',
      scenery: 'coco-4',
      mood: MOODS.jungleRiver,
      puppets: [
        { id: 'coco', art: 'coco', name: 'Coco the chameleon', x: 0.08, z: 0.74, h: 1.35, move: 'wiggle', sound: 'coco', word: 'Hello!' },
        { id: 'flamingo', art: 'flamingo', name: 'Pink flamingo', x: -0.5, z: 0.44, h: 1.9, move: 'wiggle', sound: 'flamingo', word: 'Pink!', colour: 'pink' },
        { id: 'bluebird', art: 'bluebird', name: 'Blue bird', x: 0.34, z: 0.22, h: 0.95, lift: 0.95, move: 'fly', sound: 'bluebird', word: 'Blue!', colour: 'blue' },
        { id: 'frog', art: 'frog-green', name: 'Green frog', x: 0.7, z: 0.66, h: 1.0, flip: true, move: 'hop', sound: 'frog', word: 'Green!', colour: 'green' },
      ],
    },
    {
      text: 'Red and yellow, green and blue. Coco is a rainbow, too!',
      voice: 'coco-5',
      scenery: 'coco-5',
      mood: MOODS.jungleRainbow,
      puppets: [
        { id: 'coco', art: 'coco-rainbow', name: 'Rainbow Coco', x: 0, z: 0.5, h: 1.75, move: 'hop', sound: 'coco-rainbow', word: 'Rainbow!', colour: 'rainbow' },
        { id: 'strawberry', art: 'strawberry', name: 'Red strawberry', x: -0.72, z: 0.52, h: 1.05, move: 'hop', sound: 'strawberry', word: 'Red!', colour: 'red' },
        { id: 'sunflower', art: 'sunflower', name: 'Yellow sunflower', x: 0.66, z: 0.3, h: 1.75, move: 'wiggle', sound: 'sunflower', word: 'Yellow!', colour: 'yellow' },
        { id: 'frog', art: 'frog-green', name: 'Green frog', x: -0.4, z: 0.84, h: 0.88, move: 'hop', sound: 'frog', word: 'Green!', colour: 'green' },
        { id: 'blueberries', art: 'blueberries', name: 'Blue blueberries', x: 0.48, z: 0.82, h: 0.88, move: 'hop', sound: 'blueberries', word: 'Blue!', colour: 'blue' },
      ],
    },
  ],
};
