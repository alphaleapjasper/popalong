import { Bone, DoubleSide, Group, Mesh, MeshPhysicalMaterial, Quaternion, SkinnedMesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { wait, type Script } from '../core/script';
import { ease } from '../core/spring';
import { Coat } from './Coat';
import { tame } from './look';
import { wet } from './skin';

const { atan2, cos, hypot, max, min, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
/** It is made ten times as large as a bee, because fur is made for larger animals. This one is a large one all the same. */
const SIZE = 0.20;

/** A bumblebee. It flies the way they do: in short straight lines, with a little stop before each. Its wings are too fast to be seen. */
export class Bee {
  readonly root = new Group();
  private readonly model = new Group();
  private readonly bones = new Map<string, { bone: Object3D; rest: Quaternion }>();
  private readonly goal = new Vector3();
  private readonly speed = new Vector3();
  private readonly drift = new Vector3();
  private facing = 0;
  private wantFacing: number | null = null;
  private lean = 0;
  private bank = 0;
  /** How fast it wants to be, in metres a second. */
  haste = 0.6;
  /** It has sat down, and its wings are still. */
  isResting = false;
  private beat = 1;

  constructor({ scene }: GLTF) {
    this.model.add(scene);
    this.model.scale.setScalar(SIZE);
    this.root.add(this.model);
    this.root.updateMatrixWorld(true);
    let skin: SkinnedMesh | null = null;
    scene.traverse((part) => {
      if (part instanceof Bone) this.bones.set(part.name, { bone: part, rest: part.quaternion.clone() });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (name === 'wet') { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (name === 'wing') {
        const glass = Object.assign(new MeshPhysicalMaterial(), { name, map: from.map, transparent: true, depthWrite: false, side: DoubleSide, roughness: 0.18, metalness: 0, iridescence: 0.8, iridescenceIOR: 1.5, opacity: 0.55 });
        part.material = glass;
        part.renderOrder = 3;
        part.castShadow = false;
        return;
      }
      if (name === 'bee' && part instanceof SkinnedMesh) skin = part;
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      tame(from, 2.2);
    });
    if (skin) {
      const coat = new Coat(skin, { apart: 0.0048, layers: 14, stands: 0.72, lies: 0.85, soft: 0.9, deep: 0.40 });
      (skin as SkinnedMesh).parent?.add(coat.mesh);
    }
  }

  get place(): Vector3 { return this.root.position; }
  stand(at: Vector3, facing = 0): void {
    this.root.position.copy(at);
    this.goal.copy(at);
    this.speed.set(0, 0, 0);
    this.facing = facing;
    this.wantFacing = facing;
    this.isResting = false;
  }
  /** Where it wants to be, and which way it looks when it is there. */
  heads(at: Vector3, facing: number | null = null): void { this.goal.copy(at); this.wantFacing = facing; }

  /** From place to place, with a little stop at each. */
  *fly(places: readonly Vector3[], haste = 0.9, stop = 0.1, facing: number | null = null): Script {
    this.isResting = false;
    this.haste = haste;
    for (const at of places) {
      this.heads(at, null);
      for (let t = 0; t < 4 && this.root.position.distanceTo(at) > 0.05; ) t += yield;
      if (stop) yield* wait(stop);
    }
    this.wantFacing = facing;
  }

  update(dt: number, time: number): void {
    const { root, speed, goal } = this;
    if (this.isResting) {
      root.position.lerp(goal, 1 - Math.exp(-14 * dt));
      speed.set(0, 0, 0);
      this.drift.set(0, 0, 0);
    } else {
      const way = goal.clone().sub(root.position).sub(this.drift);
      const far = way.length();
      // It brakes late.
      const want = way.multiplyScalar(min(this.haste, far * 5) / max(far, 1e-4));
      speed.lerp(want, 1 - Math.exp(-9 * dt));
      root.position.addScaledVector(speed, dt);
      const next = new Vector3(0.016 * sin(time * 2.3) + 0.008 * sin(time * 5.1), 0.014 * sin(time * 3.1 + 1) + 0.006 * sin(time * 7.3), 0.012 * sin(time * 2.7 + 2));
      root.position.add(next.clone().sub(this.drift));
      this.drift.copy(next);
    }
    const fast = hypot(speed.x, speed.z);
    const want = fast > 0.18 ? atan2(speed.x, speed.z) : this.wantFacing ?? this.facing;
    const turn = atan2(sin(want - this.facing), cos(want - this.facing));
    this.facing += turn * (1 - Math.exp(-8 * dt));
    this.lean = ease(this.lean, min(0.5, fast * 0.42) - 0.12, 8, dt);
    this.bank = ease(this.bank, max(-0.6, min(0.6, -turn * fast * 0.9)), 7, dt);
    if (this.isResting) { this.lean = ease(this.lean, 0, 10, dt); this.bank = ease(this.bank, 0, 10, dt); }
    root.quaternion.setFromAxisAngle(Y, this.facing).multiply(q.setFromAxisAngle(X, this.lean)).multiply(p.setFromAxisAngle(Z, this.bank));
    // Nobody can see a wing that beats two hundred times a second. What one sees is where it happens to be.
    this.beat = ease(this.beat, this.isResting ? 0 : 1, 12, dt);
    [['wing', 1], ['hind', 0.8]].forEach(([name, much], k) => {
      for (const s of ['L', 'R'] as const) {
        const out = s === 'L' ? 1 : -1;
        const joint = this.bones.get(`${name as string}${s}`);
        const angle = this.beat * (0.25 + 0.75 * sin(time * 143 + k * 0.7)) * (much as number);
        // At rest they lie along its back.
        joint?.bone.quaternion.copy(q.setFromAxisAngle(Y, out * (1 - this.beat) * 1.05)).multiply(o.setFromAxisAngle(Z, out * (angle + (1 - this.beat) * 0.10))).multiply(joint.rest);
      }
    });
    this.bones.get('back')?.bone.quaternion.copy(q.setFromAxisAngle(X, -0.10 + 0.06 * sin(time * 4) * (this.isResting ? 1 : 0.4))).multiply(this.bones.get('back')!.rest);
  }
}
