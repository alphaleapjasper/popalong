import { CatmullRomCurve3, Color, Mesh, MeshStandardMaterial, Quaternion, TubeGeometry, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, during, over, wait, type Script } from '../core/script';
import { Puppy, type Kind } from './Puppy';

const { PI, sin } = Math;
/** Short, thick hair with black ends. Its ears stand up, and its tail is hardly there. When it races, both hind paws push at once, and land before the front ones. */
const HARE: Kind = {
  skin: 'hare', pelt: { apart: 0.0017, layers: 15, stands: 0.55, lies: 1.10, soft: 0.6, deep: 0.36 }, size: 1.25, head: 1.18, neck: 1, pricked: true, tail: { quick: 0.3, wide: 0.3, high: 0 },
  race: { duty: 0.24, beats: { hindL: 0, hindR: 0.05, foreR: 0.50, foreL: 0.62 }, high: 1.7, tip: 1.35, curl: 1.45 }, sweep: 1.0, gaze: 0.91,
};
/** All of a hind foot on the ground, up to the heel. */
const FLAT = -0.80;
const LEGS = ['foreL', 'foreR', 'hindL', 'hindR'] as const;

/** The hare. It has the bones of the puppy and the fox, and hind legs that are twice as long as it needs. */
export class Hare extends Puppy {
  private readonly lashes: Mesh[] = [];
  constructor(file: GLTF) {
    super(file, HARE);
    this.wag(0.15);
    // Where its lids meet when they are shut there is a dark line, and lashes.
    const head = this.joints.get('head');
    const dark = new MeshStandardMaterial({ color: new Color(0.020, 0.010, 0.006), roughness: 0.8 });
    if (head) for (const side of [1, -1]) {
      const at = Array.from({ length: 13 }, (_, i) => { const u = (i - 6) / 6; const [a, e] = [0.91 + u * 1.02, -0.30 - 0.34 * (1 - u * u)]; return new Vector3(side * (0.0335 + 0.0152 * sin(a) * Math.cos(e)), 0.4270 + 0.0152 * sin(e), 0.2360 + 0.0152 * Math.cos(a) * Math.cos(e)).sub(head.at).applyQuaternion(new Quaternion().copy(head.rest).invert()); });
      const line = new Mesh(new TubeGeometry(new CatmullRomCurve3(at), 24, 0.00085, 6), dark);
      line.visible = false;
      this.lashes.push(line);
      head.bone.add(line);
    }
    // Its lids have the colour of its face.
    this.root.traverse((part) => { const { material } = part as Mesh; if (material instanceof MeshStandardMaterial && material.name.startsWith('lid')) material.color.setRGB(0.36, 0.215, 0.105); });
  }

  override update(dt: number, time: number): void { super.update(dt, time); for (const line of this.lashes) line.visible = this.sleep > 0.8; }

  /** On its haunches, with its front straight up: look at me! */
  override *sit(): Script { yield* this.into(0.34, { high: -0.118, ahead: -0.045, tip: -0.72, curl: 0.12 }, { hind: 0.095, fore: -0.050 }); }
  override *rise(): Script { yield* this.into(0.28, { high: 0, ahead: 0, tip: 0, curl: 0 }, { hind: 0, fore: 0 }); }

  /** A place on its head: right, up and ahead, as it was made. */
  private onHead(x: number, y: number, z: number): Vector3 {
    const head = this.joints.get('head');
    return head ? head.bone.localToWorld(new Vector3(x, y, z).sub(head.at).applyQuaternion(new Quaternion().copy(head.rest).invert())) : this.place.clone();
  }
  get nose(): Vector3 { return this.onHead(0, 0.408, 0.306); }
  get brow(): Vector3 { return this.onHead(0, 0.47, 0.20); }
  get isAsleep(): boolean { return this.sleep > 0.5; }

  /** Down on its belly, with its paws under it. */
  *lies(seconds = 0.6): Script { for (const k of ['hindL', 'hindR'] as const) this.paws[k].roll = FLAT; yield* this.into(seconds, { high: -0.182, ahead: 0.010, tip: 0.05, curl: 0.18 }, { hind: 0.150, fore: 0.115 }); }
  /** Only for a moment. It is so far ahead, after all. */
  *nods(seconds = 0.8): Script { yield* over(seconds, (t) => { this.sleep = t; }); }
  /** Fast asleep already, without anybody having seen how. */
  dozes(): void {
    Object.assign(this.pose, { high: -0.182, ahead: 0.010, tip: 0.05, curl: 0.18 });
    for (const k of LEGS) { this.paws[k].at.copy(this.spot(this.place, this.way, k)).add(new Vector3(sin(this.way), 0, Math.cos(this.way)).multiplyScalar(k.startsWith('hind') ? 0.150 : 0.115)); Object.assign(this.paws[k], { up: 0, roll: k.startsWith('hind') ? FLAT : 0 }); }
    this.sleep = 1;
  }
  /** What was that? */
  *starts(): Script {
    this.show({ wide: 1, smile: 0 });
    yield* over(0.12, (t) => { this.sleep = 1 - t; this.pose.high = -0.182 + 0.050 * t; this.pose.tip = 0.05 - 0.22 * t; });
    yield* over(0.25, (t) => { this.pose.high = -0.132 - 0.012 * t; });
  }
  /** Nothing. Good night. */
  *settles(): Script {
    const { high, tip } = this.pose;
    this.show({ wide: 0, open: 0.8 });
    yield* wait(0.55);
    this.show({ open: 0 });
    yield* over(0.7, (t) => { this.pose.high = high + (-0.182 - high) * t; this.pose.tip = tip + (0.05 - tip) * t; this.sleep = t; });
  }
  /** It runs in its dream: its paws twitch. */
  *dreams(seconds = 1.6): Script {
    yield* over(seconds, (t) => { const k = sin(PI * t); LEGS.forEach((leg, i) => { this.paws[leg].up = 0.020 * k * Math.max(0, sin(t * seconds * 24 + i * 1.7)); }); this.pose.aside = 0.003 * k * sin(t * seconds * 24); }, curves.even);
    for (const leg of LEGS) this.paws[leg].up = 0;
    this.pose.aside = 0;
  }
  /** Quite out of breath. */
  *puffs(seconds: number): Script { this.pant(1); this.show({ open: 0.5 }); yield* during(wait(seconds), over(seconds, (t) => { this.pose.high = -0.012 + 0.010 * sin(t * seconds * 15); }, curves.even)); this.pose.high = 0; this.show({ open: 0 }); }
}
