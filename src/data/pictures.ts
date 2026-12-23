import { COLOUR_NAMES, type SpreadDef } from './types';

export type PictureSize = 'full' | 'small';

/** Phones are no wider than this, in CSS pixels, whichever way up they are held. */
const PHONE_SIDE = 500;
/** Already small, or repeated like wallpaper, so there is only one of each. */
const ONE_SIZE = /^(view-|grain$)/;

export function pictureSizeFor({ width, height }: { readonly width: number; readonly height: number }): PictureSize {
  const side = Math.min(width, height);
  return side > 0 && side <= PHONE_SIDE ? 'small' : 'full';
}

/** The size for this device. It goes by the screen, not the window, so it never changes during a visit. */
export const pictureSize = (): PictureSize => (typeof screen === 'undefined' ? 'full' : pictureSizeFor(screen));

export const pictureFile = (name: string, size: PictureSize = pictureSize()): string =>
  size === 'small' && !ONE_SIZE.test(name) ? `./art/small/${name}.webp` : `./art/${name}.webp`;

/** Every colour Coco changes into on a page. */
export const dyesOn = ({ puppets }: SpreadDef): string[] =>
  COLOUR_NAMES.filter((colour) => colour !== 'rainbow' && puppets.some((p) => p.colour === colour));

/** Every picture that pops up from a page. */
export function spreadArt(spread: SpreadDef): string[] {
  const { scenery, puppets } = spread;
  const dyed = puppets.some((p) => p.art === 'coco') ? dyesOn(spread).map((colour) => `coco-${colour}`) : [];
  const looks = [...new Set([...puppets.map((p) => p.art), ...dyed])];
  return [`scene-${scenery}-back`, `scene-${scenery}-mid`, ...looks.flatMap((look) => [`${look}-a`, `${look}-b`])];
}
