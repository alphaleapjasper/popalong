import table from './places.json';

/** A real place, photographed for one page. See studio/places. */
export interface PlaceDef {
  /** Where the camera stood: degrees below level, and how far from the middle of the book. */
  readonly pitch: number;
  readonly far: number;
  /** The edges of the picture, as slopes from the middle of the lens. */
  readonly frame: { readonly left: number; readonly right: number; readonly bottom: number; readonly top: number };
  /** How many points across and down its depth is known for. */
  readonly grid: readonly [across: number, down: number];
  /** `at` is where the sun or the moon stands, seen from the middle of the page. */
  readonly sun: { readonly at?: readonly [number, number, number]; readonly colour: string; readonly power: number };
  /** How bright the light from all round is. */
  readonly sky: number;
  /** 0 by day, 1 at night. */
  readonly night?: number;
  /** What is printed on the page: a picture of its own, taken from above, or its part of the picture of the place. */
  readonly print: 'page' | 'place';
}

export const PLACES = table as unknown as Readonly<Record<string, PlaceDef>>;
