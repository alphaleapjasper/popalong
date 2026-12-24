import { BufferAttribute, BufferGeometry, Matrix4, SkinnedMesh, type Bone, type Mesh, type Object3D } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { drawing } from './matter';
import { surfaceNumber } from './surfaces';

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

/** The faces a model came with, before any were taken out. */
export const allFaces = (geometry: BufferGeometry): BufferAttribute | null => (geometry.userData.faces as BufferAttribute | undefined) ?? geometry.index;

/** Takes out whatever is drawn in another way: flames, which are all puffs with nothing solid in the middle, and window glass. */
function sortFaces(geometry: BufferGeometry): void {
  const { index } = geometry;
  const [kind, surf] = [geometry.getAttribute('_kind'), geometry.getAttribute('_surf')];
  if (drawing.byHand || !index || !kind || !surf) return;
  const [vapour, glass] = [surfaceNumber('vapour'), surfaceNumber('glass')];
  const kept: number[] = [];
  const panes: number[] = [];
  for (let i = 0; i < index.count; i += 3) {
    const corners = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
    const isIt = (number: number, also: (corner: number) => boolean = () => true): boolean => corners.filter((corner) => Math.round(kind.getX(corner)) % 64 === number && also(corner)).length > 1;
    if (isIt(glass)) panes.push(...corners);
    else if (!isIt(vapour, (corner) => surf.getZ(corner) > 0.5)) kept.push(...corners);
  }
  if (kept.length === index.count) return;
  geometry.userData.faces = index;
  geometry.setIndex(kept);
  if (panes.length) geometry.userData.glass = new BufferAttribute(new Uint32Array(panes), 1);
}

const copies = new WeakMap<BufferGeometry, number>();

/** A copy of a shape, to which a few things can be added. The graphics chip holds one set of points for all of them, until the last copy goes. */
export class SharedShape extends BufferGeometry {
  private isGone = false;

  constructor(private readonly original: BufferGeometry) {
    super();
    this.setIndex(original.index);
    for (const [name, attribute] of Object.entries(original.attributes)) this.setAttribute(name, attribute);
    this.boundingSphere = original.boundingSphere;
    copies.set(original, (copies.get(original) ?? 0) + 1);
  }

  override dispose(): void {
    if (this.isGone) return;
    this.isGone = true;
    const left = (copies.get(this.original) ?? 1) - 1;
    copies.set(this.original, left);
    if (left > 0) {
      // Throwing away a shape throws away all its points, and somebody is still using these.
      this.setIndex(null);
      for (const name of Object.keys(this.original.attributes)) this.deleteAttribute(name);
    }
    super.dispose();
  }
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
    sortFaces(found.geometry);
    return { mesh: found, bones: first ?? null, notes };
  }
  unpackPoints(found.geometry, found.matrixWorld);
  found.position.set(0, 0, 0);
  found.quaternion.identity();
  found.scale.setScalar(1);
  sortFaces(found.geometry);
  return { mesh: found, bones: null, notes };
}
