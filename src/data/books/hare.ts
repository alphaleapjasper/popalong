import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Aesop: keep going, and do not show off. */
export const hareBook: BookDef = {
  id: 'hare',
  title: 'The Tortoise and the Hare',
  titleLines: ['The Tortoise', 'and the Hare'],
  lesson: 'story',
  cover: 'cover-hare',
  ground: 'ground-hare',
  music: 'music-hare',
  titleVoice: 'title-hare',
  theme: { board: '#3f8f5b', letters: ['#ffd23f', '#ff7a59', '#fff6df', '#8fd8f2'], table: '#7cc47f' },
  spreads: [
    {
      text: 'Hare is fast. Tortoise is slow. Let us have a race! Go!',
      voice: 'hare-1',
      scenery: 'hare-1',
      mood: MOODS.meadowMorning,
      puppets: [
        { id: 'hare', art: 'hare-ready', name: 'Hare', x: -0.5, z: 0.5, h: 1.65, move: 'hop', sound: 'hare', word: 'I am fast!' },
        { id: 'tortoise', art: 'tortoise-ready', name: 'Tortoise', x: 0.14, z: 0.68, h: 1.05, move: 'wiggle', sound: 'tortoise', word: 'Hello!' },
        { id: 'robin', art: 'robin-flag', name: 'Robin with a flag', x: 0.68, z: 0.5, h: 1.15, move: 'hop', sound: 'whistle', word: 'Go!' },
      ],
    },
    {
      text: 'Zoom! Hare runs far ahead. Step, step, step, goes Tortoise.',
      voice: 'hare-2',
      scenery: 'hare-2',
      mood: MOODS.meadowNoon,
      puppets: [
        { id: 'hare', art: 'hare-run', name: 'Hare running', x: 0.42, z: 0.36, h: 1.35, move: 'drive', sound: 'zoom', word: 'Zoom!' },
        { id: 'tortoise', art: 'tortoise-walk', name: 'Tortoise walking', x: -0.4, z: 0.62, h: 1.05, move: 'plod', sound: 'steps', word: 'Step, step' },
        { id: 'hedgehog', art: 'hedgehog-cheer', name: 'Hedgehog cheering', x: 0.66, z: 0.84, h: 0.9, move: 'hop', sound: 'cheer', word: 'Hooray!' },
      ],
    },
    {
      text: 'Hare stops for a nap. Zzz. He is sure he will win.',
      voice: 'hare-3',
      scenery: 'hare-3',
      mood: MOODS.meadowAfternoon,
      puppets: [
        { id: 'hare', art: 'hare-nap', name: 'Hare asleep', x: 0.3, z: 0.5, h: 1.05, move: 'snuggle', sound: 'sun-snore', word: 'Zzz' },
        { id: 'ladybird', art: 'ladybird', name: 'Ladybird', x: -0.2, z: 0.82, h: 0.68, move: 'fly', sound: 'butterfly', word: 'Flutter!' },
        { id: 'mole', art: 'mole', name: 'Mole', x: -0.62, z: 0.56, h: 0.95, move: 'grow', sound: 'mole', word: 'Peekaboo!' },
      ],
    },
    {
      text: 'Step, step, step. Tortoise does not stop. Shhh! Past Hare he goes.',
      voice: 'hare-4',
      scenery: 'hare-4',
      mood: MOODS.meadowGolden,
      puppets: [
        { id: 'tortoise', art: 'tortoise-walk', name: 'Tortoise walking', x: -0.18, z: 0.72, h: 1.15, move: 'plod', sound: 'steps', word: 'Step, step' },
        { id: 'hare', art: 'hare-nap', name: 'Hare asleep', x: 0.42, z: 0.36, h: 1.0, move: 'snuggle', sound: 'sun-snore', word: 'Zzz' },
        { id: 'mole', art: 'mole', name: 'Mole', x: -0.68, z: 0.46, h: 0.95, move: 'grow', sound: 'mole', word: 'Shhh!' },
        { id: 'ladybird', art: 'ladybird', name: 'Ladybird', x: 0.7, z: 0.84, h: 0.62, flip: true, move: 'fly', sound: 'butterfly', word: 'Flutter!' },
      ],
    },
    {
      text: 'Tortoise wins the race! Slow and steady gets you there. Hooray!',
      voice: 'hare-5',
      scenery: 'hare-5',
      mood: MOODS.meadowGolden,
      moodAfter: MOODS.meadowNoon,
      puppets: [
        { id: 'tortoise', art: 'tortoise-win', name: 'Tortoise with the cup', x: 0, z: 0.5, h: 1.5, move: 'hop', sound: 'cheer', word: 'I did it!' },
        { id: 'hare', art: 'hare-late', name: 'Hare out of breath', x: -0.6, z: 0.46, h: 1.4, move: 'wiggle', sound: 'clap', word: 'Well done!' },
        { id: 'robin', art: 'robin-flag', name: 'Robin with a flag', x: 0.7, z: 0.5, h: 1.05, flip: true, move: 'hop', sound: 'whistle', word: 'The winner!' },
        { id: 'hedgehog', art: 'hedgehog-cheer', name: 'Hedgehog cheering', x: 0.4, z: 0.84, h: 0.88, move: 'hop', sound: 'cheer', word: 'Hooray!' },
        { id: 'balloons', art: 'party-balloons', name: 'Party balloons', x: 0.36, z: 0.1, h: 1.3, lift: 0.65, move: 'swim', sound: 'pop-balloon', word: 'Pop!' },
      ],
    },
  ],
};
