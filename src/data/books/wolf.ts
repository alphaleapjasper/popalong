import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Aesop: tell the truth, so that people can believe you. Every sheep stays safe. */
export const wolfBook: BookDef = {
  id: 'wolf',
  title: 'The Boy Who Cried Wolf',
  titleLines: ['The Boy Who', 'Cried Wolf'],
  lesson: 'story',
  cover: 'cover-wolf',
  ground: 'ground-wolf',
  music: 'music-sun',
  titleVoice: 'title-wolf',
  theme: { board: '#2f6f9f', letters: ['#fff6df', '#ffd23f', '#ff8a5c', '#a8e08a'], table: '#8fbf6a' },
  spreads: [
    {
      text: 'A boy looks after the sheep. Baa! It is a quiet day.',
      voice: 'wolf-1',
      scenery: 'wolf-1',
      mood: MOODS.meadowMorning,
      puppets: [
        { id: 'boy', art: 'shepherd', name: 'Shepherd boy', x: -0.36, z: 0.48, h: 1.7, move: 'wiggle', sound: 'boy-yawn', word: 'So bored!' },
        { id: 'sheep', art: 'sheep', name: 'Sheep', x: 0.44, z: 0.46, h: 1.2, flip: true, move: 'hop', sound: 'sheep', word: 'Baa!' },
        { id: 'lamb', art: 'lamb', name: 'Lamb', x: 0.12, z: 0.82, h: 0.85, move: 'hop', sound: 'lamb', word: 'Maa!' },
      ],
    },
    {
      text: 'For fun, he shouts, Wolf! Wolf! Everyone comes running. There is no wolf.',
      voice: 'wolf-2',
      scenery: 'wolf-2',
      mood: MOODS.meadowNoon,
      puppets: [
        { id: 'boy', art: 'shepherd-shout', name: 'Shepherd boy shouting', x: -0.52, z: 0.46, h: 1.6, move: 'hop', sound: 'boy-laugh', word: 'Wolf! Wolf!' },
        { id: 'baker', art: 'baker', name: 'Baker', x: 0.18, z: 0.5, h: 1.55, move: 'wiggle', sound: 'baker', word: 'Where?' },
        { id: 'farmer', art: 'farmer', name: 'Farmer', x: 0.68, z: 0.42, h: 1.75, flip: true, move: 'wiggle', sound: 'farmer', word: 'What wolf?' },
        { id: 'dog', art: 'sheepdog', name: 'Sheepdog', x: -0.12, z: 0.86, h: 0.95, move: 'hop', sound: 'dog', word: 'Woof?' },
      ],
    },
    {
      text: 'He does it again. Wolf! Wolf! Now everyone is cross with him.',
      voice: 'wolf-3',
      scenery: 'wolf-3',
      mood: MOODS.meadowAfternoon,
      puppets: [
        { id: 'boy', art: 'shepherd-shout', name: 'Shepherd boy shouting', x: -0.56, z: 0.48, h: 1.6, move: 'hop', sound: 'boy-laugh', word: 'Wolf! Wolf!' },
        { id: 'baker', art: 'baker', name: 'Baker', x: 0.08, z: 0.56, h: 1.55, move: 'wiggle', sound: 'baker', word: 'Not funny!' },
        { id: 'farmer', art: 'farmer', name: 'Farmer', x: 0.6, z: 0.44, h: 1.75, flip: true, move: 'wiggle', sound: 'farmer', word: 'Not again!' },
      ],
    },
    {
      text: 'Then a real wolf comes! Wolf! Wolf! But nobody believes the boy.',
      voice: 'wolf-4',
      scenery: 'wolf-4',
      mood: MOODS.forestTwilight,
      puppets: [
        { id: 'wolf', art: 'wolf', name: 'Wolf', x: 0.52, z: 0.34, h: 1.5, move: 'wiggle', sound: 'wolf', word: 'Awoo!' },
        { id: 'boy', art: 'shepherd-scared', name: 'Frightened shepherd boy', x: -0.24, z: 0.52, h: 1.6, move: 'hop', sound: 'boy-help', word: 'Help!' },
        { id: 'sheep', art: 'sheep', name: 'Sheep', x: -0.68, z: 0.66, h: 1.05, move: 'wiggle', sound: 'sheep', word: 'Baa!' },
      ],
    },
    {
      text: 'The sheep are safe. The boy says sorry. Always tell the truth.',
      voice: 'wolf-5',
      scenery: 'wolf-5',
      mood: MOODS.meadowGolden,
      puppets: [
        { id: 'boy', art: 'shepherd-sorry', name: 'Shepherd boy saying sorry', x: -0.04, z: 0.5, h: 1.6, move: 'wiggle', sound: 'aww', word: 'I am sorry.' },
        { id: 'baker', art: 'baker', name: 'Baker', x: 0.54, z: 0.42, h: 1.5, flip: true, move: 'wiggle', sound: 'aww', word: 'Thank you.' },
        { id: 'sheep', art: 'sheep', name: 'Sheep', x: -0.62, z: 0.48, h: 1.15, move: 'hop', sound: 'sheep', word: 'Baa!' },
        { id: 'lamb', art: 'lamb', name: 'Lamb', x: 0.36, z: 0.84, h: 0.82, flip: true, move: 'hop', sound: 'lamb', word: 'Maa!' },
      ],
    },
  ],
};
