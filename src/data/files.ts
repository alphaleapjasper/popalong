import { PLACES } from './places';
import { SETS } from './sets';
import type { SpreadDef } from './types';

export type FileSize = 'full' | 'small';

/** Phones are no wider than this, in CSS pixels, whichever way up they are held. */
const PHONE_SIDE = 500;

export function fileSizeFor({ width, height }: { readonly width: number; readonly height: number }): FileSize {
  const side = Math.min(width, height);
  return side > 0 && side <= PHONE_SIDE ? 'small' : 'full';
}

/** The size for this device. It goes by the screen, not the window, so it never changes during a visit. */
export const fileSize = (): FileSize => (typeof screen === 'undefined' ? 'full' : fileSizeFor(screen));

/**
 * Saved copies are shown before new ones are fetched, so a picture that has changed needs a new address, or readers would
 * see the old one again. Raise this when models, covers or surfaces change.
 */
const EDITION = 7;
const edition = `?v=${EDITION}`;

/** Tall covers, for upright phones and tablets, come in one size. */
export const coverFile = (name: string, size: FileSize = fileSize()): string => `./covers/${size === 'small' && !name.endsWith('-tall') ? 'small/' : ''}${name}.webp${edition}`;

/** Phones get simpler models. Nobody can tell at that size, and they are quicker to fetch and draw. */
export const modelFile = (name: string, size: FileSize = fileSize()): string => `./models/${size === 'small' ? 'small/' : ''}${name}.glb${edition}`;

/** A material such as bark or brick. Phones get them half the size. */
export const surfaceFile = (name: string, size: FileSize = fileSize()): string => `./surfaces/${size}/${name}.webp${edition}`;

/** A real place round a page: its picture, how far away everything in it is, the light, and what is printed on the page, unless that is part of the picture. */
export type PlacePart = 'place.webp' | 'depth.bin' | 'around.hdr' | 'page.webp';
/** The light is the same whichever way up the screen is held, so there is only one picture of that. */
export const placeFile = (place: string, part: PlacePart): string => `./places/${part === 'around.hdr' ? place.replace(/-tall$/, '') : place}/${part}${edition}`;

/** The real place of a page, photographed for a screen of this shape, or null if there is none. */
export function placeOf(scenery: string, shape: 'wide' | 'tall'): string | null {
  const name = shape === 'tall' ? `${scenery}-tall` : scenery;
  return name in PLACES ? name : null;
}

/** Every file of a real place, or none if the page has none. */
export function placeFiles(scenery: string, shape: 'wide' | 'tall' = 'wide'): string[] {
  const place = placeOf(scenery, shape);
  if (!place) return [];
  const parts: PlacePart[] = ['place.webp', 'depth.bin', 'around.hdr', ...(PLACES[place]?.print === 'page' ? (['page.webp'] as const) : [])];
  return parts.map((part) => placeFile(place, part));
}

/** Pages that are made like a film instead of a pop-up: everything on them is real, and so is how it moves. */
const FILMS = {
  'bus-1': ['plate.webp', 'water.webp', 'around.webp', 'cast/bus.glb', 'cast/signal.glb', 'cast/bunny.glb', 'cast/suitcase.glb', 'cast/crate.glb'],
  'bus-2': ['plate.webp', 'water.webp', 'around.webp', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/train.glb', 'cast/boat.glb', 'cast/scooter.glb', 'cast/bear.glb', 'cast/bunny.glb'],
  'bus-3': ['plate.webp', 'water.webp', 'around.webp', 'cast/soil-colour.webp', 'cast/soil-normal.webp', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/digger.glb', 'cast/dumper.glb', 'cast/mixer.glb', 'cast/bear.glb', 'cast/bunny.glb'],
  'bus-4': ['plate.webp', 'water.webp', 'around.webp', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/engine.glb', 'cast/police.glb', 'cast/copter.glb', 'cast/bear.glb', 'cast/bunny.glb'],
  'bus-5': ['plate.webp', 'water.webp', 'around.webp', 'biplane.glb', 'basket.glb', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/bus.glb', 'cast/bear.glb', 'cast/bunny.glb', 'cast/suitcase.glb'],
  'hare-1': ['plate.webp', 'water.webp', 'around.webp', 'cast/hare.glb', 'cast/tortoise.glb', 'cast/robin.glb'],
  'hare-2': ['plate.webp', 'water.webp', 'around.webp', 'cast/hare.glb', 'cast/tortoise.glb', 'cast/hedgehog.glb'],
  'hare-3': ['plate.webp', 'water.webp', 'around.webp', 'cast/hare.glb', 'cast/mole.glb'],
  'hare-4': ['plate.webp', 'water.webp', 'around.webp', 'cast/hare.glb', 'cast/tortoise.glb', 'cast/mole.glb'],
  'hare-5': ['plate.webp', 'water.webp', 'around.webp', 'cast/hare.glb', 'cast/tortoise.glb', 'cast/robin.glb', 'cast/hedgehog.glb'],
  'lion-1': ['plate.webp', 'water.webp', 'around.webp', 'cast/lion.glb', 'cast/mouse.glb', 'cast/meerkat.glb'],
  'lion-2': ['plate.webp', 'water.webp', 'around.webp', 'cast/lion.glb', 'cast/mouse.glb', 'cast/meerkat.glb'],
  'lion-3': ['plate.webp', 'water.webp', 'around.webp', 'cast/lion.glb', 'cast/mouse.glb', 'cast/meerkat.glb'],
  'lion-4': ['plate.webp', 'water.webp', 'around.webp', 'cast/lion.glb', 'cast/mouse.glb', 'cast/meerkat.glb'],
  'lion-5': ['plate.webp', 'water.webp', 'around.webp', 'cast/lion.glb', 'cast/mouse.glb', 'cast/meerkat.glb', 'cast/bluebird.glb'],
  'coco-1': ['plate.webp', 'water.webp', 'around.webp', 'cast/chameleon.glb', 'cast/frog.glb'],
  'coco-2': ['plate.webp', 'water.webp', 'around.webp', 'cast/chameleon.glb', 'cast/strawberry.glb', 'cast/sunflower.glb', 'cast/blueberries.glb'],
  'coco-3': ['plate.webp', 'water.webp', 'around.webp', 'cast/chameleon.glb', 'cast/orange.glb', 'cast/pear.glb'],
  'coco-4': ['plate.webp', 'water.webp', 'around.webp', 'cast/chameleon.glb', 'cast/frog.glb', 'cast/flamingo.glb', 'cast/bluebird.glb'],
  'coco-5': ['plate.webp', 'water.webp', 'around.webp', 'cast/chameleon.glb', 'cast/frog.glb', 'cast/strawberry.glb', 'cast/sunflower.glb', 'cast/blueberries.glb'],
  'fire-1': ['plate.webp', 'water.webp', 'alarm-a.webp', 'alarm-b.webp', 'around.webp', 'bell.glb', 'cast/firefighter.glb', 'cast/crew.glb', 'cast/turnout-tan.webp'],
  'fire-2': ['plate.webp', 'water.webp', 'around.webp', 'cast/engine.glb', 'cast/firefighter.glb', 'cast/crew.glb', 'cast/turnout-tan.webp', 'cast/puppy.glb', 'cast/scooter.glb', 'cast/bear.glb'],
  'fire-3': ['plate.webp', 'water.webp', 'around.webp', 'cast/engine.glb', 'cast/firefighter.glb', 'cast/turnout-tan.webp', 'cast/puppy.glb', 'cast/smoke-a.webp', 'cast/smoke-b.webp'],
  'fire-4': ['plate.webp', 'water.webp', 'around.webp', 'cast/engine.glb', 'cast/firefighter.glb', 'cast/turnout-tan.webp', 'cast/kitten.glb'],
  'fire-5': ['plate.webp', 'water.webp', 'around.webp', 'cast/engine.glb', 'cast/firefighter.glb', 'cast/turnout-tan.webp', 'cast/crew.glb', 'cast/puppy.glb', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/campfire.webp'],
  'grapes-1': ['plate.webp', 'water.webp', 'around.webp', 'cast/fox.glb', 'cast/bee.glb'],
  'grapes-2': ['plate.webp', 'water.webp', 'around.webp', 'cast/fox.glb', 'cast/crow.glb'],
  'grapes-3': ['plate.webp', 'water.webp', 'around.webp', 'cast/fox.glb', 'cast/crow.glb'],
  'grapes-4': ['plate.webp', 'water.webp', 'around.webp', 'cast/fox.glb', 'cast/crow.glb'],
  'grapes-5': ['plate.webp', 'water.webp', 'around.webp', 'cast/fox.glb', 'cast/bee.glb', 'cast/crow.glb', 'cast/squirrel.glb'],
  'space-1': ['plate.webp', 'fire.webp', 'high.webp', 'sky.webp', 'around.webp', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/pip.glb', 'cast/bot.glb', 'cast/rocket.glb'],
  'space-2': ['plate.webp', 'fire.webp', 'high.webp', 'sky.webp', 'ground.webp', 'around.webp', 'tube.glb', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/rocket.glb'],
  'space-3': ['telescope.glb', 'cast/ship.glb', 'cast/earth-day.webp', 'cast/earth-more.webp', 'cast/milkyway.webp'],
  'space-4': ['plate.webp', 'around.webp', 'earth.webp', 'pack.glb', 'rover.glb', 'cast/pip.glb', 'cast/bot.glb', 'cast/alien.glb'],
  'space-5': ['asteroid.glb', 'cast/ship.glb', 'cast/alien.glb', 'cast/saturn.webp', 'cast/saturn-ring.webp', 'cast/mars-colour.webp', 'cast/mars-normal.webp', 'cast/milkyway.webp'],
} as const;
export type FilmName = keyof typeof FILMS;

/** The film of a page, or null if it is still a pop-up. */
export const filmOf = ({ scenery }: Pick<SpreadDef, 'scenery'>): FilmName | null => (scenery in FILMS ? (scenery as FilmName) : null);

/** The folder that a film is in. Phones have their own, with everything made for a small screen. The cast is in a folder that all films share. */
export const filmFile = (film: FilmName, part: string, size: FileSize = fileSize()): string => part.startsWith('cast/') ? `./films/cast/${size}/${part.slice(5)}${edition}` : `./films/${film}/${size}/${part}${edition}`;

export const filmFiles = (film: FilmName, size: FileSize = fileSize()): string[] => FILMS[film].map((part) => filmFile(film, part, size));

/** Every model on the scenery of a page. */
export function setModels(scenery: string): string[] {
  const set = SETS[scenery];
  if (!set) throw new Error(`Nobody has designed the scenery "${scenery}".`);
  return [...new Set([...set.props, ...(set.scatter ?? [])].map(({ prop }) => prop))];
}

/** Everybody on a page, and what they bring along. In a real place that is all there is to fetch. */
export const castModels = ({ puppets, extras = [] }: SpreadDef): string[] => [...new Set([...puppets.flatMap(({ art, perch }) => (perch ? [art, perch] : [art])), ...extras])];

/** Every model that comes out of a page that is set on the table. */
export const spreadModels = (spread: SpreadDef): string[] => [...new Set([...setModels(spread.scenery), ...castModels(spread)])];
