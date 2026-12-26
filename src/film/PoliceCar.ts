import { Color, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, ease } from '../core/spring';
import { Beacon } from './Beacon';
import { BLUE, dress, RED, type Lit } from './FireEngine';
import { Glow } from './Glow';
import { Vehicle, type Frame } from './Vehicle';

const { atan2, cos, max, min, sin } = Math;
/** A large old saloon on soft springs. The numbers are in studio/shots/police.py. */
const FRAME: Frame = { front: 1.455, back: -1.205, side: [0.735, 0.735], hub: 0.297, radius: 0.295, tall: 1.55, long: 5.05, springs: { quick: 8.2, damp: 0.24, nods: 0.0125, sways: 0.026 }, idles: 0.6 };
/** The middle of its steering wheel, how far that leans, and how far it is from there to the paws. */
const [HELM, LEAN, RIM] = [new Vector3(-0.34, 0.84, 0.40), 0.55, 0.165];
const AXIS = new Vector3(0, sin(LEAN), -cos(LEAN));

/** The police car. Its driver knows what a handbrake is for. */
export class PoliceCar extends Vehicle {
  private readonly helm: Object3D | undefined;
  readonly beacons: Beacon[];
  private readonly glows: Glow[] = [];
  private readonly found: Lit;
  private stops = 0;
  /** Where its driver's feet are: one window is down. */
  static readonly seat = new Vector3(-0.37, 0.44, -0.06);

  constructor(file: GLTF) {
    const found: Lit = { bulbs: [], stops: [], amber: [], domes: new Map() };
    super(file, FRAME, (mesh, material, name) => dress(mesh, material, name, found));
    this.found = found;
    this.helm = this.body.getObjectByName('helm-joint');
    this.beacons = (['red', 'blue'] as const).flatMap((name, i) => {
      const dome = found.domes.get(name);
      return dome ? [new Beacon(dome.mesh, dome.material, name === 'blue' ? BLUE : RED, new Vector3(i ? 0.33 : -0.33, 1.45, -0.20), this.body, null, i / 2, 1.7)] : [];
    });
    for (const x of [0.58, -0.58]) { const glow = new Glow(new Color(1, 0.90, 0.70), 1.0, 0.4); glow.mesh.position.set(x, 0.68, 2.33); this.glows.push(glow); this.body.add(glow.mesh); }
  }

  set siren(isOn: boolean) {
    for (const beacon of this.beacons) beacon.isOn = isOn;
  }

  /** How far its steering wheel is turned. */
  get turned(): number {
    return clamp(this.steer * 5, -2.2, 2.2);
  }

  /** Where a paw holds the steering wheel: 1 is the left one. When the wheel turns far, the paws let it slip through. */
  grip(side: number): Vector3 {
    const a = side * 1.15 + clamp(this.turned, -0.7, 0.7);
    return this.at(HELM.x + sin(a) * RIM, HELM.y + cos(LEAN) * cos(a) * RIM + 0.012, HELM.z + sin(LEAN) * cos(a) * RIM - 0.03);
  }

  /**
   * Its driver pulls the handbrake: the back wheels stop turning, its tail comes round, and it slides on the way it was going until the tyres have
   * used up all of its speed. It ends at `to`, looking the way of `yaw`.
   */
  *slide(to: Vector3, yaw: number, comesBy?: (wheel: Vector3, speed: number) => void): Script {
    const from = this.root.position.clone();
    const way = to.clone().sub(from);
    const far = way.length();
    way.normalize();
    // The same grip all the way: so it stops exactly there.
    const [fast, heading] = [this.speed, this.yaw];
    const long = (2 * far) / fast;
    const slows = fast / long;
    const turn = atan2(sin(yaw - heading), cos(yaw - heading));
    const goes = atan2(way.x, way.z);
    let t = 0;
    while (t < long) {
      const dt: number = yield;
      const step = min(dt, long - t);
      t += step;
      const u = t / long;
      this.speed = max(0, fast * (1 - u));
      this.root.position.copy(from).addScaledVector(way, fast * t - (slows * t * t) / 2);
      // First the tail breaks away, then it swings round, and the tyres catch it.
      const share = u < 0.12 ? 0 : (u - 0.12) / 0.88;
      const now = share * share * (3 - 2 * share) * 0.35 + (1 - (1 - share) ** 2.4) * 0.65;
      this.yaw = heading + turn * now;
      const slip = atan2(sin(goes - this.yaw), cos(goes - this.yaw));
      // It looks where it wants to go.
      this.steer = ease(this.steer, clamp(slip, -0.62, 0.62), 12, dt);
      this.pushes.ahead = ease(this.pushes.ahead, -slows * cos(slip) * 0.7, 10, dt);
      this.pushes.aside = ease(this.pushes.aside, clamp(-slows * sin(slip) * 0.75, -5, 5), 9, dt);
      for (const wheel of this.wheels) if (wheel.name[5] === 'F') wheel.rolled += (this.speed * step * cos(slip - this.steer)) / this.frame.radius;
      this.went += this.speed * step;
      if (comesBy) for (const { x, z } of this.wheels) comesBy(new Vector3(x * cos(this.yaw) + z * sin(this.yaw) + this.root.position.x, to.y, -x * sin(this.yaw) + z * cos(this.yaw) + this.root.position.z), this.speed);
    }
    this.root.position.copy(to);
    this.yaw = yaw;
    this.speed = 0;
    // And it rocks back.
    this.shove(0.03, -0.10 * cos(goes - yaw), -0.22 * sin(goes - yaw));
  }

  override update(dt: number, time: number): void {
    super.update(dt, time);
    const { found } = this;
    this.helm?.quaternion.setFromAxisAngle(AXIS, -this.turned);
    this.stops = ease(this.stops, this.pushes.ahead < -0.8 ? 1 : 0, 14, dt);
    const shines = this.beacons[0]?.strength ?? 0;
    for (const material of found.bulbs) material.emissiveIntensity = 0.35 + shines * 8;
    for (const material of found.amber) material.emissiveIntensity = 0.06;
    for (const material of found.stops) material.emissiveIntensity = 0.15 + this.stops * 6;
    for (const glow of this.glows) glow.strength = 0.05 + shines * 0.8;
  }

  flash(dt: number, eye: Vector3, isCalm: boolean): void {
    for (const beacon of this.beacons) beacon.update(dt, this.facing, eye, isCalm);
  }

  /** How far it still has to go once its driver pulls the handbrake at this speed. */
  static readonly slides = (speed: number): number => (speed * speed) / 13;
}
