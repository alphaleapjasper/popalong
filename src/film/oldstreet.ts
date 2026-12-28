import { BoxGeometry, ExtrudeGeometry, Group, Mesh, MeshBasicMaterial, Path, Shape, Vector3 } from 'three';
import { RAD } from './Film';

const { asin, atan2, cos, sin } = Math;

/** The street of the old fire station. One looks a little to the right of where it goes. The same numbers are in studio/shots/oldstreet.py, where it is built. */
export const OLD = {
  plate: { left: -58, right: 58, bottom: -38, top: 46 }, way: 21 * RAD, eye: new Vector3(0, 1.35, 0),
  /** Where the sun is: to the right of what one looks at, and how high. */
  sun: ((right: number, high: number) => new Vector3(sin(right) * cos(high), sin(high), -cos(right) * cos(high)))(-118 * RAD, 11 * RAD),
  /** The front of the station, the middle of it along the street, half its width, and its gates. */
  side: 11, middle: 20, half: 10.6, gates: [26.6, 20, 13.4], gate: { wide: 4.2, high: 3.9, rise: 0.95 },
  /** Between these two houses the sun gets into the street. */
  gap: [-0.5, 25] as const,
} as const;

/** A place in the street: so far across it, towards the station, and so far along it, away from us. */
export const down = (across: number, along: number, high = 0): Vector3 => new Vector3(across * cos(OLD.way) - along * sin(OLD.way), high, -(across * sin(OLD.way) + along * cos(OLD.way)));
/** Which way somebody looks who looks that way in the street. */
export const facing = (across: number, along: number): number => { const v = down(across, along); return atan2(v.x, v.z); };

/** What is only in the picture: the station, which hides whoever is behind it, the row of houses at the far end, and those that keep the sun out. */
export function walls(): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const { side, middle, half, gates, gate: { wide, high, rise } } = OLD;
  const put = (mesh: Mesh, casts: boolean): void => { mesh.castShadow = casts; mesh.renderOrder = -3; all.add(mesh); };
  /** Its corners are given in the street. */
  const box = ([x0, x1]: readonly [number, number], [y0, y1]: readonly [number, number], [z0, z1]: readonly [number, number], casts = true): void => {
    const mesh = new Mesh(new BoxGeometry(x1 - x0, z1 - z0, y1 - y0), nothing);
    mesh.position.copy(down((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2));
    mesh.rotation.y = -OLD.way + 2 * OLD.way;
    put(mesh, casts);
  };
  // The front of the station, with the opening of the gate that is not shut.
  const [open] = [gates[2]];
  const wall = new Shape([[middle - half, 0], [middle + half + 3.9, 0], [middle + half + 3.9, 11], [middle - half, 11]].map(([a, b]) => ({ x: a, y: b }) as never));
  const r = (wide * wide / 4 + rise * rise) / (2 * rise);
  const a = asin(wide / 2 / r);
  const hole = new Path().moveTo(open - wide / 2, 0).lineTo(open - wide / 2, high);
  for (let i = 0; i <= 24; i += 1) { const t = -a + (2 * a * i) / 24; hole.lineTo(open + r * sin(t), high + rise - r + r * cos(t)); }
  hole.lineTo(open + wide / 2, 0);
  wall.holes.push(hole);
  const front = new Mesh(new ExtrudeGeometry(wall, { depth: 0.44, bevelEnabled: false }), nothing);
  // Drawn from left to right, and turned so that left to right goes away from us.
  front.position.copy(down(side, 0));
  front.rotation.y = Math.PI / 2 + OLD.way;
  // Their own shadows are in the picture already.
  put(front, false);
  for (const s of [-1, 1]) { const y = open + s * (wide / 2 + 0.1); box([side - 1.15, side - 0.1], [y - 0.09, y + 0.09], [0, high], false); }
  // The houses on the left, further away than anybody goes, and the shade of those next to us.
  box([-24, -17.5], [32.8, 53.2], [0, 11], false);
  box([-28.5, -17.5], [OLD.gap[1], 60], [0, 10.5]);
  box([-28.5, -17.5], [-45, OLD.gap[0]], [0, 11]);
  return all;
}

/** Where the sun gets between the houses: a piece of a shader that says it for a place `p`, from 0 to 1. */
export const SUNNY = ((): string => {
  const { x, z } = OLD.sun.clone().applyAxisAngle(new Vector3(0, 1, 0), -OLD.way);
  const [slant, c, s] = [-z / x, cos(OLD.way), sin(OLD.way)].map((v) => v.toFixed(5));
  const [near, far] = OLD.gap;
  // Across the street and along it. The near house shades the street with its further corner, and the far one with its nearer corner.
  return `float x = p.x * ${c} - p.z * ${s}, y = -p.x * ${s} - p.z * ${c}; return smoothstep(-0.12, 0.12, y - ${near.toFixed(2)} - (x + 28.5) * ${slant}) * smoothstep(0.3, -0.3, y - ${far.toFixed(2)} - (x + 17.5) * ${slant});`;
})();
