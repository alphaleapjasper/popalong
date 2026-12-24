import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Naming feelings, and one small thing that helps with each. */
export const feelBook: BookDef = {
  id: 'feel',
  title: 'How Do You Feel?',
  titleLines: ['How Do', 'You Feel?'],
  lesson: 'finding-out',
  cover: 'cover-feel',
  music: 'music-shelf',
  titleVoice: 'title-feel',
  theme: { board: '#c9567f', letters: ['#ffd23f', '#fff6df', '#8fd8f2', '#a8e08a'], table: '#f29a9a' },
  spreads: [
    {
      text: 'Elephant is happy! He flaps his ears and dances. Tra-la-la!',
      voice: 'feel-1',
      scenery: 'feel-1',
      mood: MOODS.playground,
      puppets: [
        { id: 'elephant', art: 'elephant-happy', name: 'Happy elephant', x: -0.16, z: 0.5, h: 1.6, move: 'hop', sound: 'elephant', word: 'Tra-la-la!', say: 'name-happy' },
        { id: 'ball', art: 'ball', name: 'Beach ball', x: 0.52, z: 0.7, h: 0.62, move: 'hop', sound: 'bounce', word: 'Boing!' },
        { id: 'butterfly', art: 'butterfly', name: 'Orange butterfly', x: -0.62, z: 0.3, h: 0.45, lift: 0.9, move: 'fly', sound: 'butterfly', word: 'Flutter!' },
      ],
    },
    {
      text: 'Penguin is sad. Her ice cream fell. A hug can help.',
      voice: 'feel-2',
      scenery: 'feel-2',
      extras: ['ice-cream'],
      mood: MOODS.seaside,
      puppets: [
        { id: 'penguin', art: 'penguin-sad', name: 'Sad penguin', x: -0.26, z: 0.52, h: 1.35, stays: true, move: 'snuggle', sound: 'aww', word: 'That helps!', say: 'name-sad' },
        { id: 'teddy', art: 'teddy', name: 'Teddy bear', x: 0.36, z: 0.64, h: 1.2, move: 'wiggle', sound: 'aww', word: 'A big hug!', say: 'name-hug' },
        { id: 'cloud', art: 'rain-cloud', name: 'Rain cloud', x: 0.56, z: 0.08, h: 0.95, lift: 1.25, move: 'swim', sound: 'rain', word: 'Drip, drop' },
      ],
    },
    {
      text: 'Tiger is angry! Breathe in. Breathe out. Phew, that is better.',
      voice: 'feel-3',
      scenery: 'feel-3',
      mood: MOODS.playroom,
      puppets: [
        { id: 'tiger', art: 'tiger-angry', name: 'Angry tiger', x: -0.2, z: 0.5, h: 1.35, stays: true, move: 'grow', sound: 'breathe', word: 'Phew!', say: 'name-angry' },
        { id: 'windmill', art: 'toy-windmill', name: 'Paper windmill', x: 0.44, z: 0.6, h: 1.3, move: 'wiggle', sound: 'breeze', word: 'Blow!', say: 'name-breathe' },
        { id: 'ball', art: 'ball', name: 'Beach ball', x: -0.68, z: 0.8, h: 0.62, move: 'hop', sound: 'bounce', word: 'Boing!' },
      ],
    },
    {
      text: 'Bunny is scared of the dark. Click! On comes the light.',
      voice: 'feel-4',
      scenery: 'feel-4',
      mood: MOODS.bedroom,
      puppets: [
        { id: 'bunny', art: 'bunny-scared', name: 'Scared bunny', x: -0.24, z: 0.62, h: 1.2, stays: true, move: 'wiggle', sound: 'aww', word: 'Oh! All safe.', say: 'name-scared' },
        { id: 'lamp', art: 'lamp', name: 'Lamp', x: 0.28, z: 0.5, h: 1.25, stays: true, move: 'grow', sound: 'click', word: 'Click!', say: 'name-light' },
        { id: 'coat', art: 'coat-stand', name: 'Coat stand', x: 0.7, z: 0.34, h: 1.75, stays: true, move: 'wiggle', sound: 'pop', word: 'Just a coat!' },
      ],
    },
    {
      text: 'Every feeling is okay. How do you feel today?',
      voice: 'feel-5',
      scenery: 'feel-5',
      mood: MOODS.hillside,
      puppets: [
        { id: 'elephant', art: 'elephant-happy', name: 'Happy elephant', x: -0.66, z: 0.44, h: 1.4, move: 'hop', sound: 'elephant', word: 'Happy!', say: 'name-happy' },
        { id: 'penguin', art: 'penguin-sad', name: 'Penguin', x: -0.26, z: 0.68, h: 1.35, startsTapped: true, move: 'wiggle', sound: 'aww', word: 'Loved!', say: 'name-loved' },
        { id: 'tiger', art: 'tiger-angry', name: 'Tiger', x: 0.24, z: 0.52, h: 1.35, startsTapped: true, move: 'wiggle', sound: 'breathe', word: 'Calm!', say: 'name-calm' },
        { id: 'bunny', art: 'bunny-scared', name: 'Bunny', x: 0.66, z: 0.7, h: 1.2, startsTapped: true, move: 'hop', sound: 'bunny-hello', word: 'Brave!', say: 'name-brave' },
      ],
    },
  ],
};
