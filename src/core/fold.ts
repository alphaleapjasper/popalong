/**
 * Pop-up book geometry.
 *
 * The gutter runs along z (towards the reader), y is up. A page's angle is measured from the
 * right-hand table: 0 lies flat on the right, PI lies flat on the left.
 *
 * Scenery is a V-fold: two rigid panels, each glued to one page along a line that leaves the gutter
 * at `phi`, joined to each other along a crease. Rigid paper means the crease must stay at right
 * angles to both glue lines, which leaves exactly one position for it at every page angle.
 */
export interface Vec3 {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

export type PageSide = 'left' | 'right';

export interface VFold {
  /** Direction up the crease. */
  readonly crease: Vec3;
  /** Direction along the glue line on the left page, away from the gutter. */
  readonly leftBase: Vec3;
  /** Direction along the glue line on the right page, away from the gutter. */
  readonly rightBase: Vec3;
}

export const dot = (a: Vec3, b: Vec3): number => a.x * b.x + a.y * b.y + a.z * b.z;

export const length = (v: Vec3): number => Math.hypot(v.x, v.y, v.z);

/** Unit vector from the gutter towards the outer edge of a page. */
export const pageDirection = (angle: number): Vec3 => ({ x: Math.cos(angle), y: Math.sin(angle), z: 0 });

/** Unit vector out of the printed face of a page. */
export const pageNormal = (angle: number, side: PageSide): Vec3 =>
  side === 'right'
    ? { x: -Math.sin(angle), y: Math.cos(angle), z: 0 }
    : { x: Math.sin(angle), y: -Math.cos(angle), z: 0 };

const glueLine = (pageAngle: number, phi: number): Vec3 => {
  const out = pageDirection(pageAngle);
  return { x: Math.sin(phi) * out.x, y: Math.sin(phi) * out.y, z: -Math.cos(phi) };
};

export function solveVFold(leftAngle: number, rightAngle: number, phi: number): VFold {
  const lean = standLean(leftAngle - rightAngle, phi);
  const middle = pageDirection((leftAngle + rightAngle) / 2);
  return {
    crease: { x: Math.cos(lean) * middle.x, y: Math.cos(lean) * middle.y, z: Math.sin(lean) },
    leftBase: glueLine(leftAngle, phi),
    rightBase: glueLine(rightAngle, phi),
  };
}

/**
 * How far standing paper leans towards the reader, in radians from upright, when the two pages are
 * `opening` radians apart. Puppets use the same curve as the scenery so everything rises together.
 */
export function standLean(opening: number, phi: number): number {
  return Math.atan(Math.tan(phi) * Math.cos(opening / 2));
}
