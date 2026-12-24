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
 * see the old one again. Raise this when the covers or the letters of the title change.
 */
const EDITION = 2;
const edition = (name: string): string => (/^(cover|title)-/.test(name) ? `?v=${EDITION}` : '');

/** Tall covers, for upright phones and tablets, come in one size. */
export const coverFile = (name: string, size: FileSize = fileSize()): string => `./covers/${size === 'small' && !name.endsWith('-tall') ? 'small/' : ''}${name}.webp${edition(name)}`;

/** Phones get simpler models. Nobody can tell at that size, and they are quicker to fetch and draw. */
export const modelFile = (name: string, size: FileSize = fileSize()): string => `./models/${size === 'small' ? 'small/' : ''}${name}.glb${edition(name)}`;

/** Every model on the scenery of a page. */
export function setModels(scenery: string): string[] {
  const set = SETS[scenery];
  if (!set) throw new Error(`Nobody has designed the scenery "${scenery}".`);
  return [...new Set([...set.props, ...(set.scatter ?? [])].map(({ prop }) => prop))];
}

/** Every model that comes out of a page. */
export const spreadModels = ({ scenery, puppets, extras = [] }: SpreadDef): string[] => [...new Set([...setModels(scenery), ...puppets.flatMap(({ art, perch }) => (perch ? [art, perch] : [art])), ...extras])];
