import { BoxGeometry, CylinderGeometry, Group, Mesh, MeshBasicMaterial, Vector3 } from 'three';
import { RAD } from './Film';

const { cos, sin } = Math;
/** The same numbers are in studio/shots/town.py, where the street is built. */
export const TOWN = {
  plate: { left: -58, right: 58, bottom: -38, top: 46 },
  eye: new Vector3(0, 1.25, 0),
  /** Our kerb, the other one, the houses on the other side and those on ours. */
  kerb: 3.0, other: 10.4, faces: 13.0, ours: -1.7,
  sun: new Vector3(sin(131 * RAD) * cos(41 * RAD), sin(41 * RAD), -cos(131 * RAD) * cos(41 * RAD)),
  stop: [12.4, 2.62],
} as const;
const BEND = 26 * RAD;
/** Along the street, away from us, and across it, to the other side. */
const [ALONG, ACROSS] = [new Vector3(sin(BEND), 0, -cos(BEND)), new Vector3(-cos(BEND), 0, -sin(BEND))];

/** A place in the street: so far along it, so far across it, and so high. */
export const street = (along: number, across: number, high = 0): Vector3 => new Vector3(0, high, 0).addScaledVector(ALONG, along).addScaledVector(ACROSS, across);
/** Which way somebody looks who comes down the street towards us, in radians, and who goes up it. */
export const DOWN = Math.atan2(-ALONG.x, -ALONG.z);
export const UP = Math.atan2(ALONG.x, ALONG.z);

/** Houses and posts that are only in the picture: they hide whoever goes behind them, and keep the sun off whoever comes past. */
export function unseen(): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const add = (mesh: Mesh, at: Vector3, order = -3): void => {
    mesh.position.copy(at);
    mesh.rotation.y = DOWN;
    mesh.castShadow = true;
    mesh.renderOrder = order;
    all.add(mesh);
  };
  // The houses on our side, up to the lane that the bus comes out of, and those beyond it.
  for (const [from, to, high] of [[19.4, 53.4, 12.5], [61, 105, 12.5]] as const) add(new Mesh(new BoxGeometry(14, high, to - from), nothing), street((from + to) / 2, TOWN.ours - 7, high / 2));
  add(new Mesh(new CylinderGeometry(0.0265, 0.0265, 2.72, 8), nothing), street(TOWN.stop[0], TOWN.stop[1], 1.36));
  for (const along of [21, 36, 54]) add(new Mesh(new CylinderGeometry(0.05, 0.09, 4.2, 8), nothing), street(along, 2.45, 2.1));
  return all;
}
