import { BufferAttribute, Matrix4, SkinnedMesh, type BufferGeometry, type Bone, type Mesh, type Object3D } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

/** How one bone is moved: turned in degrees, shifted, or scaled. */
export interface BonePose {
  readonly r?: readonly [number, number, number];
  readonly t?: readonly [number, number, number];
  readonly s?: readonly [number, number, number];
}
export type PoseName = 'a' | 'b';

/** What the sculptor wrote on the bottom of the model. */
export interface ModelNotes {
  /** Which way it likes to stand, in degrees. */
  readonly yaw: number;
  /** Resting (a) and tapped (b). */
  readonly poses: Readonly<Record<PoseName, Readonly<Record<string, BonePose>>>>;
  /** Parts that are out of sight in each pose. */
  readonly hidden: Readonly<Record<PoseName, readonly string[]>>;
  readonly blinks?: readonly string[];
}

/** A model fresh out of its box. Anything on screen is a copy of one of these. */
export interface Model {
  readonly mesh: Mesh<BufferGeometry> | SkinnedMesh<BufferGeometry>;
  readonly bones: Bone | null;
  readonly notes: ModelNotes;
}

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

/** Files store points as small whole numbers. Turn them back into real sizes, so every model is measured the same way. */
function unpackPoints(geometry: BufferGeometry, by: Matrix4): void {
  const packed = geometry.getAttribute('position');
  const points = new BufferAttribute(new Float32Array(packed.count * 3), 3);
  for (let i = 0; i < packed.count; i += 1) points.setXYZ(i, packed.getX(i), packed.getY(i), packed.getZ(i));
  geometry.setAttribute('position', points.applyMatrix4(by));
  geometry.computeBoundingSphere();
}

export async function openModel(file: ArrayBuffer): Promise<Model> {
  const { scene } = await loader.parseAsync(file, '');
  let mesh: Mesh<BufferGeometry> | null = null;
  scene.traverse((thing: Object3D) => {
    if ((thing as Mesh).isMesh) mesh = thing as Mesh<BufferGeometry>;
  });
  if (!mesh) throw new Error('There is nothing in this model.');
  const found = mesh as Mesh<BufferGeometry>;
  scene.updateMatrixWorld(true);
  const notes = scene.userData as ModelNotes;
  if (found instanceof SkinnedMesh) {
    // Points are stored relative to the first bone's rest place, scaled to fit.
    const [first] = found.skeleton.bones;
    const [inverse] = found.skeleton.boneInverses;
    if (first && inverse) unpackPoints(found.geometry, new Matrix4().multiplyMatrices(first.matrixWorld, inverse));
    found.skeleton.calculateInverses();
    found.bindMatrix.identity();
    found.bindMatrixInverse.identity();
    return { mesh: found, bones: first ?? null, notes };
  }
  unpackPoints(found.geometry, found.matrixWorld);
  found.position.set(0, 0, 0);
  found.quaternion.identity();
  found.scale.setScalar(1);
  return { mesh: found, bones: null, notes };
}
