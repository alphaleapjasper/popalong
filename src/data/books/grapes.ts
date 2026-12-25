import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Aesop, with a kinder ending: it is fine to want something, and fine to ask for help. */
export const grapesBook: BookDef = {
  id: 'grapes',
  title: 'The Fox and the Grapes',
  titleLines: ['The Fox', 'and the Grapes'],
  lesson: 'story',
  cover: 'cover-grapes',
  music: 'music-hare',
  titleVoice: 'title-grapes',
  theme: { board: '#7b4fa8', letters: ['#ffd23f', '#ff9a4d', '#fff6df', '#a8e08a'], table: '#b59ad8' },
  spreads: [
    {
      text: 'Fox is hungry. High up on a vine, he sees purple grapes.',
      voice: 'grapes-1',
      scenery: 'grapes-1',
      mood: MOODS.meadowMorning,
      puppets: [
        { id: 'fox', art: 'fox-hungry', name: 'Hungry fox', x: -0.34, z: 0.58, h: 1.35, move: 'wiggle', sound: 'tummy', word: 'Yum!' },
        { id: 'grapes', art: 'grape-bunch', perch: 'vine-stand', name: 'Bunch of grapes', x: 0.36, z: 0.06, h: 0.8, lift: 1.3, glued: true, move: 'swing', sound: 'grapes', word: 'Grapes!' },
        { id: 'bee', art: 'bee', name: 'Bee', x: 0.62, z: 0.6, h: 0.4, lift: 0.5, move: 'fly', sound: 'bee', word: 'Bzzz!' },
      ],
    },
    {
      text: 'Fox jumps up high. Hup! The grapes are out of reach.',
      voice: 'grapes-2',
      scenery: 'grapes-2',
      extras: ['grape'],
      mood: MOODS.meadowNoon,
      puppets: [
        { id: 'fox', art: 'fox-jump', name: 'Fox jumping', x: -0.06, z: 0.56, h: 1.55, move: 'hop', sound: 'jump', word: 'Hup!' },
        { id: 'grapes', art: 'grape-bunch', perch: 'vine-stand', name: 'Bunch of grapes', x: 0.1, z: 0.06, h: 0.8, lift: 1.45, glued: true, move: 'swing', sound: 'grapes', word: 'Too high!' },
        { id: 'crow', art: 'crow', name: 'Crow', x: 0.66, z: 0.56, h: 0.85, flip: true, move: 'hop', sound: 'crow', word: 'Caw, caw!' },
      ],
    },
    {
      text: 'Fox runs and jumps. Boing! Oh no, down he goes. Bump!',
      voice: 'grapes-3',
      scenery: 'grapes-3',
      extras: ['grape'],
      mood: MOODS.meadowAfternoon,
      puppets: [
        { id: 'fox', art: 'fox-fall', name: 'Fox falling down', x: -0.24, z: 0.62, h: 0.85, move: 'hop', sound: 'bump', word: 'Bump!' },
        { id: 'grapes', art: 'grape-bunch', perch: 'vine-stand', name: 'Bunch of grapes', x: 0.3, z: 0.06, h: 0.8, lift: 1.4, glued: true, move: 'swing', sound: 'grapes', word: 'Missed!' },
        { id: 'crow', art: 'crow', name: 'Crow', x: 0.64, z: 0.54, h: 0.85, flip: true, move: 'hop', sound: 'crow', word: 'Ha ha!' },
      ],
    },
    {
      text: 'Fox is cross. Those grapes are sour! I never wanted them anyway.',
      voice: 'grapes-4',
      scenery: 'grapes-4',
      mood: MOODS.meadowGrey,
      puppets: [
        { id: 'fox', art: 'fox-cross', name: 'Cross fox', x: -0.22, z: 0.6, h: 1.15, move: 'wiggle', sound: 'hmph', word: 'Hmph!' },
        { id: 'grapes', art: 'grape-bunch', perch: 'vine-stand', name: 'Bunch of grapes', x: 0.36, z: 0.06, h: 0.8, lift: 1.4, glued: true, move: 'swing', sound: 'grapes', word: 'Sour?' },
        { id: 'crow', art: 'crow', name: 'Crow', x: 0.64, z: 0.56, h: 0.85, flip: true, move: 'wiggle', sound: 'crow', word: 'Really?' },
      ],
    },
    {
      text: 'But the grapes were sweet! Next time, Fox, ask a friend to help.',
      voice: 'grapes-5',
      scenery: 'grapes-5',
      extras: ['grape'],
      mood: MOODS.meadowGolden,
      puppets: [
        { id: 'squirrel', art: 'squirrel-helper', name: 'Squirrel with grapes', x: 0.36, z: 0.1, h: 0.95, lift: 1.15, glued: true, move: 'wiggle', sound: 'squirrel', word: 'Here you are!' },
        { id: 'fox', art: 'fox-happy', name: 'Happy fox', x: -0.1, z: 0.6, h: 1.35, move: 'hop', sound: 'munch', word: 'So sweet!' },
        { id: 'crow', art: 'crow', name: 'Crow', x: -0.66, z: 0.56, h: 0.85, move: 'hop', sound: 'crow', word: 'Share?' },
        { id: 'bee', art: 'bee', name: 'Bee', x: 0.66, z: 0.68, h: 0.4, lift: 0.4, flip: true, move: 'fly', sound: 'bee', word: 'Bzzz!' },
      ],
    },
  ],
};
