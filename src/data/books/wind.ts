import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Aesop: being gentle works better than being forceful. */
export const windBook: BookDef = {
  id: 'wind',
  title: 'The North Wind and the Sun',
  titleLines: ['The North Wind', 'and the Sun'],
  lesson: 'story',
  cover: 'cover-wind',
  ground: 'ground-wind',
  music: 'music-sea',
  titleVoice: 'title-wind',
  theme: { board: '#3f78b5', letters: ['#ffd23f', '#fff6df', '#ff9a4d', '#fff6df'], table: '#8fc4e8' },
  spreads: [
    {
      text: 'I am the strongest, says Wind. Let us see, says Sun.',
      voice: 'wind-1',
      scenery: 'wind-1',
      mood: MOODS.townMorning,
      puppets: [
        { id: 'wind', art: 'wind', name: 'North Wind', x: 0.5, z: 0.06, h: 1.35, lift: 1.05, move: 'grow', sound: 'wind', word: 'Whoosh!' },
        { id: 'sun', art: 'sun-awake', name: 'Sun', x: -0.5, z: 0.06, h: 1.35, lift: 1.05, move: 'wiggle', sound: 'sun-hello', word: 'Hello!' },
        { id: 'man', art: 'traveller', name: 'Man in a coat', x: 0, z: 0.62, h: 1.55, move: 'plod', sound: 'steps', word: 'La la la' },
      ],
    },
    {
      text: 'Who can take off his coat? Wind blows first. Whoosh!',
      voice: 'wind-2',
      scenery: 'wind-2',
      mood: MOODS.windy,
      puppets: [
        { id: 'wind', art: 'wind', name: 'North Wind', x: 0.52, z: 0.06, h: 1.45, lift: 1.0, move: 'grow', sound: 'wind', word: 'Whoosh!' },
        { id: 'man', art: 'traveller-cold', name: 'Man feeling cold', x: -0.18, z: 0.58, h: 1.55, move: 'wiggle', sound: 'brr', word: 'Brrr!' },
        { id: 'hat', art: 'hat', name: 'Hat', x: -0.66, z: 0.72, h: 0.72, move: 'fly', sound: 'whoosh', word: 'My hat!' },
      ],
    },
    {
      text: 'The harder Wind blows, the tighter he holds his coat. Brrr!',
      voice: 'wind-3',
      scenery: 'wind-3',
      mood: MOODS.stormy,
      puppets: [
        { id: 'wind', art: 'wind-puff', name: 'Tired North Wind', x: 0.48, z: 0.06, h: 1.6, lift: 0.9, move: 'grow', sound: 'wind-big', word: 'WHOOSH!' },
        { id: 'man', art: 'traveller-cold', name: 'Man holding his coat', x: -0.28, z: 0.58, h: 1.55, move: 'wiggle', sound: 'brr', word: 'Brrr!' },
        { id: 'hat', art: 'hat', name: 'Hat', x: 0.36, z: 0.8, h: 0.72, move: 'spin', sound: 'whoosh', word: 'Tumble!' },
      ],
    },
    {
      text: 'Now Sun smiles. Warm, warmer, warmest. Off comes the coat!',
      voice: 'wind-4',
      scenery: 'wind-4',
      mood: MOODS.townMorning,
      moodAfter: MOODS.farmMorning,
      puppets: [
        { id: 'sun', art: 'sun-awake', name: 'Warm sun', x: -0.4, z: 0.06, h: 1.7, lift: 0.95, move: 'wiggle', sound: 'sun-hello', word: 'Warmer!' },
        { id: 'man', art: 'traveller-warm', name: 'Man taking off his coat', x: 0.18, z: 0.56, h: 1.55, stays: true, move: 'wiggle', sound: 'aah', word: 'Aah, lovely!' },
        { id: 'tulip', art: 'flower-bud', name: 'Tulip', x: 0.7, z: 0.72, h: 0.95, stays: true, move: 'grow', sound: 'sparkle', word: 'Hello, sun!' },
      ],
    },
    {
      text: 'Being kind and gentle works better than huffing and puffing.',
      voice: 'wind-5',
      scenery: 'wind-5',
      mood: MOODS.farmMorning,
      puppets: [
        { id: 'wind', art: 'wind-friend', name: 'Gentle North Wind', x: 0.54, z: 0.06, h: 1.25, lift: 1.1, move: 'swim', sound: 'breeze', word: 'Whooo' },
        { id: 'sun', art: 'sun-awake', name: 'Sun', x: -0.56, z: 0.06, h: 1.3, lift: 1.1, move: 'wiggle', sound: 'sun-hello', word: 'Well done!' },
        { id: 'kite', art: 'kite', name: 'Kite', x: 0, z: 0.3, h: 1.15, lift: 0.95, move: 'fly', sound: 'whoosh', word: 'Wheee!' },
        { id: 'man', art: 'traveller-warm', name: 'Happy man', x: -0.12, z: 0.74, h: 1.35, startsTapped: true, move: 'hop', sound: 'aah', word: 'Thank you!' },
      ],
    },
  ],
};
