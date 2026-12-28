import { Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { during, over, type Script } from '../core/script';
import { Puppy, type Kind } from './Puppy';

/** Short hair, legs like stilts, ears that hear everything, and a tail that is a brush. */
const DEER: Kind = { skin: 'deer', pelt: { apart: 0.0018, layers: 12, stands: 0.45, lies: 1.15, soft: 0.6, deep: 0.45 }, size: 1.55, head: 1.16, neck: 1, pricked: true, gaze: 0.5, tail: { quick: 0.8, wide: 0.5, high: 0.1 } };

const { cos, sin } = Math;
const LEGS = ['foreL', 'foreR', 'hindL', 'hindR'] as const;
const DOWN = { high: -0.415, ahead: 0.0, tip: 0.0, curl: 0.10, bend: 0.25 };
const REACH = { hind: 0.20, fore: 0.385 };

/** A young deer. It has the bones of the puppy, only much longer, and moves by the same rules. */
export class Fawn extends Puppy {
  constructor(file: GLTF) {
    super(file, DEER);
    this.wag(0.2);
    this.lidded([0.27, 0.125, 0.048], new Vector3(0.0345, 0.8210, 0.2290), 0.0178, 0.70);
  }
  /** First on its knees, and then all of it. */
  *lies(seconds = 1.6): Script { this.wag(0.05); yield* during(this.into(seconds, DOWN, REACH), over(seconds * 0.98, (t) => { for (const k of LEGS) this.paws[k].roll = (k.startsWith('hind') ? -1.2 : 0.9) * t; })); }
  /** Already asleep, without anybody having seen how. */
  rests(): void {
    this.wag(0.05);
    Object.assign(this.pose, DOWN);
    const ahead = new Vector3(sin(this.facing), 0, cos(this.facing));
    for (const k of LEGS) { const hind = k.startsWith('hind'); this.paws[k].at.copy(this.spot(this.place, this.facing, k)).addScaledVector(ahead, hind ? REACH.hind : REACH.fore); Object.assign(this.paws[k], { up: 0, roll: hind ? -1.2 : 0.9 }); }
    this.sleep = 1;
  }
}
