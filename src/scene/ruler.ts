import type { Screen } from '../core/bookcase';

/** Turns pixels down the page into places on the wall, at the depth where the front of a book stands. */
export interface Ruler {
  /** Size of one pixel. */
  readonly unit: number;
  readonly x: (pixels: number) => number;
  readonly y: (pixels: number) => number;
}

interface Lens {
  /** Distance from the camera to the wall. */
  readonly distance: number;
  /** Half the height of the view, for each step away from the camera. */
  readonly slope: number;
  /** Lens shift, from -1 to 1. */
  readonly shiftY: number;
}

/** `reach` is how far the books stick out from the wall, in pixels. */
export function makeRuler({ width, height }: Screen, { distance, slope, shiftY }: Lens, reach: number): Ruler {
  const unit = (2 * slope * distance) / (height + 2 * slope * reach);
  const half = (unit * height) / 2;
  return {
    unit,
    x: (pixels) => (pixels - width / 2) * unit,
    y: (pixels) => half * (1 - shiftY) - pixels * unit,
  };
}
