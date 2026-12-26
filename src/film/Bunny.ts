import { Bone, Group, Mesh, MeshPhysicalMaterial, Quaternion, SkinnedMesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { Coat } from './Coat';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, exp, hypot, max, min, random, sin, sqrt } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const G = 9.81;
type Side = 'L' | 'R';
const SIDES = ['L', 'R'] as const;
interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3 }
/** Something soft that hangs or stands on it, and follows a moment later. */
interface Loose { x: Spring; z: Spring }

/** A young rabbit who travels. It hops on both feet, its nose is never still, and its ears say how it feels. */
export class Bunny {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  private readonly faces: Mesh[] = [];
  private readonly coat: Coat | null = null;
  readonly tall = 0.74;
  /** What it carries: it hangs from its right paw. */
  readonly load = new Group();
  carries = true;
  private yaw = 0;
  private facing = 0;
  private air = 0;
  private base = 0;
  private sink: Spring = still(0);
  private sunk = 0;
  private lean: Spring = still(0);
  private leant = 0;
  private stretch = 0;
  private readonly look = { goal: new Vector3(0, 1, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, eyes: [0, 0] as [number, number] };
  private readonly arms: Record<Side, { up: Spring; goal: number }> = { L: { up: still(0), goal: 0 }, R: { up: still(0), goal: 0 } };
  private readonly ears: Record<Side, Loose> = { L: { x: still(0), z: still(0) }, R: { x: still(0), z: still(0) } };
  private readonly ends: Record<'A' | 'B', Loose> = { A: { x: still(0), z: still(0) }, B: { x: still(0), z: still(0) } };
  private readonly swing: Loose = { x: still(0), z: still(0) };
  /** 1 is straight up, and 0 lies back. */
  private perk = 1;
  private perked = 1;
  private wag = 0;
  private readonly mood = { smile: 0.3, open: 0, wide: 0 };
  private readonly feel = { smile: 0.3, open: 0, wide: 0 };
  private blink = 1.2;
  private sniff = 0;
  private sniffs = 0;
  private flick: { side: Side; left: number } = { side: 'L', left: 0 };
  private was = new Vector3();
  private speed = new Vector3();
  private readonly push = new Vector3();

  constructor({ scene }: GLTF, load?: Object3D) {
    this.root.add(scene);
    const skins: SkinnedMesh[] = [];
    scene.traverse((part) => {
      if (part instanceof Bone) this.joints.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone() });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (part.morphTargetInfluences) { part.morphTargetInfluences.fill(0); this.faces.push(part); }
      if (name === 'wet') { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (name === 'eye') { part.material = Object.assign(new MeshPhysicalMaterial(), { name, map: from.map, roughness: 0.5, metalness: 0, specularIntensity: 0.3 }); part.castShadow = false; tame(part.material as MeshPhysicalMaterial, 1.6); return; }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      if (name === 'whisker') part.castShadow = false;
      if (name === 'bunny' && part instanceof SkinnedMesh) skins.push(part);
      tame(from, 2.4);
    });
    const [skin] = skins;
    if (skin) {
      this.coat = new Coat(skin);
      skin.parent?.add(this.coat.mesh);
    }
    if (load) this.load.add(load);
    this.root.add(this.load);
  }

  stand(x: number, y: number, z: number, yaw: number): void {
    this.root.position.set(x, y, z);
    this.base = y;
    this.yaw = this.facing = yaw;
  }

  get place(): Vector3 {
    return this.root.position;
  }

  watch(at: Vector3): void {
    this.look.goal.copy(at);
  }

  turn(yaw: number): void {
    this.yaw = yaw;
  }

  show(mood: Partial<{ smile: number; open: number; wide: number; ears: number }>): void {
    const { ears, ...face } = mood;
    Object.assign(this.mood, face);
    if (ears !== undefined) this.perked = ears;
  }

  // --- what it does -----------------------------------------------------------------------------------

  /** One hop to a place. It gathers itself, pushes off with both feet at once, and lands on them again. */
  *hop(x: number, z: number, high: number, floor = this.base, quick = 1): Script {
    this.sunk = 0.052;
    this.leant = 0.16;
    const { x: x0, z: z0 } = this.root.position;
    const y0 = this.base;
    const far = hypot(x - x0, z - z0);
    if (far > 0.04) this.yaw = atan2(x - x0, z - z0);
    yield* wait(0.13 / quick);
    this.sunk = -0.03;
    // Up from here, and down to there. Its weight says how long that takes.
    const up = sqrt(2 * G * (high + max(0, floor - y0)));
    const long = (up + sqrt(max(0, up * up - 2 * G * (floor - y0)))) / G;
    this.leant = min(0.55, far * 0.55);
    this.perked = 0.35;
    for (let t = 0; t < long; ) {
      t = min(long, t + (yield));
      const share = t / long;
      this.root.position.x = x0 + (x - x0) * share;
      this.root.position.z = z0 + (z - z0) * share;
      this.air = y0 + up * t - (G * t * t) / 2 - floor;
      this.base = floor;
      this.stretch = sin(PI * min(1, share * 1.15)) * min(1, far * 1.6);
      if (share > 0.7) this.leant = 0.02;
    }
    this.air = this.stretch = 0;
    this.sink = { at: 0.012, speed: 0.55 };
    this.sunk = 0.034;
    yield* wait(0.075 / quick);
    this.sunk = 0;
    this.leant = 0;
    this.perked = 1;
  }

  /** As many hops as it takes, along some places. */
  *travel(points: readonly Vector3[], stride = 1.0, high = 0.17): Script {
    for (const goal of points) {
      const from = this.root.position.clone();
      const far = hypot(goal.x - from.x, goal.z - from.z);
      const many = max(1, Math.ceil(far / stride));
      for (let i = 1; i <= many; i += 1) yield* this.hop(from.x + ((goal.x - from.x) * i) / many, from.z + ((goal.z - from.z) * i) / many, high, goal.y, 1.25);
    }
  }

  *wave(side: Side = 'L', seconds = 1.5): Script {
    this.arms[side].goal = 1;
    yield* wait(0.28);
    yield* over(seconds, (t) => (this.wag = sin(t * PI * 2 * seconds * 2.1) * min(1, t * 6, (1 - t) * 6)), curves.even);
    this.wag = 0;
    this.arms[side].goal = 0;
    yield* wait(0.22);
  }

  /** Stands on its toes to see better. */
  *peer(seconds = 0.9): Script {
    this.sunk = -0.022;
    this.perked = 1.12;
    yield* wait(seconds);
    this.sunk = 0;
    this.perked = 1;
  }

  /** It smells something nice. */
  smell(seconds: number): void {
    this.sniffs = seconds;
  }

  // --- every picture ----------------------------------------------------------------------------------

  private set(name: string, turn: Quaternion): void {
    const joint = this.joints.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }

  update(dt: number, time: number): void {
    const { root } = this;
    this.sink = pull(this.sink, this.sunk, 24, 0.42, dt);
    this.lean = pull(this.lean, this.leant, 13, 0.7, dt);
    this.facing += atan2(sin(this.yaw - this.facing), cos(this.yaw - this.facing)) * (1 - exp(-9 * dt));
    this.perk = ease(this.perk, this.perked, 9, dt);
    root.position.y = this.base + this.air;
    root.rotation.set(0, this.facing, 0);
    const now = root.position.clone().add(new Vector3(0, 0.4, 0));
    const speed = now.clone().sub(this.was).divideScalar(max(dt, 1e-4)).clampLength(0, 8);
    this.was.copy(now);
    this.push.copy(speed).sub(this.speed).multiplyScalar(0.016 / max(dt, 1 / 120)).clampLength(0, 1).applyAxisAngle(Y, -this.facing);
    this.speed.copy(speed);
    this.trunk(dt, time);
    this.head(dt, time);
    this.limbs(dt, time);
    this.soft(dt, time);
    this.face(dt, time);
  }

  private trunk(dt: number, time: number): void {
    const hips = this.joints.get('hips');
    if (!hips) return;
    const [down, lean] = [this.sink.at, this.lean.at];
    const breath = sin(time * 3.1) * 0.006;
    // When it gathers itself, its back rounds and its knees come up beside it.
    hips.bone.position.copy(hips.home).add(new Vector3(0, -down * 0.72, -down * 0.25));
    this.set('hips', q.setFromAxisAngle(X, lean * 0.75 + down * 1.6));
    this.set('chest', q.setFromAxisAngle(X, down * 2.6 - this.stretch * 0.10 + 0.012 * sin(time * 0.8)).multiply(p.setFromAxisAngle(Z, 0.014 * sin(time * 0.6 + 1))));
    this.joints.get('chest')?.bone.scale.set(1 + breath, 1 + breath * 0.4, 1 + breath * 1.6);
    this.set('neck', q.setFromAxisAngle(X, -lean * 0.45 - down * 2.4));
    void dt;
  }

  private head(dt: number, time: number): void {
    const { look } = this;
    const eye = this.joints.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.root.position;
    const to = look.goal.clone().sub(eye);
    const yaw = atan2(sin(atan2(to.x, to.z) - this.facing), cos(atan2(to.x, to.z) - this.facing));
    const pitch = -atan2(to.y, hypot(to.x, to.z));
    look.yaw = pull(look.yaw, clamp(yaw, -1.25, 1.25) * 0.86, 12, 0.75, dt);
    look.pitch = pull(look.pitch, clamp(pitch, -0.75, 0.5) * 0.85, 12, 0.75, dt);
    look.eyes[0] = ease(look.eyes[0], clamp(yaw - look.yaw.at, -0.35, 0.35), 26, dt);
    look.eyes[1] = ease(look.eyes[1], clamp(pitch - look.pitch.at, -0.3, 0.3), 26, dt);
    this.set('head', q.setFromAxisAngle(Y, look.yaw.at).multiply(p.setFromAxisAngle(X, look.pitch.at - this.lean.at * 0.25)).multiply(o.setFromAxisAngle(Z, 0.07 * sin(time * 0.43))));
    for (const s of SIDES) this.set(`eye${s}`, q.setFromAxisAngle(Y, look.eyes[0]).multiply(p.setFromAxisAngle(X, look.eyes[1])));
  }

  private limbs(dt: number, time: number): void {
    const { air, stretch } = this;
    const [down, lean] = [this.sink.at, this.lean.at];
    const flying = clamp(air * 9);
    for (const s of SIDES) {
      const sign = s === 'L' ? 1 : -1;
      // Its feet stay flat on the ground until they push off. In the air they trail, and reach out again to land.
      const reach = stretch * 0.75 - flying * (1 - stretch) * 0.35;
      this.set(`leg${s}`, q.setFromAxisAngle(X, -lean * 0.75 - down * 5.2 + reach * 0.9));
      this.set(`foot${s}`, q.setFromAxisAngle(X, down * 3.6 + reach * 0.55));
      this.set(`toes${s}`, q.setFromAxisAngle(X, reach * 0.35));
      const arm = this.arms[s];
      const holds = s === 'R' && this.carries;
      arm.up = pull(arm.up, arm.goal, 11, 0.55, dt);
      const up = arm.up.at;
      const idle = 0.05 * sin(time * 1.3 + sign);
      this.set(`arm${s}`, q.setFromAxisAngle(Z, (up * 1.95 + idle * 0.4 + (holds ? 0.10 : 0)) * sign).multiply(p.setFromAxisAngle(X, -up * 0.10 - stretch * 0.7 + (holds ? 0.55 : 0) - lean * 0.3)));
      this.set(`fore${s}`, q.setFromAxisAngle(Z, (up * -0.10 + this.wag * up * 0.45) * sign).multiply(p.setFromAxisAngle(X, up * 0.55 + idle + (holds ? 0.75 : 0))));
      this.set(`hand${s}`, q.setFromAxisAngle(Z, (up * 0.1 + this.wag * up * 0.55) * sign).multiply(p.setFromAxisAngle(X, up * -0.3 + (holds ? 0.35 : 0))));
    }
    this.set('tail', q.setFromAxisAngle(X, -0.3 * flying + 0.10 * sin(time * 2.1)).multiply(p.setFromAxisAngle(Y, 0.16 * sin(time * 9) * exp(-((time % 3.7) * 2.4)))));
  }

  /** Its ears, its scarf, and what it carries: nothing pushes them but what they hang on. */
  private soft(dt: number, time: number): void {
    const { push, perk, flick } = this;
    if (flick.left <= 0 && random() < dt * 0.35) this.flick = { side: random() < 0.5 ? 'L' : 'R', left: 0.22 };
    this.flick.left -= dt;
    for (const s of SIDES) {
      const sign = s === 'L' ? 1 : -1;
      const ear = this.ears[s];
      const kick = this.flick.side === s && this.flick.left > 0 ? 0.35 : 0;
      ear.x = pull(ear.x, -push.z * 1.0 + push.y * 0.5 - (1 - perk) * 0.75 - kick + 0.02 * sin(time * 0.9 + sign), 13, 0.24, dt);
      ear.z = pull(ear.z, push.x * 0.8 + (0.05 + 0.10 * (1 - perk)) * -sign, 13, 0.24, dt);
      const [x, z] = [clamp(ear.x.at, -1.3, 0.8), clamp(ear.z.at, -0.6, 0.6)];
      this.set(`ear${s}0`, q.setFromAxisAngle(X, x * 0.55).multiply(p.setFromAxisAngle(Z, z * 0.6)));
      this.set(`ear${s}1`, q.setFromAxisAngle(X, x * 0.45 + ear.x.speed * 0.012).multiply(p.setFromAxisAngle(Z, z * 0.5)));
      this.set(`ear${s}2`, q.setFromAxisAngle(X, x * 0.45 + ear.x.speed * 0.024).multiply(p.setFromAxisAngle(Z, z * 0.5)));
    }
    const tilt = this.lean.at * 0.75 + this.sink.at * 4;
    for (const k of ['A', 'B'] as const) {
      const end = this.ends[k];
      end.x = pull(end.x, -push.z * 0.9 - push.y * 0.35 - tilt * 0.8, 9.5, 0.2, dt);
      end.z = pull(end.z, push.x * 0.9 + 0.03 * sin(time * 1.1 + (k === 'A' ? 0 : 2)), 8.6, 0.2, dt);
      // They cannot go through its chest.
      const x = clamp(end.x.at, -1.1, 0.10);
      this.set(`scarf${k}0`, q.setFromAxisAngle(X, x * 0.7).multiply(p.setFromAxisAngle(Z, clamp(end.z.at, -0.5, 0.5))));
      this.set(`scarf${k}1`, q.setFromAxisAngle(X, clamp(end.x.at * 0.6 - end.x.speed * 0.02, -0.7, 0.12)).multiply(p.setFromAxisAngle(Z, clamp(end.z.at * 0.8, -0.4, 0.4))));
    }
    this.coat?.push.set(-push.x * 0.012, -push.y * 0.010 - 0.0016, -push.z * 0.012);
    const paw = this.joints.get('handR')?.bone;
    if (!paw || !this.carries) return;
    // It hangs from its handle, straight down, and swings.
    this.swing.x = pull(this.swing.x, push.z * 0.9, 8, 0.12, dt);
    this.swing.z = pull(this.swing.z, -push.x * 0.9, 8, 0.12, dt);
    paw.getWorldPosition(this.load.position);
    this.root.worldToLocal(this.load.position).add(new Vector3(-0.040, -0.008, 0.004));
    this.load.rotation.set(clamp(this.swing.x.at, -0.5, 0.5), 0, clamp(this.swing.z.at, -0.4, 0.4));
  }

  private face(dt: number, time: number): void {
    const { feel, mood } = this;
    this.blink -= dt;
    if (this.blink < -0.13) this.blink = random() < 0.15 ? 0.12 : 1.8 + random() * 3.6;
    const shut = this.blink < 0 ? sin((-this.blink / 0.13) * PI) ** 0.7 : 0;
    for (const k of ['smile', 'open', 'wide'] as const) feel[k] = ease(feel[k], mood[k], 10, dt);
    // A rabbit's nose goes up and down several times a second, and rests now and then.
    this.sniffs -= dt;
    const busy = this.sniffs > 0 ? 1 : clamp(sin(time * 0.7) * 3 + 1.2);
    this.sniff = ease(this.sniff, busy * (0.5 + 0.5 * sin(time * 27)), 40, dt);
    const lid = clamp(0.04 + feel.smile * 0.10 - feel.wide * 0.25 + this.look.eyes[1] * 0.4, -0.2, 0.4);
    for (const s of SIDES) {
      this.set(`upper${s}`, q.setFromAxisAngle(X, lid + shut * (1.0 - lid)));
      this.set(`lower${s}`, q.setFromAxisAngle(X, -(feel.smile * 0.10 + shut * 0.34)));
    }
    const jaw = feel.open;
    const ways: Record<string, number> = { shut: clamp(1 - jaw * 1.1), open: jaw, smile: feel.smile, sniff: this.sniff };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) {
      if (names && much) for (const [k, value] of Object.entries(ways)) { const i = names[k]; if (i !== undefined) much[i] = value; }
    }
  }
}
