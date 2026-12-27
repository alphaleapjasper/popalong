import { Bone, Group, Mesh, Quaternion, SkinnedMesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { Coat } from './Coat';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, hypot, max, random, sin, sqrt } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const smooth = (t: number): number => { const k = clamp(t); return k * k * (3 - 2 * k); };
const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));
const turned = (a0: Vector3, b0: Vector3, a: Vector3, b: Vector3): Quaternion => new Quaternion().setFromUnitVectors(b0.clone().sub(a0).normalize(), b.clone().sub(a).normalize());

type Side = 'L' | 'R';
const SIDES = ['L', 'R'] as const;
interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3; readonly at: Vector3 }

/** A red squirrel. It sits on its hind legs, holds things with both hands, and never keeps still for long. Its tail is the last to hear about anything. */
export class Squirrel {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  private readonly faces: Mesh[] = [];
  private readonly coat: Coat | null = null;
  private facing = 0;
  /** Its body, away from how it sits: how high, bent forwards, and how far its legs are stretched. */
  private readonly pose = { high: 0, tip: 0, legs: 0 };
  private readonly look = { goal: new Vector3(0, 0.5, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, roll: still(0) as Spring, tilt: 0 };
  private readonly tail = [0, 1, 2, 3].map(() => ({ x: still(0) as Spring, z: still(0) as Spring }));
  private readonly mood = { smile: 0.4, open: 0, full: 0 };
  private readonly feel = { smile: 0.4, open: 0, full: 0 };
  /** Where its hands are, as itself sees it, and where they are going. Nothing: before its chest. */
  private readonly hands: Record<Side, { at: Vector3; goal: Vector3 | null }> = { L: { at: new Vector3(), goal: null }, R: { at: new Vector3(), goal: null } };
  private munching = 0;
  private flick = 0;
  private blink = 1.5;
  private was = new Vector3();
  private speed = new Vector3();
  private readonly push = new Vector3();

  constructor({ scene }: GLTF) {
    this.root.add(scene);
    this.root.updateMatrixWorld(true);
    let skin: SkinnedMesh | null = null;
    scene.traverse((part) => {
      if (part instanceof Bone) this.joints.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone(), at: this.root.worldToLocal(part.getWorldPosition(new Vector3())) });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (part.morphTargetInfluences) { part.morphTargetInfluences.fill(0); this.faces.push(part); }
      if (name === 'wet') { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (name === 'eye' || name === 'whisker') part.castShadow = false;
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      if (name === 'squirrel' && part instanceof SkinnedMesh) skin = part;
      tame(from, 2.4);
    });
    if (skin) {
      this.coat = new Coat(skin, { apart: 0.00115, layers: 20, stands: 0.62, lies: 0.95, soft: 0.9, deep: 0.46 });
      (skin as SkinnedMesh).parent?.add(this.coat.mesh);
    }
    // Larger than in the wood, because it has so much to do.
    this.root.scale.setScalar(1.28);
    for (const s of SIDES) this.hands[s].at.copy(this.rest(`hand${s}`));
    this.stand(new Vector3(), 0);
  }

  private rest(name: string): Vector3 { return this.joints.get(name)?.at ?? new Vector3(); }
  private set(name: string, turn: Quaternion): void {
    const joint = this.joints.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }

  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.facing = yaw;
    Object.assign(this.pose, { high: 0, tip: 0, legs: 0 });
    this.was.copy(at);
  }

  get place(): Vector3 { return this.root.position; }
  get way(): number { return this.facing; }
  watch(at: Vector3): void { this.look.goal.copy(at); }
  tilt(much: number): void { this.look.tilt = much; }
  show(mood: Partial<{ smile: number; open: number; full: number }>): void { Object.assign(this.mood, mood); }
  /** Both hands go to a place, a little apart. Nothing brings them back to its chest. */
  holds(at: Vector3 | null, apart = 0.012): void {
    for (const s of SIDES) this.hands[s].goal = at ? at.clone().add(new Vector3(cos(this.facing), 0, -sin(this.facing)).multiplyScalar(s === 'L' ? apart : -apart)) : null;
  }
  bend(much: number): void { this.pose.tip = much; }
  /** Between its hands. */
  get grip(): Vector3 {
    const [a, b] = SIDES.map((s) => this.joints.get(`hand${s}`)!.bone.getWorldPosition(new Vector3())) as [Vector3, Vector3];
    return a.add(b).multiplyScalar(0.5);
  }

  /** In one bound: its hind legs throw it, it stretches, and it folds up again where it lands. */
  *hop(to: Vector3, high = 0.07, yaw = atan2(to.x - this.root.position.x, to.z - this.root.position.z)): Script {
    const { root, pose } = this;
    const [from, start, end] = [root.position.clone(), this.facing, near(this.facing, yaw)];
    yield* over(0.10, (t) => { pose.high = -0.010 * t; pose.tip = 0.45 * t; });
    const top = max(from.y, to.y) + high;
    const [rises, falls] = [sqrt((2 * (top - from.y)) / 9.81), sqrt((2 * (top - to.y)) / 9.81)];
    const long = rises + falls;
    yield* over(long, (t) => {
      const s = t * long;
      root.position.lerpVectors(from, to, t).setY(from.y + 9.81 * rises * s - (9.81 * s * s) / 2);
      this.facing = mix(start, end, smooth(t * 1.5));
      const air = sin(PI * clamp(t * 1.05));
      pose.high = mix(-0.010, 0, smooth(t * 5));
      pose.tip = mix(0.45, 0.55, t) + 0.55 * air;
      pose.legs = air;
      this.reach = air;
    }, curves.even);
    root.position.copy(to);
    this.facing = end;
    this.reach = 0;
    pose.legs = 0;
    const tip = pose.tip;
    yield* over(0.13, (t) => { pose.tip = tip * (1 - 0.35 * smooth(t)); pose.high = -0.012 * sin(PI * t); });
  }
  private reach = 0;

  /** Several bounds, one after the other, and then it sits up. */
  *hops(to: Vector3, stride = 0.24, high = 0.05): Script {
    const from = this.root.position.clone();
    const many = max(1, Math.round(from.distanceTo(to) / stride));
    for (let i = 1; i <= many; i += 1) yield* this.hop(from.clone().lerp(to, i / many), high);
    yield* this.up();
  }

  *up(): Script {
    const { pose } = this;
    const tip = pose.tip;
    yield* over(0.22, (t) => { pose.tip = tip * (1 - smooth(t)); });
  }

  *turn(yaw: number): Script {
    if (Math.abs(near(this.facing, yaw) - this.facing) > 0.15) { yield* this.hop(this.root.position.clone(), 0.018, yaw); yield* this.up(); }
  }

  /** Its cheeks are full, and its jaw goes very fast. */
  *munch(seconds = 1.4): Script {
    this.munching = 1;
    this.show({ full: 1 });
    yield* wait(seconds);
    this.munching = 0;
    this.show({ full: 0 });
  }

  /** It flicks its tail when it wants to be seen. */
  *flicks(times = 3, said?: (i: number) => void): Script {
    for (let i = 0; i < times; i += 1) {
      said?.(i);
      this.mood.open = 0.8;
      this.flick = 1;
      yield* over(0.13, (t) => { this.pose.high = 0.006 * sin(PI * t); });
      this.mood.open = 0;
      this.flick = 0;
      yield* wait(0.12);
    }
  }

  // --- every picture ------------------------------------------------------------------------------------

  update(dt: number, time: number): void {
    const { root, pose, look, feel, mood } = this;
    root.rotation.set(0, this.facing, 0);
    const now = root.position.clone().add(new Vector3(0, pose.high + 0.1, 0)).addScaledVector(new Vector3(sin(this.facing), 0, cos(this.facing)), pose.tip * 0.08);
    const speed = now.clone().sub(this.was).divideScalar(max(dt, 1e-4)).clampLength(0, 5);
    this.was.copy(now);
    this.push.copy(speed).sub(this.speed).multiplyScalar(0.016 / max(dt, 1 / 120)).clampLength(0, 1.4).applyAxisAngle(Y, -this.facing);
    this.speed.copy(speed);
    const hips = this.joints.get('hips');
    if (!hips) return;
    // It breathes twice as fast as anybody else.
    const breath = sin(time * 9);
    const Qh = turnOf(0, pose.tip * 0.62);
    const middle = new Vector3(0, 0.028, -0.012);
    const at = hips.at.clone().sub(middle).applyQuaternion(Qh).add(middle).add(new Vector3(0, pose.high + 0.014 * pose.legs, 0));
    hips.bone.position.copy(hips.home).add(at).sub(hips.at);
    this.set('hips', Qh);
    const qc = turnOf(0, pose.tip * 0.45);
    this.set('chest', qc);
    this.joints.get('chest')?.bone.scale.set(1 + breath * 0.008, 1, 1 + breath * 0.012);
    const Qc = Qh.clone().multiply(qc);
    const chest = this.rest('chest').clone().sub(hips.at).applyQuaternion(Qh).add(at);
    for (const s of SIDES) {
      // Its feet stay flat while it bends over them. In the air they hang back.
      this.set(`leg${s}`, Qh.clone().invert().multiply(q.setFromAxisAngle(X, pose.tip * 0.30 + 1.0 * pose.legs)));
      this.set(`foot${s}`, new Quaternion().setFromAxisAngle(X, -pose.tip * 0.30 + 0.35 * pose.legs));
      this.arm(s, chest, Qc, dt);
    }
    const eye = this.joints.get('head')?.bone.getWorldPosition(new Vector3()) ?? root.position;
    const to = look.goal.clone().sub(eye);
    look.yaw = pull(look.yaw, clamp(near(0, atan2(to.x, to.z) - this.facing), -1.5, 1.5) * 0.92, 19, 0.75, dt);
    look.pitch = pull(look.pitch, clamp(-atan2(to.y, hypot(to.x, to.z)), -0.8, 0.8) * 0.9, 19, 0.75, dt);
    look.roll = pull(look.roll, look.tilt * 0.4 + 0.10 * clamp(sin(time * 0.8) * 4 - 3), 16, 0.7, dt);
    this.set('neck', turnOf(look.yaw.at * 0.4, look.pitch.at * 0.3 - pose.tip * 0.45));
    this.set('head', turnOf(look.yaw.at * 0.6, look.pitch.at * 0.7 - pose.tip * 0.55 + 0.02 * this.munching * sin(time * 40), look.roll.at));
    this.soft(dt, time);
    for (const k of ['smile', 'open', 'full'] as const) feel[k] = ease(feel[k], mood[k], 14, dt);
    this.blink -= dt;
    if (this.blink < -0.10) this.blink = 1.4 + random() * 3;
    const shut = this.blink < 0 ? sin((-this.blink / 0.10) * PI) : 0;
    for (const s of SIDES) { this.set(`upper${s}`, q.setFromAxisAngle(X, -0.12 + 0.95 * shut)); this.set(`lower${s}`, q.setFromAxisAngle(X, -0.45 * shut - 0.08 * feel.smile)); }
    const jaw = max(feel.open, this.munching * (0.25 + 0.22 * sin(time * 40)));
    const ways: Record<string, number> = { shut: clamp(1 - jaw * 1.2), open: jaw, smile: feel.smile, full: feel.full * (0.8 + 0.2 * sin(time * 20)), sniff: clamp(sin(time * 1.1) * 3 - 0.8) * (0.5 + 0.5 * sin(time * 33)) };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) if (names && much) for (const [k, value] of Object.entries(ways)) { const i = names[k]; if (i !== undefined) much[i] = value; }
  }

  private arm(side: Side, chest: Vector3, turn: Quaternion, dt: number): void {
    const hand = this.hands[side];
    const [top0, mid0, low0] = [this.rest(`arm${side}`), this.rest(`fore${side}`), this.rest(`hand${side}`)];
    const home = low0.clone().sub(this.rest('chest')).applyQuaternion(turn).add(chest);
    // When it leaps, its arms go forwards and down.
    if (this.reach) home.add(new Vector3(0, -0.035, 0.035).multiplyScalar(this.reach));
    else if (this.pose.tip > 0.25) home.lerp(new Vector3(low0.x, 0.008, home.z), smooth(this.pose.tip * 2.2 - 0.55));
    const goal = hand.goal ? this.root.worldToLocal(hand.goal.clone()) : home;
    if (hand.goal) hand.at.lerp(goal, 1 - Math.exp(-16 * dt)); else hand.at.lerp(goal, 1 - Math.exp(-(this.pose.tip > 0.05 ? 40 : 14) * dt));
    const top = top0.clone().sub(this.rest('chest')).applyQuaternion(turn).add(chest);
    const [long, short] = [top0.distanceTo(mid0), mid0.distanceTo(low0)];
    const line = hand.at.clone().sub(top);
    const far = clamp(line.length(), Math.abs(long - short) + 0.002, (long + short) * 0.995);
    line.normalize();
    const low = top.clone().addScaledVector(line, far);
    const along = (long * long - short * short + far * far) / (2 * far);
    const pole = new Vector3((side === 'L' ? 1 : -1) * 0.55, -1, -0.35).applyQuaternion(turn);
    pole.addScaledVector(line, -pole.dot(line)).normalize();
    const mid = top.clone().addScaledVector(line, along).addScaledVector(pole, sqrt(max(0, long * long - along * along)));
    const [upper, lower] = [turned(top0, mid0, top, mid), turned(mid0, low0, mid, low)];
    this.set(`arm${side}`, turn.clone().invert().multiply(upper));
    this.set(`fore${side}`, upper.clone().invert().multiply(lower));
    this.set(`hand${side}`, new Quaternion());
  }

  /** Its tail: each part follows the one before it, a little later. */
  private soft(dt: number, time: number): void {
    const { push, tail, pose } = this;
    tail.forEach((part, i) => {
      const late = i * 0.7;
      part.x = pull(part.x, 0.05 * sin(time * 1.4 - late) - this.flick * [0.15, 0.35, 0.45, 0.5][i]! - pose.tip * [0.35, 0.10, -0.35, -0.45][i]! + push.z * 0.35 - push.y * 0.30, 15 - i * 1.6, 0.36, dt);
      part.z = pull(part.z, 0.07 * sin(time * 1.1 - late) + push.x * 0.4, 13 - i * 1.4, 0.36, dt);
      this.set(`tail${i}`, q.setFromAxisAngle(X, clamp(part.x.at, -0.9, 0.9)).multiply(o.setFromAxisAngle(Z, clamp(part.z.at, -0.6, 0.6))));
    });
    for (const s of SIDES) { const out = s === 'L' ? 1 : -1; this.set(`ear${s}`, q.setFromAxisAngle(Y, out * 0.35 * clamp(sin(time * 0.9 + out * 2) * 4 - 3)).multiply(p.setFromAxisAngle(X, -0.25 * clamp(pose.tip) - push.y * 0.2))); }
    this.coat?.push.set(-push.x * 0.010, -push.y * 0.008 - 0.0006, -push.z * 0.010);
  }
}
