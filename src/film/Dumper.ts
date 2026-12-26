import { CubicBezierCurve3, Group, Mesh, MeshStandardMaterial, Quaternion, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, pull, still, type Spring } from '../core/spring';
import { tame } from './look';
import { Soil } from './Soil';

const { abs, atan2, cos, hypot, max, min, sin, sqrt } = Math;
const X = new Vector3(1, 0, 0);
/** From where it bends, in metres (see studio/shots/dumper.py): its axles, its wheels, and the pin that its skip turns on. */
const [FRONT, BACK, HALF, WHEEL] = [1.030, 0.815, 0.679, 0.392];
const HINGE = { ahead: 1.301, high: 0.799 };
const RAM = { from: [0.265, 0.606], to: [0.551, 0.745] } as const;
/** Where its driver sits, and its steering wheel: how far behind, and how high. */
const [SEAT, HELM] = [{ back: 1.094, high: 1.386 }, { back: 0.644, high: 1.70 }];
/** The middle of its load is so far behind the pin of the skip: it ends 0.45 metres ahead of it, at the lip. */
const MIDDLE = 0.50;
/** Its steering wheel leans towards whoever sits behind it. */
const [LEAN, RIM] = [0.54, 0.185];
const AXIS = new Vector3(0, cos(LEAN), -sin(LEAN));
/** How far its skip tips over, in radians. */
export const TIPS = 1.12;

/** The inside of its skip, as it was measured: across, and ahead of the pin. Below its rim it is 0. */
function wall(x: number, z: number): number {
  const y = -z - HINGE.ahead;
  const corner = y > -0.45 ? 1.25 * max(0, abs(x) + 1.1 * max(-0.4, y + 0.23) - 0.34) : 0;
  return 0.92 + max(0.48 * max(0, -0.75 - y), 1.9 * max(0, y + 0.15), corner, 4.3 * max(0, abs(x) - 0.62)) - HINGE.high;
}
/** Outside of it there is only its rim. */
const RIM_HIGH = 0.60;
export const tub = (x: number, z: number): number => min(RIM_HIGH, wall(x, z));

interface Pose { readonly at: Vector3; readonly front: number; readonly back: number; readonly rolled: readonly [number, number] }

/** A small dump truck that bends in the middle to steer. Its load is real earth: it settles, it shakes, and it slides out when the skip tips. */
export class Dumper {
  readonly root = new Group();
  readonly tall = 2.5;
  /** Everything that rides on the back half. */
  readonly sprung = new Group();
  private readonly front: Object3D;
  private readonly back: Object3D;
  private readonly skip: Object3D;
  private readonly helm: Object3D;
  private readonly ram: readonly [Object3D, Object3D];
  private readonly wheels: { readonly part: Object3D; readonly half: 0 | 1; readonly side: number }[] = [];
  readonly load: Soil;
  /** The way it went, step by step, so that it can go back exactly the same way. */
  private road: Pose[] = [];
  private gone = 0;
  speed = 0;
  readonly pushes = { ahead: 0, aside: 0 };
  readonly tilt = 0;
  private bounce: readonly [Spring, Spring] = [still(0), still(0)];
  private nods: Spring = still(0);
  private sways: Spring = still(0);
  private turnedWheel: Spring = still(0);
  tip = 0;
  engine = 1;

  constructor({ scene }: GLTF, earth: MeshStandardMaterial) {
    const find = (name: string): Object3D => { const o = scene.getObjectByName(name); if (!o) throw new Error(`The dump truck has no ${name}`); return o; };
    scene.traverse((part) => {
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      const from = part.material as MeshStandardMaterial;
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      tame(from, 9);
    });
    [this.front, this.back, this.skip, this.helm] = [find('front-joint'), find('rear-joint'), find('skip-joint'), find('helm-joint')];
    this.ram = [find('ram-joint'), find('ram-rod-joint')];
    for (const [name, half, side] of [['wheelFR', 0, 1], ['wheelFL', 0, -1], ['wheelBR', 1, 1], ['wheelBL', 1, -1]] as const) this.wheels.push({ part: find(name), half, side });
    this.front.add(...this.ram);
    this.front.rotation.order = this.back.rotation.order = 'YXZ';
    this.back.add(this.sprung);
    this.load = new Soil({ wide: 1.56, deep: 1.90, step: 0.052, low: (x, z) => tub(x, z - MIDDLE), high: () => -9, out: (x, z) => wall(x, z - MIDDLE) > RIM_HIGH + 0.10, rough: 0.020, open: true, tile: 1.4 }, earth);
    this.load.mesh.position.z = -MIDDLE;
    this.skip.add(this.load.mesh);
    this.root.add(scene);
  }

  /** Stands at a place and looks one way. */
  stand(at: Vector3, yaw: number): void {
    this.road = [{ at: at.clone(), front: yaw, back: yaw, rolled: [0, 0] }];
    [this.gone, this.speed, this.tip] = [0, 0, 0];
    this.load.sink(1);
    [this.nods, this.sways, this.turnedWheel] = [still(0), still(0), still(0)];
    this.pose(0);
  }

  private get now(): Pose {
    const i = clamp(this.gone / 0.02, 0, this.road.length - 1);
    const [a, b] = [this.road[Math.floor(i)] as Pose, this.road[Math.ceil(i)] as Pose];
    const k = i - Math.floor(i);
    const mix = (p: number, q: number): number => p + (q - p) * k;
    return { at: a.at.clone().lerp(b.at, k), front: mix(a.front, b.front), back: mix(a.back, b.back), rolled: [mix(a.rolled[0], b.rolled[0]), mix(a.rolled[1], b.rolled[1])] };
  }

  get place(): Vector3 { return this.now.at; }
  /** The way its driver looks. */
  get facing(): number { return this.now.back; }
  get bent(): number { const { front, back } = this.now; return front - back; }

  /** Its front axle. */
  get axle(): Vector3 { const { at, front } = this.now; return at.clone().add(new Vector3(sin(front) * FRONT, 0, cos(front) * FRONT)); }

  /** Plans the way to a place where it looks straight at the camera. Its front axle goes there, and its back half is pulled along behind. `leaves` and `comes` are how far it goes straight on at both ends. */
  plan(to: Vector3, leaves: number, comes: number): number {
    const from = this.axle;
    const curve = new CubicBezierCurve3(from, from.clone().add(new Vector3(sin(this.facing), 0, cos(this.facing)).multiplyScalar(leaves)), to.clone().add(new Vector3(0, 0, -comes)), to.clone());
    curve.arcLengthDivisions = 600;
    const long = curve.getLength();
    const start = this.now;
    const road: Pose[] = [];
    const ahead = (a: number): Vector3 => new Vector3(sin(a), 0, cos(a));
    const middle = start.at.clone();
    let [front, back, rolledF, rolledB] = [start.front, start.back, 0, 0];
    for (let s = 0; s <= long; s += 0.02) {
      const u = min(1, s / long);
      const [at, way] = [curve.getPointAt(u), curve.getTangentAt(u)];
      const goal = atan2(way.x, way.z);
      front += atan2(sin(goal - front), cos(goal - front));
      const to = at.addScaledVector(ahead(front), -FRONT);
      // Its back axle can only roll the way its back half looks. Pulled by the middle, it swings round behind it.
      const step = to.clone().sub(middle);
      const aside = step.x * cos(back) - step.z * sin(back);
      back += aside / BACK;
      rolledF += s ? 0.02 : 0;
      rolledB += step.x * sin(back) + step.z * cos(back);
      middle.copy(to);
      road.push({ at: middle.clone(), front, back, rolled: [rolledF, rolledB] });
    }
    this.road = road;
    this.gone = 0;
    return long;
  }

  /** How long the way is that it has planned. */
  get long(): number { return (this.road.length - 1) * 0.02; }

  /** Drives along the way that it planned, forwards or backwards, and stops at its end. */
  *drive(to: number, { pace, speedsUp, brakes }: { readonly pace: number; readonly speedsUp: number; readonly brakes: number }): Script {
    const way = Math.sign(to - this.gone);
    while (way && (to - this.gone) * way > 0.004) {
      const dt: number = yield;
      const left = abs(to - this.gone);
      const goal = min(pace, sqrt(2 * brakes * 0.92 * left) + 0.02);
      const was = abs(this.speed);
      const now = was < goal ? min(goal, was + speedsUp * dt) : max(goal, was - brakes * 1.6 * dt);
      this.pushes.ahead = clamp(((now - was) * way) / max(dt, 1e-3), -brakes, speedsUp);
      this.speed = now * way;
      this.gone = way > 0 ? min(to, this.gone + now * dt) : max(to, this.gone - now * dt);
    }
    // The last jerk, when it stands.
    this.nods = { at: this.nods.at, speed: this.nods.speed + this.speed * 0.10 };
    [this.speed, this.pushes.ahead, this.gone] = [0, 0, to];
  }

  /** Something heavy falls into the skip, or the skip falls back. */
  knock(front: number, back = front * 0.3): void {
    const [a, b] = this.bounce;
    this.bounce = [{ at: a.at, speed: a.speed - front }, { at: b.at, speed: b.speed - back }];
  }

  /** As seen from its skip: where a place in the world is. */
  inSkip(at: Vector3): Vector3 {
    return this.load.mesh.worldToLocal(at.clone());
  }

  fromSkip(x: number, y: number, z: number): Vector3 {
    this.root.updateWorldMatrix(true, true);
    return this.load.mesh.localToWorld(new Vector3(x, y, z));
  }

  /** Its bucket seat, for whoever drives it. */
  get seat(): Vector3 { return new Vector3(0, SEAT.high, -SEAT.back); }

  /** Where hands are on its steering wheel, as seen from the back half. They go round with it, as far as arms can. */
  grip(side: number): Vector3 {
    const a = clamp(this.turnedWheel.at * 2.4, -0.62, 0.62) + side * 1.05;
    // Its wrists are a little behind the rim, and above it.
    return new Vector3(sin(a) * RIM, sin(LEAN) * cos(a) * RIM + HELM.high + 0.05, cos(LEAN) * cos(a) * RIM - HELM.back - 0.075);
  }

  get bar(): Quaternion { return new Quaternion().setFromAxisAngle(X, -0.22); }

  update(dt: number, time: number): void {
    const weight = this.load.much * 1.7;
    const shiver = 0.0012 * this.engine;
    const rough = this.speed ? 0.011 * min(1, abs(this.speed) / 2) : 0;
    const s = this.gone;
    const ruts = (at: number): number => rough * (sin(at * 4.3) + 0.7 * sin(at * 9.1 + 1) + 0.4 * sin(at * 17.7));
    const [f, b] = this.bounce;
    // Only its tyres give. Each half of it bounces by itself.
    this.bounce = [pull(f, -0.022 * weight + ruts(s), 21, 0.22, dt), pull(b, -0.004 * weight + ruts(s - 1.85), 24, 0.24, dt)];
    this.nods = pull(this.nods, clamp(-this.pushes.ahead * 0.0060, -0.022, 0.022), 15, 0.28, dt);
    this.sways = pull(this.sways, rough * 1.1 * (sin(s * 3.1 + 1) + 0.6 * sin(s * 7.7)) + clamp(-this.speed * this.speed * this.bent * 0.004, -0.03, 0.03), 14, 0.30, dt);
    this.turnedWheel = pull(this.turnedWheel, this.bent, 9, 0.8, dt);
    this.load.tilt = this.tip;
    this.pose(sin(time * 131) * shiver + 0.5 * sin(time * 87) * shiver);
  }

  private pose(shiver: number): void {
    const { at, front, back, rolled } = this.now;
    this.root.position.copy(at);
    this.root.rotation.set(0, 0, 0);
    this.front.rotation.set(this.nods.at * 0.7, front, this.sways.at * 0.8);
    this.back.rotation.set(this.nods.at, back, -this.sways.at * 0.5 + shiver * 0.8);
    this.front.position.y = this.bounce[0].at;
    this.back.position.y = this.bounce[1].at + shiver;
    // Each wheel goes as far as its side of the road is long: more on the outside of the bend.
    for (const { part, half, side } of this.wheels) part.rotation.x = ((rolled[half] ?? 0) - side * (half ? back : front) * HALF) / WHEEL;
    this.helm.quaternion.setFromAxisAngle(AXIS, this.turnedWheel.at * 2.4);
    this.skip.rotation.x = this.tip;
    // The ram goes from its frame to the back of the skip.
    const [y, z] = [RAM.to[1] - HINGE.high, RAM.to[0] - HINGE.ahead];
    const [high, ahead] = [HINGE.high + y * cos(this.tip) - z * sin(this.tip), HINGE.ahead + y * sin(this.tip) + z * cos(this.tip)];
    const [dy, dz] = [high - RAM.from[1], ahead - RAM.from[0]];
    const turn = atan2(dz, dy);
    this.ram[0].position.set(0, RAM.from[1], RAM.from[0]);
    this.ram[1].position.set(0, high, ahead);
    for (const part of this.ram) part.rotation.x = turn;
    this.ram[1].scale.y = max(1, (hypot(dy, dz) - 0.2) / 0.3);
  }

  /** Its exhaust, beside the bonnet. */
  get pipe(): Vector3 {
    return this.back.localToWorld(new Vector3(-0.42, 1.30, -1.55));
  }

  /** Whether a place is over the skip: how high the earth in it stands there, seen from the skip. */
  height(at: Vector3): number | null {
    if (this.tip > 0.5) return null;
    const p = this.inSkip(at);
    const high = this.load.height(p.x, p.z);
    return high === null || abs(p.x) > 0.72 || abs(p.z) > 0.88 ? null : this.fromSkip(p.x, high, p.z).y;
  }
}
