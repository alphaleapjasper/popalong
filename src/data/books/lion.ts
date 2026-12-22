import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Aesop: be kind, because even the smallest friend can help. */
export const lionBook: BookDef = {
  id: 'lion',
  title: 'The Lion and the Mouse',
  titleLines: ['The Lion', 'and the Mouse'],
  lesson: 'story',
  cover: 'cover-lion',
  ground: 'ground-lion',
  music: 'music-coco',
  titleVoice: 'title-lion',
  theme: { board: '#d9742b', letters: ['#fff6df', '#ffd23f', '#d93a2b', '#fff6df'], table: '#f0a94a' },
  spreads: [
    {
      text: 'Big Lion is fast asleep. Little Mouse runs over his nose!',
      voice: 'lion-1',
      scenery: 'lion-1',
      mood: MOODS.savannahMorning,
      puppets: [
        { id: 'lion', art: 'lion-sleep', name: 'Sleeping lion', x: 0.1, z: 0.4, h: 1.5, move: 'snuggle', sound: 'sun-snore', word: 'Zzz' },
        { id: 'mouse', art: 'mouse-run', name: 'Mouse running', x: -0.42, z: 0.76, h: 0.78, move: 'drive', sound: 'mouse', word: 'Squeak!' },
        { id: 'meerkat', art: 'meerkat', name: 'Meerkat', x: 0.72, z: 0.62, h: 1.15, move: 'hop', sound: 'meerkat', word: 'Uh oh!' },
      ],
    },
    {
      text: 'Roar! Please let me go, says Mouse. One day I will help you.',
      voice: 'lion-2',
      scenery: 'lion-2',
      mood: MOODS.savannahNoon,
      puppets: [
        { id: 'lion', art: 'lion-roar', name: 'Roaring lion', x: 0.3, z: 0.4, h: 1.9, move: 'grow', sound: 'lion', word: 'ROAR!' },
        { id: 'mouse', art: 'mouse-plead', name: 'Mouse asking nicely', x: -0.34, z: 0.7, h: 0.85, move: 'hop', sound: 'mouse', word: 'Please!' },
        { id: 'meerkat', art: 'meerkat', name: 'Meerkat', x: -0.72, z: 0.46, h: 1.1, move: 'hop', sound: 'meerkat', word: 'Eek!' },
      ],
    },
    {
      text: 'Lion laughs, and he lets Mouse go. Bye-bye, little Mouse!',
      voice: 'lion-3',
      scenery: 'lion-3',
      mood: MOODS.savannahNoon,
      puppets: [
        { id: 'lion', art: 'lion-laugh', name: 'Laughing lion', x: -0.32, z: 0.42, h: 1.8, move: 'wiggle', sound: 'lion-laugh', word: 'Ha ha ha!' },
        { id: 'mouse', art: 'mouse-run', name: 'Mouse running', x: 0.34, z: 0.7, h: 0.8, move: 'drive', sound: 'mouse', word: 'Thank you!' },
        { id: 'meerkat', art: 'meerkat', name: 'Meerkat', x: 0.72, z: 0.42, h: 1.1, flip: true, move: 'hop', sound: 'meerkat', word: 'Phew!' },
      ],
    },
    {
      text: 'Oh no! Lion is stuck in a net. Who can help him?',
      voice: 'lion-4',
      scenery: 'lion-4',
      mood: MOODS.jungleRiver,
      puppets: [
        { id: 'lion', art: 'lion-net', name: 'Lion in a net', x: 0.22, z: 0.42, h: 1.65, move: 'wiggle', sound: 'lion-sad', word: 'Help!' },
        { id: 'mouse', art: 'mouse-nibble', name: 'Mouse nibbling the rope', x: -0.36, z: 0.72, h: 0.95, move: 'wiggle', sound: 'nibble', word: 'Nibble, snap!' },
        { id: 'meerkat', art: 'meerkat', name: 'Meerkat', x: -0.72, z: 0.44, h: 1.1, move: 'hop', sound: 'meerkat', word: 'Hurry!' },
      ],
    },
    {
      text: 'Nibble, nibble, snap! Lion is free. Little friends can be great friends.',
      voice: 'lion-5',
      scenery: 'lion-5',
      mood: MOODS.savannahSunset,
      puppets: [
        { id: 'friends', art: 'lion-friends', name: 'Lion and Mouse together', x: 0, z: 0.48, h: 1.95, move: 'hop', sound: 'lion', word: 'Best friends!' },
        { id: 'meerkat', art: 'meerkat', name: 'Meerkat', x: -0.66, z: 0.56, h: 1.1, move: 'hop', sound: 'cheer', word: 'Hooray!' },
        { id: 'butterfly', art: 'butterfly', name: 'Orange butterfly', x: 0.6, z: 0.34, h: 0.75, lift: 1.0, move: 'fly', sound: 'butterfly', word: 'Flutter!' },
        { id: 'bird', art: 'bluebird', name: 'Blue bird', x: 0.62, z: 0.78, h: 0.8, flip: true, move: 'hop', sound: 'bluebird', word: 'Tweet!' },
      ],
    },
  ],
};
