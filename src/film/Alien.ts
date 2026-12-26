import { Bone, Color, Group, Mesh, MeshPhysicalMaterial, Quaternion, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, hypot, max, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p] = [new Quaternion(), new Quaternion()];
type Side = 'L' | 'R';
const SIDES = ['L', 'R'] as const;
interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3 }

/** Somebody small and soft who lives on the Moon. All of it moves by springs: what is at the ends arrives last. */
export class Alien {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  private skin: Mesh | null = null;
  private readonly glow: MeshStandardMaterial[] = [];
  private yaw = 0;
  /** How deep it sits in its hole, in metres. */
  private depth: Spring = still(0);
  private deep = 0;
  private squash: Spring = still(0);
  private squashed = 0;
  private hop = 0;
  private readonly look = { goal: new Vector3(0, 1, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, eyes: [0, 0] as [number, number] };
  private readonly horns: Record<Side, [Spring, Spring]> = { L: [still(0), still(0)], R: [still(0), still(0)] };
  private readonly arms: Record<Side, { up: Spring; goal: number }> = { L: { up: still(0), goal: 0 }, R: { up: still(0), goal: 0 } };
  private wag = 0;
  private blink = 1.4;
  private readonly mood = { smile: 0.4, open: 0, oh: 0, wide: 0 };
  private readonly feel = { smile: 0.4, open: 0, oh: 0, wide: 0 };
  private shine = 0;
  private was = new Vector3();
  private speed = new Vector3();
  private head = new Vector3();
  tilt = 0;

  constructor({ scene }: GLTF) {
    this.root.add(scene);
    scene.traverse((o) => {
      if (o instanceof Bone) this.joints.set(o.name, { bone: o, rest: o.quaternion.clone(), home: o.position.clone() });
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      o.morphTargetInfluences?.fill(0);
      const from = o.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (name === 'wet') { o.material = wet(); o.castShadow = false; o.renderOrder = 2; return; }
      if (name === 'eye') { o.material = Object.assign(new MeshPhysicalMaterial(), { name, map: from.map, roughness: 0.6, metalness: 0, specularIntensity: 0.15 }); o.castShadow = false; tame(o.material as MeshPhysicalMaterial, 2.4); return; }
      // Damp skin: soft light from inside, and a thin film of water on top.
      const material = Object.assign(new MeshPhysicalMaterial(), { name: `alien-${name}`, map: from.map, normalMap: from.normalMap, roughnessMap: from.roughnessMap, aoMap: from.roughnessMap, emissiveMap: from.emissiveMap, roughness: from.roughnessMap ? 1 : 0.42, metalness: 0, clearcoat: 0.32, clearcoatRoughness: 0.28, sheen: 0.5, sheenRoughness: 0.5, ior: 1.42 });
      if (!from.map) material.color.copy(from.color);
      material.sheenColor.setRGB(0.10, 0.34, 0.32);
      if (from.emissiveMap) { material.emissive = new Color(0.12, 1, 0.82); this.glow.push(material); }
      tame(material, 2.6);
      o.material = material;
      if (name === 'alien') this.skin = o;
    });
  }

  get tall(): number {
    return max(0.24, 0.79 - max(0, this.depth.at));
  }

  get isOut(): boolean {
    return this.deep < 0.1;
  }

  stand(x: number, z: number, yaw: number, deep = 0): void {
    this.root.position.set(x, 0, z);
    this.yaw = yaw;
    this.deep = deep;
    this.depth = still(deep);
  }

  watch(at: Vector3): void {
    this.look.goal.copy(at);
  }

  show(mood: Partial<{ smile: number; open: number; oh: number; wide: number }>): void {
    Object.assign(this.mood, mood);
  }

  flash(): void {
    this.shine = 2.4;
  }

  // --- what it does -----------------------------------------------------------------------------------

  /** Comes up out of its hole. `deep` is how far it stays inside. */
  *rise(deep: number): Script {
    this.squashed = 0.16;
    yield* wait(0.16);
    this.squashed = -0.10;
    this.deep = deep;
    yield* wait(0.26);
    this.squashed = 0;
    yield* wait(0.2);
  }

  *duck(deep = 0.86): Script {
    this.squashed = 0.12;
    yield* wait(0.12);
    this.deep = deep;
    this.squashed = 0;
    yield* wait(0.62);
  }

  *wave(side: Side, seconds = 1.7): Script {
    this.arms[side].goal = 1;
    yield* wait(0.3);
    yield* over(seconds, (t) => (this.wag = sin(t * PI * 2 * seconds * 1.7) * Math.min(1, t * 6, (1 - t) * 6)), curves.even);
    this.wag = 0;
    this.arms[side].goal = 0;
    yield* wait(0.25);
  }

  /** Claps both hands over its eyes, and looks out from behind them. */
  *giggle(times = 3): Script {
    this.show({ smile: 1, open: 0.7 });
    for (let i = 0; i < times; i += 1) {
      this.squashed = 0.07;
      yield* wait(0.11);
      this.squashed = -0.03;
      yield* wait(0.14);
    }
    this.squashed = 0;
    this.show({ smile: 0.7, open: 0 });
  }

  /** One hop to a place, as high and as slow as they are there. */
  *leap(x: number, z: number, high: number, gravity: number, lands?: () => void): Script {
    this.squashed = 0.2;
    yield* wait(0.2);
    this.squashed = -0.12;
    const { x: x0, z: z0 } = this.root.position;
    const up = Math.sqrt(2 * gravity * high);
    const long = (2 * up) / gravity;
    if (hypot(x - x0, z - z0) > 0.05) this.yaw += atan2(sin(atan2(x - x0, z - z0) - this.yaw), cos(atan2(x - x0, z - z0) - this.yaw)) * 0.7;
    this.arms.L.goal = this.arms.R.goal = 0.7;
    for (let t = 0; t < long; ) {
      t = Math.min(long, t + (yield));
      this.hop = max(0, up * t - (gravity * t * t) / 2);
      this.root.position.x = x0 + ((x - x0) * t) / long;
      this.root.position.z = z0 + ((z - z0) * t) / long;
    }
    this.hop = 0;
    this.arms.L.goal = this.arms.R.goal = 0;
    this.squash = { at: this.squash.at, speed: 2.4 };
    this.squashed = 0;
    lands?.();
    yield* wait(0.25);
  }

  turn(yaw: number): void {
    this.yaw = yaw;
  }

  // --- every picture ----------------------------------------------------------------------------------

  private joint(name: string): Joint {
    const found = this.joints.get(name);
    if (!found) throw new Error(`The alien has no ${name}.`);
    return found;
  }

  private set(name: string, turn: Quaternion): void {
    const { bone, rest } = this.joint(name);
    bone.quaternion.copy(turn).multiply(rest);
  }

  private facing = 0;

  update(dt: number, time: number): void {
    this.depth = pull(this.depth, this.deep, 11, 0.62, dt);
    this.squash = pull(this.squash, this.squashed, 17, 0.32, dt);
    this.facing += atan2(sin(this.yaw - this.facing), cos(this.yaw - this.facing)) * (1 - Math.exp(-7 * dt));
    this.root.position.y = this.hop - this.depth.at;
    this.root.rotation.set(0, this.facing, 0);
    // It is as large as ever when it is squashed: what it loses in height it gains in width.
    const s = clamp(this.squash.at, -0.3, 0.4);
    const breath = sin(time * 1.9) * 0.008;
    const { bone: hips, home } = this.joint('hips');
    hips.position.copy(home);
    hips.scale.set(1 + s * 0.55 + breath, 1 - s, 1 + s * 0.55 + breath);
    hips.position.y = home.y * (1 - s);
    this.set('hips', q.identity());
    this.set('chest', q.setFromAxisAngle(X, 0.03 * sin(time * 0.9)).multiply(p.setFromAxisAngle(Z, 0.02 * sin(time * 0.7 + 1))));
    this.glance(dt, time);
    this.limbs(dt, time);
    this.face(dt, time);
  }

  private glance(dt: number, time: number): void {
    const { look } = this;
    const from = this.head.set(this.root.position.x, 0.52 + this.root.position.y, this.root.position.z);
    const to = look.goal.clone().sub(from);
    const yaw = atan2(sin(atan2(to.x, to.z) - this.facing), cos(atan2(to.x, to.z) - this.facing));
    const pitch = -atan2(to.y, hypot(to.x, to.z));
    look.yaw = pull(look.yaw, clamp(yaw, -1.1, 1.1) * 0.85, 10, 0.62, dt);
    look.pitch = pull(look.pitch, clamp(pitch, -0.7, 0.5) * 0.8, 10, 0.62, dt);
    look.eyes[0] = ease(look.eyes[0], clamp(yaw - look.yaw.at, -0.5, 0.5), 26, dt);
    look.eyes[1] = ease(look.eyes[1], clamp(pitch - look.pitch.at, -0.35, 0.35), 26, dt);
    this.tilt = ease(this.tilt, 0.10 * sin(time * 0.5), 2, dt);
    this.set('head', q.setFromAxisAngle(Y, look.yaw.at).multiply(p.setFromAxisAngle(X, look.pitch.at)).multiply(new Quaternion().setFromAxisAngle(Z, this.tilt)));
    for (const s of SIDES) this.set(`eye${s}`, q.setFromAxisAngle(Y, look.eyes[0]).multiply(p.setFromAxisAngle(X, look.eyes[1])));
  }

  private limbs(dt: number, time: number): void {
    // What its head goes through, as its two horns feel it.
    const now = this.joint('head').bone.getWorldPosition(new Vector3()).add(new Vector3(0, 0.35, 0).applyQuaternion(this.joint('head').bone.getWorldQuaternion(q)));
    const speed = now.clone().sub(this.was).divideScalar(max(dt, 1e-4)).clampLength(0, 6);
    this.was.copy(now);
    const push = speed.clone().sub(this.speed).multiplyScalar(0.05 / max(dt, 1 / 120)).clampLength(0, 1.2);
    this.speed.copy(speed);
    push.applyAxisAngle(Y, -this.facing);
    for (const s of SIDES) {
      const sign = s === 'L' ? 1 : -1;
      const horn = this.horns[s];
      horn[0] = pull(horn[0], push.x * 1.1 + 0.05 * sin(time * 1.3 + sign), 13, 0.16, dt);
      horn[1] = pull(horn[1], -push.z * 1.1 - push.y * 0.35 + 0.04 * sin(time * 1.1 + sign * 2), 13, 0.16, dt);
      const bend = clamp(horn[0].at, -0.9, 0.9);
      const nod = clamp(horn[1].at, -0.9, 0.9);
      this.set(`ant${s}0`, q.setFromAxisAngle(Z, bend * 0.6).multiply(p.setFromAxisAngle(X, nod * 0.6)));
      this.set(`ant${s}1`, q.setFromAxisAngle(Z, bend).multiply(p.setFromAxisAngle(X, nod)));
      const arm = this.arms[s];
      arm.up = pull(arm.up, arm.goal, 9.5, 0.5, dt);
      const up = arm.up.at;
      const swing = 0.06 * sin(time * 1.5 + sign) + 0.35 * clamp(this.speed.y, -1, 1) * (1 - up);
      this.set(`arm${s}`, q.setFromAxisAngle(Z, (up * 1.12 + swing * 0.4) * sign).multiply(p.setFromAxisAngle(X, -up * 0.30)));
      this.set(`fore${s}`, q.setFromAxisAngle(Z, (up * 0.62 + this.wag * up * 0.46 + swing * 0.2) * sign).multiply(p.setFromAxisAngle(X, -up * 0.35)));
      this.set(`hand${s}`, q.setFromAxisAngle(Z, (up * 0.25 + this.wag * up * 0.5) * sign));
      for (const i of [0, 1, 2]) this.set(`finger${s}${i}`, q.setFromAxisAngle(Z, (i - 1) * -0.16 * up * sign + 0.05 * sin(time * 1.7 + i)));
      this.set(`foot${s}`, q.setFromAxisAngle(X, clamp(this.hop * 1.2, 0, 0.5)));
    }
  }

  private face(dt: number, time: number): void {
    this.blink -= dt;
    if (this.blink < -0.18) this.blink = Math.random() < 0.2 ? 0.14 : 1.6 + Math.random() * 3.2;
    const shut = this.blink < 0 ? sin((-this.blink / 0.18) * PI) ** 0.7 : 0;
    const { feel, mood } = this;
    for (const k of ['smile', 'open', 'oh', 'wide'] as const) feel[k] = ease(feel[k], mood[k], 8, dt);
    // Its lids hang a little lower when it smiles, and follow its eyes.
    const lid = clamp(0.10 + feel.smile * 0.10 - feel.wide * 0.35 + this.look.eyes[1] * 0.5, -0.3, 0.5);
    for (const s of SIDES) {
      this.set(`upper${s}`, q.setFromAxisAngle(X, lid + shut * (1.02 - lid)));
      this.set(`lower${s}`, q.setFromAxisAngle(X, -(feel.smile * 0.16 + shut * 0.30)));
    }
    const { skin } = this;
    const [names, much] = [skin?.morphTargetDictionary, skin?.morphTargetInfluences];
    // It was modelled with its mouth open.
    const ways: Record<string, number> = { shut: clamp(1 - feel.open * 0.95 - feel.oh * 0.85), open: feel.open, smile: feel.smile, oh: feel.oh };
    if (names && much) for (const [k, value] of Object.entries(ways)) { const i = names[k]; if (i !== undefined) much[i] = value; }
    // Its lights breathe, and flash when it is excited.
    this.shine = ease(this.shine, 0, 2.6, dt);
    for (const material of this.glow) material.emissiveIntensity = 1.5 + 0.5 * sin(time * 1.6) + this.shine * (1.6 + 1.2 * sin(time * 17));
  }
}
