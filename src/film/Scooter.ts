import { CatmullRomCurve3, Group, Mesh, MeshStandardMaterial, Quaternion, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { tame } from './look';
import { CLOSE } from './Pip';

const { atan, atan2, cos, exp, max, min, PI, sin, sqrt } = Math;
const G = 9.81;
/** Metres from the middle: its two axles, how large its wheels are, where its handlebar turns, and how far that axis leans back (see studio/shots/scooter.py). */
const [FRONT, BACK, WHEEL] = [0.538, -0.641, 0.209];
const LONG = FRONT - BACK;
const HEAD = new Vector3(0, 0.598, 0.403);
const AXIS = new Vector3(0, cos((27 * PI) / 180), -sin((27 * PI) / 180));
/** How hard anybody may be pushed sideways in a bend: this is a lean of 27 degrees. */
const ASIDE = 5.0;

export interface Ride {
  readonly pace: number;
  readonly speedsUp: number;
  readonly brakes: number;
}

/**
 * A scooter. Nobody can steer two wheels round a bend without leaning into it, so it falls into every bend just as far as its speed says, a moment
 * before it turns, and slows down for the tight ones. Its handlebar turns as much as the bend needs.
 */
export class Scooter {
  readonly root = new Group();
  /** Everything that leans, and in it everything that hangs on the springs. */
  readonly leans = new Group();
  readonly sprung = new Group();
  private readonly steers = new Group();
  private readonly fork = new Group();
  private readonly wheels: Object3D[] = [];
  private stand_: Object3D | null = null;
  private yaw = 0;
  speed = 0;
  /** How far it leans: to its right is above 0. */
  private lean: Spring = still(0);
  private bend = 0;
  private steer = 0;
  private rolled = 0;
  readonly pushes = { ahead: 0 };
  private nod: Spring = still(0);
  private bob: Spring = still(0);
  /** While it is parked it stands on its stand. That folds up as soon as it rolls. */
  private parked = 1;
  private folds: Spring = still(0);
  /** How fast its engine turns. */
  revs = 0.3;
  private lamp: MeshStandardMaterial | null = null;
  readonly tall = 1.72;

  constructor({ scene }: GLTF) {
    scene.updateMatrixWorld(true);
    const parts = Object.fromEntries(['body', 'steer', 'wheelF', 'wheelB', 'stand'].map((name) => [name, scene.getObjectByName(name)]));
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      o.layers.set(CLOSE);
      const material = o.material as MeshStandardMaterial;
      if (material.roughnessMap) material.aoMap = material.roughnessMap;
      material.envMapIntensity = 0.95;
      if (material.name.startsWith('glass')) this.lamp = material;
      tame(material, 9);
    });
    const { body, steer, wheelF, wheelB, stand } = parts;
    if (wheelF) { const hub = new Group(); hub.position.set(0, WHEEL, FRONT).sub(HEAD); wheelF.position.set(0, 0, 0); hub.add(wheelF); this.fork.add(hub); this.wheels.push(wheelF); }
    if (wheelB) { const hub = new Group(); hub.position.set(0, WHEEL, BACK); wheelB.position.set(0, 0, 0); hub.add(wheelB); this.leans.add(hub); this.wheels.push(wheelB); }
    this.fork.position.copy(HEAD);
    this.steers.position.copy(HEAD);
    if (steer) { steer.position.set(0, 0, 0); this.steers.add(steer); }
    if (body) this.sprung.add(body);
    if (stand) { this.stand_ = stand; this.sprung.add(stand); }
    this.sprung.add(this.steers);
    this.leans.add(this.sprung, this.fork);
    this.root.add(this.leans);
  }

  get place(): Vector3 {
    return this.root.position;
  }

  get facing(): number {
    return this.yaw;
  }

  /** How far it leans now, and how it is turned with everything on it. */
  get tilt(): number {
    return this.lean.at;
  }

  /** Something on its handlebar, where it is now, seen by the rest of the scooter. */
  onBar(at: Vector3): Vector3 {
    return at.clone().sub(HEAD).applyQuaternion(this.steers.quaternion).add(HEAD);
  }

  /** Where the wrists of whoever rides it are (see studio/shots/bear.py). */
  grip(side: number): Vector3 {
    return this.onBar(new Vector3(0.285 * side, 0.945, 0.236));
  }

  get bar(): Quaternion {
    return this.steers.quaternion;
  }

  park(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.yaw = yaw;
    this.speed = 0;
    this.bend = 0;
  }

  /** Along some places. How fast it may go at every one of them was worked out beforehand, as every rider does without thinking. */
  *ride(points: readonly Vector3[], { pace, speedsUp, brakes }: Ride): Script {
    const { root } = this;
    const line = new CatmullRomCurve3([...points], false, 'centripetal');
    line.arcLengthDivisions = 600;
    const long = line.getLength();
    const many = Math.ceil(long / 0.12);
    const step = long / many;
    const way = Array.from({ length: many + 1 }, (_, i) => { const t = line.getTangentAt(i / many); return atan2(t.x, t.z); });
    const raw = way.map((_, i) => { const [a, b] = [way[max(0, i - 2)] as number, way[min(many, i + 2)] as number]; return atan2(sin(b - a), cos(b - a)) / (step * 4); });
    const bends = raw.map((_, i) => { let [sum, n] = [0, 0]; for (let k = max(0, i - 5); k <= min(many, i + 5); k += 1) { sum += raw[k] as number; n += 1; } return sum / n; });
    const fast = bends.map((k) => min(pace, sqrt(ASIDE / max(1e-3, Math.abs(k)))));
    fast[many] = 0;
    for (let i = many - 1; i >= 0; i -= 1) fast[i] = min(fast[i] as number, sqrt((fast[i + 1] as number) ** 2 + 2 * brakes * step));
    const look = (from: readonly number[], s: number): number => { const x = clamp(s / long) * many; const i = min(many - 1, Math.floor(x)); return (from[i] as number) + ((from[i + 1] as number) - (from[i] as number)) * (x - i); };
    const at = new Vector3();
    let push = 0;
    for (let s = 0; s < long - 0.004; ) {
      const dt: number = yield;
      const goal = max(0.25, look(fast, s + this.speed * 0.05));
      push = ease(push, clamp((goal - this.speed) * 7, -brakes * 1.3, speedsUp), 9, dt);
      this.speed = max(0.12, this.speed + push * dt);
      if (this.speed > goal) this.speed = max(goal, this.speed - brakes * 1.6 * dt);
      this.pushes.ahead = ease(this.pushes.ahead, push, 8, dt);
      const go = min(long - s, this.speed * dt);
      s += go;
      this.rolled += go;
      line.getPointAt(s / long, at);
      root.position.set(at.x, root.position.y, at.z);
      const turned = look(way.map((a, i) => (i ? a : a)), s);
      this.yaw += atan2(sin(turned - this.yaw), cos(turned - this.yaw)) * (1 - exp(-22 * dt));
      // It begins to lean before the bend begins.
      this.bend = look(bends, s + this.speed * 0.20);
      this.steer = ease(this.steer, atan(LONG * look(bends, s)), 12, dt);
    }
    this.speed = 0;
    this.bend = 0;
  }

  update(dt: number, time: number): void {
    const { root, leans, sprung, speed, pushes } = this;
    this.parked = ease(this.parked, speed < 0.6 ? 1 : 0, speed < 0.6 ? 5 : 3, dt);
    if (speed === 0) { pushes.ahead = ease(pushes.ahead, 0, 8, dt); this.steer = ease(this.steer, 0.12, 3, dt); }
    const goal = -atan((speed * speed * this.bend) / G) * (1 - this.parked);
    const was = this.lean.at;
    this.lean = pull(this.lean, goal, 7.5, 0.82, dt);
    const falls = (this.lean.at - was) / max(dt, 1e-4);
    // To fall into a bend, one first steers the other way for a moment. Slowly, it wobbles.
    const slow = exp(-speed * 0.9) * min(1, speed * 3);
    const steer = clamp(this.steer + falls * 0.045 * min(1, speed / 3) + 0.05 * slow * sin(time * 7.3), -0.55, 0.55);
    this.steers.quaternion.setFromAxisAngle(AXIS, steer);
    this.fork.quaternion.copy(this.steers.quaternion);
    const rough = min(1, speed / 4);
    this.bob = pull(this.bob, (sin(this.rolled * 5.3) + 0.7 * sin(this.rolled * 11.1 + 1) + 0.4 * sin(this.rolled * 23)) * 0.0045 * rough, 24, 0.4, dt);
    this.nod = pull(this.nod, -pushes.ahead * 0.0125, 13, 0.32, dt);
    const shiver = 0.0011 * this.revs;
    root.rotation.set(0, this.yaw, 0);
    leans.rotation.z = this.lean.at;
    sprung.position.set(0, this.bob.at + shiver * sin(time * 97) - 0.006 * Math.abs(this.nod.at) * 10, 0);
    sprung.rotation.set(this.nod.at + shiver * 0.5 * sin(time * 83), 0, shiver * sin(time * 89));
    for (const wheel of this.wheels) wheel.rotation.x = (this.rolled / WHEEL) % (PI * 2);
    this.folds = pull(this.folds, speed > 0.35 ? 1.38 : 0, 14, 0.7, dt);
    if (this.stand_) this.stand_.rotation.x = max(0, this.folds.at);
    this.revs = ease(this.revs, speed ? 0.6 + max(0, pushes.ahead) * 0.35 : 0.9, 5, dt);
    if (this.lamp) this.lamp.emissiveIntensity = ease(this.lamp.emissiveIntensity, 1, 6, dt);
  }

  /** Its lamp flashes. */
  flash(): void {
    if (!this.lamp) return;
    this.lamp.emissive.setRGB(1, 0.8, 0.45);
    this.lamp.emissiveIntensity = 14;
  }

  /** Where its wheels touch the ground. */
  sole(front: boolean): { at: Vector3; yaw: number; up: number } {
    const z = front ? FRONT : BACK;
    return { at: new Vector3(sin(this.yaw) * z, 0, cos(this.yaw) * z).add(this.root.position).setY(0), yaw: this.yaw + (front ? this.steer : 0), up: 0 };
  }
}
