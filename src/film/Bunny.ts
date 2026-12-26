import { Bone, Group, Mesh, MeshPhysicalMaterial, Quaternion, SkinnedMesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { Coat } from './Coat';
import { hardHat } from './hats';
import { faceAs, reach } from './limbs';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, exp, hypot, max, min, random, sin, sqrt } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const o1 = new Vector3();
const G = 9.81;
/** Where the joints of its left leg are while it stands, in metres (see studio/shots/bunny.py). */
const REST = { hips: new Vector3(0, 0.190, -0.026), hip: new Vector3(0.050, 0.184, -0.030), knee: new Vector3(0.071, 0.124, 0.044), ankle: new Vector3(0.075, 0.034, -0.050), ball: new Vector3(0.079, 0.016, 0.056) } as const;
const [THIGH, SHIN] = [REST.hip.distanceTo(REST.knee), REST.knee.distanceTo(REST.ankle)];
/** How high its hips are when it gathers itself, when it leaves the ground with its legs stretched, and when its feet touch it again. */
const [LOW, OFF, ON] = [0.112, 0.236, 0.222];
/** Seconds that its feet are on the ground between two leaps. */
const STANCE = 0.17;
const mirrored = (v: Vector3, side: Side): Vector3 => (side === 'L' ? v.clone() : v.clone().setX(-v.x));
const smooth = (t: number): number => { const k = clamp(t); return k * k * (3 - 2 * k); };
const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
/** From one place and speed to another in some time, as smoothly as that can be. `t` goes from 0 to 1. */
const glide = (a: number, va: number, b: number, vb: number, long: number, t: number): number => { const [t2, t3] = [t * t, t * t * t]; return a * (2 * t3 - 3 * t2 + 1) + va * long * (t3 - 2 * t2 + t) + b * (3 * t2 - 2 * t3) + vb * long * (t3 - t2); };

export interface Leaps {
  /** How far it rises above the higher one of two places. */
  readonly high?: number;
  /** Which way it looks in the end. */
  readonly yaw?: number;
  /** Called whenever its feet touch the ground. */
  readonly lands?: (at: Vector3) => void;
}
/** Where the middle of its hat is, seen from the ground. */
const HAT = new Vector3(0, 0.532, 0.012);
type Side = 'L' | 'R';
const SIDES = ['L', 'R'] as const;
interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3 }
/** One of its hind feet: where the ball of it is in the world, how far the heel is up, and how far the toes hang. */
interface Foot { readonly ball: Vector3; heel: number; toe: number }
/** Something soft that hangs or stands on it, and follows a moment later. */
interface Loose { x: Spring; z: Spring }

/**
 * A young rabbit who travels. It leaps on both feet: it gathers itself, pushes off until its legs are stretched, flies as its weight says, and what
 * it sinks in when it lands carries it into the next leap. Its feet stay where they are put. Its nose is never still, and its ears say how it feels.
 */
export class Bunny {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  private readonly faces: Mesh[] = [];
  private readonly coat: Coat | null = null;
  private readonly dress: MeshStandardMaterial[] = [];
  readonly tall = 0.78;
  /** What it carries: it hangs from its right paw. */
  readonly load = new Group();
  carries = true;
  private facing = 0;
  private readonly feet: Record<Side, Foot> = { L: { ball: new Vector3(), heel: 0, toe: 0 }, R: { ball: new Vector3(), heel: 0, toe: 0 } };
  /** How high its hips are, how far they are ahead of where they rest, how far it leans forwards, and how round its back is. */
  private high: number = REST.hips.y;
  private ahead = 0;
  private tip = 0;
  private curl = 0;
  /** Its arms swing: back is below 0. */
  private pump = 0;
  private leaping = false;
  private held: ((side: Side) => { readonly at: Vector3; readonly way: Quaternion }) | null = null;
  private holding = 0;
  private sink: Spring = still(0);
  private sunk = 0;
  private readonly look = { goal: new Vector3(0, 1, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, eyes: [0, 0] as [number, number] };
  private readonly arms: Record<Side, { up: Spring; goal: number }> = { L: { up: still(0), goal: 0 }, R: { up: still(0), goal: 0 } };
  private readonly ears: Record<Side, Loose> = { L: { x: still(0), z: still(0) }, R: { x: still(0), z: still(0) } };
  private readonly ends: Record<'A' | 'B', Loose> = { A: { x: still(0), z: still(0) }, B: { x: still(0), z: still(0) } };
  private readonly swing: Loose = { x: still(0), z: still(0) };
  /** 1 is straight up, and 0 lies back. */
  private perk = 1;
  private perked = 1;
  private wag = 0;
  private readonly mood = { smile: 0.3, open: 0, wide: 0 };
  private readonly feel = { smile: 0.3, open: 0, wide: 0 };
  private blink = 1.2;
  private sniff = 0;
  private sniffs = 0;
  private flick: { side: Side; left: number } = { side: 'L', left: 0 };
  private was = new Vector3();
  private speed = new Vector3();
  private readonly push = new Vector3();
  /** Wind that comes from somewhere else: which way it blows, and how hard. 1 lays its ears flat. */
  readonly gust = new Vector3();

  constructor({ scene }: GLTF, load?: Object3D) {
    this.root.add(scene);
    const skins: SkinnedMesh[] = [];
    scene.traverse((part) => {
      if (part instanceof Bone) this.joints.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone() });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (part.morphTargetInfluences) { part.morphTargetInfluences.fill(0); this.faces.push(part); }
      if (name === 'wet') { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (name === 'eye') { part.material = Object.assign(new MeshPhysicalMaterial(), { name, map: from.map, roughness: 0.5, metalness: 0, specularIntensity: 0.3 }); part.castShadow = false; tame(part.material as MeshPhysicalMaterial, 1.6); return; }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      if (name === 'whisker') part.castShadow = false;
      if (from.map) this.dress.push(from);
      if (name === 'bunny' && part instanceof SkinnedMesh) skins.push(part);
      tame(from, 2.4);
    });
    const [skin] = skins;
    if (skin) {
      this.coat = new Coat(skin);
      skin.parent?.add(this.coat.mesh);
      this.dress.push(this.coat.mesh.material as MeshStandardMaterial);
    }
    for (const material of this.dress) Object.assign(material, { emissiveMap: material.map, emissiveIntensity: 0 }).emissive.setRGB(1, 0.94, 0.84);
    if (load) this.load.add(load);
    this.root.add(this.load);
  }

  stand(x: number, y: number, z: number, yaw: number): void {
    this.root.position.set(x, y, z);
    this.facing = yaw;
    [this.high, this.ahead, this.tip, this.curl, this.pump] = [REST.hips.y, 0, 0, 0, 0];
    this.plant(this.root.position, yaw);
  }

  /** Puts both feet down where they belong when it stands at a place. */
  private plant(at: Vector3, yaw: number, back = 0): void {
    for (const s of SIDES) Object.assign(this.feet[s], { heel: 0, toe: 0 }).ball.copy(this.spot(at, yaw, s, back));
  }

  private spot(at: Vector3, yaw: number, side: Side, back = 0): Vector3 {
    const ball = mirrored(REST.ball, side);
    ball.z += back + (side === 'L' ? 0.006 : -0.006);
    return ball.applyAxisAngle(Y, yaw).add(at);
  }

  /** The lamps of a bus shine on it, as strongly as this. */
  lamplight(much: number): void {
    for (const material of this.dress) material.emissiveIntensity = much;
  }

  /** Between its ears there is room for a small hat. */
  wearHat(hat = hardHat()): void {
    const head = this.joints.get('head')?.bone;
    if (!head) return;
    hat.position.copy(HAT);
    hat.rotation.x = -0.30;
    this.root.updateMatrixWorld(true);
    this.root.add(hat);
    head.attach(hat);
  }

  /** Both of its paws hold on to something, or let go of it. */
  hold(at: ((side: Side) => { readonly at: Vector3; readonly way: Quaternion }) | null): void {
    this.held = at;
  }

  /** It hangs somewhere, and its legs dangle: 0 is standing, and 1 is hanging. */
  dangle(at: Vector3, yaw: number, much: number, swing: number, leans = 0): void {
    this.root.position.copy(at);
    this.facing = yaw;
    this.tip = leans;
    for (const s of SIDES) {
      const foot = this.feet[s];
      const ball = mirrored(REST.ball, s);
      ball.y -= 0.030 * much;
      ball.z += (swing - 0.045 + (s === 'L' ? 0.012 : -0.012)) * much;
      foot.ball.copy(ball.applyAxisAngle(Y, yaw).add(at));
      [foot.heel, foot.toe] = [0.85 * much, 0.4 * much];
    }
  }

  /** Whatever it stands on takes it along. */
  carry(at: Vector3, yaw: number): void {
    const [from, turned] = [this.root.position.clone(), yaw - this.facing];
    for (const s of SIDES) this.feet[s].ball.sub(from).applyAxisAngle(Y, turned).add(at);
    this.root.position.copy(at);
    this.facing = yaw;
  }

  /** Where one of its feet is, for the shadow under it. */
  sole(side: Side): { at: Vector3; yaw: number; up: number } {
    const foot = this.feet[side];
    const at = new Vector3(0, 0, -0.045).applyAxisAngle(Y, this.facing).add(foot.ball);
    return { at, yaw: this.facing, up: foot.ball.y - REST.ball.y };
  }

  get place(): Vector3 {
    return this.root.position;
  }

  watch(at: Vector3): void {
    this.look.goal.copy(at);
  }

  get way(): number {
    return this.facing;
  }

  show(mood: Partial<{ smile: number; open: number; wide: number; ears: number }>): void {
    const { ears, ...face } = mood;
    Object.assign(this.mood, face);
    if (ears !== undefined) this.perked = ears;
  }

  // --- what it does -----------------------------------------------------------------------------------

  /** From where it stands from place to place, one leap for each. */
  *leap(places: readonly Vector3[], { high, yaw, lands }: Leaps = {}): Script {
    const { root, feet } = this;
    const stops = [root.position.clone(), ...places.map((at) => at.clone())];
    const last = stops.length - 1;
    const way = (i: number): number => { const [a, b] = [stops[i] as Vector3, stops[i + 1] as Vector3]; return hypot(b.x - a.x, b.z - a.z) > 0.05 ? atan2(b.x - a.x, b.z - a.z) : (yaw ?? this.facing); };
    const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));
    // It never turns while its feet are on the ground: first a little hop that brings it round.
    const first = near(this.facing, way(0));
    if (Math.abs(first - this.facing) > 0.45 && places.length) yield* this.pivot(first);
    this.leaping = true;
    const flights = stops.slice(1).map((to, i) => {
      const from = stops[i] as Vector3;
      const far = hypot(to.x - from.x, to.z - from.z);
      const rise = to.y - from.y;
      const top = max(0, rise) + (high ?? 0.065 + far * 0.055);
      const up = sqrt(2 * G * top);
      const long = (up + sqrt(max(0, up * up - 2 * G * (rise + ON - OFF)))) / G;
      const [before, after] = [i ? STANCE * 0.45 : (OFF - LOW) / up, i + 1 < last ? STANCE * 0.45 : 0.075];
      return { from, to, up, long, falls: up - G * long, speed: new Vector3((to.x - from.x) / (long + before + after), 0, (to.z - from.z) / (long + before + after)), before, after, yaw: way(i) };
    });
    // It gathers itself: down, back a little, arms behind it, and its ears lie down.
    const [start, one] = [stops[0] as Vector3, flights[0]!];
    const strength = clamp(one.up / 2.2, 0.45, 1);
    this.perked = 0.35;
    const [high0, turned0] = [this.high, this.facing];
    yield* over(0.17 + 0.07 * strength, (t) => {
      this.high = mix(high0, mix(REST.hips.y, LOW, strength), t);
      this.tip = 0.50 * strength * t;
      this.curl = 0.30 * strength * t;
      this.pump = -t * strength;
      this.ahead = -0.012 * t;
      this.facing = mix(turned0, near(turned0, one.yaw), t);
    });
    yield* wait(0.03);
    // And pushes off. Both feet stay on the ground until its legs are straight.
    const low = this.high;
    const gather = (2 * (OFF - low)) / one.up;
    for (let t = 0; t < gather; ) {
      t = min(gather, t + (yield));
      const k = t / gather;
      this.high = low + (OFF - low) * k * k;
      root.position.copy(start).addScaledVector(one.speed, (gather * k * k) / 2);
      this.tip = mix(0.50 * strength, 0.24 + 0.10 * min(1.4, one.speed.length()), smooth(k));
      this.curl = mix(0.30 * strength, -0.16, smooth(k));
      this.pump = mix(-strength, 1, smooth(k * 1.1));
      this.ahead = -0.012 * (1 - k);
      for (const s of SIDES) feet[s].heel = 1.15 * smooth((k - 0.35) / 0.65);
    }
    for (const [i, flight] of flights.entries()) {
      yield* this.fly(flight, i + 1 < last || yaw === undefined ? flight.yaw : near(flight.yaw, yaw), i + 1 < last ? -0.03 : 0);
      lands?.(flight.to);
      const next = flights[i + 1];
      if (next) yield* this.rebound(flight, next);
      else yield* this.settle(flight);
    }
    this.leaping = false;
    this.perked = 1;
  }

  /** Through the air, with nothing to hold on to. Its feet trail behind it, are pulled up, and reach out for the ground. */
  private *fly(flight: { from: Vector3; to: Vector3; up: number; long: number; speed: Vector3; after: number }, yaw: number, back: number): Script {
    const { root, feet } = this;
    const { from, to, up, long, speed, after } = flight;
    const [begin, turned, tip, floor] = [root.position.clone(), this.facing, this.tip, from.y];
    const touch = to.clone().addScaledVector(speed, -after);
    // Seen from its hips, because that is what they hang on.
    const hang = (at: Vector3, body: Vector3, high: number, face: number): Vector3 => at.clone().sub(body).setY(at.y - body.y - high).applyAxisAngle(Y, -face);
    const plan = SIDES.map((s) => ({ foot: feet[s], late: s === 'L' ? 0 : 0.035, out: hang(feet[s].ball, begin, this.high, turned), tuck: mirrored(REST.ball, s).setY(-0.128).setZ(0.050), down: hang(this.spot(to, yaw, s, back), touch, ON, yaw) }));
    const pace = min(1, speed.length() / 2);
    for (let t = 0; t < long; ) {
      t = min(long, t + (yield));
      const u = t / long;
      const hips = floor + OFF + up * t - (G * t * t) / 2;
      // Its place on the ground is under it, wherever that is.
      root.position.set(begin.x + speed.x * t, u < 0.5 ? floor : to.y, begin.z + speed.z * t);
      this.high = hips - root.position.y;
      this.facing = mix(turned, yaw, smooth(u * 1.15));
      this.tip = mix(tip, 0.06 - 0.08 * pace, smooth((u - 0.08) / 0.85));
      this.curl = u < 0.5 ? mix(-0.16, 0.12, smooth(u * 2)) : mix(0.12, 0.20, smooth(u * 2 - 1));
      this.pump = mix(1, 0.15, smooth(u * 1.1));
      for (const { foot, late, out, tuck, down } of plan) {
        const v = clamp(u * (1 + late) - late);
        const at = v < 0.44 ? out.clone().lerp(tuck, smooth(v / 0.44)) : tuck.clone().lerp(down, smooth((v - 0.44) / 0.56));
        foot.ball.copy(at.applyAxisAngle(Y, this.facing)).add(root.position).setY(at.y + hips);
        foot.heel = v < 0.44 ? mix(1.15, 0.72, smooth(v / 0.44)) : mix(0.72, -0.16, smooth((v - 0.44) / 0.5));
        foot.toe = foot.heel * smooth(v * 4) * 0.8 - 0.12 * smooth((v - 0.6) / 0.4);
      }
    }
    root.position.copy(touch).setY(to.y);
    this.facing = yaw;
    this.plant(to, yaw, back);
  }

  /** What it sinks in when it lands throws it up again. Its body never stops: it goes over its feet. */
  private *rebound(on: { to: Vector3; falls: number; speed: Vector3; yaw: number }, off: { up: number; speed: Vector3; yaw: number }): Script {
    const { root, feet } = this;
    const [begin, end] = [root.position.clone(), on.to.clone().addScaledVector(off.speed, STANCE * 0.45)];
    const [tip, pace] = [this.tip, min(1.4, off.speed.length())];
    for (let t = 0; t < STANCE; ) {
      t = min(STANCE, t + (yield));
      const k = t / STANCE;
      root.position.set(glide(begin.x, on.speed.x, end.x, off.speed.x, STANCE, k), on.to.y, glide(begin.z, on.speed.z, end.z, off.speed.z, STANCE, k));
      this.high = glide(ON, on.falls, OFF, off.up, STANCE, k);
      this.tip = mix(tip, 0.24 + 0.10 * pace, smooth(k));
      this.curl = mix(0.20, -0.16, smooth(k * k)) + 0.14 * sin(PI * k);
      this.pump = k < 0.4 ? mix(0.15, -0.55, smooth(k / 0.4)) : mix(-0.55, 1, smooth((k - 0.4) / 0.6));
      for (const s of SIDES) feet[s].heel = 1.15 * smooth((k - 0.45) / 0.55);
    }
  }

  /** It comes to rest: its legs give, its back rounds, and then it stands up again. */
  private *settle({ to, falls, speed }: { to: Vector3; falls: number; speed: Vector3 }): Script {
    const { root } = this;
    const begin = root.position.clone();
    const [tip, deep] = [this.tip, clamp(0.165 + falls * 0.022, LOW, 0.16)];
    const long = clamp((2 * (ON - deep)) / max(0.5, -falls), 0.08, 0.2);
    for (let t = 0; t < long; ) {
      t = min(long, t + (yield));
      const k = t / long;
      this.high = glide(ON, falls, deep, 0, long, k);
      root.position.set(glide(begin.x, speed.x, to.x, 0, long, k), to.y, glide(begin.z, speed.z, to.z, 0, long, k));
      this.tip = mix(tip, 0.30, smooth(k));
      this.curl = mix(0.20, 0.34, smooth(k));
      this.pump = mix(0.15, -0.35, smooth(k));
    }
    this.perked = 1;
    const [low, lean, round] = [this.high, this.tip, this.curl];
    // A little too far, and back.
    yield* over(0.36, (t) => {
      const rise = 1 - exp(-5.2 * t) * cos(5.4 * t);
      this.high = mix(low, REST.hips.y, rise);
      this.tip = mix(lean, 0, smooth(t * 1.2));
      this.curl = mix(round, 0, smooth(t));
      this.pump = mix(-0.35, 0, smooth(t));
    }, curves.even);
    [this.high, this.tip, this.curl, this.pump, this.ahead] = [REST.hips.y, 0, 0, 0, 0];
  }

  /** Turns round where it stands, with a small hop: nobody can turn on feet that stay where they are. */
  *pivot(yaw: number): Script {
    this.leaping = true;
    const { root, feet } = this;
    const turned = this.facing;
    const goal = turned + atan2(sin(yaw - turned), cos(yaw - turned));
    const [at, up] = [root.position.clone(), 0.75];
    yield* over(0.09, (t) => { this.high = mix(REST.hips.y, 0.158, t); this.tip = 0.16 * t; this.pump = -0.3 * t; });
    yield* over(0.06, (t) => { this.high = mix(0.158, 0.206, t); for (const s of SIDES) feet[s].heel = 0.6 * t; });
    const long = (2 * up) / G;
    yield* over(long, (t) => {
      this.high = 0.206 + up * t * long - (G * (t * long) ** 2) / 2;
      this.facing = mix(turned, goal, smooth(t));
      for (const s of SIDES) { feet[s].ball.copy(this.spot(at, this.facing, s)); feet[s].ball.y += 0.055 * sin(PI * t); feet[s].heel = 0.6 * (1 - t); feet[s].toe = 0.3 * sin(PI * t); }
    }, curves.even);
    this.facing = goal;
    this.plant(at, goal);
    yield* over(0.16, (t) => { this.high = mix(0.206, REST.hips.y, t) - 0.034 * sin(PI * t); this.tip = 0.16 * (1 - t); this.pump = -0.3 * (1 - t); });
    [this.high, this.tip, this.pump] = [REST.hips.y, 0, 0];
    this.leaping = false;
  }

  /** As many leaps as it takes, along some places. */
  *travel(points: readonly Vector3[], stride = 1.15, how: Leaps = {}): Script {
    const places: Vector3[] = [];
    let from = this.root.position.clone();
    for (const goal of points) {
      const many = max(1, Math.round(hypot(goal.x - from.x, goal.z - from.z) / stride));
      for (let i = 1; i <= many; i += 1) places.push(from.clone().lerp(goal, i / many).setY(i === many ? goal.y : goal.y === from.y ? goal.y : from.y));
      from = goal;
    }
    yield* this.leap(places, how);
  }

  *wave(side: Side = 'L', seconds = 1.5): Script {
    this.arms[side].goal = 1;
    yield* wait(0.28);
    yield* over(seconds, (t) => (this.wag = sin(t * PI * 2 * seconds * 2.1) * min(1, t * 6, (1 - t) * 6)), curves.even);
    this.wag = 0;
    this.arms[side].goal = 0;
    yield* wait(0.22);
  }

  /** Stands on its toes to see better. */
  *peer(seconds = 0.9): Script {
    this.sunk = -0.026;
    this.perked = 1.12;
    yield* wait(seconds);
    this.sunk = 0;
    this.perked = 1;
  }

  /** It smells something nice. */
  smell(seconds: number): void {
    this.sniffs = seconds;
  }

  // --- every picture ----------------------------------------------------------------------------------

  private set(name: string, turn: Quaternion): void {
    const joint = this.joints.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }

  update(dt: number, time: number): void {
    const { root } = this;
    this.sink = pull(this.sink, this.sunk, 24, 0.42, dt);
    this.perk = ease(this.perk, this.perked, 9, dt);
    root.rotation.set(0, this.facing, 0);
    const now = root.position.clone().add(new Vector3(0, this.high + 0.25, 0));
    const speed = now.clone().sub(this.was).divideScalar(max(dt, 1e-4)).clampLength(0, 8);
    this.was.copy(now);
    this.push.copy(speed).sub(this.speed).multiplyScalar(0.016 / max(dt, 1 / 120)).clampLength(0, 1).applyAxisAngle(Y, -this.facing);
    this.speed.copy(speed);
    // Wind comes in puffs, and everything loose flaps in it. It pulls where a push would leave things behind.
    const puff = this.gust.length();
    if (puff > 0.01) this.push.addScaledVector(o1.copy(this.gust).applyAxisAngle(Y, -this.facing), -(0.75 + 0.35 * sin(time * 17) + 0.25 * sin(time * 29.3 + 1)));
    this.trunk(dt, time);
    this.legs();
    this.head(dt, time);
    this.limbs(dt, time);
    this.grasp(dt);
    this.soft(dt, time);
    this.face(dt, time);
  }

  /** Where its hips are, seen from the place it stands on, and how they are turned. */
  private readonly middle = new Vector3();
  private readonly turned = new Quaternion();
  /** How far everything up to its neck is tipped forwards. */
  private bent = 0;

  private trunk(dt: number, time: number): void {
    const hips = this.joints.get('hips');
    if (!hips) return;
    const down = this.leaping ? 0 : this.sink.at;
    const [breath, idle] = [sin(time * 3.1) * 0.006, this.leaping ? 0 : 1];
    // While it only stands, its weight goes slowly from one foot to the other.
    const sway = sin(time * 0.53) * 0.006 * idle;
    const tip = this.tip + down * 2.2 + 0.012 * sin(time * 0.8) * idle;
    this.middle.set(sway, this.high - down + breath * 0.25, REST.hips.z + this.ahead - down * 0.15);
    hips.bone.position.copy(hips.home).add(this.middle).sub(REST.hips);
    this.set('hips', this.turned.setFromAxisAngle(X, tip).multiply(p.setFromAxisAngle(Z, -sway * 3)));
    const chest = this.curl - tip * 0.22 + down * 1.4;
    const neck = -tip * 0.38 - this.curl * 0.55 - down * 1.6;
    this.set('chest', q.setFromAxisAngle(X, chest).multiply(p.setFromAxisAngle(Z, sway * 4)));
    this.joints.get('chest')?.bone.scale.set(1 + breath, 1 + breath * 0.4, 1 + breath * 1.6);
    this.set('neck', q.setFromAxisAngle(X, neck));
    this.bent = tip + chest + neck;
    void dt;
  }

  /** Its feet are where they are. Its knees bend as much as that needs, and if that is not enough, its heels come up. */
  private legs(): void {
    const { root, middle, turned } = this;
    const reach = (THIGH + SHIN) * 0.992;
    for (const s of SIDES) {
      const foot = this.feet[s];
      const [hip0, knee0, ankle0, ball0] = [mirrored(REST.hip, s), mirrored(REST.knee, s), mirrored(REST.ankle, s), mirrored(REST.ball, s)];
      const hip = hip0.clone().sub(REST.hips).applyQuaternion(turned).add(middle);
      const ball = foot.ball.clone().sub(root.position).applyAxisAngle(Y, -this.facing);
      const sole = ankle0.clone().sub(ball0);
      let heel = foot.heel;
      const ankle = sole.clone().applyAxisAngle(X, heel).add(ball);
      while (ankle.distanceTo(hip) > reach && heel < 1.4) { heel += 0.03; ankle.copy(sole).applyAxisAngle(X, heel).add(ball); }
      const line = ankle.clone().sub(hip);
      const far = clamp(line.length(), Math.abs(THIGH - SHIN) + 0.004, reach);
      line.normalize();
      ankle.copy(hip).addScaledVector(line, far);
      // Its knees point forwards, and a little out.
      const along = (THIGH * THIGH - SHIN * SHIN + far * far) / (2 * far);
      const pole = new Vector3(s === 'L' ? 0.20 : -0.20, 0.25, 1).applyQuaternion(turned);
      pole.addScaledVector(line, -pole.dot(line)).normalize();
      const knee = hip.clone().addScaledVector(line, along).addScaledVector(pole, sqrt(max(0, THIGH * THIGH - along * along)));
      const [thigh, shin, flat, toes] = [new Quaternion().setFromUnitVectors(knee0.clone().sub(hip0).normalize(), knee.clone().sub(hip).normalize()), new Quaternion().setFromUnitVectors(ankle0.clone().sub(knee0).normalize(), ankle.clone().sub(knee).normalize()), new Quaternion().setFromAxisAngle(X, heel), new Quaternion().setFromAxisAngle(X, foot.toe)];
      this.set(`leg${s}`, turned.clone().invert().multiply(thigh));
      this.set(`shin${s}`, thigh.clone().invert().multiply(shin));
      this.set(`foot${s}`, shin.clone().invert().multiply(flat));
      this.set(`toes${s}`, flat.clone().invert().multiply(toes));
    }
  }

  private head(dt: number, time: number): void {
    const { look } = this;
    const eye = this.joints.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.root.position;
    const to = look.goal.clone().sub(eye);
    const yaw = atan2(sin(atan2(to.x, to.z) - this.facing), cos(atan2(to.x, to.z) - this.facing));
    const pitch = -atan2(to.y, hypot(to.x, to.z));
    look.yaw = pull(look.yaw, clamp(yaw, -1.25, 1.25) * 0.86, 12, 0.75, dt);
    look.pitch = pull(look.pitch, clamp(pitch, -0.75, 0.5) * 0.85, 12, 0.75, dt);
    look.eyes[0] = ease(look.eyes[0], clamp(yaw - look.yaw.at, -0.35, 0.35), 26, dt);
    look.eyes[1] = ease(look.eyes[1], clamp(pitch - look.pitch.at, -0.3, 0.3), 26, dt);
    this.set('head', q.setFromAxisAngle(Y, look.yaw.at).multiply(p.setFromAxisAngle(X, look.pitch.at - this.bent)).multiply(o.setFromAxisAngle(Z, 0.07 * sin(time * 0.43))));
    for (const s of SIDES) this.set(`eye${s}`, q.setFromAxisAngle(Y, look.eyes[0]).multiply(p.setFromAxisAngle(X, look.eyes[1])));
  }

  private limbs(dt: number, time: number): void {
    const { pump } = this;
    for (const s of SIDES) {
      const sign = s === 'L' ? 1 : -1;
      const arm = this.arms[s];
      const holds = s === 'R' && this.carries;
      arm.up = pull(arm.up, arm.goal, 11, 0.55, dt);
      const up = arm.up.at;
      const idle = 0.05 * sin(time * 1.3 + sign);
      // They swing back when it gathers itself, and pull it up when it leaves the ground. What is heavy swings less.
      const swing = pump * (holds ? 0.45 : 1) * (1 - up);
      this.set(`arm${s}`, q.setFromAxisAngle(Z, (up * 1.95 + idle * 0.4 + (holds ? 0.10 : 0) + Math.abs(swing) * 0.22) * sign).multiply(p.setFromAxisAngle(X, -up * 0.10 - swing * 1.15 + (holds ? 0.55 : 0) - this.tip * 0.3)));
      this.set(`fore${s}`, q.setFromAxisAngle(Z, (up * -0.10 + this.wag * up * 0.45) * sign).multiply(p.setFromAxisAngle(X, up * 0.55 + idle - max(0, swing) * 0.55 + (holds ? 0.75 : 0))));
      this.set(`hand${s}`, q.setFromAxisAngle(Z, (up * 0.1 + this.wag * up * 0.55) * sign).multiply(p.setFromAxisAngle(X, up * -0.3 + (holds ? 0.35 : 0))));
    }
    this.set('tail', q.setFromAxisAngle(X, -0.4 * (this.leaping ? 1 : 0) + 0.10 * sin(time * 2.1)).multiply(p.setFromAxisAngle(Y, 0.16 * sin(time * 9) * exp(-((time % 3.7) * 2.4)))));
  }

  private grasp(dt: number): void {
    this.holding = ease(this.holding, this.held ? 1 : 0, 14, dt);
    if (!this.held || this.holding < 0.02) return;
    this.root.updateWorldMatrix(true, true);
    for (const s of SIDES) {
      // A paw that waves lets go.
      const share = this.holding * clamp(1 - this.arms[s].up.at * 1.6);
      const [upper, fore, hand] = ['arm', 'fore', 'hand'].map((k) => this.joints.get(k + s)?.bone);
      if (!upper || !fore || !hand || share < 0.02) continue;
      const { at, way } = this.held(s);
      reach(upper, fore, hand, at, new Vector3(s === 'L' ? 0.8 : -0.8, -0.7, -0.4).applyAxisAngle(Y, this.facing), share);
      faceAs(hand, way, share);
    }
  }

  /** Its ears, its scarf, and what it carries: nothing pushes them but what they hang on. */
  private soft(dt: number, time: number): void {
    const { push, perk, flick } = this;
    if (flick.left <= 0 && random() < dt * 0.35) this.flick = { side: random() < 0.5 ? 'L' : 'R', left: 0.22 };
    this.flick.left -= dt;
    for (const s of SIDES) {
      const sign = s === 'L' ? 1 : -1;
      const ear = this.ears[s];
      const kick = this.flick.side === s && this.flick.left > 0 ? 0.35 : 0;
      ear.x = pull(ear.x, -push.z * 1.0 + push.y * 0.5 - (1 - perk) * 0.75 - kick + 0.02 * sin(time * 0.9 + sign), 13, 0.24, dt);
      ear.z = pull(ear.z, push.x * 0.8 + (0.05 + 0.10 * (1 - perk)) * -sign, 13, 0.24, dt);
      const [x, z] = [clamp(ear.x.at, -1.3, 0.8), clamp(ear.z.at, -0.6, 0.6)];
      this.set(`ear${s}0`, q.setFromAxisAngle(X, x * 0.55).multiply(p.setFromAxisAngle(Z, z * 0.6)));
      this.set(`ear${s}1`, q.setFromAxisAngle(X, x * 0.45 + ear.x.speed * 0.012).multiply(p.setFromAxisAngle(Z, z * 0.5)));
      this.set(`ear${s}2`, q.setFromAxisAngle(X, x * 0.45 + ear.x.speed * 0.024).multiply(p.setFromAxisAngle(Z, z * 0.5)));
    }
    const tilt = this.tip + this.curl + this.sink.at * 4;
    for (const k of ['A', 'B'] as const) {
      const end = this.ends[k];
      end.x = pull(end.x, -push.z * 0.9 - push.y * 0.35 - tilt * 0.8, 9.5, 0.2, dt);
      end.z = pull(end.z, push.x * 0.9 + 0.03 * sin(time * 1.1 + (k === 'A' ? 0 : 2)), 8.6, 0.2, dt);
      // They cannot go through its chest.
      const x = clamp(end.x.at, -1.1, 0.10);
      this.set(`scarf${k}0`, q.setFromAxisAngle(X, x * 0.7).multiply(p.setFromAxisAngle(Z, clamp(end.z.at, -0.5, 0.5))));
      this.set(`scarf${k}1`, q.setFromAxisAngle(X, clamp(end.x.at * 0.6 - end.x.speed * 0.02, -0.7, 0.12)).multiply(p.setFromAxisAngle(Z, clamp(end.z.at * 0.8, -0.4, 0.4))));
    }
    this.coat?.push.set(-push.x * 0.012, -push.y * 0.010 - 0.0016, -push.z * 0.012);
    const paw = this.joints.get('handR')?.bone;
    if (!paw || !this.carries) return;
    // It hangs from its handle, straight down, and swings.
    this.swing.x = pull(this.swing.x, push.z * 0.9, 8, 0.12, dt);
    this.swing.z = pull(this.swing.z, -push.x * 0.9, 8, 0.12, dt);
    paw.getWorldPosition(this.load.position);
    this.root.worldToLocal(this.load.position).add(new Vector3(-0.040, -0.008, 0.004));
    this.load.rotation.set(clamp(this.swing.x.at, -0.5, 0.5), 0, clamp(this.swing.z.at, -0.4, 0.4));
  }

  private face(dt: number, time: number): void {
    const { feel, mood } = this;
    this.blink -= dt;
    if (this.blink < -0.13) this.blink = random() < 0.15 ? 0.12 : 1.8 + random() * 3.6;
    const shut = this.blink < 0 ? sin((-this.blink / 0.13) * PI) ** 0.7 : 0;
    for (const k of ['smile', 'open', 'wide'] as const) feel[k] = ease(feel[k], mood[k], 10, dt);
    // A rabbit's nose goes up and down several times a second, and rests now and then.
    this.sniffs -= dt;
    const busy = this.sniffs > 0 ? 1 : clamp(sin(time * 0.7) * 3 + 1.2);
    this.sniff = ease(this.sniff, busy * (0.5 + 0.5 * sin(time * 27)), 40, dt);
    const lid = clamp(0.04 + feel.smile * 0.10 - feel.wide * 0.25 + this.look.eyes[1] * 0.4, -0.2, 0.4);
    for (const s of SIDES) {
      this.set(`upper${s}`, q.setFromAxisAngle(X, lid + shut * (1.0 - lid)));
      this.set(`lower${s}`, q.setFromAxisAngle(X, -(feel.smile * 0.10 + shut * 0.34)));
    }
    const jaw = feel.open;
    const ways: Record<string, number> = { shut: clamp(1 - jaw * 1.1), open: jaw, smile: feel.smile, sniff: this.sniff };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) {
      if (names && much) for (const [k, value] of Object.entries(ways)) { const i = names[k]; if (i !== undefined) much[i] = value; }
    }
  }
}
