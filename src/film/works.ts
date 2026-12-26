import { Group, Mesh, MeshBasicMaterial, PlaneGeometry, Vector3 } from 'three';
import { RAD } from './Film';

const { cos, sin } = Math;
const [SUN, HIGH] = [-128 * RAD, 38 * RAD];
/** The same numbers are in studio/shots/works.py, where the building site is made. */
export const WORKS = {
  plate: { left: -58, right: 58, bottom: -38, top: 46 },
  eye: new Vector3(0, 2.1, 0),
  sun: new Vector3(sin(SUN) * cos(HIGH), sin(HIGH), -cos(SUN) * cos(HIGH)),
  /** The trench that has to be filled: left, right, near, far. */
  trench: { left: -1.75, right: 0.75, near: 5.10, far: 6.85 },
} as const;

/** A place on the ground: so far to the right, and so far ahead. */
export const spot = (right: number, ahead: number, high = 0): Vector3 => new Vector3(right, high, -ahead);

/** The ground is only in the picture, but it hides whatever is under it. Round the trench there is a hole in it. */
export function ground(): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const { left, right, near, far } = WORKS.trench;
  for (const [l, r, n, f] of [[-40, 40, -4, near], [-40, left, near, far], [right, 40, near, far], [-40, 40, far, 70]] as const) {
    const part = new Mesh(new PlaneGeometry(r - l, f - n), nothing);
    part.rotation.x = -Math.PI / 2;
    part.position.copy(spot((l + r) / 2, (n + f) / 2, -0.012));
    part.renderOrder = -3;
    all.add(part);
  }
  return all;
}
