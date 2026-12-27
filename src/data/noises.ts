import type { FilmName } from './files';
import type { BookId } from './types';

/** Sounds that the scenes of each book make (see `src/acts`), besides everybody's own. A test keeps this list right. */
export const NOISES: Readonly<Record<BookId, readonly string[]>> = {
  sun: ['boing', 'bounce', 'breeze', 'horse', 'pop', 'purr', 'sheep', 'splash', 'steps'],
  sea: ['bump', 'clap', 'pop', 'sparkle', 'splash', 'tap-light', 'whale', 'whoosh'],
  coco: ['bluebird', 'boing', 'bounce', 'frog', 'munch', 'pop', 'sneeze'],
  bus: ['bump', 'bus', 'digger', 'dumptruck', 'pop', 'splash', 'tap-light', 'train'],
  night: ['breeze', 'pop', 'sparkle', 'splash'],
  hare: ['cheer', 'clap', 'pop', 'pop-balloon', 'sneeze', 'steps', 'whistle', 'zoom'],
  grapes: ['boing', 'bump', 'munch', 'pop'],
  wolf: ['boy-laugh', 'hmph', 'pop', 'tap-light'],
  lion: ['pop', 'sneeze', 'tap'],
  wind: ['aah', 'breeze', 'pop', 'sparkle', 'tap-light', 'whoosh'],
  dino: ['baby-dino', 'bump', 'munch', 'parasaurolophus', 'pop', 'slide', 'splash', 'tap-light'],
  fire: ['aww', 'boots', 'cat', 'dog', 'fire-engine', 'ladder', 'pop', 'purr', 'sizzle', 'slide', 'spray', 'steps'],
  space: ['alien', 'boing', 'launch', 'pop', 'rocket-fly', 'tap', 'tap-light'],
  seed: ['munch', 'pop', 'snail', 'splash'],
  feel: ['aww', 'bounce', 'breeze', 'click', 'munch', 'pop', 'sneeze', 'sparkle', 'spray'],
};

/** And the sounds of the pages that are made like a film (see `src/film`). */
export const FILM_NOISES: Readonly<Record<FilmName, readonly string[]>> = {
  'bus-1': ['bump', 'bunny-hello', 'bus', 'sizzle', 'steps', 'tap-light', 'traffic-light'],
  'bus-2': ['bunny-hello', 'sailboat', 'scooter', 'sizzle', 'spray', 'train'],
  'bus-3': ['bump', 'bunny-hello', 'digger', 'dumptruck', 'mixer', 'sizzle'],
  'bus-4': ['bump', 'bunny-hello', 'fire-engine', 'helicopter', 'police-car', 'sizzle', 'spray', 'steps'],
  'bus-5': ['balloon', 'bump', 'bunny-hello', 'bus', 'plane', 'sizzle', 'steps', 'whoosh'],
  'fire-1': ['alarm', 'boots', 'helmet', 'slide', 'steps'],
  'fire-2': ['bump', 'dog', 'fire-engine', 'scooter', 'siren', 'steps'],
  'fire-3': ['dog', 'pour', 'pump', 'spray'],
  'fire-4': ['boing', 'boots', 'cat', 'ladder', 'purr'],
  'fire-5': ['cheer', 'dog', 'fire-engine', 'sizzle', 'spray', 'whoosh'],
  'grapes-1': ['bee', 'grapes', 'munch', 'sneeze', 'tummy'],
  'grapes-2': ['crow', 'grapes', 'jump', 'steps', 'whoosh'],
  'grapes-3': ['boing', 'bump', 'crow', 'grapes', 'jump', 'munch', 'pop', 'steps', 'whoosh'],
  'grapes-4': ['breeze', 'crow', 'grapes', 'hmph', 'steps', 'tummy'],
  'grapes-5': ['bee', 'cheer', 'crow', 'grapes', 'munch', 'nibble', 'pop', 'squirrel'],
  'space-1': ['alarm', 'helmet', 'liftoff', 'robot', 'whirr'],
  'space-2': ['alarm', 'click', 'liftoff', 'tap-light'],
  'space-3': ['launch', 'planet', 'robot', 'rocket-fly', 'sparkle'],
  'space-4': ['alien', 'boing', 'buggy', 'robot'],
  'space-5': ['alien', 'boing', 'launch', 'planet', 'rocket-fly', 'sparkle'],
};
