import { BoxGeometry, CylinderGeometry, Group, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, PlaneGeometry, Vector3 } from 'three';
import { RAD } from './Film';

const { cos, PI, sin } = Math;
const [SUN, HIGH, SLANT] = [-113 * RAD, 35 * RAD, 5 * RAD];
/** The same numbers are in studio/shots/river.py, where the river is made. */
export const RIVER = {
  plate: { left: -58, right: 58, bottom: -38, top: 46 },
  eye: new Vector3(0, 1.65, 0),
  /** Where the quay ends, how high the water stands, how high the rails on the viaduct are, and how far away its near side is. */
  edge: 7.6, water: -0.95, rails: 9.6, far: 38.6, deep: 4.6,
  sun: new Vector3(sin(SUN) * cos(HIGH), sin(HIGH), -cos(SUN) * cos(HIGH)),
} as const;
const [ALONG, ACROSS] = [new Vector3(cos(SLANT), 0, -sin(SLANT)), new Vector3(-sin(SLANT), 0, -cos(SLANT))];

/** A place on the ground: so far to the right, and so far ahead. */
export const spot = (right: number, ahead: number, high = 0): Vector3 => new Vector3(right, high, -ahead);
/** A place on the viaduct: so far along it, and so far across from its near side. */
export const viaduct = (along: number, across: number = RIVER.deep / 2, high: number = RIVER.rails): Vector3 => new Vector3(0, high, -RIVER.far).addScaledVector(ALONG, along).addScaledVector(ACROSS, across);
/** Which way a train looks that goes over it to the right. */
export const EASTWARDS = Math.atan2(ALONG.x, ALONG.z);

/** What is only in the picture, but stands in front of somebody who is alive: the wall and the railing of the viaduct, and the water round the boat. */
export function unseen(): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const add = (mesh: Mesh, at: Vector3, turn = EASTWARDS - PI / 2): void => { mesh.position.copy(at); mesh.rotation.y = turn; mesh.renderOrder = -3; all.add(mesh); };
  add(new Mesh(new BoxGeometry(330, 0.9, 0.40), nothing), viaduct(0, 0.06, 9.52 - 0.45));
  for (const [high, wide] of [[10.5, 0.05], [10.03, 0.03]] as const) add(new Mesh(new CylinderGeometry(wide / 2, wide / 2, 330, 6).rotateZ(PI / 2), nothing), viaduct(0, 0.06, high));
  const bay = 12.4;
  const posts = new InstancedMesh(new CylinderGeometry(0.0225, 0.0225, 1.0, 6), nothing, 27 * 8);
  const at = new Matrix4();
  for (let i = 0; i < 27; i += 1) for (let k = 0; k < 8; k += 1) posts.setMatrixAt(i * 8 + k, at.setPosition(viaduct((i - 13.5) * bay + 3 + (k * bay) / 8, 0.06, 10.0)));
  posts.renderOrder = -3;
  posts.frustumCulled = false;
  all.add(posts);
  const water = new Mesh(new PlaneGeometry(140, 40), nothing);
  water.rotation.x = -PI / 2;
  water.position.copy(spot(0, 27, RIVER.water));
  water.renderOrder = -3;
  all.add(water);
  return all;
}
