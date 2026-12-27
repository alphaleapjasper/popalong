import { Matrix4, Quaternion, Vector3, type Object3D } from 'three';

const [a, b, c, to, side, elbow, now, want] = Array.from({ length: 8 }, () => new Vector3()) as [Vector3, Vector3, Vector3, Vector3, Vector3, Vector3, Vector3, Vector3];
const [turn, above, own, was] = [new Quaternion(), new Quaternion(), new Quaternion(), new Quaternion()];
const basis = new Matrix4();

/** Turns a part about its own joint, as seen from the outside, and leaves everything above it alone. */
export function turnBy(part: Object3D, by: Quaternion): void {
  part.updateWorldMatrix(true, false);
  part.getWorldQuaternion(own).premultiply(by);
  (part.parent as Object3D).getWorldQuaternion(above).invert();
  part.quaternion.copy(above.multiply(own));
}

export function faceAs(part: Object3D, world: Quaternion, share = 1): void {
  part.updateWorldMatrix(true, false);
  (part.parent as Object3D).getWorldQuaternion(above).invert();
  part.quaternion.slerp(above.multiply(world), share);
}

/** Bends an arm or a leg so that its end is at a place. `pole` is the way the elbow or the knee points. `share` is how much of that is done. */
export function reach(upper: Object3D, lower: Object3D, end: Object3D, goal: Vector3, pole: Vector3, share = 1): void {
  if (share < 0.001) return;
  upper.updateWorldMatrix(true, true);
  a.setFromMatrixPosition(upper.matrixWorld);
  b.setFromMatrixPosition(lower.matrixWorld);
  c.setFromMatrixPosition(end.matrixWorld);
  to.copy(c).lerp(goal, share);
  const [long, short] = [a.distanceTo(b), b.distanceTo(c)];
  now.copy(to).sub(a);
  const far = Math.min(Math.max(now.length(), Math.abs(long - short) + 1e-4), (long + short) * 0.9985);
  now.normalize();
  // The elbow keeps pointing where it does by itself, as far as it is not told otherwise.
  side.copy(b).sub(a);
  side.addScaledVector(now, -side.dot(now)).normalize().lerp(want.copy(pole).addScaledVector(now, -pole.dot(now)).normalize(), share).normalize();
  const cos = (long * long + far * far - short * short) / (2 * long * far);
  elbow.copy(a).addScaledVector(now, long * cos).addScaledVector(side, long * Math.sqrt(Math.max(0, 1 - cos * cos)));
  turnBy(upper, turn.setFromUnitVectors(want.copy(b).sub(a).normalize(), side.copy(elbow).sub(a).normalize()));
  upper.updateWorldMatrix(false, true);
  b.setFromMatrixPosition(lower.matrixWorld);
  c.setFromMatrixPosition(end.matrixWorld);
  to.copy(a).addScaledVector(now, far);
  turnBy(lower, turn.setFromUnitVectors(want.copy(c).sub(b).normalize(), side.copy(to).sub(b).normalize()));
  lower.updateWorldMatrix(false, true);
}

/** A chain of many joints, such as a tail or a long neck, feels its way to a place: every joint turns a little, over and over, until its end is there. Then so much of that is kept. */
export function chase(chain: readonly Object3D[], end: Object3D, goal: Vector3, share: (i: number) => number, rounds = 5, lazy = 0.45): void {
  const before = chain.map((bone) => bone.quaternion.clone());
  const [from, way, wish, by, now2] = [new Vector3(), new Vector3(), new Vector3(), new Quaternion(), new Quaternion()];
  for (let round = 0; round < rounds; round += 1) for (const bone of chain) {
    if (bone === end) continue;
    bone.updateWorldMatrix(true, true);
    from.setFromMatrixPosition(bone.matrixWorld);
    way.setFromMatrixPosition(end.matrixWorld).sub(from).normalize();
    wish.copy(goal).sub(from).normalize();
    by.setFromUnitVectors(way, wish).slerp(IDLE, lazy);
    bone.getWorldQuaternion(now2).premultiply(by);
    bone.quaternion.copy((bone.parent as Object3D).getWorldQuaternion(by).invert().multiply(now2));
  }
  chain.forEach((bone, i) => bone.quaternion.copy(before[i]!.slerp(bone.quaternion, share(i))));
}
const IDLE = new Quaternion();

/** The turn that takes one pair of directions to another: which way something points, and which way its flat side is. */
export function aligned(way: Vector3, flat: Vector3, into: Quaternion): Quaternion {
  const x = new Vector3().copy(way).normalize();
  const z = new Vector3().crossVectors(x, flat).normalize();
  const y = new Vector3().crossVectors(z, x);
  return into.setFromRotationMatrix(basis.makeBasis(x, y, z));
}

export const between = (from: Quaternion, share: number): Quaternion => was.identity().slerp(from, share).clone();
