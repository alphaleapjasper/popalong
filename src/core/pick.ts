export interface Point {
  readonly x: number;
  readonly y: number;
}

export interface Bounds {
  readonly left: number;
  readonly top: number;
  readonly right: number;
  readonly bottom: number;
}

export interface PickTarget {
  readonly id: string;
  readonly bounds: Bounds;
  /** Distance from the viewer; smaller is nearer. */
  readonly depth: number;
  /** Whether there is paper at this point, rather than an empty corner of the cut-out. */
  readonly isSolid: (point: Point) => boolean;
}

/** Zero inside the bounds, otherwise the distance to the nearest edge. */
const distanceTo = ({ left, top, right, bottom }: Bounds, { x, y }: Point): number =>
  Math.hypot(Math.max(left - x, 0, x - right), Math.max(top - y, 0, y - bottom));

const nearest = (targets: readonly PickTarget[], score: (t: PickTarget) => number): PickTarget | undefined =>
  targets.reduce<PickTarget | undefined>(
    (best, candidate) => (best === undefined || score(candidate) < score(best) ? candidate : best),
    undefined,
  );

/**
 * Finds what a small finger meant to tap: paper first, front to back, then the closest puppet
 * within `slop` pixels.
 */
export function pickTarget(point: Point, targets: readonly PickTarget[], slop: number): string | null {
  const touched = targets.filter((t) => distanceTo(t.bounds, point) === 0);
  const solid = nearest(touched.filter((t) => t.isSolid(point)), (t) => t.depth);
  if (solid) return solid.id;
  const inReach = targets.filter((t) => distanceTo(t.bounds, point) <= slop);
  return nearest(inReach, (t) => distanceTo(t.bounds, point) * 1000 + t.depth)?.id ?? null;
}
