import { BoxGeometry, ExtrudeGeometry, Group, Mesh, MeshBasicMaterial, Path, Shape, Vector3 } from 'three';
import { RAD } from './Film';

const { cos, PI, sin } = Math;
const [SUN, HIGH] = [158 * RAD, 15 * RAD];
/** A place on the floor: so far to the right, and so far ahead. */
export const spot = (right: number, ahead: number, high = 0): Vector3 => new Vector3(right, high, -ahead);

/** The same numbers are in studio/shots/hall.py, where the hall is built. */
export const HALL = {
  plate: { left: -58, right: 58, bottom: -38, top: 46 },
  eye: new Vector3(0, 1.4, 0),
  sun: new Vector3(sin(SUN) * cos(HIGH), sin(HIGH), -cos(SUN) * cos(HIGH)),
  pole: spot(-1.15, 5.2),
  /** How wide the hole in the ceiling is, how high the ceiling, and where it ends on the right. */
  hole: 0.56, up: 3.95, slab: 1.15,
  /** The top of the chest of tools. */
  chest: spot(1.08, 5.25, 0.91),
} as const;

/** The gate and the ceiling are only in the picture. The one keeps the sun off whoever is too high up, and the other hides whoever is upstairs. */
export function building(): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const add = (mesh: Mesh, casts: boolean): void => { mesh.castShadow = casts; mesh.renderOrder = -3; all.add(mesh); };
  const [left, right, near, far] = [-5.4, HALL.slab, -0.6, 21];
  const floor = new Shape([[left, near], [right, near], [right, far], [left, far]].map(([x, y]) => ({ x, y }) as never));
  floor.holes.push(new Path().absarc(HALL.pole.x, -HALL.pole.z, HALL.hole, 0, 2 * PI, true));
  const slab = new Mesh(new ExtrudeGeometry(floor, { depth: 0.22, bevelEnabled: false, curveSegments: 40 }), nothing);
  slab.rotation.x = -PI / 2;
  slab.position.y = HALL.up;
  add(slab, true);
  const lintel = new Mesh(new BoxGeometry(14, 2.2, 0.5), nothing);
  lintel.position.copy(spot(1.1, -3.4, 5.6 + 1.1));
  add(lintel, true);
  return all;
}
