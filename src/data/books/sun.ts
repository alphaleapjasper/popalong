import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Animal sounds. Every page the farm gets louder and the sky gets lighter. */
export const sunBook: BookDef = {
  id: 'sun',
  title: 'Wake Up, Sun!',
  titleLines: ['Wake Up,', 'Sun!'],
  lesson: 'sounds',
  cover: 'cover-sun',
  music: 'music-sun',
  titleVoice: 'title-sun',
  theme: {
    board: '#f2a92b',
    letters: ['#d93a2b', '#fff4d6', '#2f6b4f', '#e8663c'],
    table: '#f5b83d',
  },
  spreads: [
    {
      text: 'Shhh. The farm is dark. The sun is still asleep.',
      voice: 'sun-1',
      scenery: 'sun-1',
      extras: ['egg'],
      mood: MOODS.farmNight,
      puppets: [
        { id: 'sun', art: 'sun-sleepy', name: 'Sleeping sun', x: 0.02, z: 0.1, h: 1.25, lift: 0.75, move: 'wiggle', sound: 'sun-snore', word: 'Zzz' },
        { id: 'cat', art: 'cat', name: 'Cat', x: -0.55, z: 0.66, h: 1.0, move: 'wiggle', sound: 'cat', word: 'Meow!' },
        { id: 'hen', art: 'hen', name: 'Hen', x: 0.52, z: 0.58, h: 0.95, move: 'hop', sound: 'hen', word: 'Cluck!' },
      ],
    },
    {
      text: 'Rooster tries. Cock-a-doodle-doo! But the sun just snores.',
      voice: 'sun-2',
      scenery: 'sun-2',
      mood: MOODS.farmBeforeDawn,
      puppets: [
        { id: 'sun', art: 'sun-sleepy', name: 'Sleeping sun', x: 0.5, z: 0.08, h: 1.2, lift: 0.8, move: 'wiggle', sound: 'sun-snore', word: 'Zzz' },
        { id: 'rooster', art: 'rooster', name: 'Rooster', x: -0.42, z: 0.5, h: 1.25, move: 'hop', sound: 'rooster', word: 'Cock-a-doodle-doo!' },
        { id: 'chick', art: 'chick', name: 'Chick', x: 0.16, z: 0.78, h: 0.72, move: 'hop', sound: 'chick', word: 'Cheep!' },
        { id: 'hen', art: 'hen', name: 'Hen', x: 0.62, z: 0.62, h: 0.95, flip: true, move: 'hop', sound: 'hen', word: 'Cluck!' },
      ],
    },
    {
      text: 'Cow tries. Moo, moo, moo! The sun rolls over.',
      voice: 'sun-3',
      scenery: 'sun-3',
      mood: MOODS.farmDawn,
      puppets: [
        { id: 'sun', art: 'sun-sleepy', name: 'Sleeping sun', x: -0.5, z: 0.08, h: 1.2, lift: 0.8, move: 'spin', sound: 'sun-snore', word: 'Zzz' },
        { id: 'cow', art: 'cow', name: 'Cow', x: 0.38, z: 0.42, h: 1.65, move: 'wiggle', sound: 'cow', word: 'Moo!' },
        { id: 'dog', art: 'dog', name: 'Dog', x: -0.6, z: 0.62, h: 1.0, move: 'hop', sound: 'dog', word: 'Woof!' },
        { id: 'duck', art: 'duck', name: 'Duck', x: -0.08, z: 0.8, h: 0.75, move: 'wiggle', sound: 'duck', word: 'Quack!' },
      ],
    },
    {
      text: 'Pig tries. Oink, oink, oink! The sun opens one eye.',
      voice: 'sun-4',
      scenery: 'sun-4',
      mood: MOODS.farmSunrise,
      puppets: [
        { id: 'sun', art: 'sun-peek', name: 'Sun with one eye open', x: 0.02, z: 0.08, h: 1.35, lift: 0.72, move: 'grow', sound: 'sun-yawn', word: 'Yawn!' },
        { id: 'pig', art: 'pig', name: 'Pig', x: 0.1, z: 0.72, h: 0.95, move: 'wiggle', sound: 'pig', word: 'Oink!' },
        { id: 'sheep', art: 'sheep', name: 'Sheep', x: -0.58, z: 0.5, h: 1.25, move: 'hop', sound: 'sheep', word: 'Baa!' },
        { id: 'horse', art: 'horse', name: 'Horse', x: 0.64, z: 0.4, h: 1.75, move: 'hop', sound: 'horse', word: 'Neigh!' },
      ],
    },
    {
      text: 'Now everybody, all together! Good morning, sun!',
      voice: 'sun-5',
      scenery: 'sun-5',
      mood: MOODS.farmSunrise,
      moodAfter: MOODS.farmMorning,
      puppets: [
        { id: 'sun', art: 'sun-awake', name: 'Happy sun', x: -0.33, z: 0.05, h: 1.72, lift: 1.0, move: 'wiggle', sound: 'sun-hello', word: 'Good morning!' },
        { id: 'rooster', art: 'rooster', name: 'Rooster', x: -0.72, z: 0.46, h: 1.25, move: 'hop', sound: 'rooster', word: 'Cock-a-doodle-doo!' },
        { id: 'cow', art: 'cow', name: 'Cow', x: 0.68, z: 0.4, h: 1.45, move: 'wiggle', sound: 'cow', word: 'Moo!' },
        { id: 'pig', art: 'pig', name: 'Pig', x: -0.24, z: 0.66, h: 0.95, move: 'wiggle', sound: 'pig', word: 'Oink!' },
        { id: 'sheep', art: 'sheep', name: 'Sheep', x: 0.24, z: 0.66, h: 1.08, flip: true, move: 'hop', sound: 'sheep', word: 'Baa!' },
        { id: 'duck', art: 'duck', name: 'Duck', x: 0.62, z: 0.86, h: 0.75, flip: true, move: 'wiggle', sound: 'duck', word: 'Quack!' },
      ],
    },
  ],
};
