import type { BookFormat } from './layout';
import { smoothstep } from './spring';

/** Places on a spread: `x` runs from -1 (left edge) to 1 (right edge), `z` from -1 (far edge) to 1 (reader's edge). */
export type Place = readonly [x: number, z: number];

export interface Pond {
  readonly at: Place;
  /** Half the width and half the depth, in world units. */
  readonly size: readonly [number, number];
}

export interface Brook {
  readonly points: readonly Place[];
  readonly width: number;
}

/** The lie of the land on one spread. */
export interface LandDef {
  /** How high the ground climbs towards the far edge. */
  readonly rise?: number;
  /** How bumpy it is. */
  readonly bumps?: number;
  readonly ponds?: readonly Pond[];
  readonly brook?: Brook;
}

/** Cream page left showing around the scenery. */
export const PAGE_MARGIN = 0.1;
const TURF = 0.1;
const WATER_DEPTH = 0.06;
/** Surface of any water, just below the grass. */
export const WATER_LEVEL = 0.074;
/** Ground nearer the reader than this stays level, so that everybody stands up straight. */
const LEVEL_FROM = -0.36;

export interface Terrain {
  readonly halfWidth: number;
  readonly halfDepth: number;
  /** Height of the ground above the page, in world units. */
  readonly height: (x: number, z: number) => number;
  /** 0 on dry land, rising to 1 well inside water. */
  readonly wetness: (x: number, z: number) => number;
}

/** A pond's edge wavers. This is how far out it is in a given direction, as a share of its size. */
export const pondEdge = (angle: number, seed: number): number => 1 + 0.07 * Math.sin(angle * 3 + seed) + 0.04 * Math.sin(angle * 5 + seed * 2.3);

export function distanceToLine(x: number, z: number, points: readonly (readonly [number, number])[]): number {
  let best = Infinity;
  for (let i = 1; i < points.length; i += 1) {
    const [ax, az] = points[i - 1] as [number, number];
    const [bx, bz] = points[i] as [number, number];
    const [dx, dz] = [bx - ax, bz - az];
    const t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
    best = Math.min(best, Math.hypot(x - ax - dx * t, z - az - dz * t));
  }
  return best;
}

/** A smooth line through every point. */
export function curveThrough(points: readonly Place[], steps: number): Place[] {
  const last = points.length - 1;
  const at = (i: number): Place => points[Math.min(last, Math.max(0, i))] as Place;
  return Array.from({ length: steps + 1 }, (_, n) => {
    const s = (n / steps) * last;
    const i = Math.min(Math.floor(s), last - 1);
    const t = s - i;
    const mix = (k: 0 | 1): number => {
      const [a, b, c, d] = [at(i - 1)[k], at(i)[k], at(i + 1)[k], at(i + 2)[k]];
      return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3);
    };
    return [mix(0), mix(1)] as const;
  });
}

export function makeTerrain({ rise = 0.12, bumps = 1, ponds = [], brook }: LandDef, { pageWidth, pageDepth }: BookFormat): Terrain {
  const halfWidth = pageWidth - PAGE_MARGIN;
  const halfDepth = pageDepth / 2 - PAGE_MARGIN;
  const banks = brook ? curveThrough(brook.points, 24).map(([x, z]) => [x * pageWidth, (z * pageDepth) / 2] as const) : [];

  const wetness = (x: number, z: number): number => {
    let wet = 0;
    ponds.forEach(({ at, size }, i) => {
      const [dx, dz] = [(x - at[0] * pageWidth) / size[0], (z - (at[1] * pageDepth) / 2) / size[1]];
      const out = Math.hypot(dx, dz) / pondEdge(Math.atan2(dz, dx), i + 1);
      wet = Math.max(wet, smoothstep(1.06, 0.86, out));
    });
    if (brook) wet = Math.max(wet, smoothstep(brook.width * 0.56, brook.width * 0.4, distanceToLine(x, z, banks)));
    return wet;
  };

  const height = (x: number, z: number): number => {
    const far = Math.max(0, (LEVEL_FROM * halfDepth - z) / (halfDepth * (1 + LEVEL_FROM)));
    const rolling = 0.72 + 0.28 * Math.sin(x * 1.9 + 0.8) + 0.2 * Math.sin(x * 4.3 + 2);
    const hills = rise * far * far * (3 - 2 * Math.min(1, far)) * rolling;
    const small = 0.01 * bumps * (Math.sin(x * 3.1 + 1) * Math.cos(z * 2.7) + Math.sin(x * 5.3 + z * 4.1));
    // The land rounds off at its edges, and dips a little where the pages meet.
    const edge = Math.min(halfWidth - Math.abs(x), halfDepth - Math.abs(z));
    const lip = Math.sqrt(smoothstep(-0.002, 0.09, edge));
    const fold = 1 - 0.3 * Math.exp(-((x / 0.05) ** 2));
    return Math.max(0, (TURF + hills + small) * lip * fold - WATER_DEPTH * wetness(x, z));
  };
  return { halfWidth, halfDepth, height, wetness };
}
