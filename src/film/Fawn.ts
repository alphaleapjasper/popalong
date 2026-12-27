import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { Puppy, type Kind } from './Puppy';

/** Short hair, legs like stilts, ears that hear everything, and a tail that is a brush. */
const DEER: Kind = { skin: 'deer', pelt: { apart: 0.0018, layers: 12, stands: 0.45, lies: 1.15, soft: 0.6, deep: 0.45 }, size: 1.55, head: 1.16, neck: 1, pricked: true, gaze: 0.5, tail: { quick: 0.8, wide: 0.5, high: 0.1 } };

/** A young deer. It has the bones of the puppy, only much longer, and moves by the same rules. */
export class Fawn extends Puppy {
  constructor(file: GLTF) {
    super(file, DEER);
    this.wag(0.2);
  }
}
