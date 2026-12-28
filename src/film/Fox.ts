import { Quaternion, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { after, curves, during, over, wait, type Script } from '../core/script';
import { Puppy, type Kind } from './Puppy';

const { cos, min, PI, sin } = Math;
/** Long hair, a sharp nose, black stockings, and a tail that is never quite still. */
const FOX: Kind = { skin: 'fox', pelt: { apart: 0.0021, layers: 17, stands: 0.55, lies: 1.10, soft: 0.6, deep: 0.38 }, size: 1.32, head: 1.22, neck: 0.74, pricked: true, tail: { quick: 0.42, wide: 0.7, high: 0 } };
const FORE = ['foreL', 'foreR'] as const;
const HIND = ['hindL', 'hindR'] as const;
/** How it lies: its body on the ground, its front paws before it, and all of its hind feet flat. */
const DOWN = { high: -0.218, ahead: 0.01, tip: 0.02, curl: 0.14, bend: 0.55 };
const REACH = { hind: 0.135, fore: 0.150 };

/** The fox. It has the bones of the puppy, only longer, and moves by the same rules. */
export class Fox extends Puppy {
  constructor(file: GLTF) {
    super(file, FOX);
    this.wag(0.35);
    this.lidded([0.36, 0.115, 0.030], new Vector3(0.0288, 0.4755, 0.2775), 0.0150, 0.42);
  }

  /** Down on its haunches. Its long feet lie flat on the ground, from the toes to the heel. */
  override *sit(): Script {
    yield* during(this.into(0.46, { high: -0.128, ahead: -0.050, tip: -0.80, curl: 0.16 }, { hind: 0.105, fore: -0.050 }), this.heels(-1.12, 0.46));
    for (const k of HIND) this.paws[k].roll = -1.12;
  }
  override *rise(): Script {
    yield* during(this.into(0.40, { high: 0, ahead: 0, tip: 0, curl: 0 }, { hind: 0, fore: 0 }), this.heels(0, 0.40));
    for (const k of HIND) this.paws[k].roll = 0;
  }
  *lies(seconds = 0.8): Script { this.wag(0.05); yield* during(this.into(seconds, DOWN, REACH), this.heels(-1.2, seconds * 0.98)); }
  /** Already asleep, without anybody having seen how. */
  rests(): void {
    this.wag(0.05);
    Object.assign(this.pose, DOWN);
    const ahead = new Vector3(sin(this.facing), 0, cos(this.facing));
    for (const k of [...FORE, ...HIND]) { const hind = k.startsWith('hind'); this.paws[k].at.copy(this.spot(this.place, this.facing, k)).addScaledVector(ahead, hind ? REACH.hind : REACH.fore); Object.assign(this.paws[k], { up: 0, roll: hind ? -1.2 : 0 }); }
    this.sleep = 1;
  }
  private *heels(to: number, seconds: number): Script {
    const from = HIND.map((k) => this.paws[k].roll);
    yield* over(seconds, (t) => { HIND.forEach((k, i) => { this.paws[k].roll = from[i]! + (to - from[i]!) * t; }); });
  }

  /** A place on its head, wherever that is just now: right, up and ahead of its forehead when it was made. */
  private onHead(x: number, y: number, z: number): Vector3 {
    const head = this.joints.get('head');
    return head ? head.bone.localToWorld(new Vector3(x, y, z).sub(head.at).applyQuaternion(new Quaternion().copy(head.rest).invert())) : this.place.clone();
  }
  /** On top of the tip of its nose. */
  get nose(): Vector3 { return this.onHead(0, 0.452, 0.372); }
  /** Between its teeth. */
  get mouth(): Vector3 { return this.onHead(0, 0.422, 0.345); }

  private ahead(far: number): Vector3 { return new Vector3(sin(this.facing), 0, cos(this.facing)).multiplyScalar(far); }

  /** Up on its hind legs, as tall as it can be, while it does something. Then down again. */
  *rears(main: Script): Script {
    const { pose, paws } = this;
    const homes = FORE.map((k) => this.spot(this.place, this.facing, k));
    const put = (k: number, sway: number): void => {
      pose.tip = -1.08 * k + 0.02 * sway;
      pose.high = 0.150 * k;
      pose.ahead = -0.115 * k + 0.006 * sway;
      pose.curl = 0.10 * k;
      FORE.forEach((leg, i) => { const paw = paws[leg]; paw.at.copy(homes[i]!).add(this.ahead(-0.055 * k)); paw.up = (0.40 + 0.03 * (i ? sway : -sway)) * k; paw.roll = 0.75 * k; });
    };
    yield* over(0.16, (t) => { pose.high = -0.050 * t; pose.tip = 0.06 * t; });
    yield* over(0.42, (t) => { put(t, 0); pose.high -= 0.050 * (1 - t); }, curves.smooth);
    let time = 0;
    yield* during(main, (function* (): Script { for (;;) { time += yield; put(1, sin(time * 5.2) * min(1, time * 2)); } })());
    yield* over(0.30, (t) => { put(1 - t, 0); }, curves.in);
    yield* over(0.20, (t) => { pose.high = -0.040 * sin(PI * t); pose.tip = 0.08 * sin(PI * t); pose.curl = 0; });
    for (const leg of FORE) Object.assign(paws[leg], { up: 0, roll: 0 });
  }

  /** As high as it can, with its mouth open for whatever is up there. */
  *jumps(to: Vector3, high: number, yaw = this.facing, snap?: () => void): Script {
    const up = Math.sqrt((2 * high) / 9.81);
    yield* during(this.leap(to, high, yaw, 0.62), after(0.22 + up * 0.62, () => this.show({ open: 1 })), after(0.22 + up * 1.08, () => { this.show({ open: 0 }); snap?.(); }));
  }

  /** Out of a run and through the air, long and flat, until its belly is about to touch the ground. */
  *flight(from: Vector3, to: Vector3, high: number): Script {
    const { pose, paws, place } = this;
    const begin = { ...pose };
    const [rises, falls] = [Math.sqrt((2 * high) / 9.81), Math.sqrt((2 * high) / 9.81)];
    const long = rises + falls;
    const start = [...FORE, ...HIND].map((k) => paws[k].at.clone().sub(place));
    yield* over(long, (t) => {
      const s = t * long;
      place.lerpVectors(from, to, t).setY(from.y + 9.81 * rises * s - (9.81 * s * s) / 2);
      const k = curves.smooth(min(1, t * 5));
      pose.high = begin.high * (1 - k);
      pose.tip = begin.tip * (1 - k) + k * (-0.95 * (1 - curves.smooth(min(1, t * 1.25))) + 0.10 * t);
      pose.curl = begin.curl * (1 - k) - 0.16 * sin(PI * t);
      [...FORE, ...HIND].forEach((leg, i) => {
        const paw = paws[leg];
        const isFore = i < 2;
        const home = this.spot(place, this.facing, leg).add(this.ahead(isFore ? 0.10 * sin(PI * t) + 0.10 * t : -0.12 * sin(PI * t) - 0.10 * t));
        paw.at.copy(place).add(start[i]!).lerp(home, k);
        // All four of them swim.
        paw.up = isFore ? 0.16 * sin(PI * min(1, t * 1.1)) + 0.05 * sin(t * 21 + i * 2.6) * sin(PI * t) : 0.08 * sin(PI * t) + 0.04 * sin(t * 21 + i * 2.6) * sin(PI * t);
        paw.roll = isFore ? 0.7 * sin(PI * t) : 1.2 * sin(PI * min(1, t * 1.1)) ** 0.7;
      });
    }, curves.even);
    place.copy(to);
  }

  /** It lands on its belly, and all four legs go their own way. */
  *flops(slide = 0.22): Script {
    const { pose, paws, place } = this;
    const begin = { ...pose };
    const from = place.clone();
    const way = this.ahead(1);
    const side = new Vector3(way.z, 0, -way.x);
    const homes = [...FORE, ...HIND].map((k) => ({ paw: paws[k], out: (k.endsWith('L') ? 1 : -1) * 0.07, far: k.startsWith('fore') ? 0.15 : -0.17, k }));
    const put = (k: number): void => { for (const { paw, out, far, k: leg } of homes) { paw.at.copy(this.spot(place, this.facing, leg)).addScaledVector(side, out * k).addScaledVector(way, far * k); paw.up = 0; paw.roll = leg.startsWith('hind') ? 1.1 * k : 0; } };
    yield* over(0.13, (t) => { pose.high = begin.high * (1 - t) - 0.205 * t; pose.tip = begin.tip * (1 - t) + 0.05 * t; pose.curl = begin.curl * (1 - t) - 0.05 * t; place.copy(from).addScaledVector(way, slide * 0.45 * t); put(t); }, curves.in);
    const mid = place.clone();
    yield* over(0.36, (t) => { pose.high = -0.205 + 0.030 * sin(PI * t) * (1 - t); place.copy(mid).addScaledVector(way, slide * 0.55 * t); put(1); }, curves.out);
  }

  /** Up from its belly, one leg after the other. */
  *getsUp(): Script {
    const { pose, paws } = this;
    const from = { ...pose };
    const begin = [...FORE, ...HIND].map((k) => ({ paw: paws[k], at: paws[k].at.clone(), roll: paws[k].roll, k }));
    yield* over(0.55, (t) => {
      begin.forEach(({ paw, at, roll, k }, i) => { const v = curves.smooth(min(1, Math.max(0, t * 1.9 - i * 0.22))); paw.at.lerpVectors(at, this.spot(this.place, this.facing, k), v); paw.up = 0.035 * sin(PI * v); paw.roll = roll * (1 - v); });
      const [front, back] = [curves.smooth(min(1, t * 1.5)), curves.smooth(Math.max(0, t * 1.6 - 0.6))];
      pose.high = from.high * (1 - (front + back) / 2);
      pose.tip = from.tip * (1 - t) - 0.22 * (front - back);
      pose.curl = from.curl * (1 - t);
      pose.ahead = from.ahead * (1 - t);
    }, curves.even);
    for (const { paw } of begin) Object.assign(paw, { up: 0, roll: 0 });
  }

  /** Ah... ah... */
  *sneezes(tshoo?: () => void): Script {
    const { pose } = this;
    this.show({ open: 0.5, wide: 1 });
    yield* over(0.55, (t) => { pose.tip = -0.13 * t; pose.high = 0.012 * t; });
    yield* wait(0.12);
    tshoo?.();
    this.show({ open: 0.9, wide: -0.6, cross: 1 });
    yield* over(0.12, (t) => { pose.tip = -0.13 + 0.40 * t; pose.high = 0.012 - 0.050 * t; }, curves.in);
    this.show({ open: 0, wide: 0, cross: 0 });
    yield* over(0.40, (t) => { pose.tip = 0.27 * (1 - t); pose.high = -0.038 * (1 - t); });
  }

  /** It chews, with its eyes nearly shut. */
  *chews(times = 4): Script {
    for (let i = 0; i < times; i += 1) {
      this.show({ open: 0.42, smile: 1 });
      yield* wait(0.13);
      this.show({ open: 0 });
      yield* wait(0.15);
    }
  }

  /** Its belly rumbles, and all of it feels that. */
  *rumbles(seconds = 0.9): Script {
    const { pose } = this;
    yield* over(seconds, (t) => { const k = sin(PI * t); pose.high = -0.012 * k + 0.0035 * k * sin(t * 62); pose.curl = 0.12 * k; pose.aside = 0.003 * k * sin(t * 47); }, curves.even);
    Object.assign(pose, { high: 0, curl: 0, aside: 0 });
  }
}
