import { Bone, Group, Mesh, MeshPhysicalMaterial, Quaternion, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { faceAs, reach } from './limbs';
import { tame } from './look';
import { wet } from './skin';

const { PI, abs, atan2, cos, hypot, max, random, sin, sqrt } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const smooth = (t: number): number => { const k = clamp(t); return k * k * (3 - 2 * k); };
const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));
const SIDES = ['L', 'R'] as const;

/** A tree frog. It sits, breathes with its throat, says what frogs say, and jumps with legs that are twice as long as one thinks. */
export class Frog {
  readonly root = new Group();
  private readonly bones = new Map<string, { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3; readonly at: Vector3 }>();
  private readonly faces: Mesh[] = [];
  private facing = 0;
  /** How high its body is, how far it is tipped up, how long its hind legs are (0 is folded, and 1 is all there is), and how far its hands reach ahead. */
  private readonly pose = { high: 0, tip: 0, legs: 0, arms: 0, ahead: 0 };
  private readonly gaze = { goal: new Vector3(0, 0.3, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, tilt: 0, roll: still(0) as Spring };
  private readonly mood = { smile: 0.4, open: 0, croak: 0 };
  private readonly feel = { smile: 0.4, open: 0, croak: 0 };
  private blink = 1.5;

  constructor({ scene }: GLTF, readonly size = 1) {
    scene.scale.setScalar(size);
    this.root.add(scene);
    this.root.updateMatrixWorld(true);
    scene.traverse((part) => {
      if (part instanceof Bone) this.bones.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone(), at: part.getWorldPosition(new Vector3()).divideScalar(size) });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (part.morphTargetInfluences) { part.morphTargetInfluences.fill(0); this.faces.push(part); }
      if (name === 'wet') { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (name === 'eye') part.castShadow = false;
      if (name === 'frog') {
        // Its skin is wet, and thin enough for light to come through.
        const skin = Object.assign(new MeshPhysicalMaterial(), { name: 'frog', map: from.map, normalMap: from.normalMap, roughnessMap: from.roughnessMap, aoMap: from.roughnessMap, roughness: 1, metalness: 0, clearcoat: 0.55, clearcoatRoughness: 0.22, normalScale: from.normalScale.clone(), emissiveMap: from.map });
        skin.emissive.setRGB(0.05, 0.05, 0.03);
        tame(skin, 2.4);
        part.material = skin;
        return;
      }
      tame(from, 2.2);
    });
  }

  private set(name: string, turn: Quaternion): void {
    const joint = this.bones.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }
  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.facing = yaw;
    Object.assign(this.pose, { high: 0, tip: 0, legs: 0, arms: 0, ahead: 0 });
  }
  get place(): Vector3 { return this.root.position; }
  get way(): number { return this.facing; }
  get head(): Vector3 { return this.bones.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.place.clone(); }
  watch(at: Vector3): void { this.gaze.goal.copy(at); }
  tilt(much: number): void { this.gaze.tilt = much; }
  show(mood: Partial<{ smile: number; open: number; croak: number }>): void { Object.assign(this.mood, mood); }

  /** Ribbit. Its throat becomes a balloon. */
  *croaks(times = 2, said?: (i: number) => void): Script {
    const { pose } = this;
    for (let i = 0; i < times; i += 1) {
      yield* over(0.12, (t) => { this.mood.croak = 0.35 * t; pose.tip = -0.05 * t; });
      said?.(i);
      yield* over(0.42, (t) => { this.mood.croak = 0.35 + 0.85 * sin(PI * t) ** 0.6 * (0.9 + 0.1 * sin(t * 60)); pose.tip = -0.05 - 0.07 * sin(PI * t); pose.high = 0.003 * sin(PI * t); }, (t) => t);
      this.mood.croak = 0;
      yield* over(0.14, (t) => { pose.tip = -0.05 * (1 - t); pose.high = 0; });
    }
  }

  /** From where it is to somewhere else. Its legs push until they are as long as they get, and fold up again before it lands on its hands. */
  *leaps(to: Vector3, high = 0.12, yaw?: number): Script {
    const { root, pose, size } = this;
    const from = root.position.clone();
    const way = atan2(to.x - from.x, to.z - from.z);
    const far = hypot(to.x - from.x, to.z - from.z);
    const [start, end] = [this.facing, near(this.facing, yaw ?? (far > 0.05 ? way : this.facing))];
    yield* over(0.16, (t) => { pose.high = -0.007 * t; pose.tip = -0.12 * t; this.facing = mix(start, near(start, far > 0.05 ? way : start), 0.5 * t); });
    const top = max(from.y, to.y) + high;
    const [rises, falls] = [sqrt((2 * (top - from.y)) / 9.81), sqrt((2 * (top - to.y)) / 9.81)];
    const long = rises + falls;
    const up = 9.81 * rises;
    const begin = this.facing;
    yield* over(long, (t) => {
      const s = t * long;
      root.position.lerpVectors(from, to, t).setY(from.y + up * s - 4.905 * s * s);
      this.facing = mix(begin, end, smooth(t * 1.3));
      const steep = atan2(up - 9.81 * s, far / long + 0.4);
      pose.tip = mix(-0.12, -steep * 0.8, smooth(t * 6)) * smooth((1 - t) * 5 + 0.1);
      pose.legs = smooth(t * 7) * smooth((1 - t) * 2.6);
      pose.arms = sin(PI * clamp(t * 1.02)) ** 0.7;
      pose.high = -0.007 * (1 - smooth(t * 8)) * 1;
    }, (t) => t);
    root.position.copy(to);
    [pose.legs, pose.arms] = [0, 0];
    const tip = pose.tip;
    yield* over(0.24, (t) => { pose.high = -0.008 * sin(PI * t); pose.tip = tip * (1 - t) + 0.10 * sin(PI * t); this.facing = end; });
    void size;
  }
  /** Up and down again on the spot. */
  *hops(high = 0.07): Script { yield* this.leaps(this.place.clone(), high, this.facing); }

  *gulps(): Script {
    yield* over(0.16, (t) => { this.mood.open = t; }, curves.out);
    yield* wait(0.05);
    this.mood.open = 0;
    // A frog swallows with its eyes.
    this.blink = 0;
    yield* over(0.4, (t) => { this.mood.croak = 0.35 * sin(PI * t); });
    this.mood.croak = 0;
  }

  update(dt: number, time: number): void {
    const { root, pose, gaze, size } = this;
    root.rotation.set(0, this.facing, 0);
    const body = this.bones.get('body');
    if (!body) return;
    const middle = new Vector3(0, 0.010, 0.0);
    const turn = turnOf(0, pose.tip, 0);
    const at = body.at.clone().sub(middle).applyQuaternion(turn).add(middle).add(new Vector3(0, pose.high + 0.0004 * sin(time * 2.2), pose.ahead));
    body.bone.position.copy(body.home).add(at).sub(body.at);
    this.set('body', turn);
    this.set('chest', new Quaternion());
    const to = gaze.goal.clone().sub(this.head);
    const [yaw, pitch] = [near(0, atan2(to.x, to.z) - this.facing), -atan2(to.y, hypot(to.x, to.z))];
    gaze.yaw = pull(gaze.yaw, clamp(yaw, -0.55, 0.55), 16, 0.9, dt);
    gaze.pitch = pull(gaze.pitch, clamp(pitch, -0.5, 0.3), 16, 0.9, dt);
    gaze.roll = pull(gaze.roll, gaze.tilt * 0.3, 12, 0.7, dt);
    this.set('head', turnOf(gaze.yaw.at * 0.55, gaze.pitch.at * 0.6 - pose.tip * 0.5, gaze.roll.at));
    root.updateMatrixWorld(true);
    const flat = root.quaternion;
    const world = (v: Vector3): Vector3 => v.multiplyScalar(size).applyQuaternion(flat).add(root.position);
    for (const s of SIDES) {
      const out = s === 'L' ? 1 : -1;
      const [arm, fore, hand, leg, shin, foot, toes] = ['arm', 'fore', 'hand', 'leg', 'shin', 'foot', 'toes'].map((name) => this.bones.get(name + s)!);
      for (const part of [arm!, fore!, leg!, shin!, toes!]) part.bone.quaternion.copy(part.rest);
      const k = pose.arms;
      // Its hands: under its chest, ahead of it in the air.
      const grip = hand!.at.clone().add(new Vector3(-out * 0.008 * k, 0.016 * k, 0.020 * k));
      reach(arm!.bone, fore!.bone, hand!.bone, world(grip), new Vector3(out, 0.3, -0.7).applyQuaternion(flat));
      faceAs(hand!.bone, flat.clone().multiply(turnOf(0, 0.8 * k, 0)));
      const l = pose.legs;
      const ankle = foot!.at.clone().lerp(new Vector3(out * 0.020, -0.012, -0.128).applyAxisAngle(X, pose.tip).add(new Vector3(0, 0.02, 0)), l);
      reach(leg!.bone, shin!.bone, foot!.bone, world(ankle), new Vector3(out * mix(0.8, 0.5, l), 0.35, mix(1, 0.2, l)).applyQuaternion(flat));
      faceAs(foot!.bone, flat.clone().multiply(turnOf(out * 0.15 * l, pose.tip * l + 2.35 * l, 0)));
      this.set(`eye${s}`, q.setFromAxisAngle(Y, clamp(yaw - gaze.yaw.at * 0.55, -0.3, 0.3)));
    }
    const { mood, feel, faces } = this;
    for (const name of ['smile', 'open', 'croak'] as const) feel[name] = ease(feel[name], mood[name], 24, dt);
    this.blink -= dt;
    if (this.blink < -0.16) this.blink = 1.4 + 3 * random();
    const shut = this.blink < 0 ? sin((-this.blink / 0.16) * PI) : 0;
    for (const s of SIDES) { this.set(`upper${s}`, q.setFromAxisAngle(X, 0.75 * shut)); this.set(`lower${s}`, q.setFromAxisAngle(X, -1.0 * shut)); }
    const throat = 0.10 * (0.5 + 0.5 * sin(time * 7.5)) * (1 - clamp(feel.croak * 3));
    const now: Record<string, number> = { shut: 1 - clamp(feel.open * 5), open: feel.open, smile: feel.smile, croak: feel.croak + throat };
    for (const part of faces) for (const [name, i] of Object.entries(part.morphTargetDictionary ?? {})) if (name in now) part.morphTargetInfluences![i] = now[name]!;
    void abs;
  }
}
