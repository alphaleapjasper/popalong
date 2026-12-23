import type { LandDef, Place } from '../core/terrain';

export type GroundKind =
  | 'grass' | 'meadow' | 'jungle' | 'dusk' | 'night' | 'autumn' | 'savannah' | 'dino'
  | 'sand' | 'soil' | 'moon' | 'space' | 'nebula' | 'sea' | 'sunset-sea' | 'seabed' | 'deep'
  | 'street' | 'cobbles' | 'yard' | 'boards' | 'carpet' | 'rainy';

/** One piece of scenery. */
export interface PropSpot {
  readonly prop: string;
  readonly at: Place;
  readonly size: number;
  /** Degrees, turning it towards the right-hand page. */
  readonly turn: number;
  /** Height above the ground, for clouds, stars and anything else that hangs in the air. */
  readonly lift: number;
  /** Mixed into its paint. */
  readonly tint?: string;
}

/** Lots of small things, sprinkled where there is room. */
export interface Scatter {
  readonly prop: string;
  readonly count: number;
  /** Left, far, right and near edges of where they may go. */
  readonly within: readonly [number, number, number, number];
  readonly size: readonly [number, number];
}

/** A row of rounded hills along the far edge. */
export interface Ridge {
  readonly z: number;
  readonly height: number;
  readonly colour: string;
  readonly seed: number;
}

export type Air = 'pollen' | 'fireflies' | 'bubbles' | 'stars' | 'rain' | 'petals' | 'leaves' | 'dust' | 'embers' | 'mist';

export interface SetDef {
  readonly ground: GroundKind;
  readonly land?: LandDef;
  readonly path?: { readonly points: readonly Place[]; readonly width: number };
  readonly props: readonly PropSpot[];
  readonly scatter?: readonly Scatter[];
  readonly ridges?: readonly Ridge[];
  readonly air?: readonly Air[];
}
