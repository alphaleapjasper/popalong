import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { Puppy, type Kind } from './Puppy';

/** Long hair, a sharp nose, black stockings, and a tail that is never quite still. */
const FOX: Kind = { skin: 'fox', pelt: { apart: 0.0021, layers: 15, stands: 0.52, lies: 1.15, soft: 0.55, deep: 0.46 }, size: 1.32, head: 1.22, neck: 0.74, pricked: true, tail: { quick: 0.42, wide: 0.7, high: 0 } };

/** The fox. It has the bones of the puppy, only longer, and moves by the same rules. */
export class Fox extends Puppy {
  constructor(file: GLTF) {
    super(file, FOX);
    this.wag(0.35);
  }
}
