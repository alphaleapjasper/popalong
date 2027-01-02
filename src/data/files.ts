import { PLACES } from './places';
import { sunBook } from './books/sun';
import { files as hareFiles } from '../film/hareLayout';
import { files as lionFiles } from '../film/lionLayout';
import { gardenFiles } from '../film/cocoLayout';
import { seaFiles } from '../film/seaLayout';
import { SETS } from './sets';
import type { BookId, SpreadDef } from './types';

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
// Refresh just this book's cover and clips in existing readers' caches.
const morningEdition = '?v=10';
const seaEdition = '?v=13';
const gardenEdition = '?v=12';
const lionEdition = '?v=11';
const hareEdition = '?v=14';
const COVER_EDITIONS: Readonly<Record<string, string>> = { 'cover-sun': morningEdition, 'cover-sea': seaEdition, 'cover-coco': gardenEdition, 'cover-lion': lionEdition, 'cover-hare': hareEdition };
const FILM_EDITIONS: Readonly<Record<NativeBook, string>> = { sun: morningEdition, sea: seaEdition, coco: gardenEdition, lion: lionEdition, hare: hareEdition };

/** Tall covers, for upright phones and tablets, come in one size. */
export const coverFile = (name: string, size: FileSize = fileSize()): string =>
  `./covers/${size === 'small' && !name.endsWith('-tall') ? 'small/' : ''}${name}.webp${COVER_EDITIONS[name.replace(/-tall$/, '')] ?? edition}`;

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
const farmFiles = (page: number, ...extra: string[]): readonly string[] => [
  'plate.webp', 'extend.webp',
  ...sunBook.spreads[page - 1]!.puppets.flatMap(({ id }) => id === 'sun' ? [] : [`${id}-rest.mp4`, `${id}.mp4`]),
  ...extra,
];
const FILMS = {
  'hare-1': hareFiles(1),
  'hare-2': hareFiles(2),
  'hare-3': hareFiles(3),
  'hare-4': hareFiles(4),
  'hare-5': hareFiles(5),
  'lion-1': lionFiles(1),
  'lion-2': lionFiles(2),
  'lion-3': lionFiles(3),
  'lion-4': lionFiles(4),
  'lion-5': lionFiles(5),
  'sun-1': farmFiles(1, 'cat-look.mp4', 'cat-wash.mp4', 'hen-peck.mp4'),
  'sun-2': farmFiles(2, 'chick-peck.mp4'),
  'sun-3': farmFiles(3, 'dog-look.mp4', 'dog-bow.mp4', 'duck-flap.mp4'),
  'sun-4': farmFiles(4, 'sheep-look.mp4', 'pig-look.mp4', 'pig-root.mp4', 'horse-run.mp4'),
  'sun-5': farmFiles(5, 'pig-look.mp4', 'sheep-look.mp4', 'sheep-hop.mp4'),
  'coco-1': gardenFiles(1),
  'coco-2': gardenFiles(2),
  'coco-3': gardenFiles(3),
  'coco-4': gardenFiles(4),
  'coco-5': gardenFiles(5),
  'sea-1': seaFiles(1),
  'sea-2': seaFiles(2),
  'sea-3': seaFiles(3),
  'sea-4': seaFiles(4),
  'sea-5': seaFiles(5),
  'bus-1': ['plate.webp', 'water.webp', 'around.webp', 'cast/bus.glb', 'cast/signal.glb', 'cast/bunny.glb', 'cast/suitcase.glb', 'cast/crate.glb'],
  'bus-2': ['plate.webp', 'water.webp', 'around.webp', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/train.glb', 'cast/boat.glb', 'cast/scooter.glb', 'cast/bear.glb', 'cast/bunny.glb'],
  'bus-3': ['plate.webp', 'water.webp', 'around.webp', 'cast/soil-colour.webp', 'cast/soil-normal.webp', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/digger.glb', 'cast/dumper.glb', 'cast/mixer.glb', 'cast/bear.glb', 'cast/bunny.glb'],
  'bus-4': ['plate.webp', 'water.webp', 'around.webp', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/engine.glb', 'cast/police.glb', 'cast/copter.glb', 'cast/bear.glb', 'cast/bunny.glb'],
  'bus-5': ['plate.webp', 'water.webp', 'around.webp', 'biplane.glb', 'basket.glb', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/bus.glb', 'cast/bear.glb', 'cast/bunny.glb', 'cast/suitcase.glb'],
  'fire-1': ['plate.webp', 'water.webp', 'alarm-a.webp', 'alarm-b.webp', 'around.webp', 'bell.glb', 'cast/firefighter.glb', 'cast/crew.glb', 'cast/turnout-tan.webp'],
  'fire-2': ['plate.webp', 'water.webp', 'around.webp', 'cast/engine.glb', 'cast/firefighter.glb', 'cast/crew.glb', 'cast/turnout-tan.webp', 'cast/puppy.glb', 'cast/scooter.glb', 'cast/bear.glb'],
  'fire-3': ['plate.webp', 'water.webp', 'around.webp', 'cast/engine.glb', 'cast/firefighter.glb', 'cast/turnout-tan.webp', 'cast/puppy.glb', 'cast/smoke-a.webp', 'cast/smoke-b.webp'],
  'fire-4': ['plate.webp', 'water.webp', 'around.webp', 'cast/engine.glb', 'cast/firefighter.glb', 'cast/turnout-tan.webp', 'cast/kitten.glb'],
  'fire-5': ['plate.webp', 'water.webp', 'around.webp', 'cast/engine.glb', 'cast/firefighter.glb', 'cast/turnout-tan.webp', 'cast/crew.glb', 'cast/puppy.glb', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/campfire.webp'],
  'space-1': ['plate.webp', 'fire.webp', 'high.webp', 'sky.webp', 'around.webp', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/pip.glb', 'cast/bot.glb', 'cast/rocket.glb'],
  'space-2': ['plate.webp', 'fire.webp', 'high.webp', 'sky.webp', 'ground.webp', 'around.webp', 'tube.glb', 'cast/smoke-a.webp', 'cast/smoke-b.webp', 'cast/rocket.glb'],
  'space-3': ['telescope.glb', 'cast/ship.glb', 'cast/earth-day.webp', 'cast/earth-more.webp', 'cast/milkyway.webp'],
  'space-4': ['plate.webp', 'around.webp', 'earth.webp', 'pack.glb', 'rover.glb', 'cast/pip.glb', 'cast/bot.glb', 'cast/alien.glb'],
  'space-5': ['asteroid.glb', 'cast/ship.glb', 'cast/alien.glb', 'cast/saturn.webp', 'cast/saturn-ring.webp', 'cast/mars-colour.webp', 'cast/mars-normal.webp', 'cast/milkyway.webp'],
} as const satisfies Readonly<Record<string, readonly string[]>>;
export type FilmName = keyof typeof FILMS;

/** The film of a page, or null if it is still a pop-up. */
export const filmOf = ({ scenery }: Pick<SpreadDef, 'scenery'>): FilmName | null => (scenery in FILMS ? (scenery as FilmName) : null);

/** Books that are made of photographs and videos from the first page to the last. They need neither models nor a graphics chip. */
export const NATIVE_BOOKS = ['sun', 'sea', 'coco', 'lion', 'hare'] as const satisfies readonly BookId[];
export type NativeBook = (typeof NATIVE_BOOKS)[number];
export const isNativeBook = (id: string): id is NativeBook => (NATIVE_BOOKS as readonly string[]).includes(id);
const bookOf = (film: FilmName): string => film.slice(0, film.indexOf('-'));
export const isNative = (film: FilmName | null): boolean => film !== null && isNativeBook(bookOf(film));

let prefersWebM: boolean | undefined;

/** Some browser builds ship only open video codecs. Download just the playable copy. */
function videoPart(part: string): string {
  if (!part.endsWith('.mp4') || typeof document === 'undefined') return part;
  if (prefersWebM === undefined) {
    const test = document.createElement('video');
    prefersWebM = !test.canPlayType('video/mp4; codecs="avc1.64001f"') && !!test.canPlayType('video/webm; codecs="vp9"');
  }
  return prefersWebM ? part.slice(0, -4) + '.webm' : part;
}

/** The folder that a film is in. Phones have their own, with everything made for a small screen. The cast is in a folder that all films share. */
export const filmFile = (film: FilmName, part: string, size: FileSize = fileSize()): string => {
  // These films are cropped to whoever is in them. They stay at source detail on high-density phones.
  const book = bookOf(film);
  if (isNativeBook(book)) return `./films/${film}/full/${videoPart(part)}${FILM_EDITIONS[book]}`;
  return part.startsWith('cast/') ? `./films/cast/${size}/${part.slice(5)}${edition}` : `./films/${film}/${size}/${part}${edition}`;
};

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
