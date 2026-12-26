import { Bone, Color, Group, Mesh, Quaternion, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { tame } from './look';

const { PI, atan2, cos, hypot, sin, tan } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p] = [new Quaternion(), new Quaternion()];
const G = 9.81;
/** Metres: the wheel, and how high its weight is above the axle. */
const WHEEL = 0.335 * 0.6;
const HIGH = 0.52;
const LINKS = 9;
type Side = 'L' | 'R';
const SIDES = ['L', 'R'] as const;

interface Joint {
  readonly bone: Object3D;
  readonly rest: Quaternion;
  readonly home: Vector3;
}

/**
 * A robot that stands on one wheel. It cannot simply go somewhere: it has to lean first, and its wheel has to run after it. That is
 * worked out from its weight and its height, 240 times a second, so it hurries, overshoots and catches itself as a real one would.
 */
export class Bot {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  /** Where it is, how fast it goes, which way it points, and how far it leans forwards. */
  private at = new Vector3();
  private speed = 0;
  private heading = 0;
  private spin = 0;
  private pitch = 0;
  private pitching = 0;
  private roll = 0;
  private rolled = 0;
  private suspension: Spring = still(0);
  private path: { readonly points: readonly Vector3[]; readonly pace: number; i: number } | null = null;
  private facing: number | null = null;
  private home = { x: 0, z: 0, yaw: 0 };
  private readonly look = { goal: new Vector3(0, 1.2, 6), yaw: still(0) as Spring, pitch: still(0) as Spring };
  /** How every hose swings, link by link: to the side and forwards. */
  private readonly swing: Record<Side, [Spring, Spring][]> = { L: [], R: [] };
  private readonly lifted: Record<Side, number> = { L: 0, R: 0 };
  private wag = 0;
  private grip = 0;
  private was = new Vector3();
  private readonly push = new Vector3();
  private lens = 1;
  private readonly glow: MeshStandardMaterial[] = [];

  constructor({ scene }: GLTF) {
    this.root.add(scene);
    scene.traverse((o) => {
      if (o instanceof Bone) this.joints.set(o.name, { bone: o, rest: o.quaternion.clone(), home: o.position.clone() });
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      const material = o.material as MeshStandardMaterial;
      material.aoMap = material.roughnessMap;
      material.aoMapIntensity = 0.8;
      // Its lens is lit from behind. Nothing else on it is that shade of green.
      material.emissive = new Color('#ffffff');
      material.onBeforeCompile = (shader) => {
        shader.uniforms.uLens = { value: 1 };
        this.uniforms = shader.uniforms as { uLens: { value: number } };
        shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uLens;').replace('#include <emissivemap_fragment>', 'float green = smoothstep(0.05, 0.22, diffuseColor.g - max(diffuseColor.r, diffuseColor.b * 0.92));\ntotalEmissiveRadiance = vec3(0.10, 1.0, 0.72) * green * uLens * 5.0;');
      };
      tame(material, 7);
      this.glow.push(material);
    });
    for (const s of SIDES) for (let i = 0; i < LINKS; i += 1) this.swing[s].push([still(0), still(0)]);
  }

  /** Whatever it rides on takes it along. It only feels how that speeds up, slows down and turns. */
  ride: { ahead: number; aside: number; readonly at: Vector3; yaw: number } | null = null;

  private uniforms: { uLens: { value: number } } | null = null;

  get tall(): number {
    return 1.24;
  }

  get place(): Vector3 {
    return this.at;
  }

  stand(x: number, z: number, yaw: number): void {
    this.at.set(x, 0, z);
    this.was.copy(this.at);
    this.heading = yaw;
    this.home = { x, z, yaw };
  }

  watch(at: Vector3): void {
    this.look.goal.copy(at);
  }

  // --- what it does -----------------------------------------------------------------------------------

  /** Drives round through some places, as fast as `pace` if it can. */
  *drive(points: readonly Vector3[], pace: number): Script {
    this.path = { points, pace, i: 0 };
    for (let t = 0; this.path && t < 14; ) t += yield;
    this.path = null;
  }

  *face(yaw: number, seconds = 1): Script {
    this.facing = yaw;
    yield* wait(seconds);
  }

  *goHome(): Script {
    yield* this.drive([new Vector3(this.home.x, 0, this.home.z)], 1.1);
    yield* this.face(this.home.yaw, 0.9);
  }

  /** Lifts a hose and waves its claw. */
  *wave(side: Side = 'L', seconds = 1.6): Script {
    yield* over(0.55, (t) => (this.lifted[side] = t), curves.over);
    yield* over(seconds, (t) => { this.wag = sin(t * PI * 2 * seconds * 1.35) * Math.min(1, t * 6, (1 - t) * 6); this.grip = 0.5 + 0.5 * sin(t * PI * 9); }, curves.even);
    this.wag = 0;
    yield* over(0.6, (t) => (this.lifted[side] = 1 - t));
  }

  *cheer(seconds = 2.2): Script {
    yield* over(0.4, (t) => (this.lifted.L = this.lifted.R = t), curves.over);
    yield* over(seconds, (t) => { this.wag = sin(t * PI * 2 * seconds * 1.8) * Math.min(1, t * 6, (1 - t) * 6); this.suspension = { at: this.suspension.at, speed: this.suspension.speed + (Math.sin(t * PI * 2 * seconds * 1.8) > 0.97 ? -0.5 : 0) }; }, curves.even);
    yield* over(0.5, (t) => (this.lifted.L = this.lifted.R = 1 - t));
  }

  /** Blinks with its lamp. */
  blink(): void {
    this.lens = 4;
  }

  // --- physics ----------------------------------------------------------------------------------------

  private steer(dt: number): { readonly pace: number; readonly turn: number } {
    const { path, at } = this;
    const goal = path?.points[path.i];
    if (path && goal) {
      const [dx, dz] = [goal.x - at.x, goal.z - at.z];
      const far = hypot(dx, dz);
      const last = path.i === path.points.length - 1;
      if (far < (last ? 0.045 : 0.34)) {
        path.i += 1;
        if (last) this.path = null;
      }
      const off = atan2(sin(atan2(dx, dz) - this.heading), cos(atan2(dx, dz) - this.heading));
      // Nearly there, it comes back in reverse rather than going round again.
      const back = last && far < 0.5 && Math.abs(off) > PI / 2;
      const turn = back ? atan2(sin(off + PI), cos(off + PI)) : off;
      const pace = Math.min(path.pace, last ? 0.12 + far * 1.5 : path.pace) * Math.max(0.12, cos(turn)) * (back ? -1 : 1);
      return { pace, turn: clamp(turn * 3.4, -3.6, 3.6) };
    }
    // Standing still is work as well: it rolls a little to and fro.
    const { home } = this;
    const facing = this.facing ?? null;
    const off = facing === null ? 0 : atan2(sin(facing - this.heading), cos(facing - this.heading));
    const drift = (at.x - home.x) * sin(this.heading) + (at.z - home.z) * cos(this.heading);
    const near = hypot(at.x - home.x, at.z - home.z) < 0.5;
    void dt;
    return { pace: near ? clamp(-drift * 1.3, -0.25, 0.25) : 0, turn: clamp(off * 4, -3, 3) };
  }

  private step(dt: number, time: number): void {
    const { pace, turn } = this.steer(dt);
    // It leans to speed up and to slow down, and the wheel is driven to put itself under its weight again.
    const wanted = clamp((pace - this.speed) * 0.24, -0.3, 0.3) + 0.007 * sin(time * 1.9) + 0.005 * sin(time * 3.1 + 1);
    const push = clamp((this.pitch - wanted) * 46 + this.pitching * 9.5 + G * tan(this.pitch), -7.5, 7.5);
    this.pitching += ((G * sin(this.pitch) - push * cos(this.pitch)) / HIGH - this.pitching * 0.4) * dt;
    this.pitch = clamp(this.pitch + this.pitching * dt, -0.6, 0.6);
    this.speed += push * dt;
    this.speed *= 1 - 0.12 * dt;
    this.spin = ease(this.spin, turn, 7, dt);
    this.heading += this.spin * dt;
    this.at.x += sin(this.heading) * this.speed * dt;
    this.at.z += cos(this.heading) * this.speed * dt;
    this.rolled += (this.speed * dt) / WHEEL;
    // Into the bend, as far as gravity asks for.
    this.roll = ease(this.roll, clamp(-atan2(this.speed * this.spin, G) * 1.15, -0.5, 0.5) + 0.006 * sin(time * 2.3 + 2), 8, dt);
  }

  update(dt: number, time: number): void {
    const { ride } = this;
    if (ride) {
      this.pitch = ease(this.pitch, clamp(-ride.ahead * 0.045, -0.3, 0.3), 5, dt);
      this.roll = ease(this.roll, clamp(ride.aside * 0.045, -0.3, 0.3), 5, dt);
      this.pitching = this.spin = this.speed = 0;
      this.at.copy(ride.at);
      this.heading = ride.yaw;
      this.root.rotation.set(0, 0, 0);
      this.suspension = pull(this.suspension, 0, 30, 0.25, dt);
      this.pose(dt, time);
      return;
    }
    const steps = Math.max(1, Math.ceil(dt * 240));
    for (let i = 0; i < steps; i += 1) this.step(dt / steps, time);
    const [sh, ch] = [sin(this.heading), cos(this.heading)];
    // What pushes its body about, as it feels it.
    const now = this.push.copy(this.at).sub(this.was).divideScalar(Math.max(dt, 1e-4));
    this.was.copy(this.at);
    const ahead = now.x * sh + now.z * ch;
    this.suspension = pull(this.suspension, 0.004 * Math.abs(ahead) + 0.0012 * sin(time * 31) * Math.min(1, Math.abs(ahead)), 34, 0.22, dt);
    this.root.position.set(this.at.x, 0, this.at.z);
    this.root.rotation.set(0, this.heading, 0);
    this.pose(dt, time);
  }

  private joint(name: string): Joint {
    const found = this.joints.get(name);
    if (!found) throw new Error(`The robot has no ${name}.`);
    return found;
  }

  private set(name: string, turn: Quaternion, shift = 0): void {
    const { bone, rest, home } = this.joint(name);
    bone.quaternion.copy(turn).multiply(rest);
    bone.position.copy(home);
    bone.position.y += shift;
  }

  private pose(dt: number, time: number): void {
    const { look } = this;
    const lean = new Quaternion().setFromAxisAngle(Z, this.roll).multiply(p.setFromAxisAngle(X, this.pitch));
    const about = (name: string, extra = new Quaternion()): void => {
      // Everything leans over about the place where the wheel touches the ground, not about its own joint.
      const { bone, rest, home } = this.joint(name);
      const roll = q.setFromAxisAngle(Z, this.roll);
      bone.position.copy(home);
      if (name !== 'wheel') {
        const axle = this.joint('wheel').home;
        bone.position.sub(axle).applyAxisAngle(X, this.pitch).add(axle);
      }
      bone.position.applyQuaternion(roll);
      bone.quaternion.copy(name === 'wheel' ? roll.clone().multiply(extra) : lean.clone().multiply(extra)).multiply(rest);
    };
    about('wheel', new Quaternion().setFromAxisAngle(X, this.rolled));
    about('fork');
    // Its head is the whole upper half: it looks where something is going on, and keeps level when it can.
    const from = new Vector3(this.at.x, this.at.y + 0.78, this.at.z);
    const to = look.goal.clone().sub(from);
    const yaw = atan2(sin(atan2(to.x, to.z) - this.heading), cos(atan2(to.x, to.z) - this.heading));
    look.yaw = pull(look.yaw, clamp(yaw, -1.35, 1.35), 9, 0.6, dt);
    look.pitch = pull(look.pitch, clamp(-atan2(to.y, hypot(to.x, to.z)), -0.55, 0.3), 9, 0.6, dt);
    const level = new Quaternion().setFromAxisAngle(Y, look.yaw.at * 0.92).multiply(new Quaternion().setFromAxisAngle(X, look.pitch.at * 0.75 - this.pitch * 0.55)).multiply(new Quaternion().setFromAxisAngle(Z, -this.roll * 0.35));
    about('body', level);
    this.joint('body').bone.position.y -= this.suspension.at / 0.6;
    const spring = this.joint('spring');
    spring.bone.scale.y = 1 - this.suspension.at * 2.6;
    this.set('mast', q.setFromAxisAngle(Y, sin(time * 0.7) * 1.1 + sin(time * 1.9) * 0.3).multiply(p.setFromAxisAngle(X, -this.pitching * 0.05)));
    this.set('iris', q.setFromAxisAngle(Z, look.yaw.at * 2 + sin(time * 0.5) * 0.4));
    this.lens = ease(this.lens, 0.85 + 0.15 * sin(time * 2.2), 3.5, dt);
    if (this.uniforms) this.uniforms.uLens.value = this.lens;
    this.hoses(dt, time);
  }

  /** Two rubber hoses, each a chain of links with its own weight: whatever the body does arrives at the claws last. */
  private hoses(dt: number, time: number): void {
    for (const s of SIDES) {
      const sign = s === 'L' ? 1 : -1;
      const up = this.lifted[s];
      let [side, fore] = [this.roll * 1.6 - this.spin * 0.035 * sign, this.pitch * 1.25 + this.pitching * 0.05];
      this.swing[s].forEach((link, i) => {
        const share = i / (LINKS - 1);
        const stiff = 15 - 6 * share;
        link[0] = pull(link[0], side * 0.2 + sin(time * 0.9 + i * 0.5 + sign) * 0.008, stiff, 0.24, dt);
        link[1] = pull(link[1], fore * 0.2 + sin(time * 0.7 + i * 0.4) * 0.007, stiff, 0.24, dt);
        // Every link follows the one before it.
        side = side * 0.55 + link[0].at * 2.2;
        fore = fore * 0.55 + link[1].at * 2.2;
        const lift = up * (i < 5 ? 0.34 : 0.12) * sign;
        const wag = up * this.wag * 0.12 * (0.3 + share) * sign;
        this.set(`arm${s}${i}`, q.setFromAxisAngle(Z, lift + link[0].at + wag).multiply(p.setFromAxisAngle(X, link[1].at - up * 0.05)));
      });
      this.set(`hand${s}`, q.setFromAxisAngle(Z, up * 0.35 * sign + this.wag * up * 0.35));
      const open = 0.1 + 0.05 * sin(time * 1.1 + sign) + up * this.grip * 0.35;
      for (const j of [0, 1]) this.set(`finger${s}${j}`, q.setFromAxisAngle(j ? X : Z, (j ? -open : open) * sign));
    }
  }
}
