import { MOODS } from '../moods';
import type { BookDef, PuppetDef } from '../types';

type Spot = readonly [x: number, z: number, lift?: number, flip?: boolean];

/** A row of the same creature to count, in left-to-right reading order. */
const crowd = (base: Omit<PuppetDef, 'id' | 'x' | 'z' | 'counts'>, spots: readonly Spot[]): PuppetDef[] =>
  spots.map(([x, z, lift, flip], index) => ({
    ...base,
    id: `${base.art}-${index + 1}`,
    x,
    z,
    counts: true,
    ...(lift === undefined ? {} : { lift }),
    ...(flip === undefined ? {} : { flip }),
  }));

/** Counting one to five. Tapped creatures are counted aloud in the order they are found. */
export const seaBook: BookDef = {
  id: 'sea',
  title: 'One, Two, Splash!',
  titleLines: ['One, Two,', 'Splash!'],
  lesson: 'counting',
  cover: 'cover-sea',
  music: 'music-sea',
  titleVoice: 'title-sea',
  theme: {
    board: '#1f9fb5',
    letters: ['#fff6df', '#ffd23f', '#ff7a59', '#fff6df'],
    table: '#2f9dbf',
  },
  spreads: [
    {
      text: 'One big whale comes up for air. Whoosh!',
      voice: 'sea-1',
      scenery: 'sea-1',
      extras: ['pearl'],
      mood: MOODS.seaSurface,
      puppets: [
        ...crowd({ art: 'whale', name: 'Whale', h: 1.95, move: 'swim', sound: 'whale', word: 'Whoosh!' }, [[-0.04, 0.02]]),
        { id: 'starfish', art: 'starfish', name: 'Starfish', x: -0.72, z: 0.86, h: 0.65, move: 'spin', sound: 'starfish', word: 'Twinkle!' },
        { id: 'clam', art: 'clam', name: 'Clam', x: 0.76, z: 0.86, h: 0.58, move: 'grow', sound: 'clam', word: 'Pop!' },
      ],
    },
    {
      text: 'Two green turtles paddle by. Flip, flap, flip!',
      voice: 'sea-2',
      scenery: 'sea-2',
      mood: MOODS.seaShallow,
      puppets: [
        ...crowd({ art: 'turtle', name: 'Turtle', h: 0.75, move: 'swim', sound: 'turtle', word: 'Flip, flap!' }, [
          [-0.45, 0.32, 0.75],
          [0.4, 0.58, 0.18, true],
        ]),
        { id: 'seahorse', art: 'seahorse', name: 'Seahorse', x: -0.1, z: 0.8, h: 1.05, move: 'hop', sound: 'seahorse', word: 'Boing!' },
      ],
    },
    {
      text: 'Three red crabs dance on the sand. Click, clack, click!',
      voice: 'sea-3',
      scenery: 'sea-3',
      mood: MOODS.seaSand,
      puppets: [
        ...crowd({ art: 'crab', name: 'Crab', h: 0.6, move: 'wiggle', sound: 'crab', word: 'Click, clack!' }, [
          [-0.62, 0.52],
          [-0.12, 0.8],
          [0.42, 0.78],
        ]),
        { id: 'chest', art: 'chest', name: 'Treasure chest', x: 0.52, z: 0.36, h: 1.3, move: 'grow', sound: 'chest', word: 'Treasure!' },
      ],
    },
    {
      text: 'Four pink jellyfish glow in the deep. Wibble, wobble!',
      voice: 'sea-4',
      scenery: 'sea-4',
      mood: MOODS.seaDeep,
      puppets: [
        ...crowd({ art: 'jellyfish', name: 'Jellyfish', h: 1.1, move: 'swim', sound: 'jellyfish', word: 'Wibble!' }, [
          [-0.7, 0.3, 0.7],
          [-0.26, 0.46, 0.35],
          [0.28, 0.24, 0.95],
          [0.7, 0.42, 0.45],
        ]),
        { id: 'octopus', art: 'octopus', name: 'Octopus', x: 0.12, z: 0.78, h: 1.15, move: 'wiggle', sound: 'octopus', word: 'Peekaboo!' },
      ],
    },
    {
      text: 'Five little fish jump up high. One, two, splash!',
      voice: 'sea-5',
      scenery: 'sea-5',
      extras: ['hoop'],
      mood: MOODS.seaLeap,
      puppets: [
        ...crowd({ art: 'fish', name: 'Fish', h: 0.78, move: 'hop', sound: 'fish', word: 'Splash!' }, [
          [-0.74, 0.62, 0.2],
          [-0.42, 0.4, 0.72],
          [-0.02, 0.6, 0.3],
          [0.32, 0.8, 0.05],
          [0.76, 0.72, 0.22],
        ]),
        { id: 'dolphin', art: 'dolphin', name: 'Dolphin', x: 0.42, z: 0.2, h: 1.35, lift: 0.6, move: 'swim', sound: 'dolphin', word: 'Eee-eee!' },
        { id: 'pufferfish', art: 'pufferfish', name: 'Pufferfish', x: -0.36, z: 0.88, h: 0.5, move: 'grow', sound: 'pufferfish', word: 'Puff!' },
      ],
    },
  ],
};
