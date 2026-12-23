/**
 * The geometry of turning pages.
 *
 * The gutter runs along z (towards the reader), y is up. A page's angle is measured from the
 * right-hand table: 0 lies flat on the right, PI lies flat on the left.
 */
export interface Vec3 {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

export type PageSide = 'left' | 'right';

export const dot = (a: Vec3, b: Vec3): number => a.x * b.x + a.y * b.y + a.z * b.z;

/** Unit vector from the gutter towards the outer edge of a page. */
export const pageDirection = (angle: number): Vec3 => ({ x: Math.cos(angle), y: Math.sin(angle), z: 0 });

/** Unit vector out of the printed face of a page. */
export const pageNormal = (angle: number, side: PageSide): Vec3 =>
  side === 'right'
    ? { x: -Math.sin(angle), y: Math.cos(angle), z: 0 }
    : { x: Math.sin(angle), y: -Math.cos(angle), z: 0 };

/** How much a page can sag, in radians between its spine and its outer edge. */
const MOST_BEND = 1.05;

/** How far a page curls while it is being turned. It lies flat at both ends of the turn, and trails behind in the middle. */
export function pageBend(angle: number, speed: number): number {
  const lifted = Math.sin(Math.min(Math.PI, Math.max(0, angle)));
  const trail = Math.max(-1, Math.min(1, speed / 6));
  const sag = Math.cos(angle) * 0.35;
  return MOST_BEND * lifted * (trail * 0.75 + sag);
}

/** How much one corner leads the rest of the page, for each unit of depth. `grab` is where it is held: 1 at the reader's corner, -1 at the far one. */
export function pageTwist(angle: number, speed: number, grab: number): number {
  const lifted = Math.sin(Math.min(Math.PI, Math.max(0, angle)));
  return -0.34 * grab * lifted * Math.max(-1, Math.min(1, speed / 1.5));
}

/** How far a scene has risen out of the book, from 0 (put away) to 1, when its pages are `opening` radians apart. */
export function room(opening: number): number {
  const t = Math.min(1, Math.max(0, (opening / Math.PI - 0.3) / 0.5));
  return t * t * (3 - 2 * t);
}
