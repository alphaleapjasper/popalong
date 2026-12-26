import { CatmullRomCurve3, Group, Mesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';

const { atan, atan2, cos, max, min, PI, random, sin, sqrt } = Math;

/** Where its wheels are, in metres from its middle, and what its springs are like. */
export interface Frame {
  readonly front: number;
  readonly back: number;
  /** Half the distance between a wheel on the left and one on the right: in front, and at the back. */
  readonly side: readonly [number, number];
  readonly hub: number;
  readonly radius: number;
  readonly tall: number;
  readonly long: number;
  readonly springs: {
    /** How quickly the body rocks, how soon that stops, how far it dips when it brakes, and how far it leans in a bend. */
    readonly quick: number;
    readonly damp: number;
    readonly nods: number;
    readonly sways: number;
  };
  /** How much its engine shakes it while it stands. */
  readonly idles?: number;
}

export interface Drive {
  /** Metres a second. */
  readonly pace: number;
  readonly speedsUp: number;
  readonly brakes: number;
  /** How fast it already is, and whether it stops at the end. */
  readonly from?: number;
  readonly stops?: boolean;
}

/**
 * Anything on four wheels. Its front wheels follow the road, the back ones are pulled along behind them, and its body rests on springs: it dips
 * when it brakes, sits down when it pulls away, and leans out of a bend. Wheels turn exactly as far as they roll.
 */
export class Vehicle {
  readonly root = new Group();
  /** Everything that hangs on the springs. */
  readonly body = new Group();
  protected readonly wheels: { readonly name: string; readonly turn: Group; readonly wheel: Group; readonly x: number; readonly z: number; rolled: number }[] = [];
  protected yaw = 0;
  protected steer = 0;
  protected went = 0;
  speed = 0;
  /** How it speeds up, and how hard it is pushed sideways. */
  readonly pushes = { ahead: 0, aside: 0 };
  private bounce: Spring = still(0);
  private nod: Spring = still(0);
  private sway: Spring = still(0);
  engine = 1;
  private shiver = 0;

  constructor({ scene }: GLTF, readonly frame: Frame, dress: (mesh: Mesh, material: MeshStandardMaterial, name: string) => void) {
    this.root.add(this.body);
    for (const part of [...scene.children]) {
      part.traverse((o) => {
        if (!(o instanceof Mesh)) return;
        o.castShadow = o.receiveShadow = true;
        o.frustumCulled = false;
        dress(o, o.material as MeshStandardMaterial, (o.material as MeshStandardMaterial).name.replace(/\.\d+$/, ''));
      });
      const which = /^wheel([FB])([LR])$/.exec(part.name);
      if (!which) { this.body.add(part); continue; }
      this.fit(part, which[1] === 'F', which[2] === 'L' ? 1 : -1);
    }
  }

  private fit(part: Object3D, isFront: boolean, side: 1 | -1): void {
    const { frame } = this;
    const [turn, wheel] = [new Group(), new Group()];
    const [x, z] = [side * frame.side[isFront ? 0 : 1], isFront ? frame.front : frame.back];
    turn.position.set(x, frame.hub, z);
    // The wheel turns about its hub, wherever it was in the file.
    part.position.sub(turn.position);
    wheel.add(part);
    turn.add(wheel);
    this.root.add(turn);
    this.wheels.push({ name: part.name, turn, wheel, x, z, rolled: random() * 6 });
  }

  get place(): Vector3 {
    return this.root.position;
  }

  get facing(): number {
    return this.yaw;
  }

  /** Where something on it is now, if this is where it would be on the plan. */
  at(x: number, y: number, z: number): Vector3 {
    return this.body.localToWorld(new Vector3(x, y, z));
  }

  stand(x: number, y: number, z: number, yaw: number): void {
    this.root.position.set(x, y, z);
    this.yaw = yaw;
    this.root.rotation.y = yaw;
  }

  /** A shove from outside, such as somebody jumping on: down at the back, or to one side. */
  shove(down: number, back = 0, side = 0): void {
    this.bounce = { at: this.bounce.at, speed: this.bounce.speed - down };
    this.nod = { at: this.nod.at, speed: this.nod.speed - back };
    this.sway = { at: this.sway.at, speed: this.sway.speed + side };
  }

  /** Along a road. `points` are where its middle comes past; it starts at the first one. */
  *drive(points: readonly Vector3[], { pace, speedsUp, brakes, from = 0, stops = true }: Drive, comesBy?: (wheel: Vector3, speed: number) => void): Script {
    const { frame, root } = this;
    const long = frame.front - frame.back;
    const line = new CatmullRomCurve3([...points], false, 'centripetal');
    line.arcLengthDivisions = 400;
    const total = line.getLength();
    const [a, b, nose, tail] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
    const at = (s: number, into: Vector3): Vector3 => {
      // Beyond both ends the road goes straight on.
      const t = clamp(s / total);
      line.getPointAt(t, into);
      const over = s - t * total;
      return over ? into.addScaledVector(line.getTangentAt(t, b), over) : into;
    };
    // The curve is where its front axle goes. The back axle starts behind it on the same line.
    at(frame.front, nose);
    at(frame.back, tail);
    // Where it really stands may be a little beside that. It does not jump on to the line, it comes to it on its way.
    const [ahead, off] = [new Vector3(sin(this.yaw), 0, cos(this.yaw)), new Vector3()];
    off.copy(root.position).addScaledVector(ahead, frame.front).sub(nose).setY(0);
    if (off.length() < 0.8) tail.copy(root.position).addScaledVector(ahead, frame.back); else off.set(0, 0, 0);
    this.speed = from;
    const y = (points[0] as Vector3).y;
    let push = 0;
    for (let s = 0; s < total - 0.004; ) {
      const dt: number = yield;
      const left = total - s;
      const goal = stops ? min(pace, sqrt(2 * brakes * max(0, left)) + 0.05) : pace;
      // Something this heavy does not start with a jerk.
      push = ease(push, clamp((goal - this.speed) * 6, -brakes * 1.25, speedsUp), 5, dt);
      if (stops && goal < pace && this.speed > goal) push = (goal - this.speed) / max(dt, 1e-3);
      this.speed = max(0.05, this.speed + push * dt);
      this.pushes.ahead = ease(this.pushes.ahead, clamp(push, -brakes * 1.3, speedsUp * 1.2), 9, dt);
      const step = stops ? min(left, this.speed * dt) : this.speed * dt;
      s += step;
      this.went += step;
      at(s + frame.front, nose).addScaledVector(off, (1 - clamp(s / 4)) ** 2);
      const way = a.copy(nose).sub(tail).setY(0).normalize();
      tail.copy(nose).addScaledVector(way, -long);
      const turned = atan2(way.x, way.z);
      const bend = atan2(sin(turned - this.yaw), cos(turned - this.yaw)) / max(step, 1e-4);
      this.yaw = turned;
      this.steer = ease(this.steer, clamp(atan(bend * long), -0.6, 0.6), 10, dt);
      this.pushes.aside = ease(this.pushes.aside, clamp(this.speed * this.speed * bend, -3, 3), 5, dt);
      root.position.copy(nose).addScaledVector(way, -frame.front).setY(y);
      for (const wheel of this.wheels) wheel.rolled += step / frame.radius;
      if (comesBy) for (const { x, z } of this.wheels) comesBy(new Vector3(x * cos(turned) + z * sin(turned) + root.position.x, y, -x * sin(turned) + z * cos(turned) + root.position.z), this.speed);
    }
    if (stops) this.speed = 0;
  }

  update(dt: number, time: number): void {
    const { root, body, frame, went, pushes, speed } = this;
    const { springs } = frame;
    root.rotation.set(0, this.yaw, 0);
    // Old stones are never quite even.
    const rough = min(1, speed / 4);
    const bump = (x: number, z: number): number => (sin(went * 1.7 + z * 1.3 + x) + sin(went * 4.3 + x * 2.1 + z * 0.7) * 0.6 + sin(went * 9.7 + z) * 0.35) * 0.0045 * rough;
    const high = this.wheels.map(({ x, z }) => bump(x, z + went * 0));
    const mean = high.reduce((sum, h) => sum + h, 0) / max(1, high.length);
    this.bounce = pull(this.bounce, mean, springs.quick * 1.3, springs.damp, dt);
    this.nod = pull(this.nod, -pushes.ahead * springs.nods, springs.quick, springs.damp, dt);
    this.sway = pull(this.sway, pushes.aside * springs.sways + sin(went * 0.9) * 0.0016 * rough, springs.quick * 0.8, springs.damp, dt);
    if (speed === 0) { pushes.ahead = ease(pushes.ahead, 0, 7, dt); pushes.aside = ease(pushes.aside, 0, 4, dt); this.steer = ease(this.steer, 0, 2, dt); }
    this.shiver = ease(this.shiver, (frame.idles ?? 0) * this.engine * (1 - 0.6 * rough), 3, dt);
    body.position.y = this.bounce.at * 2.2 + this.shiver * 0.0012 * sin(time * 61);
    body.rotation.set(this.nod.at + this.shiver * 0.0007 * sin(time * 47 + 1), 0, this.sway.at + this.shiver * 0.0011 * sin(time * 53));
    for (const [i, { turn, wheel, name, rolled }] of this.wheels.entries()) {
      turn.position.y = frame.hub + (high[i] ?? 0);
      turn.rotation.y = name[5] === 'F' ? this.steer : 0;
      wheel.rotation.x = rolled % (PI * 2);
    }
  }
}
