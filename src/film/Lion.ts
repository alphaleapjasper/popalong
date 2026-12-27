import { Quaternion, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, during, over, type Script } from '../core/script';
import { Puppy, type Kind } from './Puppy';

const { abs, cos, PI, sin } = Math;
/** So many times larger than it was measured. A lion is not a cat. */
const K = 1.85;
/** Short hair, a mane, and a weight that one can hear. */
const LION: Kind = { skin: 'lion', pelt: { apart: 0.0021, layers: 14, stands: 0.45, lies: 1.10, soft: 0.6, deep: 0.45 }, size: 1.75 * K, head: 1.30, neck: 1, pricked: true, jaw: 0.52, tail: { quick: 0.25, wide: 0.55, high: 0 } };
const HIND = ['hindL', 'hindR'] as const;
const LEGS = ['foreL', 'foreR', 'hindL', 'hindR'] as const;
/** All of a hind foot on the ground, up to the heel. */
const FLAT = -1.22;
const DOWN = { high: -0.243 * K, ahead: 0.02 * K, tip: 0.02, curl: 0.12 };
const REACH = { hind: 0.16 * K, fore: 0.20 * K };
const SAT = { hind: 0.165 * K, fore: -0.085 * K };

/** The big lion. It has the bones of the puppy, and everything it does takes a little longer. */
export class Lion extends Puppy {
  constructor(file: GLTF) {
    super(file, LION);
    this.wag(0.2);
    this.lidded([0.40, 0.225, 0.085], new Vector3(0.0355, 0.5570, 0.3240).multiplyScalar(K), 0.0160 * K, 0.28);
  }
  private onHead(x: number, y: number, z: number): Vector3 {
    const head = this.joints.get('head');
    return head ? head.bone.localToWorld(new Vector3(x, y, z).multiplyScalar(K).sub(head.at).applyQuaternion(new Quaternion().copy(head.rest).invert())) : this.place.clone();
  }
  /** On top of its nose, on its brow, and on its crown, where a small friend can sit. */
  get nose(): Vector3 { return this.onHead(0, 0.545, 0.375); }
  get brow(): Vector3 { return this.onHead(0, 0.60, 0.29); }
  get crown(): Vector3 { return this.onHead(0, 0.640, 0.245); }
  /** Before its face. */
  get front(): Vector3 { return this.onHead(0, 0.50, 0.55); }
  /** Which way its head looks. */
  get gaze(): number { const [a, b] = [this.onHead(0, 0.5, 0.2), this.onHead(0, 0.5, 0.5)]; return Math.atan2(b.x - a.x, b.z - a.z); }
  /** Places on its back and its sides, for whatever lies on it: right, up and ahead, as it was made, and how large it is there. */
  *lumps(): Iterable<{ at: Vector3; r: number }> {
    const on = (name: string, x: number, y: number, z: number, r: number): { at: Vector3; r: number } => { const joint = this.joints.get(name)!; return { at: joint.bone.localToWorld(new Vector3(x, y, z).multiplyScalar(K).sub(joint.at).applyQuaternion(new Quaternion().copy(joint.rest).invert())), r: r * K * 0.62 }; };
    yield on('hips', 0, 0.36, -0.235, 0.185);
    yield on('spine', 0, 0.345, -0.13, 0.175);
    yield on('spine', 0, 0.345, -0.02, 0.180);
    yield on('chest', 0, 0.36, 0.09, 0.225);
    yield on('chest', 0, 0.40, 0.17, 0.245);
    yield on('neck', 0, 0.48, 0.21, 0.240);
    yield on('head', 0, 0.55, 0.255, 0.225);
    yield on('head', 0, 0.515, 0.355, 0.105);
    for (const s of ['L', 'R']) { const x = s === 'L' ? 1 : -1; yield on(`shin${s}`, x * 0.080, 0.215, -0.145, 0.085); yield on(`paw${s}`, x * 0.070, 0.03, -0.215, 0.080); yield on(`fore${s}`, x * 0.072, 0.20, 0.125, 0.080); yield on(`wrist${s}`, x * 0.070, 0.04, 0.15, 0.080); }
  }
  get isAsleep(): boolean { return this.sleep > 0.5; }

  override *sit(): Script {
    this.wag(0.2, 1.5);
    yield* during(this.into(0.8, { high: -0.200 * K, ahead: -0.085 * K, tip: -0.70, curl: 0.14 }, SAT), this.heels(-1.15, 0.8));
  }
  override *rise(): Script { this.wag(0.2); yield* during(this.into(0.8, { high: 0, ahead: 0, tip: 0, curl: 0 }, { hind: 0, fore: 0 }), this.heels(0, 0.8)); }
  *lies(seconds = 0.9): Script { this.wag(0.15, 1.8); yield* during(this.into(seconds, DOWN, REACH), this.heels(FLAT, seconds)); }
  private *heels(to: number, seconds: number): Script {
    const from = HIND.map((k) => this.paws[k].roll);
    yield* over(seconds * 0.98, (t) => { HIND.forEach((k, i) => { this.paws[k].roll = from[i]! + (to - from[i]!) * t; }); });
    for (const k of HIND) this.paws[k].roll = to;
  }
  /** Already sitting, or already lying, without anybody having seen how. */
  sits(): void { this.wag(0.2, 1.5); this.puts({ high: -0.200 * K, ahead: -0.085 * K, tip: -0.70, curl: 0.14 }, SAT, -1.15); }
  rests(asleep = false): void { this.wag(0.10, 1.8); this.puts(DOWN, REACH, FLAT); this.sleep = asleep ? 1 : 0; }
  private puts(pose: Partial<Puppy['pose']>, reach: { readonly hind: number; readonly fore: number }, roll: number): void {
    Object.assign(this.pose, pose);
    const ahead = new Vector3(sin(this.way), 0, cos(this.way));
    for (const k of LEGS) { this.paws[k].at.copy(this.spot(this.place, this.way, k)).addScaledVector(ahead, k.startsWith('hind') ? reach.hind : reach.fore); Object.assign(this.paws[k], { up: 0, roll: k.startsWith('hind') ? roll : 0 }); }
  }
  *dozes(seconds = 1): Script { yield* over(seconds, (t) => { this.sleep = t; }); }
  /** One eye, and then the other. */
  *wakes(seconds = 0.5): Script { yield* over(seconds, (t) => { this.sleep = 1 - t; }); }

  /** So loud that everything trembles. `loud` tells how loud it is just now, from 0 to 1. */
  *roars(seconds = 1.5, loud?: (much: number) => void): Script {
    const { tip, high } = this.pose;
    this.show({ smile: 0, cross: 0.9 });
    yield* over(0.42, (t) => { this.pose.tip = tip + 0.07 * t; this.pose.high = high - 0.02 * K * t; });
    this.show({ open: 1, wide: 0 });
    yield* over(seconds, (t) => {
      const k = Math.min(1, t * 6) * Math.min(1, (1 - t) * 4);
      this.pose.tip = tip + 0.07 * (1 - k) - 0.035 * k;
      this.pose.high = high - 0.02 * K * (1 - k);
      this.pose.aside = 0.004 * K * k * sin(t * seconds * 71);
      this.squint = 0.45 * k;
      loud?.(k);
    }, curves.even);
    this.squint = this.pose.aside = 0;
    loud?.(0);
    this.show({ open: 0 });
    yield* over(0.3, (t) => { this.pose.tip = tip + 0.07 * (1 - t); this.pose.high = high - 0.02 * K * (1 - t); });
    Object.assign(this.pose, { tip, high });
    this.show({ cross: 0, smile: 0.4 });
  }
  /** Ah... ah... Further and further back. */
  *gasps(seconds = 0.8): Script { const { tip } = this.pose; yield* over(seconds, (t) => { this.pose.tip = tip - 0.10 * t - 0.03 * sin(t * 14); this.squint = 0.9 * t; }); this.squint = 0; this.pose.tip = tip; }
  /** He tries to get up, to the left and to the right, and can not. */
  *struggles(seconds = 1.7): Script {
    const { high, tip } = this.pose;
    yield* over(seconds, (t) => {
      const k = sin(PI * t) ** 0.6;
      this.pose.high = high + K * (0.045 + 0.030 * sin(t * seconds * 13)) * k;
      this.pose.aside = 0.030 * K * k * sin(t * seconds * 9);
      this.pose.lean = 0.10 * k * sin(t * seconds * 9 + 0.5);
      this.pose.tip = tip - 0.10 * k * abs(sin(t * seconds * 6));
      this.look.tilt = 0.9 * k * sin(t * seconds * 11);
    }, curves.even);
    Object.assign(this.pose, { high, tip, aside: 0, lean: 0 });
    this.look.tilt = 0;
  }
  /** Ha, ha, ha! All of it laughs, down to its tail. */
  *laughs(seconds = 1.9): Script {
    const { high } = this.pose;
    this.show({ smile: 1.6, open: 0.7, cross: 0 });
    this.wag(0.8);
    yield* over(seconds, (t) => {
      const k = sin(PI * t) ** 0.4;
      const beat = abs(sin(t * seconds * PI * 3.4));
      this.pose.high = high + 0.022 * K * k * beat;
      this.mood.open = 0.25 + 0.55 * k * beat;
      this.squint = 0.8 * k;
      this.look.tilt = 0.5 * k * sin(t * seconds * 5);
    }, curves.even);
    this.pose.high = high;
    this.squint = 0;
    this.look.tilt = 0;
    this.wag(0.2);
    this.show({ open: 0, smile: 0.8 });
  }
}
