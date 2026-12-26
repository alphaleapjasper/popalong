import { BoxGeometry, Group, Mesh, MeshBasicMaterial, Vector3 } from 'three';
import { RAD } from './Film';

const { cos, sin } = Math;
const [SUN, HIGH] = [-164 * RAD, 21 * RAD];
/** A place on the ground: so far to the right, and so far ahead. */
export const spot = (right: number, ahead: number, high = 0): Vector3 => new Vector3(right, high, -ahead);

/** The same numbers are in studio/shots/square.py, where the square is built. */
export const SQUARE = {
  plate: { left: -58, right: 58, bottom: -38, top: 46 },
  eye: new Vector3(0, 1.45, 0),
  sun: new Vector3(sin(SUN) * cos(HIGH), sin(HIGH), -cos(SUN) * cos(HIGH)),
  /** The middle of the top of the chimney that smokes. */
  chimney: spot(7.6, 35.6, 13.1),
} as const;

/** Where the rain is still standing: right, ahead, how wide and how deep. */
const POOLS = [[-1.4, 6.5, 2.5, 0.75], [3.0, 5.6, 1.9, 0.55], [-5.4, 7.2, 1.3, 0.5], [0.7, 9.3, 2.4, 0.6], [6.6, 10.6, 2.8, 0.9], [-4.6, 14.6, 2.6, 0.8], [-3.4, 20, 3.2, 1.1], [-7.5, 28, 2.6, 1.6], [4.6, 23, 3.6, 1.1], [-1.2, 3.5, 1.0, 0.30], [10.5, 17, 2.6, 1.0], [-10, 41, 2.0, 3.0]] as const;
/** Whether somebody at this place has wet feet. */
export const inPool = ({ x, z }: Vector3): boolean => POOLS.some(([right, ahead, wide, deep]) => ((x - right) / wide) ** 2 + ((-z - ahead) / deep) ** 2 < 1);

/** The houses are only in the picture, but they keep the low sun off the street. As left, right, near, far and high. */
export function houses(): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  for (const [left, right, near, far, high] of [[-24, -13.5, 18.8, 30, 11.5], [-26, -14.7, 30, 40, 11.5], [-27, -16.1, 40, 50, 11.5], [-29, -18.6, 50, 70, 11.5]] as const) {
    const house = new Mesh(new BoxGeometry(right - left, high, far - near), nothing);
    house.position.copy(spot((left + right) / 2, (near + far) / 2, high / 2));
    house.castShadow = true;
    house.renderOrder = -3;
    all.add(house);
  }
  return all;
}
