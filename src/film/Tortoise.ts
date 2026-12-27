import { Bone, CatmullRomCurve3, Group, Mesh, Quaternion, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { faceAs, reach } from './limbs';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, floor, hypot, max, min, random, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const smooth = (t: number): number => { const k = clamp(t); return k * k * (3 - 2 * k); };
const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));
const LEGS = ['handL', 'footR', 'handR', 'footL'] as const;
type Leg = (typeof LEGS)[number];
/** What is above each of them. */
const ABOVE: Record<'hand' | 'foot', readonly [string, string]> = { hand: ['arm', 'fore'], foot: ['leg', 'shin'] };
/** A foot is on the ground for three quarters of a step, and never are two of them in the air for long. */
const DUTY = 0.72;
const BEATS: Record<Leg, number> = { footL: 0, handL: 0.25, footR: 0.5, handR: 0.75 };

interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3; readonly at: Vector3 }

/** The tortoise. It puts one foot before the other, and it does not stop. When something is too loud, it goes home for a moment, which is never far. */
export class Tortoise {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  private readonly faces: Mesh[] = [];
  private facing = 0;
  private readonly pose = { high: 0, tip: 0, lean: 0 };
  private readonly feet: Record<Leg, { at: Vector3; up: number; roll: number }>;
  private readonly look = { goal: new Vector3(0, 0.4, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, roll: still(0) as Spring, tilt: 0 };
  /** How far its neck is out: 0 is how it walks, 1 is as far as it goes, and −1 is inside. */
  private readonly neck = { now: still(0) as Spring, goal: 0, dip: still(0) as Spring, low: 0 };
  private readonly mood = { smile: 0.5, open: 0, glad: 0 };
  private readonly feel = { smile: 0.5, open: 0, glad: 0 };
  private blink = 2;
  private sway = 0;

  constructor({ scene }: GLTF, readonly size = 1.35) {
    this.root.add(scene);
    this.root.updateMatrixWorld(true);
    scene.traverse((part) => {
      if (part instanceof Bone) this.joints.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone(), at: part.getWorldPosition(new Vector3()) });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      if (part.morphTargetInfluences) { part.morphTargetInfluences.fill(0); this.faces.push(part); }
      if (from.name.startsWith('wet')) { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      tame(from, 2.2);
    });
    this.root.scale.setScalar(size);
    this.feet = Object.fromEntries(LEGS.map((k) => [k, { at: new Vector3(), up: 0, roll: 0 }])) as Record<Leg, { at: Vector3; up: number; roll: number }>;
    this.stand(new Vector3(), 0);
  }

  private set(name: string, turn: Quaternion): void {
    const joint = this.joints.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }
  private spot(at: Vector3, yaw: number, leg: Leg): Vector3 { return this.joints.get(leg)!.at.clone().setY(0).multiplyScalar(this.size).applyAxisAngle(Y, yaw).add(at); }

  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.facing = yaw;
    Object.assign(this.pose, { high: 0, tip: 0, lean: 0 });
    for (const k of LEGS) Object.assign(this.feet[k], { up: 0, roll: 0 }).at.copy(this.spot(at, yaw, k));
    this.neck.now = still(0);
    this.neck.goal = 0;
    Object.assign(this.neck, { low: 0, dip: still(0) });
  }
  get place(): Vector3 { return this.root.position; }
  get way(): number { return this.facing; }
  get head(): Vector3 { return this.joints.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.place.clone(); }
  /** Somewhere on it: right, up and ahead, as it was made. */
  on(right: number, up: number, ahead: number): Vector3 { const body = this.joints.get('body'); return body ? body.bone.localToWorld(new Vector3(right, up, ahead).sub(body.at).applyQuaternion(q.copy(body.rest).invert())) : this.place.clone(); }
  watch(at: Vector3): void { this.look.goal.copy(at); }
  tilt(much: number): void { this.look.tilt = much; }
  show(mood: Partial<{ smile: number; open: number; glad: number }>): void { Object.assign(this.mood, mood); }
  /** Its neck, as long as it is: 1 is all of it, and −1 is nothing of it. */
  stretch(much: number): void { this.neck.goal = much; }
  /** Down to the ground with its head: 1 is all the way. */
  bend(much: number): void { this.neck.low = much; }
  sole(leg: Leg): { at: Vector3; up: number } { return { at: this.feet[leg].at, up: this.feet[leg].up }; }

  /** Step, step, step. `step` is called whenever a front foot is put down. `back` is how it goes when it has walked past something nice. */
  *walks(points: readonly Vector3[], speed = 0.22, step?: (at: Vector3) => void, back = false): Script {
    const { root, pose, feet } = this;
    const line = new CatmullRomCurve3(back ? [...points.map((at) => at.clone())].reverse().concat(root.position.clone()) : [root.position.clone(), ...points.map((at) => at.clone())], false, 'centripetal');
    const total = line.getLength();
    const stride = total / max(1, Math.round(total / (0.17 * this.size)));
    const on = (s: number): { at: Vector3; yaw: number } => { const u = clamp(s / total); const way = line.getTangentAt(u); return { at: line.getPointAt(u).add(way.clone().multiplyScalar(s < 0 ? s : max(0, s - total))), yaw: atan2(way.x, way.z) }; };
    const begin = LEGS.map((k) => feet[k].at.clone());
    const faced = this.facing;
    const rounds = new Map<Leg, number>();
    let [s, t, gone] = [0, 0, 0];
    while (gone < total - 0.002) {
      const dt = yield;
      t += dt;
      const awake = smooth(t / 0.6);
      gone = min(total, gone + speed * max(0.12, awake) * min(1, 0.25 + (total - gone) / (0.10 * this.size)) * dt);
      s = back ? total - gone : gone;
      const { at, yaw } = on(s);
      root.position.copy(at);
      this.facing = mix(faced, near(faced, yaw), smooth(t / 1.2));
      const beat = s / stride;
      LEGS.forEach((k, i) => {
        const mine = beat - BEATS[k] + 1;
        const n = floor(mine);
        const f = mine - n;
        const put = (m: number): Vector3 => { const { at: under, yaw: way } = on((m - 1 + BEATS[k] + DUTY / 2) * stride); return this.spot(under, way, k); };
        const foot = feet[k];
        const v = clamp((f - DUTY) / (1 - DUTY));
        foot.at.copy(put(n));
        if (f >= DUTY) foot.at.lerp(put(n + 1), smooth(v));
        foot.up = 0.036 * this.size * sin(PI * v) ** 0.8 * awake;
        foot.roll = f < DUTY ? 0.35 * smooth((f / DUTY - 0.75) / 0.25) : mix(0.55, -0.22, smooth(v * 1.1));
        foot.roll *= awake;
        if (awake < 1) foot.at.lerpVectors(begin[i]!, foot.at.clone(), awake);
        if (k.startsWith('hand') && rounds.has(k) && rounds.get(k) !== n) step?.(foot.at);
        rounds.set(k, n);
      });
      const c = beat * PI * 2;
      // The whole shell goes from side to side, and its head nods along.
      pose.lean = 0.050 * sin(c + 0.6) * awake;
      pose.high = 0.004 * sin(c * 2) * awake;
      pose.tip = 0.014 * sin(c * 2 + 1) * awake;
      this.sway = sin(c * 2 + 0.4) * awake;
    }
    const from = LEGS.map((k) => ({ at: feet[k].at.clone(), up: feet[k].up, roll: feet[k].roll }));
    const was = { ...pose };
    yield* over(0.5, (k) => {
      LEGS.forEach((leg, i) => { const v = smooth(clamp(k * 1.6 - (i % 2) * 0.6)); const a = from[i]!; feet[leg].at.lerpVectors(a.at, this.spot(root.position, this.facing, leg), v); feet[leg].up = a.up * (1 - v) + 0.012 * sin(PI * v) * min(1, a.at.distanceTo(this.spot(root.position, this.facing, leg)) / 0.02); feet[leg].roll = a.roll * (1 - v); });
      pose.lean = was.lean * (1 - k);
      pose.high = was.high * (1 - k);
      pose.tip = was.tip * (1 - k);
      this.sway *= 1 - k;
    });
  }

  /** Round to another side, with very small steps. */
  *turn(yaw: number, seconds = 1.6): Script {
    const { root, feet, pose } = this;
    const [from, to] = [this.facing, near(this.facing, yaw)];
    const many = max(1, Math.ceil(Math.abs(to - from) / 0.45));
    for (let i = 0; i < many; i += 1) {
      const [a, b] = [mix(from, to, i / many), mix(from, to, (i + 1) / many)];
      const begin = LEGS.map((k) => feet[k].at.clone());
      yield* over(seconds / many, (t) => {
        this.facing = mix(a, b, t);
        pose.lean = 0.03 * sin(PI * 2 * t);
        LEGS.forEach((k, j) => { const v = smooth(clamp(t * 2.2 - j * 0.4)); feet[k].at.lerpVectors(begin[j]!, this.spot(root.position, b, k), v); feet[k].up = 0.022 * this.size * sin(PI * v); });
      }, curves.even);
    }
    this.facing = to;
    pose.lean = 0;
  }

  /** In goes its head, and down comes its shell. Nobody at home. */
  *hides(seconds = 0.8): Script {
    this.neck.goal = -1;
    yield* over(0.28, (t) => { this.pose.high = -0.055 * t; });
    yield* wait(seconds);
    this.neck.goal = 0.2;
    yield* over(0.8, (t) => { this.pose.high = -0.055 * (1 - t); });
    this.neck.goal = 0;
  }

  /** Up on its toes and down again: that is how a tortoise jumps for joy. */
  *cheers(times = 3): Script {
    this.neck.goal = 1;
    this.mood.glad = 1;
    yield* over(times * 0.42, (t) => {
      const k = Math.abs(sin(PI * t * times));
      this.pose.high = 0.030 * k;
      this.pose.tip = -0.10 * k;
      this.pose.lean = 0.05 * sin(PI * t * times);
    }, curves.even);
    Object.assign(this.pose, { high: 0, tip: 0, lean: 0 });
    this.mood.glad = 0;
    this.neck.goal = 0.2;
  }

  /** It says something, slowly. */
  *says(seconds = 0.7): Script { yield* over(seconds, (t) => { this.mood.open = 0.7 * Math.abs(sin(PI * 2 * t)) * (1 - t * 0.3); }, curves.even); this.mood.open = 0; }

  update(dt: number, time: number): void {
    const { root, pose, look, feel, mood, neck, joints } = this;
    for (const k of ['smile', 'open', 'glad'] as const) feel[k] = ease(feel[k], mood[k], 8, dt);
    root.rotation.set(0, this.facing, 0);
    const body = joints.get('body');
    if (!body) return;
    const breath = sin(time * 1.5);
    body.bone.position.copy(body.home).add(o_.set(0, pose.high + breath * 0.0012, 0));
    this.set('body', turnOf(0, pose.tip, pose.lean));
    this.set('tail', turnOf(0.25 * sin(time * 2.1) * (0.3 + feel.glad), 0, 0));
    neck.now = pull(neck.now, neck.goal, neck.goal < 0 ? 16 : 6, 0.85, dt);
    const out = neck.now.at;
    // Out and up, or folded away under its shell.
    const inside = clamp(-out);
    const long = 1 + 0.42 * max(0, out) - 0.78 * inside;
    for (const [i, name] of (['neck1', 'neck2', 'head'] as const).entries()) { const joint = joints.get(name)!; joint.bone.position.copy(joint.home).multiplyScalar(long * (i === 2 ? 1 + 0.1 * inside : 1)); }
    root.updateMatrixWorld(true);
    const eye = this.head;
    const to = look.goal.clone().sub(eye);
    const yaw = near(0, atan2(to.x, to.z) - this.facing);
    look.yaw = pull(look.yaw, clamp(yaw, -1.15, 1.15) * (1 - inside), 5, 0.9, dt);
    look.pitch = pull(look.pitch, clamp(-atan2(to.y, hypot(to.x, to.z)), -0.7, 0.4) * (1 - inside), 5, 0.9, dt);
    look.roll = pull(look.roll, look.tilt * 0.35, 6, 0.8, dt);
    neck.dip = pull(neck.dip, neck.low, 5, 0.9, dt);
    const dip = neck.dip.at;
    const lift = -0.16 * max(0, out) * (1 - dip) + 0.62 * inside;
    this.set('neck0', turnOf(look.yaw.at * 0.28, look.pitch.at * 0.15 + lift + 0.85 * dip + 0.030 * this.sway, 0));
    this.set('neck1', turnOf(look.yaw.at * 0.28, look.pitch.at * 0.2 + lift * 0.6 + 0.45 * dip, 0));
    this.set('neck2', turnOf(look.yaw.at * 0.22, look.pitch.at * 0.2 - lift * 0.4 - 0.25 * dip, 0));
    root.updateMatrixWorld(true);
    faceAs(joints.get('head')!.bone, q.setFromAxisAngle(Y, this.facing + look.yaw.at).multiply(turnOf(0, look.pitch.at * 0.9 + 0.03 * sin(time * 0.7) + 0.04 * this.sway, look.roll.at + 0.02 * sin(time * 0.5))).multiply(joints.get('head')!.rest));
    root.updateMatrixWorld(true);
    for (const k of LEGS) {
      const [end, side] = [k.slice(0, 4) as 'hand' | 'foot', k.slice(-1)];
      const [one, two] = ABOVE[end].map((name) => joints.get(name + side)!) as [Joint, Joint];
      const tip = joints.get(k)!;
      for (const part of [one, two]) part.bone.quaternion.copy(part.rest);
      const { at, up, roll } = this.feet[k];
      const sole = joints.get(k)!.at.y * this.size;
      const goal = at.clone().add(o_.set(0, up + sole * cos(roll) , -sole * sin(roll) * -0.6).applyAxisAngle(Y, this.facing));
      // Its elbows point out and forwards, and its knees out and back.
      const wide = side === 'L' ? 1 : -1;
      reach(one.bone, two.bone, tip.bone, goal, o_.set(wide * 0.9, 0.25, end === 'hand' ? 0.35 : -0.25).applyAxisAngle(Y, this.facing).clone());
      faceAs(tip.bone, q.setFromAxisAngle(Y, this.facing).multiply(turnOf(0, roll, 0)).multiply(tip.rest));
    }
    this.blink -= dt;
    if (this.blink < -0.22) this.blink = 2.4 + 4 * random();
    const shut = max(this.blink < 0 ? sin((-this.blink / 0.22) * PI) : 0, inside, 0.42 * feel.glad);
    for (const s of ['L', 'R']) { this.set(`upper${s}`, q.setFromAxisAngle(X, 0.10 + 0.85 * shut)); this.set(`lower${s}`, q.setFromAxisAngle(X, -(0.05 + 0.35 * shut))); }
    this.set('jaw', q.setFromAxisAngle(X, 0.16 * feel.open));
    const ways: Record<string, number> = { shut: clamp(1 - feel.open * 1.3), open: feel.open, smile: feel.smile };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) if (names && much) for (const [k, value] of Object.entries(ways)) { const i = names[k]; if (i !== undefined) much[i] = value; }
  }
}
const o_ = new Vector3();
