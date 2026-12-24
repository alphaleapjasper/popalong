import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** What every part of a fire engine is for. */
export const fireBook: BookDef = {
  id: 'fire',
  title: 'How a Fire Engine Works',
  titleLines: ['How a Fire', 'Engine Works'],
  lesson: 'finding-out',
  cover: 'cover-fire',
  music: 'music-bus',
  titleVoice: 'title-fire',
  theme: { board: '#c93424', letters: ['#ffd23f', '#fff6df', '#8fd8f2', '#ffd23f'], table: '#f5c13d' },
  spreads: [
    {
      text: 'Ring, ring! Fire! The firefighters slide down the pole.',
      voice: 'fire-1',
      scenery: 'fire-1',
      mood: MOODS.townHurry,
      puppets: [
        { id: 'pole', art: 'firefighter-slide', perch: 'fire-pole', name: 'Firefighter on the pole', x: -0.3, z: 0.42, h: 1.6, lift: 0.4, glued: true, move: 'slide', sound: 'slide', word: 'Whee!', say: 'name-pole' },
        { id: 'bell', art: 'alarm-bell', perch: 'bell-post', name: 'Alarm bell', x: 0.3, z: 0.3, h: 0.5, lift: 1.05, glued: true, move: 'wiggle', sound: 'alarm', word: 'Ring, ring!', say: 'name-bell' },
        { id: 'boots', art: 'helmet-boots', name: 'Helmet and boots', x: 0.56, z: 0.68, h: 0.55, move: 'hop', sound: 'boots', word: 'Quick, quick!', say: 'name-boots' },
      ],
    },
    {
      text: 'In they jump. Nee-naw! The siren says, make way!',
      voice: 'fire-2',
      scenery: 'fire-2',
      mood: MOODS.townMorning,
      puppets: [
        { id: 'engine', art: 'fire-engine', name: 'Fire engine', x: 0, z: 0.5, h: 1.4, move: 'drive', sound: 'fire-engine', word: 'Nee-naw!', say: 'name-engine' },
        { id: 'siren', art: 'siren', name: 'Siren', x: 0.7, z: 0.84, h: 0.5, move: 'grow', sound: 'siren', word: 'Make way!', say: 'name-siren' },
        { id: 'dog', art: 'dalmatian', name: 'Dalmatian puppy', x: -0.66, z: 0.8, h: 0.62, move: 'hop', sound: 'dog', word: 'Woof!' },
      ],
    },
    {
      text: 'The big tank is full of water. The pump pushes it out.',
      voice: 'fire-3',
      scenery: 'fire-3',
      mood: MOODS.stationYard,
      puppets: [
        { id: 'tank', art: 'engine-tank', name: 'Inside the fire engine', x: -0.1, z: 0.42, h: 1.4, move: 'wiggle', sound: 'pump', word: 'Glug, glug!', say: 'name-tank' },
        { id: 'hose', art: 'hose', name: 'Fire hose', x: 0.56, z: 0.72, h: 1.1, move: 'grow', sound: 'spray', word: 'Swoosh!', say: 'name-hose' },
        { id: 'dog', art: 'dalmatian', name: 'Dalmatian puppy', x: -0.64, z: 0.82, h: 0.62, move: 'hop', sound: 'dog', word: 'Woof!' },
      ],
    },
    {
      text: 'Up, up, up goes the long ladder. Hold on tight!',
      voice: 'fire-4',
      scenery: 'fire-4',
      mood: MOODS.townRiver,
      puppets: [
        { id: 'ladder', art: 'ladder-truck', name: 'Ladder truck', x: 0.2, z: 0.46, h: 1.42, move: 'wiggle', sound: 'ladder', word: 'Up, up, up!', say: 'name-ladder' },
        { id: 'climber', art: 'firefighter-climb', name: 'Firefighter climbing', x: 0.7, z: 0.62, h: 1.25, move: 'hop', sound: 'boots', word: 'Nearly there!', say: 'name-firefighter' },
        { id: 'kitten', art: 'kitten', perch: 'cat-branch', name: 'Kitten in a tree', x: -0.52, z: 0.1, h: 0.42, lift: 1.3, glued: true, move: 'hop', sound: 'cat', word: 'Meow!' },
      ],
    },
    {
      text: 'Swoosh! The fire is out. Well done, firefighters!',
      voice: 'fire-5',
      scenery: 'fire-5',
      mood: MOODS.townSunset,
      puppets: [
        { id: 'firefighter', art: 'firefighter-hose', name: 'Firefighter with a hose', x: -0.42, z: 0.5, h: 1.35, move: 'wiggle', sound: 'spray', word: 'Swoosh!', say: 'name-hose' },
        { id: 'flame', art: 'flame', name: 'Little fire', x: 0.24, z: 0.62, h: 0.95, stays: true, move: 'wiggle', sound: 'sizzle', word: 'All gone!' },
        { id: 'dog', art: 'dalmatian', name: 'Dalmatian puppy', x: -0.74, z: 0.86, h: 0.62, move: 'hop', sound: 'dog', word: 'Hooray!' },
        { id: 'engine', art: 'fire-engine', name: 'Fire engine', x: 0.62, z: 0.36, h: 1.4, move: 'drive', sound: 'fire-engine', word: 'Nee-naw!', say: 'name-engine' },
      ],
    },
  ],
};
