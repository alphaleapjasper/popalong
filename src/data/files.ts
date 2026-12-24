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
const EDITION = 4;
const edition = `?v=${EDITION}`;

/** Tall covers, for upright phones and tablets, come in one size. */
export const coverFile = (name: string, size: FileSize = fileSize()): string => `./covers/${size === 'small' && !name.endsWith('-tall') ? 'small/' : ''}${name}.webp${edition}`;

/** Phones get simpler models. Nobody can tell at that size, and they are quicker to fetch and draw. */
export const modelFile = (name: string, size: FileSize = fileSize()): string => `./models/${size === 'small' ? 'small/' : ''}${name}.glb${edition}`;

/** A material such as bark or brick. Phones get them half the size. */
export const surfaceFile = (name: string, size: FileSize = fileSize()): string => `./surfaces/${size}/${name}.webp${edition}`;

/** A real place round a page: its picture, how far away everything in it is, the light, and what is printed on the page, unless that is part of the picture. */
export type PlacePart = 'place.webp' | 'depth.bin' | 'around.hdr' | 'page.webp';
export const placeFile = (scenery: string, part: PlacePart): string => `./places/${scenery}/${part}${edition}`;

/** Every file of a real place, or none if the page has none. */
export function placeFiles(scenery: string): string[] {
  const place = PLACES[scenery];
  if (!place) return [];
  const parts: PlacePart[] = ['place.webp', 'depth.bin', 'around.hdr', ...(place.print === 'page' ? (['page.webp'] as const) : [])];
  return parts.map((part) => placeFile(scenery, part));
}

/** Every model on the scenery of a page. */
export function setModels(scenery: string): string[] {
  const set = SETS[scenery];
  if (!set) throw new Error(`Nobody has designed the scenery "${scenery}".`);
  return [...new Set([...set.props, ...(set.scatter ?? [])].map(({ prop }) => prop))];
}

/** Every model that comes out of a page. */
export const spreadModels = ({ scenery, puppets, extras = [] }: SpreadDef): string[] => [...new Set([...setModels(scenery), ...puppets.flatMap(({ art, perch }) => (perch ? [art, perch] : [art])), ...extras])];
