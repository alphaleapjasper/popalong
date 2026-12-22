import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Counting down from five, and what is out in space. */
export const spaceBook: BookDef = {
  id: 'space',
  title: 'Zoom to the Moon!',
  titleLines: ['Zoom to', 'the Moon!'],
  lesson: 'countdown',
  cover: 'cover-space',
  ground: 'ground-space',
  music: 'music-space',
  titleVoice: 'title-space',
  theme: { board: '#3a2f86', letters: ['#ffd23f', '#fff6df', '#ff8a5c', '#8fd8f2'], table: '#5a4fb5' },
  spreads: [
    {
      text: 'Astronaut Pip puts on a space suit. Helmet on! Ready?',
      voice: 'space-1',
      scenery: 'space-1',
      mood: MOODS.launchDawn,
      puppets: [
        { id: 'pip', art: 'astronaut', name: 'Astronaut Pip', x: -0.34, z: 0.56, h: 1.6, stays: true, move: 'hop', sound: 'helmet', word: 'Ready!', say: 'name-astronaut' },
        { id: 'rocket', art: 'rocket', name: 'Rocket', x: 0.36, z: 0.34, h: 2.05, move: 'wiggle', sound: 'rumble', word: 'Rumble!', say: 'name-rocket' },
        { id: 'robot', art: 'robot', name: 'Robot', x: 0.72, z: 0.78, h: 0.95, move: 'wiggle', sound: 'robot', word: 'Beep boop!', say: 'name-robot' },
      ],
    },
    {
      text: 'Count down with me! Five, four, three, two, one. Blast off!',
      voice: 'space-2',
      scenery: 'space-2',
      mood: MOODS.launchCount,
      puppets: [
        { id: 'light-1', art: 'count-light', name: 'Countdown light', x: -0.76, z: 0.66, h: 0.8, stays: true, move: 'grow', sound: 'tap-light', word: 'Ding!', counts: true },
        { id: 'light-2', art: 'count-light', name: 'Countdown light', x: -0.4, z: 0.8, h: 0.8, stays: true, move: 'grow', sound: 'tap-light', word: 'Ding!', counts: true },
        { id: 'light-3', art: 'count-light', name: 'Countdown light', x: 0, z: 0.86, h: 0.8, stays: true, move: 'grow', sound: 'tap-light', word: 'Ding!', counts: true },
        { id: 'light-4', art: 'count-light', name: 'Countdown light', x: 0.4, z: 0.8, h: 0.8, stays: true, move: 'grow', sound: 'tap-light', word: 'Ding!', counts: true },
        { id: 'light-5', art: 'count-light', name: 'Countdown light', x: 0.76, z: 0.66, h: 0.8, stays: true, move: 'grow', sound: 'tap-light', word: 'Ding!', counts: true },
        { id: 'rocket', art: 'rocket', name: 'Rocket', x: 0, z: 0.3, h: 2.15, move: 'launch', sound: 'launch', word: 'Blast off!', say: 'name-blastoff' },
      ],
    },
    {
      text: 'Up, up, up! The Earth looks small and blue.',
      voice: 'space-3',
      scenery: 'space-3',
      mood: MOODS.spaceBlue,
      puppets: [
        { id: 'rocket', art: 'rocket-fly', name: 'Rocket flying', x: -0.34, z: 0.34, h: 1.45, lift: 0.5, move: 'fly', sound: 'rocket-fly', word: 'Zoom!', say: 'name-rocket' },
        { id: 'earth', art: 'earth', name: 'Planet Earth', x: 0.46, z: 0.1, h: 1.35, lift: 0.85, move: 'spin', sound: 'planet', word: 'Hello, Earth!', say: 'name-earth' },
        { id: 'satellite', art: 'satellite', name: 'Satellite', x: 0.34, z: 0.72, h: 0.9, lift: 0.35, move: 'swim', sound: 'robot', word: 'Beep, beep!', say: 'name-satellite' },
      ],
    },
    {
      text: 'Boing, boing! On the Moon, everybody bounces.',
      voice: 'space-4',
      scenery: 'space-4',
      mood: MOODS.moonGrey,
      puppets: [
        { id: 'pip', art: 'astronaut-bounce', name: 'Astronaut Pip bouncing', x: -0.2, z: 0.52, h: 1.5, move: 'moonhop', sound: 'seahorse', word: 'Boing!', say: 'name-astronaut' },
        { id: 'buggy', art: 'moon-buggy', name: 'Moon buggy', x: 0.48, z: 0.46, h: 1.15, move: 'drive', sound: 'buggy', word: 'Vroom!', say: 'name-buggy' },
        { id: 'alien', art: 'alien', name: 'Friendly alien', x: -0.66, z: 0.76, h: 0.9, move: 'grow', sound: 'alien', word: 'Hello!', say: 'name-alien' },
      ],
    },
    {
      text: 'Hello, Saturn! Hello, Mars! Goodnight, stars. Time to fly home.',
      voice: 'space-5',
      scenery: 'space-5',
      mood: MOODS.nebula,
      puppets: [
        { id: 'saturn', art: 'saturn', name: 'Saturn', x: -0.46, z: 0.1, h: 1.25, lift: 0.9, move: 'swim', sound: 'planet', word: 'Hello!', say: 'name-saturn' },
        { id: 'mars', art: 'mars', name: 'Mars', x: 0.5, z: 0.14, h: 1.0, lift: 1.05, move: 'swim', sound: 'planet', word: 'Hello!', say: 'name-mars' },
        { id: 'rocket', art: 'rocket-fly', name: 'Rocket flying home', x: 0.02, z: 0.62, h: 1.35, lift: 0.35, move: 'fly', sound: 'rocket-fly', word: 'Zoom!', say: 'name-rocket' },
        { id: 'alien', art: 'alien', name: 'Friendly alien', x: 0.7, z: 0.78, h: 0.85, move: 'grow', sound: 'alien', word: 'Bye-bye!', say: 'name-alien' },
      ],
    },
  ],
};
