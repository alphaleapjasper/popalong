import { CatmullRomCurve3, DoubleSide, Group, Mesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import type { Dust } from './Dust';
import { tame } from './look';

const { atan, atan2, cos, max, min, PI, sin, sqrt } = Math;
/** Metres: half the distance between its wheels, sideways and lengthways, and how large they are. */
const [SIDE, LONG, RADIUS] = [0.92, 1.145, 0.41];
const WHEELS = [['FL', 1, 1], ['FR', -1, 1], ['BL', 1, -1], ['BR', -1, -1]] as const;

/** The buggy of the last three crews. On soft springs and with a sixth of its weight it bounces like a boat. */
export class Rover {
  readonly root = new Group();
  /** What hangs on the springs, and whoever sits on it. */
  readonly body = new Group();
  private readonly wheels: { readonly turn: Group; readonly wheel: Object3D; readonly x: number; readonly z: number }[] = [];
  private yaw = 0;
  private rolled = 0;
  private steer = 0;
  private bounce: Spring = still(0);
  private nod: Spring = still(0);
  private sway: Spring = still(0);
  private speed = 0;
  private went = 0;
  /** How it speeds up, and how hard it turns, for whoever rides on it. */
  readonly pushes = { ahead: 0, aside: 0 };
  readonly tall = 1.75;
  private due = 0;

  constructor({ scene }: GLTF, private readonly dust: Dust) {
    this.root.add(this.body);
    const parts: Object3D[] = [...scene.children];
    for (const part of parts) {
      part.traverse((o) => {
        if (!(o instanceof Mesh)) return;
        o.castShadow = o.receiveShadow = true;
        o.frustumCulled = false;
        const material = o.material as MeshStandardMaterial;
        const name = material.name.replace(/\.\d+$/, '');
        if (name === 'web') Object.assign(material, { transparent: false, alphaTest: 0.5, alphaToCoverage: true, side: DoubleSide });
        if (name === 'net') material.side = DoubleSide;
        tame(material, name === 'foil' ? 9 : 2.8);
      });
      const wheel = /^wheel(\w\w)$/.exec(part.name)?.[1];
      const arm = /^arm(\w\w)$/.exec(part.name)?.[1];
      const which = WHEELS.find(([id]) => id === (wheel ?? arm));
      if (!which) { this.body.add(part); continue; }
      let hub = this.wheels.find((w) => w.turn.name === which[0]);
      if (!hub) {
        const turn = new Group();
        turn.name = which[0];
        turn.position.set(which[1] * SIDE, RADIUS, which[2] * LONG);
        this.root.add(turn);
        hub = { turn, wheel: new Group(), x: which[1], z: which[2] };
        this.wheels.push(hub);
      }
      if (wheel) {
        part.position.set(0, 0, 0);
        hub.wheel.add(part);
        hub.turn.add(hub.wheel);
      } else {
        // Its fender and its arms turn with it, but do not roll.
        part.position.sub(new Vector3(which[1] * SIDE, RADIUS, which[2] * LONG));
        hub.turn.add(part);
      }
    }
  }

  get place(): Vector3 {
    return this.root.position;
  }

  get facing(): number {
    return this.yaw;
  }

  stand(x: number, z: number, yaw: number): void {
    this.root.position.set(x, 0, z);
    this.yaw = yaw;
  }

  /** Round through some places, and back to where it stands now. */
  *drive(points: readonly Vector3[], pace: number): Script {
    const home = this.root.position.clone();
    const line = new CatmullRomCurve3([home, ...points], true, 'centripetal');
    line.arcLengthDivisions = 600;
    const long = line.getLength();
    const [at, next, after] = [new Vector3(), new Vector3(), new Vector3()];
    const way = (s: number): number => { line.getPointAt((((s - 0.12) / long) % 1 + 1) % 1, at); line.getPointAt(((s + 0.12) / long) % 1, next); return atan2(next.x - at.x, next.z - at.z); };
    const turned = this.yaw;
    for (let s = 0; s < long - 0.01; ) {
      const dt: number = yield;
      // As fast as it can stop again, and slower in a bend.
      const bend = sin(way(min(long, s + 0.9)) - way(s)) / 0.9;
      const goal = min(pace, sqrt(2 * 1.5 * max(0, long - s)) + 0.12, 1.55 / sqrt(max(0.05, Math.abs(bend))));
      const was = this.speed;
      this.speed += clamp(goal - this.speed, -2.6 * dt, 1.7 * dt);
      this.pushes.ahead = ease(this.pushes.ahead, (this.speed - was) / max(dt, 1e-3), 6, dt);
      s = min(long, s + this.speed * dt);
      line.getPointAt(min(0.99999, s / long), after);
      this.root.position.set(after.x, 0, after.z);
      const wanted = way(s);
      const blend = min(1, s / 1.2, (long - s) / 1.2 + 0.0);
      const goalYaw = turned + atan2(sin(wanted - turned), cos(wanted - turned)) * (s < long / 2 ? blend : max(blend, 0));
      this.yaw += atan2(sin(goalYaw - this.yaw), cos(goalYaw - this.yaw)) * min(1, 9 * dt);
      this.steer = ease(this.steer, clamp(atan(bend * LONG) * 1.1, -0.5, 0.5), 6, dt);
      this.pushes.aside = ease(this.pushes.aside, this.speed * this.speed * bend, 6, dt);
      this.went += this.speed * dt;
      this.rolled += (this.speed * dt) / RADIUS;
      this.spray(dt);
    }
    this.speed = 0;
    this.root.position.copy(home);
  }

  /** What its wheels throw up behind them. */
  private spray(dt: number): void {
    this.due += this.speed * 62 * dt;
    const { yaw, speed } = this;
    const [s, c] = [sin(yaw), cos(yaw)];
    while (this.due > 1) {
      this.due -= 1;
      const { x, z } = WHEELS.map(([, a, b]) => ({ x: a * SIDE, z: b * LONG }))[Math.floor(Math.random() * 4)] as { x: number; z: number };
      const at = new Vector3(this.root.position.x + x * c + z * s - s * 0.3, 0.05, this.root.position.z - x * s + z * c - c * 0.3);
      const back = -speed * (0.30 + Math.random() * 0.45);
      this.dust.throw(at, new Vector3(s * back, 0.55 + speed * 0.36, c * back), 5, 0.42, 0.036);
    }
  }

  update(dt: number, time: number): void {
    const { root, body, went, speed } = this;
    root.rotation.set(0, this.yaw, 0);
    const rough = min(1, speed / 1.5);
    const bump = (x: number, z: number): number => (sin(went * 2.3 + z * 1.9 + x) + sin(went * 3.7 + x * 2.4 + z) * 0.7 + sin(went * 6.1 + z * 3) * 0.3) * 0.022 * rough;
    const high = this.wheels.map(({ x, z }) => bump(x, z));
    const [fl = 0, fr = 0, bl = 0, br = 0] = WHEELS.map(([id]) => high[this.wheels.findIndex((w) => w.turn.name === id)] ?? 0);
    this.bounce = pull(this.bounce, (fl + fr + bl + br) / 4, 7.2, 0.13, dt);
    this.nod = pull(this.nod, (bl + br - fl - fr) / 2 / (2 * LONG) - this.pushes.ahead * 0.030, 6.6, 0.16, dt);
    this.sway = pull(this.sway, (fl + bl - fr - br) / 2 / (2 * SIDE) + this.pushes.aside * 0.040, 6.2, 0.16, dt);
    this.pushes.ahead = ease(this.pushes.ahead, 0, 2, dt);
    this.pushes.aside = ease(this.pushes.aside, 0, 2, dt);
    if (speed === 0) this.steer = ease(this.steer, 0, 3, dt);
    body.position.y = this.bounce.at * 2.4 + 0.0015 * sin(time * 1.1);
    body.rotation.set(this.nod.at, 0, this.sway.at);
    this.wheels.forEach(({ turn, wheel, x, z }, i) => {
      turn.position.y = RADIUS + max(0, high[i] ?? 0);
      // All four of them steer: the ones at the back the other way.
      turn.rotation.y = this.steer * z;
      wheel.rotation.x = this.rolled;
      void x;
    });
    void PI;
  }
}
