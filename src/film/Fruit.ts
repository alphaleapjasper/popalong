import { Bone, CylinderGeometry, Group, Mesh, Quaternion, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clamp, pull, still, type Spring } from '../core/spring';
import { tame } from './look';

const { sin } = Math;
const [X, Z] = [new Vector3(1, 0, 0), new Vector3(0, 0, 1)];
const [q, p] = [new Quaternion(), new Quaternion()];

/** A piece of fruit that hangs from its stalk and swings, or a flower that stands on its own and nods. */
export class Fruit {
  readonly root = new Group();
  private readonly bones = new Map<string, { readonly bone: Object3D; readonly rest: Quaternion }>();
  private x: Spring = still(0);
  private z: Spring = still(0);
  private readonly turn: { at: number; speed: number } = { at: 0, speed: 0 };

  /** `long` is how far below its hook its middle is. A flower grows up from there, so for that it is less than nothing. */
  constructor({ scene }: GLTF, readonly long: number, readonly size = 1) {
    scene.scale.setScalar(size);
    this.root.add(scene);
    let green: MeshStandardMaterial | null = null;
    scene.traverse((part) => {
      if (part instanceof Bone) this.bones.set(part.name, { bone: part, rest: part.quaternion.clone() });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      if (/leaf|petal|star/.test(from.name)) {
        // The sun shines through leaves and petals.
        from.side = 2;
        from.emissiveMap = from.map;
        from.emissive.setRGB(0.16, 0.16, 0.10);
      }
      if (/stem|stalk/.test(from.name)) green = from;
      tame(from, 2.4);
    });
    // A flower comes from further down than anybody looks.
    if (long < 0 && green) {
      const low = new Mesh(new CylinderGeometry(0.0105, 0.0135, 1.1, 12), green);
      low.position.y = -0.55;
      low.castShadow = low.receiveShadow = true;
      this.root.add(low);
    }
  }

  get isFlower(): boolean { return this.long < 0; }
  /** Its middle, wherever that has swung. */
  get middle(): Vector3 { return this.root.localToWorld(new Vector3(0, -this.long * this.size, 0)); }
  /** Somebody has pushed it: to the right, and towards us. */
  nudge(right: number, near = 0, round = 0): void {
    this.z = { at: this.z.at, speed: this.z.speed + right };
    this.x = { at: this.x.at, speed: this.x.speed - near };
    this.turn.speed += round;
  }

  update(dt: number, time: number): void {
    const eager = this.isFlower ? 9 : 7.6 / Math.sqrt(this.size);
    this.x = pull(this.x, 0.010 * sin(time * 0.9 + this.root.position.x * 5), eager, 0.09, dt);
    this.z = pull(this.z, 0.014 * sin(time * 0.7 + this.root.position.x * 3), eager, 0.09, dt);
    this.turn.speed += (-this.turn.at * 14 - this.turn.speed * 1.1) * dt;
    this.turn.at += this.turn.speed * dt;
    const [a, b] = [clamp(this.x.at, -0.9, 0.9), clamp(this.z.at, -0.9, 0.9)];
    const set = (name: string, share: number): void => { const joint = this.bones.get(name); joint?.bone.quaternion.copy(q.setFromAxisAngle(Z, b * share)).multiply(p.setFromAxisAngle(X, a * share)).multiply(joint.rest); };
    if (this.isFlower) {
      // A long stalk bends a little everywhere.
      for (const [name, share] of [['stem', 0.18], ['middle', 0.32], ['fruit', 0.55]] as const) set(name, -share);
      this.bones.get('fruit')?.bone.rotateY(this.turn.at * 0.4);
      return;
    }
    this.root.quaternion.setFromAxisAngle(Z, b * 0.8).multiply(q.setFromAxisAngle(X, a * 0.8));
    set('fruit', 0.35);
    this.bones.get('fruit')?.bone.rotateY(this.turn.at);
  }
}
