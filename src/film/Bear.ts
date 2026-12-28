import { Bone, Color, Group, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Quaternion, SkinnedMesh, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { Coat, type Pelt } from './Coat';
import { faceAs, reach } from './limbs';
import { brim, fireRed, shield } from './hats';
import { tame } from './look';
import { CLOSE } from './Pip';
import { wet } from './skin';

const { atan2, cos, hypot, max, min, PI, random, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o, world] = [new Quaternion(), new Quaternion(), new Quaternion(), new Quaternion()];
type Side = 'L' | 'R';
const SIDES = ['L', 'R'] as const;
/** Its behind, where it sits (see studio/shots/bear.py). */
const SITS = new Vector3(0, 0.815, -0.285);
/** What only somebody on a scooter wears. */
const GOGGLES = /^(band|bridge|cup|glass|rim)/;
/** Anything that it can sit on and steer. */
export interface Seat {
  readonly root: Object3D;
  /** What carries it. */
  readonly sprung: Object3D;
  /** Where it sits on that. Without this it sits as it does on its scooter. */
  readonly seat?: Vector3;
  readonly speed: number;
  readonly facing: number;
  readonly tilt: number;
  readonly pushes: { readonly ahead: number };
  /** Where its wrists are, as seen from what carries it: 1 is its left one. */
  grip(side: number): Vector3;
  /** How its paws are turned. */
  readonly bar: Quaternion;
}

interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3 }

/** A young bear who drives. Its paws hold the handlebar or the wheel wherever that turns, its body goes with every bend, and its head stays level. */
export class Bear {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  private readonly faces: Mesh[] = [];
  private readonly coat: Coat | null = null;
  private readonly look = { goal: new Vector3(0, 1, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, eyes: [0, 0] as [number, number] };
  /** An arm that waves: 0 is on the handlebar. */
  private readonly arms: Record<Side, { up: Spring; goal: number }> = { L: { up: still(0), goal: 0 }, R: { up: still(0), goal: 0 } };
  private wag = 0;
  private readonly mood = { smile: 0.4, open: 0, wide: 0 };
  private readonly feel = { smile: 0.4, open: 0, wide: 0 };
  private blink = 1.4;
  private readonly ends = { A: { x: still(0) as Spring, z: still(0) as Spring }, B: { x: still(0) as Spring, z: still(0) as Spring } };
  private sag: Spring = still(0);
  private lean: Spring = still(0);
  private hop: Spring = still(0);
  private flick = { side: 'L' as Side, left: 0 };

  constructor({ scene }: GLTF, private readonly ride: Seat, wears: 'goggles' | 'hard hat' | 'fire helmet' = 'goggles', pelt: Pelt = {}) {
    this.root.add(scene);
    if (ride.seat) this.root.position.copy(ride.seat).sub(SITS);
    const skins: SkinnedMesh[] = [];
    scene.traverse((part) => {
      if (part instanceof Bone) this.joints.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone() });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      part.layers.set(CLOSE);
      const from = part.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (part.morphTargetInfluences) { part.morphTargetInfluences.fill(0); this.faces.push(part); }
      if (name === 'wet') { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (name === 'eye') { part.material = Object.assign(new MeshPhysicalMaterial(), { name, map: from.map, roughness: 0.45, metalness: 0, specularIntensity: 0.35 }); part.castShadow = false; tame(part.material as MeshPhysicalMaterial, 2); return; }
      if (name === 'goggle') { part.material = Object.assign(new MeshPhysicalMaterial(), { name, color: from.color, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.45, depthWrite: false }); part.castShadow = false; part.renderOrder = 3; tame(part.material as MeshPhysicalMaterial, 8); return; }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      if (name === 'bear' && part instanceof SkinnedMesh) skins.push(part);
      tame(from, name === 'steel' || name === 'helmet' || name === 'stripe' ? 8 : 2.4);
    });
    const [skin] = skins;
    if (skin) { this.coat = new Coat(skin, { apart: 0.0034, layers: 16, stands: 0.62, lies: 1.05, soft: 0.6, ...pelt }); skin.parent?.add(this.coat.mesh); }
    ride.sprung.add(this.root);
    if (wears !== 'goggles') this.dressUp(scene, wears === 'fire helmet');
  }

  /** Its helmet becomes a hard hat, with a brim and without goggles, or the red helmet of a fire crew, whose brim is long at the back. */
  private dressUp(scene: Object3D, isFire: boolean): void {
    const shell = isFire ? fireRed() : Object.assign(new MeshStandardMaterial(), { name: 'hard-hat', color: new Color(0.80, 0.42, 0.012), roughness: 0.32, metalness: 0 });
    if (!isFire) tame(shell, 6);
    scene.traverse((part) => {
      if (!(part instanceof Mesh)) return;
      if (GOGGLES.test(part.name)) part.visible = false;
      if (/^(helmet|edge|stripes)/.test(part.name)) part.material = shell;
    });
    scene.updateMatrixWorld(true);
    const [edge, head] = [brim(shell, { wide: 0.170, long: 0.172, out: isFire ? 0.085 : 0.062 }), this.joints.get('head')?.bone];
    edge.position.set(0, 1.486, -0.150);
    edge.rotation.x = -0.34;
    if (isFire) {
      const badge = shield(0.075);
      badge.position.set(0, 0.095, 0.172);
      badge.rotation.x = -0.42;
      const front = brim(shell, { wide: 0.170, long: 0.172, out: 0.030 });
      edge.rotation.set(0.34, PI, 0);
      front.position.copy(edge.position);
      front.rotation.x = -0.34;
      front.add(badge);
      scene.add(front);
      head?.attach(front);
    }
    scene.add(edge);
    head?.attach(edge);
  }

  watch(at: Vector3): void {
    this.look.goal.copy(at);
  }

  show(mood: Partial<{ smile: number; open: number; wide: number }>): void {
    Object.assign(this.mood, mood);
  }

  get head(): Vector3 {
    return this.joints.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.root.getWorldPosition(new Vector3());
  }

  *wave(side: Side, seconds = 1.6): Script {
    this.arms[side].goal = 1;
    yield* wait(0.38);
    yield* over(seconds, (t) => (this.wag = sin(t * PI * 2 * seconds * 1.7) * min(1, t * 6, (1 - t) * 6)), curves.even);
    this.wag = 0;
    this.arms[side].goal = 0;
    yield* wait(0.35);
  }

  /** A little jump on the saddle. */
  bounce(): void {
    this.hop = { at: this.hop.at, speed: this.hop.speed + 0.42 };
  }

  private set(name: string, turn: Quaternion): void {
    const joint = this.joints.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }

  update(dt: number, time: number): void {
    const { ride } = this;
    const { speed } = ride;
    const [tilt, push] = [ride.tilt, ride.pushes.ahead];
    const breath = sin(time * 1.9);
    const idle = speed ? 0 : 1;
    // Its back gives when it is pushed: back when they pull away, forwards when they brake. In a bend it leans a little more than the scooter does.
    this.sag = pull(this.sag, clamp(-push * 0.030, -0.16, 0.20) + 0.05 * min(1, speed / 6), 8, 0.55, dt);
    this.lean = pull(this.lean, tilt * 0.16 + 0.018 * sin(time * 0.6) * idle, 6, 0.7, dt);
    this.hop = pull(this.hop, 0, 13, 0.3, dt);
    const hips = this.joints.get('hips');
    if (hips) hips.bone.position.copy(hips.home).add(new Vector3(0, max(-0.02, this.hop.at) + breath * 0.0012, 0));
    this.set('hips', q.setFromAxisAngle(X, this.sag.at * 0.35).multiply(p.setFromAxisAngle(Z, this.lean.at * 0.4)));
    this.set('chest', q.setFromAxisAngle(X, this.sag.at * 0.65 + breath * 0.008).multiply(p.setFromAxisAngle(Z, this.lean.at * 0.6)));
    this.joints.get('chest')?.bone.scale.set(1 + breath * 0.009, 1 + breath * 0.003, 1 + breath * 0.013);
    this.set('neck', q.setFromAxisAngle(X, -this.sag.at * 0.5).multiply(p.setFromAxisAngle(Z, -this.lean.at * 0.5 - tilt * 0.22)));
    ride.root.updateMatrixWorld(true);
    this.turnHead(dt, time, tilt);
    this.hold(dt);
    this.soft(dt, time, speed);
    this.face(dt);
  }

  private turnHead(dt: number, time: number, tilt: number): void {
    const { look, ride } = this;
    const to = look.goal.clone().sub(this.head);
    const yaw = atan2(sin(atan2(to.x, to.z) - ride.facing), cos(atan2(to.x, to.z) - ride.facing));
    const pitch = -atan2(to.y, hypot(to.x, to.z));
    look.yaw = pull(look.yaw, clamp(yaw, -1.35, 1.35) * 0.88, 8.5, 0.8, dt);
    look.pitch = pull(look.pitch, clamp(pitch, -0.6, 0.45) * 0.85, 8.5, 0.8, dt);
    look.eyes[0] = ease(look.eyes[0], clamp(yaw - look.yaw.at, -0.32, 0.32), 24, dt);
    look.eyes[1] = ease(look.eyes[1], clamp(pitch - look.pitch.at, -0.25, 0.25), 24, dt);
    // Its head stays nearly level, whatever the scooter does.
    this.set('head', o.setFromAxisAngle(Z, -tilt * 0.40).multiply(q.setFromAxisAngle(Y, look.yaw.at)).multiply(p.setFromAxisAngle(X, look.pitch.at - this.sag.at * 0.5)).multiply(world.setFromAxisAngle(Z, 0.05 * sin(time * 0.43))));
    for (const s of SIDES) this.set(`eye${s}`, q.setFromAxisAngle(Y, look.eyes[0]).multiply(p.setFromAxisAngle(X, look.eyes[1])));
  }

  /** Its paws are on the grips, unless one of them waves. */
  private hold(dt: number): void {
    const { sprung, bar } = this.ride;
    const ride = sprung.getWorldQuaternion(new Quaternion());
    for (const s of SIDES) {
      const sign = s === 'L' ? 1 : -1;
      const arm = this.arms[s];
      arm.up = pull(arm.up, arm.goal, 8.5, 0.62, dt);
      const up = clamp(arm.up.at, 0, 1.1);
      const [upper, fore, hand] = ['arm', 'fore', 'hand'].map((k) => this.joints.get(k + s)?.bone);
      if (!upper || !fore || !hand) return;
      const grip = sprung.localToWorld(this.ride.grip(sign));
      const high = this.root.localToWorld(new Vector3((0.40 + this.wag * 0.09) * sign, 1.60 + 0.02 * this.wag, 0.02));
      // On its way up it goes round in front, not through the handlebar.
      const goal = grip.clone().lerp(high, up).addScaledVector(new Vector3(0.10 * sign, 0.04, 0.08).applyQuaternion(ride), sin(PI * clamp(up)));
      reach(upper, fore, hand, goal, new Vector3(0.75 * sign, -0.6, -0.35 - up * 0.3).applyQuaternion(ride));
      const held = ride.clone().multiply(bar);
      const waves = ride.clone().multiply(q.setFromAxisAngle(Z, (-0.12 - this.wag * 0.42) * sign)).multiply(p.setFromAxisAngle(X, -1.45));
      faceAs(hand, held.slerp(waves, clamp(up)));
    }
  }

  private soft(dt: number, time: number, speed: number): void {
    // The wind of the ride lifts the ends of its scarf, and they flap.
    const wind = (speed * speed) / (speed * speed + 7);
    for (const [k, late] of [['A', 0], ['B', 1.7]] as const) {
      const end = this.ends[k];
      const flap = wind * (0.20 * sin(time * 13 + late) + 0.12 * sin(time * 21.7 + late * 2));
      end.x = pull(end.x, wind * 1.02 + flap - this.ride.pushes.ahead * 0.02 + 0.03 * sin(time * 1.1 + late), 9, 0.32, dt);
      end.z = pull(end.z, -this.ride.tilt * 0.8 + wind * 0.22 * sin(time * 9.3 + late * 1.6), 8, 0.35, dt);
      const [x, z] = [clamp(end.x.at, -0.12, 1.5), clamp(end.z.at, -0.7, 0.7)];
      this.set(`scarf${k}0`, q.setFromAxisAngle(X, x * 0.72).multiply(p.setFromAxisAngle(Z, z * 0.6)));
      this.set(`scarf${k}1`, q.setFromAxisAngle(X, x * 0.38 + clamp(end.x.speed * 0.03, -0.4, 0.4)).multiply(p.setFromAxisAngle(Z, z * 0.7 + wind * 0.25 * sin(time * 15 + late))));
    }
    this.coat?.push.set(0.0025 * sin(time * 1.7), -0.002 + wind * 0.0015 * sin(time * 31), -wind * 0.016 + 0.0015 * sin(time * 1.1));
    if (this.flick.left <= 0 && random() < dt * 0.3) this.flick = { side: random() < 0.5 ? 'L' : 'R', left: 0.2 };
    this.flick.left -= dt;
    for (const s of SIDES) this.set(`ear${s}`, q.setFromAxisAngle(X, -0.16 * wind - (this.flick.side === s && this.flick.left > 0 ? 0.28 * sin((this.flick.left / 0.2) * PI) : 0)));
  }

  private face(dt: number): void {
    const { feel, mood } = this;
    this.blink -= dt;
    if (this.blink < -0.15) this.blink = random() < 0.15 ? 0.12 : 1.9 + random() * 3.4;
    const shut = this.blink < 0 ? sin((-this.blink / 0.15) * PI) ** 0.7 : 0;
    for (const k of ['smile', 'open', 'wide'] as const) feel[k] = ease(feel[k], mood[k], 10, dt);
    const lid = clamp(0.06 + feel.smile * 0.10 - feel.wide * 0.22 + this.look.eyes[1] * 0.4, -0.2, 0.4);
    for (const s of SIDES) {
      this.set(`upper${s}`, q.setFromAxisAngle(X, lid + shut * (1.02 - lid)));
      this.set(`lower${s}`, q.setFromAxisAngle(X, -(feel.smile * 0.10 + shut * 0.40)));
    }
    const ways: Record<string, number> = { shut: clamp(1 - feel.open * 1.1), open: feel.open, smile: feel.smile };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) {
      if (names && much) for (const [k, value] of Object.entries(ways)) { const i = names[k]; if (i !== undefined) much[i] = value; }
    }
  }
}
