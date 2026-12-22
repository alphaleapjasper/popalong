import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Things that go. Vehicles drive off one side of the book and come back on the other. */
export const busBook: BookDef = {
  id: 'bus',
  title: 'Beep Beep, Big Red Bus!',
  titleLines: ['Beep Beep,', 'Big Red Bus!'],
  lesson: 'vehicles',
  cover: 'cover-bus',
  ground: 'ground-bus',
  music: 'music-bus',
  titleVoice: 'title-bus',
  theme: {
    board: '#d8402f',
    letters: ['#fff6df', '#ffd23f', '#8fd8f2', '#fff6df'],
    table: '#6cb7e8',
  },
  spreads: [
    {
      text: 'Beep, beep! Here comes the big red bus. All aboard!',
      voice: 'bus-1',
      scenery: 'bus-1',
      mood: MOODS.townMorning,
      puppets: [
        { id: 'bus', art: 'bus', name: 'Big red bus', x: 0.08, z: 0.42, h: 1.7, move: 'drive', sound: 'bus', word: 'Beep, beep!' },
        { id: 'bunny', art: 'bunny-traveller', name: 'Bunny with a suitcase', x: -0.72, z: 0.72, h: 1.1, move: 'hop', sound: 'bunny-hello', word: 'Hello!' },
        { id: 'light', art: 'traffic-light', name: 'Traffic light', x: 0.76, z: 0.7, h: 1.35, move: 'wiggle', sound: 'traffic-light', word: 'Go!' },
      ],
    },
    {
      text: 'Choo, choo! A train goes over the bridge. Hello, train!',
      voice: 'bus-2',
      scenery: 'bus-2',
      mood: MOODS.townRiver,
      puppets: [
        { id: 'train', art: 'train', name: 'Train', x: -0.16, z: 0, h: 0.98, lift: 1.44, glued: true, move: 'drive', sound: 'train', word: 'Choo, choo!' },
        { id: 'boat', art: 'sailboat', name: 'Sailing boat', x: 0.4, z: 0.1, h: 1.12, lift: 0.34, glued: true, move: 'swim', sound: 'sailboat', word: 'Ahoy!' },
        { id: 'bear', art: 'bear-scooter', name: 'Bear on a scooter', x: -0.4, z: 0.62, h: 1.3, move: 'drive', sound: 'scooter', word: 'Ring, ring!' },
      ],
    },
    {
      text: 'Dig, dig, dig! The digger fills the dump truck.',
      voice: 'bus-3',
      scenery: 'bus-3',
      mood: MOODS.townDig,
      puppets: [
        { id: 'digger', art: 'digger', name: 'Digger', x: -0.48, z: 0.44, h: 1.65, move: 'wiggle', sound: 'digger', word: 'Dig, dig!' },
        { id: 'dumptruck', art: 'dumptruck', name: 'Dump truck', x: 0.38, z: 0.46, h: 1.45, move: 'wiggle', sound: 'dumptruck', word: 'Crash!' },
        { id: 'mixer', art: 'mixer', name: 'Cement mixer', x: 0.04, z: 0.82, h: 1.05, move: 'drive', sound: 'mixer', word: 'Round and round!' },
      ],
    },
    {
      text: 'Nee-naw, nee-naw! The fire engine is on its way.',
      voice: 'bus-4',
      scenery: 'bus-4',
      mood: MOODS.townHurry,
      puppets: [
        { id: 'fire', art: 'fire-engine', name: 'Fire engine', x: 0.14, z: 0.5, h: 1.45, move: 'drive', sound: 'fire-engine', word: 'Nee-naw!' },
        { id: 'helicopter', art: 'helicopter', name: 'Helicopter', x: -0.44, z: 0.16, h: 1.15, lift: 0.95, move: 'fly', sound: 'helicopter', word: 'Chop, chop!' },
        { id: 'police', art: 'police-car', name: 'Police car', x: -0.5, z: 0.8, h: 0.95, move: 'drive', sound: 'police-car', word: 'Wee-oo!' },
      ],
    },
    {
      text: 'Zoom! Up goes the plane. Bye-bye, big red bus!',
      voice: 'bus-5',
      scenery: 'bus-5',
      mood: MOODS.townSunset,
      puppets: [
        { id: 'plane', art: 'plane', name: 'Plane', x: -0.34, z: 0.18, h: 1.2, lift: 0.95, move: 'fly', sound: 'plane', word: 'Zoom!' },
        { id: 'balloon', art: 'balloon', name: 'Hot-air balloon', x: 0.54, z: 0.14, h: 1.55, lift: 0.7, move: 'swim', sound: 'balloon', word: 'Up, up!' },
        { id: 'bus', art: 'bus', name: 'Big red bus', x: 0.06, z: 0.62, h: 1.5, move: 'drive', sound: 'bus', word: 'Beep, beep!' },
        { id: 'bunny', art: 'bunny-traveller', name: 'Bunny with a suitcase', x: -0.74, z: 0.76, h: 1.05, move: 'hop', sound: 'bunny-hello', word: 'Bye-bye!' },
      ],
    },
  ],
};
