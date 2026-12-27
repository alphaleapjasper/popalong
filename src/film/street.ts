import { BoxGeometry, ExtrudeGeometry, Group, Mesh, MeshBasicMaterial, Path, Shape, Vector3 } from 'three';
import { RAD } from './Film';

const { asin, cos, sin } = Math;
/** A place on the ground: so far to the right, and so far ahead. */
export const spot = (right: number, ahead: number, high = 0): Vector3 => new Vector3(right, high, -ahead);
const sunAt = (right: number, high: number): Vector3 => new Vector3(sin(right * RAD) * cos(high * RAD), sin(high * RAD), -cos(right * RAD) * cos(high * RAD));

/** The street of the fire station. The same numbers are in studio/shots/street.py, where it is built. */
export const STREET = { plate: { left: -58, right: 58, bottom: -38, top: 46 }, front: 21, half: 11, gates: [-7, 0, 7], road: [4.2, 11.2] } as const;
/** The gate that stands open: how wide it is, how high at its sides, and how much higher in the middle. */
const GATE = { x: -7, wide: 4.3, high: 4.3, rise: 0.75 } as const;

/** The second page: from the pavement on the other side, one looks straight at the station. */
export const ACROSS = { eye: new Vector3(0, 1.35, 0), sun: sunAt(-128, 30) } as const;

/** The front of the station is only in the picture. It hides whoever is behind it, and keeps the sun out of the hall. */
export function station(): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const add = (mesh: Mesh, casts = true): void => { mesh.castShadow = casts; mesh.renderOrder = -3; all.add(mesh); };
  const { x, wide, high, rise } = GATE;
  const { front, half } = STREET;
  const wall = new Shape([[-half, 0], [half + 3.9, 0], [half + 3.9, 11], [-half, 11]].map(([a, b]) => ({ x: a, y: b }) as never));
  // An opening with a flat arch on top.
  const r = (wide * wide / 4 + rise * rise) / (2 * rise);
  const a = asin(wide / 2 / r);
  const hole = new Path().moveTo(x - wide / 2, 0).lineTo(x - wide / 2, high);
  for (let i = 0; i <= 24; i += 1) { const t = -a + (2 * a * i) / 24; hole.lineTo(x + r * sin(t), high + rise - r + r * cos(t)); }
  hole.lineTo(x + wide / 2, 0);
  wall.holes.push(hole);
  const mesh = new Mesh(new ExtrudeGeometry(wall, { depth: 0.44, bevelEnabled: false }), nothing);
  mesh.position.copy(spot(0, front + 0.44));
  add(mesh);
  const box = (at: Vector3, w: number, h: number, d: number): void => { const b = new Mesh(new BoxGeometry(w, h, d), nothing); b.position.copy(at); add(b); };
  // The leaves of the gate, folded back on either side, and the roof of the hall.
  for (const s of [-1, 1]) box(spot(x + s * (wide / 2 + 0.06), front - 0.58, 2.3), 0.13, 4.54, 1.1);
  box(spot(x, front + 7.2, 5.3), 7, 0.1, 13.4);
  return all;
}

/** The third page: one stands with one's back to the station, and looks over the forecourt at the road and the park. */
export const YARD = { eye: new Vector3(0, 1.35, 0), sun: sunAt(-52, 34) } as const;

/** The fourth page: high up in a tree on the pavement, one looks along the front of the station, and down at the fire engine. */
export const PERCH = { eye: new Vector3(0, 7.4, 0), sun: sunAt(120, 38), plate: { left: -58, right: 58, bottom: -54, top: 30 } } as const;
/** The bough the kitten has climbed to: its middle, and how thick it is there. */
const LINE = [[1.98, 2.98, -0.50, 0.135], [1.55, 2.80, -0.40, 0.100], [1.05, 2.60, -0.36, 0.082], [0.55, 2.42, -0.355, 0.068], [0.15, 2.32, -0.33, 0.046], [-0.16, 2.27, -0.27, 0.007]] as const;
export const BOUGH = LINE.map(([right, ahead, high, thick]) => ({ at: spot(right, ahead, PERCH.eye.y + high), thick }));

/** The fifth page: on the pavement by the park, when the sun is low. The pavement is the ground here, and the road lies a little below it. */
export const DUSK = { eye: new Vector3(0, 1.24, 0), sun: sunAt(-42, 13), fire: spot(-1.35, 5.4), road: -0.11 } as const;
