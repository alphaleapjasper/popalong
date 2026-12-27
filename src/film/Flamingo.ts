import { Bone, Group, Mesh, Quaternion, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { over, wait, type Script } from '../core/script';
import { clamp, pull, still, type Spring } from '../core/spring';
import { chase, faceAs, reach } from './limbs';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, floor, hypot, random, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const smooth = (t: number): number => { const k = clamp(t); return k * k * (3 - 2 * k); };
const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));
const SIDES = ['L', 'R'] as const;
type Side = (typeof SIDES)[number];
const NECK = 8;

/** A flamingo. It stands on one leg for as long as it likes, looks for its breakfast upside down, and dances when somebody looks. */
export class Flamingo {
  readonly root = new Group();
  private readonly bones = new Map<string, { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3; readonly at: Vector3 }>();
  private facing = 0;
  private readonly pose = { high: 0, tip: 0, lean: 0 };
  /** How far each foot is off the ground, and how far ahead. */
  private readonly feet: Record<Side, { up: number; ahead: number }> = { L: { up: 0, ahead: 0 }, R: { up: 0, ahead: 0 } };
  /** Where its beak wants to be, and how much of that is done. */
  private readonly bend = { at: new Vector3(), much: 0, down: 0 };
  private readonly gaze = { goal: new Vector3(0, 1, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, roll: still(0) as Spring, tilt: 0 };
  private jaw = 0;
  private blink = 1;

  constructor({ scene }: GLTF, private readonly size = 1) {
    this.root.add(scene);
    this.root.updateMatrixWorld(true);
    scene.traverse((part) => {
      if (part instanceof Bone) this.bones.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone(), at: part.getWorldPosition(new Vector3()) });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      if (from.name.startsWith('wet')) { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      if (from.name === 'plume' || from.name === 'flamingo') { from.emissiveMap = from.map; from.emissive.setRGB(0.20, 0.13, 0.13); }
      tame(from, 2.2);
    });
    this.root.scale.setScalar(size);
  }

  private set(name: string, turn: Quaternion): void {
    const joint = this.bones.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }
  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.facing = yaw;
    Object.assign(this.pose, { high: 0, tip: 0, lean: 0 });
    // One leg is always warmer than two.
    Object.assign(this.feet.L, { up: 0, ahead: 0 });
    Object.assign(this.feet.R, { up: 0.30, ahead: 0.02 });
    Object.assign(this.bend, { much: 0, down: 0 });
  }
  get place(): Vector3 { return this.root.position; }
  get way(): number { return this.facing; }
  get head(): Vector3 { return this.bones.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.place.clone().setY(1.1); }
  watch(at: Vector3): void { this.gaze.goal.copy(at); }
  tilt(much: number): void { this.gaze.tilt = much; }

  private *foot(side: Side, up: number, seconds: number): Script {
    const foot = this.feet[side];
    const from = foot.up;
    yield* over(seconds, (t) => { foot.up = from + (up - from) * t; });
  }

  /** Down goes its long neck, and its beak looks for something in the water, upside down. `dips` is what happens when it touches it. */
  *drinks(level: number, dips: (at: Vector3) => void): Script {
    const { bend, root, pose } = this;
    yield* this.foot('R', 0, 0.35);
    const goal = new Vector3(0.03, 0, 0.36).multiplyScalar(this.size).applyAxisAngle(Y, this.facing).add(root.position).setY(level + 0.09 * this.size);
    bend.at.copy(goal);
    yield* over(1.0, (t) => { bend.much = t; bend.down = t; pose.tip = 0.30 * t; });
    dips(goal.clone().setY(level));
    yield* over(1.2, (t) => { bend.at.copy(goal).add(new Vector3(0.05 * sin(t * 13), 0.012 * sin(t * 21), 0.02 * cos(t * 9)).multiplyScalar(this.size)); this.jaw = 0.25 + 0.25 * sin(t * 40); }, (t) => t);
    this.jaw = 0;
    dips(goal.clone().setY(level));
    yield* over(0.9, (t) => { bend.much = 1 - t; bend.down = 1 - t; pose.tip = 0.30 * (1 - t); });
    // And it lifts its head to swallow.
    yield* over(0.7, (t) => { pose.tip = -0.10 * sin(PI * t); }, (t) => t);
  }

  /** Left, right, left, right, with its head going to and fro: that is how flamingos dance. */
  *dances(steps = 6, step?: () => void): Script {
    const { pose, feet, gaze } = this;
    yield* this.foot('R', 0, 0.3);
    yield* over(steps * 0.30, (t) => {
      const s = t * steps;
      const [i, k] = [floor(s) % 2, s - floor(s)];
      feet.L.up = i ? 0 : 0.13 * sin(PI * k);
      feet.R.up = i ? 0.13 * sin(PI * k) : 0;
      if (k < 0.05 && i !== this.last) { this.last = i; step?.(); }
      const much = Math.min(1, t * 6, (1 - t) * 5);
      pose.high = 0.012 * sin(PI * k) * much;
      pose.lean = (i ? 1 : -1) * 0.05 * sin(PI * k) * much;
      gaze.tilt = 1.1 * sin(s * PI) * much;
    }, (t) => t);
    gaze.tilt = 0;
    Object.assign(pose, { high: 0, lean: 0 });
    yield* this.foot('R', 0.30, 0.6);
  }
  private last = -1;

  /** One leg goes up, as it was. */
  *rests(): Script { yield* wait(0.2); yield* this.foot('R', 0.30, 0.6); }

  update(dt: number, time: number): void {
    const { root, pose, gaze, bend } = this;
    root.rotation.set(0, this.facing, 0);
    const body = this.bones.get('body');
    if (!body) return;
    const breath = sin(time * 1.7);
    const middle = new Vector3(0, 0.52, 0);
    const turn = turnOf(0, pose.tip, pose.lean + 0.010 * sin(time * 0.6));
    const at = body.at.clone().sub(middle).applyQuaternion(turn).add(middle).add(new Vector3(0, pose.high + breath * 0.0015, 0));
    body.bone.position.copy(body.home).add(at).sub(body.at);
    this.set('body', turn);
    this.set('tail', turnOf(0.06 * sin(time * 2.6) * (sin(time * 0.4) > 0.5 ? 2.5 : 0.4), 0, 0));
    // Its neck is never quite still.
    for (let i = 0; i < NECK; i += 1) this.set(`neck${i}`, turnOf(0.020 * sin(time * 0.8 - i * 0.4) + gaze.yaw.at * (i > 3 ? 0.10 : 0.02), 0.016 * sin(time * 0.6 - i * 0.5) - (i === 0 ? pose.tip * 0.6 : 0), 0.012 * sin(time * 0.7 - i * 0.6)));
    root.updateMatrixWorld(true);
    if (bend.much > 0.001) {
      const chain = Array.from({ length: NECK }, (_, i) => this.bones.get(`neck${i}`)!.bone);
      const head = this.bones.get('head')!.bone;
      chase(chain, head, bend.at, (i) => smooth(bend.much * 1.5 - (1 - i / NECK) * 0.5), 9, 0.35);
      root.updateMatrixWorld(true);
    }
    // Its head is level, whatever its neck does, and looks at what it wants to see.
    const head = this.bones.get('head')!;
    const eye = this.head;
    const to = gaze.goal.clone().sub(eye);
    const yaw = near(0, atan2(to.x, to.z) - this.facing);
    gaze.yaw = pull(gaze.yaw, clamp(yaw, -1.5, 1.5) * (1 - bend.down), 9, 0.8, dt);
    gaze.pitch = pull(gaze.pitch, clamp(-atan2(to.y, hypot(to.x, to.z)), -0.5, 0.7) * (1 - bend.down), 9, 0.8, dt);
    gaze.roll = pull(gaze.roll, gaze.tilt * 0.4, 12, 0.7, dt);
    faceAs(head.bone, turnOf(this.facing + gaze.yaw.at, gaze.pitch.at * 0.8 + bend.down * 1.15, gaze.roll.at));
    this.set('jaw', q.setFromAxisAngle(X, 0.3 * this.jaw));
    root.updateMatrixWorld(true);
    for (const s of SIDES) {
      const out = s === 'L' ? 1 : -1;
      const [leg, shin, foot] = ['leg', 'shin', 'foot'].map((name) => this.bones.get(name + s)!);
      const { up, ahead } = this.feet[s];
      for (const part of [leg!, shin!]) part.bone.quaternion.copy(part.rest);
      const goal = foot!.at.clone().add(new Vector3(-out * 0.03 * smooth(up * 5), up, ahead - up * 0.10)).multiplyScalar(this.size).applyQuaternion(root.quaternion).add(root.position);
      // What looks like its knee is its heel, and it points back.
      reach(leg!.bone, shin!.bone, foot!.bone, goal, new Vector3(out * 0.12, 0, -1).applyQuaternion(root.quaternion));
      faceAs(foot!.bone, root.quaternion.clone().multiply(turnOf(0, smooth(up * 6) * 1.25, 0)));
    }
    this.blink -= dt;
    if (this.blink < -0.12) this.blink = 1.5 + 3 * random();
    const shut = this.blink < 0 ? sin((-this.blink / 0.12) * PI) : 0;
    for (const s of SIDES) { this.set(`upper${s}`, q.setFromAxisAngle(X, 0.6 * shut)); this.set(`lower${s}`, q.setFromAxisAngle(X, -0.8 * shut)); }
  }
}
