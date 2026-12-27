import { Bone, CatmullRomCurve3, Color, Group, Mesh, MeshStandardMaterial, TubeGeometry, Quaternion, SkinnedMesh, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { Coat, type Pelt } from './Coat';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, hypot, max, random, sin, sqrt } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o, v_] = [new Quaternion(), new Quaternion(), new Quaternion(), new Vector3()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));
const SIDES = ['L', 'R'] as const;
type Side = (typeof SIDES)[number];
interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3 }

/** What makes one of them different from another. */
export interface Sort { readonly skin: string; readonly pelt: Pelt; readonly size: number; readonly head: number; /** How far to the side its eyes look: its lids turn round the same way. */ readonly gaze: number; readonly ball: number; /** How far its ears lie down when it sleeps, or runs. */ readonly ears?: number }
export const HEDGEHOG: Sort = { skin: 'hedgehog', pelt: { apart: 0.0009, layers: 11, stands: 0.45, lies: 1.2, soft: 0.6, deep: 0.45 }, size: 2.0, head: 1.12, gaze: 0.7, ball: 0.0072 };
export const MOLE: Sort = { skin: 'mole', pelt: { apart: 0.0008, layers: 11, stands: 0.75, lies: 0.8, soft: 0.6, deep: 0.35 }, size: 2.0, head: 1.0, gaze: 0.7, ball: 0.0044 };

export const MOUSE: Sort = { skin: 'mouse', pelt: { apart: 0.0008, layers: 11, stands: 0.55, lies: 1.1, soft: 0.6, deep: 0.40 }, size: 1.4, head: 1.15, gaze: 0.73, ball: 0.0088 };
export const MEERKAT: Sort = { skin: 'meerkat', pelt: { apart: 0.0008, layers: 11, stands: 0.55, lies: 1.1, soft: 0.6, deep: 0.40 }, size: 2.3, head: 1.15, gaze: 0.56, ball: 0.0066 };
export const RABBIT: Sort = { skin: 'rabbit', pelt: { apart: 0.0008, layers: 12, stands: 0.6, lies: 1.1, soft: 0.6, deep: 0.40 }, size: 1.9, head: 1.12, gaze: 0.91, ball: 0.0088, ears: 1.35 };
export const RACCOON: Sort = { skin: 'raccoon', pelt: { apart: 0.0009, layers: 13, stands: 0.55, lies: 1.2, soft: 0.6, deep: 0.42 }, size: 2.2, head: 1.10, gaze: 0.63, ball: 0.0072 };
export const OWL: Sort = { skin: 'owl', pelt: { apart: 0.0012, layers: 9, stands: 0.35, lies: 1.3, soft: 0.6, deep: 0.55 }, size: 2.4, head: 1.06, gaze: 0.28, ball: 0.0128 };
export const BEAR: Sort = { skin: 'bear', pelt: { apart: 0.0010, layers: 13, stands: 0.55, lies: 1.2, soft: 0.6, deep: 0.45 }, size: 5.2, head: 1.0, gaze: 0.52, ball: 0.0056 };

/** How somebody sleeps: how low its body is, how far it sinks and tips, where its hands are, and whether it is down on four feet. */
const NESTS = {
  sits: { high: -0.018, squat: 1.0, tip: 0.30, lean: 0.10, four: 0, up: 0.16, out: -0.75, tilt: 0.75 },
  lies: { high: -0.030, squat: 0.4, tip: 0.02, lean: 0.05, four: 0.93, up: 0, out: 0, tilt: 0.45 },
  perches: { high: -0.012, squat: 0.8, tip: 0.10, lean: 0.03, four: 0, up: 0, out: 0, tilt: 0.55 },
} as const;
export type Nest = keyof typeof NESTS;
const ease3 = (t: number): number => t * t * (3 - 2 * t);

/** Somebody small who stands on two feet and has two hands: a hedgehog that cheers, or a mole that looks out of its hill. */
export class Critter {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  private readonly faces: Mesh[] = [];
  private readonly coat: Coat | null = null;
  private facing = 0;
  private readonly pose = { high: 0, tip: 0, lean: 0, squat: 0 };
  /** Its arms: how far up, how far out, and how far bent. */
  private readonly arms: Record<Side, { up: Spring; out: Spring; goal: { up: number; out: number } }> = { L: { up: still(0), out: still(0), goal: { up: 0, out: 0 } }, R: { up: still(0), out: still(0), goal: { up: 0, out: 0 } } };
  private readonly look = { goal: new Vector3(0, 0.5, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, roll: still(0) as Spring, tilt: 0 };
  private readonly mood = { smile: 0.4, open: 0 };
  private readonly feel = { smile: 0.4, open: 0 };
  private blink = 1.4;
  private was = new Vector3();
  private speed = 0;
  private sag = still(0) as Spring;
  /** 1 while it runs on four feet, and where in its step it is. */
  private readonly run = { much: 0, beat: 0 };
  private readonly lashes: Mesh[] = [];
  /** 1 is fast asleep: its eyes are shut, and it breathes slowly and deeply. */
  private sleep = 0;

  constructor({ scene }: GLTF, readonly sort: Sort) {
    this.root.add(scene);
    this.root.updateMatrixWorld(true);
    let skin: SkinnedMesh | null = null;
    scene.traverse((part) => {
      if (part instanceof Bone) this.joints.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone() });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (part.morphTargetInfluences) { part.morphTargetInfluences.fill(0); this.faces.push(part); }
      if (name === 'wet') { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      if (name === sort.skin && part instanceof SkinnedMesh) skin = part;
      tame(from, 2.4);
    });
    this.lashed();
    if (skin) { this.coat = new Coat(skin, sort.pelt); (skin as SkinnedMesh).parent?.add(this.coat.mesh); }
    this.root.scale.setScalar(sort.size);
    this.joints.get('head')?.bone.scale.setScalar(sort.head);
  }

  /** Where its lids meet when they are shut there is a dark line. */
  private lashed(): void {
    const head = this.joints.get('head')?.bone;
    const { gaze, ball } = this.sort;
    const dark = new MeshStandardMaterial({ color: new Color(0.012, 0.008, 0.006), roughness: 0.8 });
    if (head) for (const side of SIDES) {
      const eye = this.joints.get(`eye${side}`)?.bone.getWorldPosition(new Vector3());
      if (!eye) continue;
      const at = Array.from({ length: 13 }, (_, i) => { const u = (i - 6) / 6; const [a, e] = [(side === 'L' ? 1 : -1) * (gaze + u * 1.0), -0.06 - 0.27 * (1 - u * u)]; return head.worldToLocal(new Vector3(sin(a) * cos(e), sin(e), cos(a) * cos(e)).multiplyScalar(ball * 1.17).add(eye)); });
      const line = new Mesh(new TubeGeometry(new CatmullRomCurve3(at), 24, ball * 0.075, 6), dark);
      line.visible = false;
      this.lashes.push(line);
      head.add(line);
    }
  }
  private set(name: string, turn: Quaternion): void {
    const joint = this.joints.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }
  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.was.copy(at);
    this.facing = yaw;
    Object.assign(this.pose, { high: 0, tip: 0, lean: 0, squat: 0 });
    this.sleep = 0;
    this.look.tilt = 0;
    this.hands(0, 0);
    this.run.much = 0;
  }
  /** It is turned by whatever it stands on. */
  turned(yaw: number): void { this.facing = yaw; }
  get place(): Vector3 { return this.root.position; }
  get way(): number { return this.facing; }
  get head(): Vector3 { return this.joints.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.place.clone(); }
  watch(at: Vector3): void { this.look.goal.copy(at); }
  tilt(much: number): void { this.look.tilt = much; }
  show(mood: Partial<{ smile: number; open: number }>): void { Object.assign(this.mood, mood); }
  hands(up: number, out = 0, side?: Side): void { for (const s of SIDES) if (!side || s === side) Object.assign(this.arms[s].goal, { up, out }); }

  /** Up with both hands, and up with all of it. */
  *cheers(times = 3, high = 0.10, land?: () => void): Script {
    const { pose } = this;
    this.show({ open: 0.8, smile: 1 });
    this.hands(1, 0.5);
    for (let i = 0; i < times; i += 1) {
      yield* over(0.11, (t) => { pose.squat = t; });
      const long = 2 * sqrt((2 * high) / 9.81);
      yield* over(long, (t) => { pose.high = 4 * high * t * (1 - t); pose.squat = max(0, 1 - t * 5); pose.lean = 0.10 * sin(PI * t) * (i % 2 ? 1 : -1); }, curves.even);
      pose.high = pose.lean = 0;
      land?.();
      yield* over(0.12, (t) => { pose.squat = 0.8 * sin(PI * t); });
    }
    pose.squat = 0;
    this.show({ open: 0, smile: 0.7 });
    this.hands(0, 0);
    yield* wait(0.2);
  }
  /** Hello, hello! */
  *waves(times = 3, side: Side = 'L'): Script {
    for (let i = 0; i < times; i += 1) { this.hands(1, 0.7, side); yield* wait(0.17); this.hands(0.85, 0.1, side); yield* wait(0.17); }
    this.hands(0, 0);
  }
  /** One finger before its mouth. */
  *hushes(seconds = 1.2): Script { this.hands(0.62, -0.75, 'R'); this.pose.tip = 0; yield* over(0.25, (t) => { this.pose.tip = 0.10 * t; }); yield* wait(seconds); yield* over(0.25, (t) => { this.pose.tip = 0.10 * (1 - t); }); this.hands(0, 0); }
  /** Down on four feet, and off, faster than one can see its legs. `step` is called now and then, for the noise. */
  *runs(points: readonly Vector3[], speed = 1.6, { starts = true, stops = true, step }: { readonly starts?: boolean; readonly stops?: boolean; readonly step?: (at: Vector3) => void } = {}): Script {
    const { root, run, sort: { size } } = this;
    const line = new CatmullRomCurve3([root.position.clone(), ...points.map((at) => at.clone())], false, 'centripetal');
    const total = line.getLength();
    const from = this.facing;
    let [s, t, last] = [0, 0, 0];
    if (!starts) run.much = 1;
    while (s < total - 0.001) {
      const dt = yield;
      t += dt;
      if (starts) run.much = clamp(t / 0.14);
      const left = total - s;
      s = Math.min(total, s + speed * (starts ? clamp(0.15 + t / 0.25) : 1) * (stops ? clamp(0.18 + left / (0.16 * speed)) : 1) * dt);
      if (stops && left < 0.10 * speed) run.much = clamp(0.25 + left / (0.10 * speed));
      const u = clamp(s / total);
      const way = line.getTangentAt(u);
      root.position.copy(line.getPointAt(u));
      const goal = near(from, atan2(way.x, way.z));
      this.facing = starts ? from + (goal - from) * clamp(t / 0.16) : goal;
      run.beat = (s / (0.105 * size)) * PI * 2;
      if (run.beat - last > PI * 4) { last = run.beat; step?.(root.position); }
    }
    yield* over(0.14, (k) => { run.much = Math.min(run.much, 1 - k); });
    run.much = 0;
  }
  /** Oh, it is so tired! A long yawn, with both hands in the air. */
  *yawns(seconds = 1.5): Script {
    const { pose } = this;
    const { tip } = pose;
    this.hands(0.92, 0.85);
    yield* over(seconds, (t) => {
      const k = sin(PI * clamp(t * 1.05) ** 0.8);
      this.mood.open = 1.25 * k;
      this.sleep = 0.92 * k;
      pose.tip = tip - 0.20 * k;
      this.look.tilt = 0.35 * sin(t * PI * 3) * k;
      if (t > 0.72) this.hands(0.1, -0.2);
    }, curves.even);
    Object.assign(this.mood, { open: 0 });
    pose.tip = tip;
    this.look.tilt = this.sleep = 0;
  }
  get isAsleep(): boolean { return this.sleep > 0.5; }
  /** Its head sinks, comes up again, and sinks for good. `down` is how: it sits where it is, or lies on its belly with its nose on the ground. */
  *dozes(down: Nest, seconds = 2.0, side = 1): Script {
    const at = NESTS[down];
    this.hands(at.up, at.out);
    this.show({ open: 0, smile: 0.6 });
    const from = { ...this.pose, four: this.run.much, sleep: this.sleep, tilt: this.look.tilt };
    this.run.beat = 0;
    yield* over(seconds, (t) => {
      const [a, b] = [ease3(clamp(t * 1.5)), ease3(clamp(t * 1.25 - 0.25))];
      const nod = sin(clamp((t - 0.30) / 0.45) * PI);
      this.pose.high = from.high + (at.high * this.sort.size - from.high) * a;
      this.pose.squat = from.squat + (at.squat - from.squat) * a;
      this.pose.tip = from.tip + (at.tip - from.tip) * b;
      this.pose.lean = from.lean + (at.lean * side - from.lean) * b;
      this.run.much = from.four + (at.four - from.four) * a;
      this.sleep = max(from.sleep, 1 * clamp(t * 1.8) - 0.75 * nod * nod);
      this.look.tilt = from.tilt + (at.tilt * side - from.tilt) * b;
    }, curves.even);
    this.sleep = 1;
  }
  /** Already asleep, without anybody having seen how. */
  rests(down: Nest, side = 1): void { const at = NESTS[down]; this.hands(at.up, at.out); this.show({ open: 0, smile: 0.6 }); Object.assign(this.pose, { high: at.high * this.sort.size, squat: at.squat, tip: at.tip, lean: at.lean * side }); Object.assign(this.run, { much: at.four, beat: 0 }); this.look.tilt = at.tilt * side; this.sleep = 1; }
  /** One eye opens. Is it morning? No. It turns over, and goes on. */
  *stirs(): Script {
    const { tip } = this.pose;
    yield* over(1.3, (t) => { const k = sin(PI * t); this.sleep = 1 - 0.55 * k ** 3; this.pose.tip = tip - 0.10 * k; this.look.tilt = this.look.tilt * (1 - 0.02) ; }, curves.even);
    Object.assign(this.pose, { tip });
    this.sleep = 1;
  }
  /** Between its teeth. */
  get mouth(): Vector3 { const jaw = this.joints.get('jaw')?.bone; return jaw ? jaw.localToWorld(v_.set(0, 0, 0)).clone().add(new Vector3(sin(this.facing), -0.1, cos(this.facing)).multiplyScalar(0.036 * this.sort.size)) : this.head; }
  /** Nibble, nibble. */
  *chews(seconds: number): Script { yield* over(seconds, (t) => { this.mood.open = 0.5 + 0.5 * sin(t * seconds * 40); this.pose.tip = 0.12 + 0.05 * sin(t * seconds * 20); }, curves.even); this.mood.open = 0; this.pose.tip = 0; }
  /** Yes. Or: thank you. */
  *nods(times = 2): Script { for (let i = 0; i < times; i += 1) yield* over(0.32, (t) => { this.pose.tip = 0.42 * sin(PI * t); }, curves.even); this.pose.tip = 0; }
  *moves(to: Vector3, seconds: number, curve = curves.smooth): Script { const from = this.place.clone(); yield* over(seconds, (t) => { this.root.position.lerpVectors(from, to, t); }, curve); }
  *turn(yaw: number, seconds = 0.4): Script { const from = this.facing; const to = near(from, yaw); yield* over(seconds, (t) => { this.facing = from + (to - from) * t; this.pose.high = 0.012 * Math.abs(sin(PI * 2 * t)); }); this.pose.high = 0; }

  update(dt: number, time: number): void {
    const { root, pose, look, feel, mood, joints } = this;
    for (const k of ['smile', 'open'] as const) feel[k] = ease(feel[k], mood[k], 12, dt);
    root.rotation.set(0, this.facing, 0);
    const { much: four, beat } = this.run;
    const tip = pose.tip + 1.70 * four;
    const now = root.position.y + pose.high + four * 0.010 * Math.abs(sin(beat));
    const speed = (now - this.was.y) / max(dt, 1e-3);
    this.was.y = now;
    this.sag = pull(this.sag, clamp((this.speed - speed) * 0.03, -0.12, 0.12), 26, 0.35, dt);
    this.speed = speed;
    const body = joints.get('body');
    if (!body) return;
    const { sleep } = this;
    const breath = sin(time * (sleep > 0.9 ? 1.7 : 3.1)) * (1 + 2.4 * sleep);
    const { size } = this.sort;
    body.bone.position.copy(body.home).add(v_.set(0, (pose.high + four * 0.010 * Math.abs(sin(beat)) - pose.squat * 0.012 * size) / size - 0.010 * four, 0));
    const fat = 1 + this.sag.at * 0.5 + breath * 0.008 + pose.squat * 0.05;
    body.bone.scale.set(fat, 1 / fat, fat);
    this.set('body', turnOf(0, tip * 0.5 + pose.squat * 0.12 + 0.10 * four * sin(beat), pose.lean + 0.012 * sin(time * 0.9) * (1 - sleep)));
    this.set('chest', turnOf(look.yaw.at * 0.25, tip * 0.5 - 0.02 * breath - 0.16 * four * sin(beat), 0));
    for (const s of SIDES) {
      const out = s === 'L' ? 1 : -1;
      const arm = this.arms[s];
      arm.up = pull(arm.up, arm.goal.up, 17, 0.55, dt);
      arm.out = pull(arm.out, arm.goal.out, 19, 0.5, dt);
      this.set(`arm${s}`, turnOf(-out * arm.out.at * 0.5, 0.42 - arm.up.at * 2.3 - four * (0.30 + 0.75 * sin(beat + (s === 'L' ? 0 : 0.7))) + 0.06 * sin(time * 1.3 + out) * (1 - sleep), out * (0.10 + arm.out.at * 0.45)));
      this.set(`hand${s}`, turnOf(0, -0.35 * arm.up.at, out * 0.25 * sin(time * 1.1) * (1 - sleep)));
      this.set(`leg${s}`, turnOf(0, -pose.squat * 0.25 - four * (0.85 + 0.65 * sin(beat + 2.6 + (s === 'L' ? 0 : 0.7))), 0));
    }
    const eye = this.head;
    const to = look.goal.clone().sub(eye);
    const awake = 1 - clamp(sleep * 1.4);
    look.yaw = pull(look.yaw, clamp(near(0, atan2(to.x, to.z) - this.facing), -1.2, 1.2) * awake, 10, 0.75, dt);
    look.pitch = pull(look.pitch, clamp(-atan2(to.y, hypot(to.x, to.z)), -0.7, 0.6) * awake, 10, 0.75, dt);
    look.roll = pull(look.roll, look.tilt * 0.35, 9, 0.7, dt);
    this.set('head', turnOf(look.yaw.at * 0.72, look.pitch.at * 0.85 * (1 - 0.5 * four) - pose.tip * 0.6 - 1.55 * four + 0.02 * sin(time * 0.8) * awake + 0.34 * sleep, look.roll.at - pose.lean * 0.6));
    this.set('tail', turnOf((0.22 * sin(time * 1.7) + 0.08 * sin(time * 4.1)) * (1 - 0.85 * sleep), -0.85 * four * sleep, 0));
    for (const s of SIDES) this.set(`ear${s}`, turnOf(0, 0.18 * clamp(sin(time * 0.6 + (s === 'L' ? 0 : 2)) * 5 - 4) - (this.sort.ears ?? 0) * (sleep + 0.8 * four), 0));
    this.blink -= dt;
    if (this.blink < -0.12) this.blink = 1.4 + 3 * random();
    const shut = max(this.blink < 0 ? sin((-this.blink / 0.12) * PI) : 0, feel.open * 0.25, sleep);
    for (const line of this.lashes) line.visible = sleep > 0.8;
    for (const s of SIDES) {
      const hinge = v_.set(cos(this.sort.gaze), 0, (s === 'L' ? -1 : 1) * sin(this.sort.gaze));
      this.set(`upper${s}`, q.setFromAxisAngle(hinge, 0.10 + 0.88 * shut + 0.24 * sleep));
      this.set(`lower${s}`, q.setFromAxisAngle(hinge, -(0.05 + 0.34 * shut + 0.34 * sleep)));
    }
    this.set('jaw', q.setFromAxisAngle(X, 0.22 * feel.open));
    const sniff = clamp(sin(time * 0.9) * 3 - 1) * (0.5 + 0.5 * sin(time * 26));
    const ways: Record<string, number> = { shut: clamp(1 - feel.open * 1.3), open: feel.open, smile: feel.smile, sniff };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) if (names && much) for (const [k, value] of Object.entries(ways)) { const i = names[k]; if (i !== undefined) much[i] = value; }
    this.coat?.push.set(0, -this.sag.at * 0.01 - 0.0004, 0);

  }
}
