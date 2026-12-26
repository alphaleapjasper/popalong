import { BoxGeometry, Group, Mesh, MeshBasicMaterial, Vector3 } from 'three';
import { RAD } from './Film';

const { cos, sin } = Math;
const [SUN, HIGH] = [64 * RAD, 8 * RAD];
/** A place on the ground: so far to the right, and so far ahead. */
export const spot = (right: number, ahead: number, high = 0): Vector3 => new Vector3(right, high, -ahead);

/** The same numbers are in studio/shots/airfield.py, where the airfield is built. */
export const FIELD = {
  plate: { left: -58, right: 58, bottom: -38, top: 46 },
  eye: new Vector3(0, 1.5, 0),
  sun: new Vector3(sin(SUN) * cos(HIGH), sin(HIGH), -cos(SUN) * cos(HIGH)),
} as const;

/** The posts of the old fence beside the lane, from the town to us. studio/shots/airfield.py says where it has put them. */
const POSTS = [[-17.27, 91.1], [-17.13, 88.43], [-16.94, 85.75], [-16.7, 83.08], [-16.41, 80.41], [-16.07, 77.75], [-15.68, 75.1], [-15.23, 72.45], [-14.74, 69.82], [-14.2, 67.2], [-13.63, 64.6], [-13.02, 62.02], [-12.38, 59.45], [-11.72, 56.91], [-11.06, 54.39], [-10.41, 51.89], [-9.72, 49.28], [-8.89, 46.59], [-7.91, 43.93], [-6.79, 41.33], [-5.56, 38.83], [-4.31, 36.47], [-3.2, 34.33], [-2.4, 32.4], [-1.71, 30.19], [-1.24, 28.05], [-0.98, 25.86], [-0.86, 23.81], [-1.11, 22.99], [-1.75, 22.15], [-3.33, 20.8], [-5.24, 19.56], [-7.48, 18.08]] as const;

/** The fence is only in the picture, but it hides whoever goes past behind it. */
export function fence(): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  POSTS.forEach(([right, ahead], i) => {
    const post = new Mesh(new BoxGeometry(0.12, 1.12, 0.12), nothing);
    post.position.copy(spot(right, ahead, 0.56));
    all.add(post);
    const before = POSTS[i - 1];
    if (!before) return;
    const [a, b] = [spot(before[0], before[1]), spot(right, ahead)];
    for (const high of [0.96, 0.54]) {
      const rail = new Mesh(new BoxGeometry(0.035, 0.11, a.distanceTo(b)), nothing);
      rail.position.copy(a).add(b).multiplyScalar(0.5).setY(high);
      rail.lookAt(b.x, high, b.z);
      all.add(rail);
    }
  });
  for (const part of all.children) part.renderOrder = -3;
  return all;
}
