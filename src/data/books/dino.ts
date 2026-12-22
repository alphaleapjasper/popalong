import { MOODS } from '../moods';
import type { BookDef } from '../types';

/** Dinosaur names and what makes each one special. */
export const dinoBook: BookDef = {
  id: 'dino',
  title: 'Stomp, Stomp, Dinosaurs!',
  titleLines: ['Stomp, Stomp,', 'Dinosaurs!'],
  lesson: 'finding-out',
  cover: 'cover-dino',
  ground: 'ground-dino',
  music: 'music-dino',
  titleVoice: 'title-dino',
  theme: { board: '#1f7f78', letters: ['#ffd23f', '#ff8a5c', '#fff6df', '#a8e08a'], table: '#4fb0a0' },
  spreads: [
    {
      text: 'Long, long ago, dinosaurs lived here. Stomp, stomp, stomp!',
      voice: 'dino-1',
      scenery: 'dino-1',
      mood: MOODS.dinoDay,
      puppets: [
        { id: 'trex', art: 'trex', name: 'T-rex', x: 0.4, z: 0.42, h: 1.95, move: 'stomp', sound: 'trex', word: 'ROAR!', say: 'name-trex' },
        { id: 'triceratops', art: 'triceratops', name: 'Triceratops', x: -0.46, z: 0.5, h: 1.35, move: 'stomp', sound: 'triceratops', word: 'Stomp!', say: 'name-triceratops' },
        { id: 'egg', art: 'dino-egg', name: 'Dinosaur egg', x: -0.02, z: 0.84, h: 0.8, move: 'wiggle', sound: 'egg', word: 'Crack!', say: 'name-egg' },
      ],
    },
    {
      text: 'Brachiosaurus is so tall! She munches the leaves at the top.',
      voice: 'dino-2',
      scenery: 'dino-2',
      mood: MOODS.dinoTall,
      puppets: [
        { id: 'brachiosaurus', art: 'brachiosaurus', name: 'Brachiosaurus', x: -0.24, z: 0.36, h: 1.75, move: 'wiggle', sound: 'brachiosaurus', word: 'Munch!', say: 'name-brachiosaurus' },
        { id: 'stegosaurus', art: 'stegosaurus', name: 'Stegosaurus', x: 0.54, z: 0.52, h: 1.25, move: 'wiggle', sound: 'stegosaurus', word: 'Swish!', say: 'name-stegosaurus' },
        { id: 'baby', art: 'baby-trike', name: 'Baby Triceratops', x: 0.1, z: 0.84, h: 0.75, move: 'hop', sound: 'baby-dino', word: 'Hee hee!', say: 'name-baby' },
      ],
    },
    {
      text: 'Triceratops has three horns. One, two, three! Can you count them?',
      voice: 'dino-3',
      scenery: 'dino-3',
      mood: MOODS.dinoRiver,
      puppets: [
        { id: 'triceratops', art: 'triceratops', name: 'Triceratops', x: -0.22, z: 0.48, h: 1.75, move: 'stomp', sound: 'triceratops', word: 'Three horns!', say: 'name-triceratops' },
        { id: 'ankylosaurus', art: 'ankylosaurus', name: 'Ankylosaurus', x: 0.58, z: 0.54, h: 1.15, move: 'wiggle', sound: 'ankylosaurus', word: 'Thump!', say: 'name-ankylosaurus' },
        { id: 'baby', art: 'baby-trike', name: 'Baby Triceratops', x: 0.2, z: 0.86, h: 0.75, move: 'hop', sound: 'baby-dino', word: 'Me too!', say: 'name-baby' },
      ],
    },
    {
      text: 'Look up! Pteranodon is a flying reptile. Flap, flap, whoosh!',
      voice: 'dino-4',
      scenery: 'dino-4',
      mood: MOODS.dinoSea,
      puppets: [
        { id: 'pteranodon', art: 'pteranodon', name: 'Pteranodon', x: -0.2, z: 0.14, h: 1.3, lift: 1.0, move: 'fly', sound: 'pteranodon', word: 'Screech!', say: 'name-pteranodon' },
        { id: 'plesiosaur', art: 'plesiosaur', name: 'Plesiosaur', x: 0.5, z: 0.44, h: 1.35, move: 'swim', sound: 'fish', word: 'Splash!', say: 'name-plesiosaur' },
        { id: 'parasaurolophus', art: 'parasaurolophus', name: 'Parasaurolophus', x: -0.52, z: 0.7, h: 1.35, move: 'hop', sound: 'parasaurolophus', word: 'Toot, toot!', say: 'name-parasaurolophus' },
      ],
    },
    {
      text: 'Time for bed, dinosaurs. T-rex gives a great big goodnight roar!',
      voice: 'dino-5',
      scenery: 'dino-5',
      mood: MOODS.dinoEvening,
      puppets: [
        { id: 'trex', art: 'trex', name: 'T-rex', x: -0.4, z: 0.44, h: 1.85, move: 'stomp', sound: 'trex', word: 'ROAR!', say: 'name-trex' },
        { id: 'baby', art: 'baby-rex', name: 'Baby T-rex', x: 0.14, z: 0.76, h: 0.95, stays: true, move: 'snuggle', sound: 'small-yawn', word: 'Night night' },
        { id: 'volcano', art: 'volcano', name: 'Volcano', x: 0.6, z: 0.16, h: 1.35, move: 'grow', sound: 'volcano', word: 'Rumble!', say: 'name-volcano' },
        { id: 'stegosaurus', art: 'stegosaurus', name: 'Stegosaurus', x: 0.62, z: 0.7, h: 1.1, flip: true, move: 'wiggle', sound: 'stegosaurus', word: 'Goodnight!', say: 'name-stegosaurus' },
      ],
    },
  ],
};
