import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { over, type Script } from '../core/script';
import { Puppy, type Kind } from './Puppy';

const { min, PI, sin } = Math;
/** Soft and long hair, a large head, ears that stand up, and a tail with a mind of its own. */
const CAT: Kind = { skin: 'kitten', pelt: { apart: 0.0015, layers: 13, stands: 0.60, lies: 1.05, soft: 0.5, deep: 0.60 }, size: 0.70, head: 1.15, neck: 0.72, pricked: true, tail: { quick: 0.32, wide: 1.25, high: 0.35 } };

/** A young tabby. It has the bones of the puppy, and moves by the same rules, but it is a cat. */
export class Kitten extends Puppy {
  constructor(file: GLTF) {
    super(file, CAT);
    this.wag(0.5);
  }

  /** Miaow! It opens its mouth, and slowly closes it again. */
  *meow(seconds = 0.75): Script {
    yield* over(seconds, (t) => this.show({ open: min(1, sin(PI * t ** 0.7) * 1.2) }), (t) => t);
    this.show({ open: 0 });
  }
}
