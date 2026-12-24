import { MOODS } from '../moods';
import type { BookDef, PuppetDef } from '../types';

type Sleeper = Omit<PuppetDef, 'move' | 'stays'>;

/** Tapped animals nod off and stay asleep. */
const sleeper = (def: Sleeper): PuppetDef => ({ ...def, move: 'snuggle', stays: true });

/** Bedtime. The forest gets darker and quieter as each animal is tucked in. */
export const nightBook: BookDef = {
  id: 'night',
  title: 'Sleepy Little Forest',
  titleLines: ['Sleepy', 'Little Forest'],
  lesson: 'bedtime',
  cover: 'cover-night',
  music: 'music-night',
  titleVoice: 'title-night',
  theme: {
    board: '#34407f',
    letters: ['#ffe08a', '#fff6df', '#c7b6f2', '#ffe08a'],
    table: '#54508f',
  },
  spreads: [
    {
      text: 'The moon is up. The stars are bright. Little owl says goodnight.',
      voice: 'night-1',
      scenery: 'night-1',
      mood: MOODS.forestDusk,
      moodAfter: MOODS.forestTwilight,
      puppets: [
        { id: 'moon', art: 'moon', name: 'Moon', x: 0.55, z: 0.03, h: 1.15, lift: 1.2, move: 'wiggle', sound: 'moon', word: 'Hello!' },
        sleeper({ id: 'owl', art: 'owl', name: 'Owl', x: -0.42, z: 0.44, h: 1.45, sound: 'owl', word: 'Hoo-hoo' }),
        sleeper({ id: 'fox', art: 'fox', name: 'Fox', x: 0.4, z: 0.72, h: 1.15, sound: 'fox', word: 'Night night' }),
      ],
    },
    {
      text: 'Goodnight, bunny. Goodnight, mouse. Snuggle in your cosy house.',
      voice: 'night-2',
      scenery: 'night-2',
      extras: ['quilt'],
      mood: MOODS.forestTwilight,
      moodAfter: MOODS.forestEvening,
      puppets: [
        sleeper({ id: 'rabbit', art: 'rabbit', name: 'Bunny', x: -0.52, z: 0.52, h: 1.35, sound: 'rabbit', word: 'Night night' }),
        sleeper({ id: 'mouse', art: 'mouse', name: 'Mouse', x: 0.04, z: 0.8, h: 0.85, sound: 'mouse', word: 'Squeak' }),
        sleeper({ id: 'hedgehog', art: 'hedgehog', name: 'Hedgehog', x: 0.58, z: 0.6, h: 1.05, sound: 'hedgehog', word: 'Snuffle' }),
      ],
    },
    {
      text: 'Goodnight, bear. One big yawn! Sleep until the early dawn.',
      voice: 'night-3',
      scenery: 'night-3',
      extras: ['quilt'],
      mood: MOODS.forestEvening,
      moodAfter: MOODS.forestNight,
      puppets: [
        sleeper({ id: 'bear', art: 'bear', name: 'Bear', x: -0.3, z: 0.42, h: 1.8, sound: 'bear', word: 'Yaaawn' }),
        sleeper({ id: 'raccoon', art: 'raccoon', name: 'Raccoon', x: 0.54, z: 0.52, h: 1.2, sound: 'raccoon', word: 'Night night' }),
        sleeper({ id: 'squirrel', art: 'squirrel', name: 'Squirrel', x: 0.2, z: 0.82, h: 0.95, sound: 'squirrel', word: 'Snooze' }),
      ],
    },
    {
      text: 'Goodnight, frog, and goodnight, snail. Goodnight, deer with the fluffy tail.',
      voice: 'night-4',
      scenery: 'night-4',
      mood: MOODS.forestNight,
      moodAfter: MOODS.forestDeepNight,
      puppets: [
        sleeper({ id: 'frog', art: 'frog-sleepy', name: 'Frog', x: -0.56, z: 0.72, h: 0.95, sound: 'frog-soft', word: 'Ribbit' }),
        sleeper({ id: 'snail', art: 'snail', name: 'Snail', x: 0.02, z: 0.84, h: 0.8, sound: 'snail', word: 'Shhh' }),
        sleeper({ id: 'deer', art: 'deer', name: 'Deer', x: 0.42, z: 0.42, h: 1.75, sound: 'deer', word: 'Night night' }),
      ],
    },
    {
      text: 'Now the forest is quiet and deep. Shhh. Everyone is fast asleep.',
      voice: 'night-5',
      scenery: 'night-5',
      mood: MOODS.forestDeepNight,
      puppets: [
        { id: 'moon', art: 'moon', name: 'Sleeping moon', x: 0.46, z: 0.03, h: 1.22, lift: 1.06, startsTapped: true, move: 'wiggle', sound: 'moon', word: 'Shhh' },
        { id: 'owl', art: 'owl', name: 'Sleeping owl', x: -0.7, z: 0.3, h: 1.2, startsTapped: true, stays: true, move: 'snuggle', sound: 'chime-1', word: 'Zzz' },
        { id: 'bear', art: 'bear', name: 'Sleeping bear', x: -0.18, z: 0.5, h: 1.45, startsTapped: true, stays: true, move: 'snuggle', sound: 'chime-2', word: 'Zzz' },
        { id: 'rabbit', art: 'rabbit', name: 'Sleeping bunny', x: 0.36, z: 0.66, h: 1.0, startsTapped: true, stays: true, move: 'snuggle', sound: 'chime-3', word: 'Zzz' },
        { id: 'fox', art: 'fox', name: 'Sleeping fox', x: 0.74, z: 0.54, h: 1.0, startsTapped: true, stays: true, move: 'snuggle', sound: 'chime-4', word: 'Zzz' },
        { id: 'mouse', art: 'mouse', name: 'Sleeping mouse', x: -0.56, z: 0.84, h: 0.7, startsTapped: true, stays: true, move: 'snuggle', sound: 'chime-5', word: 'Zzz' },
      ],
    },
  ],
};
