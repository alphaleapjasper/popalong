import { Bone, CatmullRomCurve3, Color, Group, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Quaternion, SkinnedMesh, TubeGeometry, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { Coat, type Pelt } from './Coat';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, floor, hypot, max, min, random, sign, sin, sqrt } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const smooth = (t: number): number => { const k = clamp(t); return k * k * (3 - 2 * k); };
const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));

type Side = 'L' | 'R';
type End = 'fore' | 'hind';
type Leg = `${End}${Side}`;
const SIDES = ['L', 'R'] as const;
const LEGS: readonly Leg[] = ['foreL', 'foreR', 'hindL', 'hindR'];
/** What the joints of its left legs are called, from the body to the paw. Its front paw hangs on its wrist, and its hind paw on its hock. */
const NAMES = { fore: ['arm', 'fore', 'wrist'], hind: ['leg', 'shin', 'hock', 'paw'] } as const;
/** Seconds of a step that a paw is on the ground, as a part of the whole step: when it trots, and when it races. */
const DUTY = { trot: 0.52, race: 0.30 };
/** When each paw begins its step. It trots on two paws that are across from each other, and races from its hind paws to its front ones. */
const BEATS: Record<'trot' | 'race', Record<Leg, number>> = { trot: { foreL: 0, hindR: 0.02, foreR: 0.5, hindL: 0.52 }, race: { hindL: 0, hindR: 0.10, foreR: 0.46, foreL: 0.58 } };

interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3; readonly at: Vector3 }
/** A paw: where it is on the ground, how high it is, and how far it is rolled over its toes. */
interface Paw { readonly at: Vector3; up: number; roll: number }

export interface Trip {
  readonly stops?: boolean;
  readonly starts?: boolean;
  /** Called whenever a front paw touches the ground. */
  readonly step?: (at: Vector3) => void;
}

/** What makes one small animal on four legs different from another. */
export interface Kind {
  /** What its skin is called in the model, and the coat on it. */
  readonly skin: string;
  readonly pelt: Pelt;
  /** How large it is beside the puppy, how large its head is beside the one in the model, and how close together it puts its paws. */
  readonly size: number;
  readonly head: number;
  /** How long its neck is beside the one in the model. */
  readonly neck: number;
  /** Ears that stand up do not swing. */
  readonly pricked: boolean;
  /** How fast its tail goes, how far it swings, and how high it is held. */
  readonly tail: { readonly quick: number; readonly wide: number; readonly high: number };
  /** If it races in a way of its own: how long a paw is on the ground, when each begins, and how high it goes, how far it tips, and how round its back gets. */
  readonly race?: { readonly duty: number; readonly beats: Record<Leg, number>; readonly high: number; readonly tip: number; readonly curl: number };
  /** How far its ears lie back when it is fast. */
  readonly sweep?: number;
  /** How far to the side its eyes look: its lids turn round the same way. */
  readonly gaze?: number;
  /** How far its lower jaw turns when its mouth is open. */
  readonly jaw?: number;
}
// Short and smooth: its hairs lie down.
const DOG: Kind = { skin: 'puppy', pelt: { apart: 0.0015, layers: 9, stands: 0.34, lies: 1.35, soft: 0.35, deep: 0.68 }, size: 1, head: 1, neck: 1, pricked: false, tail: { quick: 1, wide: 1, high: 0 } };

/**
 * A young Dalmatian. Its paws stay where they are put, whatever its body does over them. It trots, races, turns, sits, bows when it wants to play,
 * and shakes itself when it is wet. Its ears and its tail follow a moment later, and the tail says how it feels.
 */
export class Puppy {
  readonly root = new Group();
  protected readonly joints = new Map<string, Joint>();
  private readonly faces: Mesh[] = [];
  private readonly coat: Coat | null = null;
  protected readonly paws: Record<Leg, Paw>;
  protected facing = 0;
  /** Its body, away from how it stands: how high, how far ahead, tipped forwards, leaning to its left, and how round its back is. */
  protected readonly pose = { high: 0, ahead: 0, tip: 0, lean: 0, curl: 0, bend: 0, aside: 0 };
  protected readonly look = { goal: new Vector3(0, 0.6, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, roll: still(0) as Spring, tilt: 0, eyes: [0, 0] as [number, number], share: 1 };
  private readonly ears: Record<Side, { x: Spring; z: Spring }> = { L: { x: still(0), z: still(0) }, R: { x: still(0), z: still(0) } };
  private readonly tail = { wag: 0.5, goal: 0.5, up: 0, lift: 0 };
  protected readonly mood = { smile: 0.3, open: 0, wide: 0, cross: 0 };
  private readonly feel = { smile: 0.3, open: 0, wide: 0, cross: 0 };
  private panting = 0;
  private barks = 0;
  private blink = 1.2;
  private twist = 0;
  private flap = 0;
  private phase = 0;
  private was = new Vector3();
  private speed = new Vector3();
  private readonly push = new Vector3();

  /** How close together its paws are: 1 is as it stands, and less than that on something narrow. */
  narrow = 1;
  /** 1 is fast asleep: its eyes are shut, it breathes slowly, and its ears hang. */
  protected sleep = 0;
  private readonly lashes: Mesh[] = [];
  /** How far it shuts its eyes because it laughs, or roars. */
  protected squint = 0;

  constructor({ scene }: GLTF, protected readonly kind: Kind = DOG) {
    this.root.add(scene);
    this.root.updateMatrixWorld(true);
    let skin: SkinnedMesh | null = null;
    scene.traverse((part) => {
      if (part instanceof Bone) this.joints.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone(), at: this.root.worldToLocal(part.getWorldPosition(new Vector3())) });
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
      if (name === kind.skin && part instanceof SkinnedMesh) skin = part;
      tame(from, 2.4);
    });
    if (skin) {
      this.coat = new Coat(skin, kind.pelt);
      (skin as SkinnedMesh).parent?.add(this.coat.mesh);
    }
    this.paws = Object.fromEntries(LEGS.map((k) => [k, { at: new Vector3(), up: 0, roll: 0 }])) as Record<Leg, Paw>;
    const head = this.joints.get('head')?.bone;
    head?.scale.setScalar(kind.head);
    head?.position.multiplyScalar(kind.neck);
    this.stand(0, 0, 0, 0);
  }

  /** Its lids get the colour of its face, and where they meet when they are shut there is a dark line. */
  protected lidded(colour: readonly [number, number, number], eye: Vector3, ball: number, gaze: number): void {
    this.root.traverse((part) => { const { material } = part as Mesh; if (material instanceof MeshStandardMaterial && material.name.startsWith('lid')) material.color.setRGB(...(colour as [number, number, number])); });
    const head = this.joints.get('head');
    if (!head) return;
    const dark = new MeshStandardMaterial({ color: new Color(0.020, 0.010, 0.006), roughness: 0.8 });
    for (const side of [1, -1]) {
      const at = Array.from({ length: 13 }, (_, i) => { const u = (i - 6) / 6; const [a, e] = [gaze + u * 1.02, -0.30 - 0.34 * (1 - u * u)]; return new Vector3(side * (eye.x + ball * sin(a) * cos(e)), eye.y + ball * sin(e), eye.z + ball * cos(a) * cos(e)).sub(head.at).applyQuaternion(new Quaternion().copy(head.rest).invert()); });
      const line = new Mesh(new TubeGeometry(new CatmullRomCurve3(at), 24, ball * 0.056, 6), dark);
      line.visible = false;
      this.lashes.push(line);
      head.bone.add(line);
    }
  }

  private rest(name: string): Vector3 {
    return this.joints.get(name)?.at ?? new Vector3();
  }

  get isAsleep(): boolean { return this.sleep > 0.5; }
  /** Its eyes shut, open again for a moment, and shut for good. */
  *dozes(seconds = 1.6): Script { const from = this.sleep; yield* over(seconds, (t) => { this.sleep = max(from, smooth(t * 1.6) - 0.7 * sin(PI * clamp((t - 0.35) / 0.4)) ** 2); }, curves.even); this.sleep = 1; }
  /** So tired! */
  *yawns(seconds = 1.4): Script {
    const { tip } = this.pose;
    yield* over(seconds, (t) => { const k = sin(PI * t ** 0.8); this.mood.open = 1.1 * k; this.squint = 0.95 * k; this.pose.tip = tip - 0.10 * k; this.look.tilt = 0.4 * k * sin(t * 7); }, curves.even);
    this.mood.open = this.squint = this.look.tilt = 0;
    this.pose.tip = tip;
  }
  /** One eye opens, looks, and shuts again. */
  *stirs(): Script { yield* over(1.3, (t) => { const k = sin(PI * t); this.sleep = 1 - 0.6 * k ** 3; this.look.tilt = 0.3 * k; }, curves.even); this.sleep = 1; this.look.tilt = 0; }
  /** Where one of its paws belongs when it stands somewhere. */
  protected spot(at: Vector3, yaw: number, leg: Leg): Vector3 {
    const side = leg.slice(-1) as Side;
    const home = this.rest(leg.startsWith('fore') ? `wrist${side}` : `hock${side}`).clone().setY(0);
    if (leg.startsWith('hind')) home.z = this.rest(`paw${side}`).z;
    home.x *= this.narrow;
    return home.applyAxisAngle(Y, yaw).add(at);
  }

  stand(x: number, y: number, z: number, yaw: number): void {
    this.root.position.set(x, y, z);
    this.facing = yaw;
    Object.assign(this.pose, { high: 0, ahead: 0, tip: 0, lean: 0, curl: 0, bend: 0, aside: 0 });
    for (const k of LEGS) Object.assign(this.paws[k], { up: 0, roll: 0 }).at.copy(this.spot(this.root.position, yaw, k));
    this.was.copy(this.root.position);
  }

  get place(): Vector3 { return this.root.position; }
  /** Whatever it stands on moves, and it goes along. */
  carry(to: Vector3): void {
    const by = to.clone().sub(this.root.position);
    this.root.position.copy(to);
    for (const k of LEGS) this.paws[k].at.add(by);
  }
  get way(): number { return this.facing; }
  watch(at: Vector3): void { this.look.goal.copy(at); }
  /** 0 lies still, and 1 shakes the whole dog. */
  wag(much: number, up = 0): void { this.tail.goal = much; this.tail.up = up; }
  pant(much: number): void { this.panting = much; }
  /** It holds its head to one side when it wonders about something. */
  tilt(much: number): void { this.look.tilt = much; }
  show(mood: Partial<{ smile: number; open: number; wide: number; cross: number }>): void { Object.assign(this.mood, mood); }
  /** Where a paw is, for the shadow under it. */
  sole(leg: Leg): { at: Vector3; up: number } { return { at: this.paws[leg].at, up: this.paws[leg].up }; }

  // --- what it does -----------------------------------------------------------------------------------

  /** Along some places, as fast as it is told to: below 1.9 metres a second it trots, and above that it races. */
  *go(points: readonly Vector3[], speed = 1.3, { stops = true, starts = true, step }: Trip = {}): Script {
    const { root, pose, paws } = this;
    const line = new CatmullRomCurve3([root.position.clone(), ...points.map((at) => at.clone())], false, 'centripetal');
    const total = line.getLength();
    const gait = speed > 1.9 ? 'race' : 'trot';
    const own = gait === 'race' ? this.kind.race : undefined;
    const [duty, beats] = [own?.duty ?? DUTY[gait], own?.beats ?? BEATS[gait]];
    // Longer steps when it is faster. The whole way is a round number of them.
    const stride = total / max(1, Math.round(total / ((gait === 'race' ? 0.46 + speed * 0.13 : 0.24 + speed * 0.17) * this.kind.size)));
    const on = (s: number): { at: Vector3; yaw: number } => { const u = clamp(s / total); const way = line.getTangentAt(u); return { at: line.getPointAt(u), yaw: atan2(way.x, way.z) }; };
    const first = on(0).yaw;
    if (Math.abs(near(this.facing, first) - this.facing) > 0.5) yield* this.turn(first);
    const [begin, base] = [LEGS.map((k) => ({ at: paws[k].at.clone(), up: paws[k].up })), { ...pose }];
    const rounds = new Map<Leg, number>();
    const faced = this.facing;
    // It gets going within its own length, and stops within one and a half.
    const pace = (s: number): number => speed * min(starts ? sqrt(clamp(0.05 + s / 0.45)) : 1, stops ? sqrt(clamp((total - s) / 0.75 + 0.02)) : 1);
    let [s, t] = [0, 0];
    while (s < total - 0.004) {
      const dt = yield;
      t += dt;
      const fast = pace(s);
      s = min(total, s + fast * dt);
      const { at, yaw } = on(s);
      const awake = starts ? smooth(t / 0.16) : 1;
      const lively = min(1, fast / speed) * awake;
      root.position.copy(at);
      const before = this.facing;
      this.facing = near(before, mix(faced, near(faced, yaw), awake));
      const curve = clamp((near(yaw, on(s + 0.35).yaw) - yaw) * 1.4, -0.6, 0.6);
      pose.bend = ease(pose.bend, curve, 9, dt);
      const beat = s / stride;
      for (const [i, k] of LEGS.entries()) {
        const mine = beat - beats[k] + 1;
        const n = floor(mine);
        const f = mine - n;
        // A paw is put down where it will be right under it when it has come half way over it.
        const put = (m: number): Vector3 => { const half = (m - 1 + beats[k] + duty / 2) * stride; const { at: under, yaw: way } = on(half); return this.spot(under, way, k); };
        const paw = paws[k];
        const v = clamp((f - duty) / (1 - duty));
        if (f < duty) paw.at.copy(put(n));
        else paw.at.copy(put(n)).lerp(put(n + 1), smooth(v));
        paw.up = (gait === 'race' ? 0.075 : 0.042) * sin(PI * v) ** 0.8 * lively;
        paw.roll = f < duty ? 0.75 * smooth((f / duty - 0.6) / 0.4) * lively : mix(0.95, -0.25, smooth(v * 1.15)) * lively;
        const from = begin[i];
        if (awake < 1 && from) { paw.at.lerpVectors(from.at, paw.at.clone(), awake); paw.up = mix(from.up, paw.up, awake); }
        if (k.startsWith('fore') && rounds.has(k) && rounds.get(k) !== n) step?.(paw.at);
        rounds.set(k, n);
      }
      const c = beat * PI * 2;
      if (gait === 'race') {
        // Its hind paws throw it forwards and stretch it, its front paws catch it, and its back rounds to bring the hind ones along.
        pose.high = mix(base.high, 0.014 + 0.030 * (own?.high ?? 1) * sin(c - 1.4), lively);
        pose.tip = mix(base.tip, 0.13 * (own?.tip ?? 1) * sin(c + 0.5), lively);
        pose.curl = mix(base.curl, -0.04 + 0.30 * (own?.curl ?? 1) * cos(c - 0.2), lively);
      } else {
        pose.high = mix(base.high, -0.004 + 0.010 * sin(c * 2 - 0.4), lively);
        pose.tip = mix(base.tip, 0.016 * sin(c * 2), lively);
        pose.curl = mix(base.curl, 0, lively);
        pose.aside = 0.004 * sin(c) * lively;
      }
      pose.lean = ease(pose.lean, -curve * 0.35 * min(1.4, fast / 1.6), 8, dt);
    }
    if (stops) yield* this.gather();
  }

  private down(): void {
    for (const k of LEGS) Object.assign(this.paws[k], { up: 0, roll: 0 });
  }

  /** All four paws under it again, one after the other. */
  private *gather(): Script {
    const { pose, paws } = this;
    const from = { ...pose };
    const begin = LEGS.map((k) => ({ at: paws[k].at.clone(), up: paws[k].up, roll: paws[k].roll }));
    yield* over(0.26, (t) => {
      for (const [i, k] of LEGS.entries()) {
        const [paw, was] = [paws[k], begin[i]!];
        const v = clamp(t * 1.5 - (i % 2 ? 0.5 : 0));
        const home = this.spot(this.root.position, this.facing, k);
        const far = min(1, was.at.distanceTo(home) / 0.03);
        paw.at.lerpVectors(was.at, home, smooth(v));
        [paw.up, paw.roll] = [was.up * (1 - v) + 0.020 * sin(PI * v) * far, was.roll * (1 - v)];
      }
      const k = smooth(t);
      for (const name of ['high', 'tip', 'curl', 'lean', 'bend', 'aside', 'ahead'] as const) pose[name] = from[name] * (1 - k);
      pose.high -= 0.022 * sin(PI * t);
    }, curves.even);
    this.down();
  }

  /** Turns round with small steps: its front goes first, and its back follows. */
  *turn(yaw: number): Script {
    const { root, pose, paws } = this;
    const [from, to] = [this.facing, near(this.facing, yaw)];
    const far = to - from;
    const many = max(1, Math.ceil(Math.abs(far) / 0.75));
    for (let i = 0; i < many; i += 1) {
      const [a, b] = [from + (far * i) / many, from + (far * (i + 1)) / many];
      const begin = LEGS.map((k) => paws[k].at.clone());
      yield* over(0.30, (t) => {
        this.facing = mix(a, b, t);
        pose.bend = sign(far) * min(0.5, Math.abs(far)) * 0.7 * (i + 1 < many ? 1 : 1 - t) * (i ? 1 : min(1, t * 3));
        pose.high = -0.010 * sin(PI * t);
        for (const [j, k] of LEGS.entries()) {
          const late = { foreL: far > 0 ? 0 : 0.22, foreR: far > 0 ? 0.22 : 0, hindL: far > 0 ? 0.42 : 0.52, hindR: far > 0 ? 0.52 : 0.42 }[k];
          const v = clamp((t - late) / 0.48);
          paws[k].at.lerpVectors(begin[j]!, this.spot(root.position, b, k), smooth(v));
          paws[k].up = 0.034 * sin(PI * v);
          paws[k].roll = 0.5 * sin(PI * v);
        }
      }, curves.even);
    }
    this.facing = to;
    pose.bend = 0;
    this.down();
  }

  protected *into(seconds: number, goal: Partial<Record<keyof Puppy['pose'], number>>, feet: Partial<Record<End, number>> = {}, curve = curves.smooth): Script {
    const { pose, paws } = this;
    const from = { ...pose };
    const begin = LEGS.map((k) => paws[k].at.clone());
    yield* over(seconds, (t) => {
      for (const [name, value] of Object.entries(goal) as [keyof Puppy['pose'], number][]) pose[name] = mix(from[name], value, t);
      for (const [i, k] of LEGS.entries()) {
        const ahead = feet[k.slice(0, 4) as End];
        if (ahead === undefined) continue;
        const v = clamp(t * 1.4 - (k.endsWith('R') ? 0.4 : 0));
        paws[k].at.lerpVectors(begin[i]!, this.spot(this.root.position, this.facing, k).add(new Vector3(0, 0, ahead).applyAxisAngle(Y, this.facing)), smooth(v));
        paws[k].up = 0.012 * sin(PI * v);
      }
    }, curve);
  }

  *sit(): Script { const { size } = this.kind; yield* this.into(0.42, { high: -0.084 * size, ahead: -0.020 * size, tip: -0.74, curl: 0.10 }, { hind: 0.075 * size, fore: -0.035 * size }); }
  *rise(): Script { yield* this.into(0.36, { high: 0, ahead: 0, tip: 0, curl: 0 }, { hind: 0, fore: 0 }); }

  /** Its elbows on the ground and its tail in the air: who wants to play? */
  *bow(seconds = 0.9): Script {
    const { size } = this.kind;
    this.wag(1, 0.5);
    yield* this.into(0.24, { high: -0.012 * size, ahead: -0.045 * size, tip: 0.46, curl: -0.16 }, { fore: 0.060 * size }, curves.out);
    yield* wait(seconds);
    yield* this.into(0.24, { high: 0, ahead: 0, tip: 0, curl: 0 }, { fore: 0 });
  }

  /** Both front paws leave the ground, and so does the rest of it for a moment. */
  *hop(high = 0.14, yaw = this.facing): Script {
    const { root, pose, paws } = this;
    const [from, to, floorY] = [this.facing, near(this.facing, yaw), root.position.y];
    yield* over(0.13, (t) => { pose.high = -0.045 * t; pose.tip = -0.05 * t; pose.curl = 0.12 * t; });
    const up = sqrt(2 * 9.81 * high);
    const long = (2 * up) / 9.81;
    yield* over(long, (t) => {
      const rise = up * t * long - (9.81 * (t * long) ** 2) / 2;
      this.facing = mix(from, to, smooth(t));
      pose.high = rise - 0.045 * (1 - min(1, t * 6)) - 0.03 * smooth(t * 3 - 2);
      pose.tip = -0.30 * sin(PI * min(1, t * 1.15)) + 0.10 * smooth(t * 2 - 1);
      pose.curl = mix(0.12, -0.10, smooth(t * 3)) + 0.16 * smooth(t * 2 - 1);
      for (const k of LEGS) {
        paws[k].at.copy(this.spot(root.position, this.facing, k));
        paws[k].up = max(0, rise + (k.startsWith('fore') ? 0.055 : 0.012) * sin(PI * t));
        paws[k].roll = 0.7 * sin(PI * t);
      }
    }, curves.even);
    root.position.y = floorY;
    this.down();
    const [low, tip, curl] = [pose.high, pose.tip, pose.curl];
    yield* over(0.24, (t) => { pose.high = low * (1 - t) - 0.035 * sin(PI * t); pose.tip = tip * (1 - t); pose.curl = curl * (1 - t); });
  }

  /** From where it is to somewhere else, through the air. Its front paws land first. */
  *leap(to: Vector3, high = 0.2, yaw = this.facing, steep = 0): Script {
    const { root, pose, paws, kind: { size } } = this;
    const [from, start, end] = [root.position.clone(), this.facing, near(this.facing, yaw)];
    // It crouches, and looks where it wants to go.
    yield* over(0.22, (t) => { pose.high = -0.060 * size * t; pose.tip = -0.10 * t; pose.curl = 0.24 * t; pose.ahead = -0.03 * size * t; });
    const top = max(from.y, to.y) + high;
    const [rises, falls] = [sqrt((2 * (top - from.y)) / 9.81), sqrt((2 * (top - to.y)) / 9.81)];
    const long = rises + falls;
    const up = rises * 9.81;
    const place = (t: number): Vector3 => new Vector3().lerpVectors(from, to, t).setY(from.y + up * t * long - (9.81 * (t * long) ** 2) / 2);
    const slope = (t: number): number => atan2(up - 9.81 * t * long, hypot(to.x - from.x, to.z - from.z) / long + 1.2);
    yield* over(long, (t) => {
      root.position.copy(place(t));
      this.facing = mix(start, end, smooth(t * 1.2));
      pose.high = mix(-0.060 * size, -0.02 * size, smooth(t * 5));
      pose.ahead = mix(-0.03 * size, 0, smooth(t * 4));
      pose.tip = mix(-0.10, -slope(t) * 0.75, smooth(t * 6) * smooth((1 - t) * 4 + 0.35)) - steep * sin(PI * clamp(t * 1.1)) ** 1.3;
      pose.curl = 0.24 * (1 - smooth(t * 4)) - 0.22 * sin(PI * clamp(t * 1.2)) + 0.20 * smooth(t * 3 - 2);
      for (const k of LEGS) {
        const isFore = k.startsWith('fore');
        const paw = paws[k];
        paw.at.copy(this.spot(root.position, this.facing, k));
        // Stretched while it flies, and front paws first when it comes down.
        paw.at.addScaledVector(new Vector3(sin(this.facing), 0, cos(this.facing)), (isFore ? 0.07 : -0.09) * size * sin(PI * t));
        paw.up = size * (isFore ? 0.09 * sin(PI * clamp(t * 1.25)) : 0.05 * sin(PI * t) + 0.05 * smooth(t * 2 - 1) * smooth((1 - t) * 8));
        paw.roll = isFore ? 0.7 * sin(PI * t) : 1.1 * sin(PI * clamp(t * 1.1)) ** 0.7;
      }
    }, curves.even);
    root.position.copy(to);
    this.facing = end;
    for (const k of LEGS) Object.assign(paws[k], { up: 0, roll: 0 }).at.copy(this.spot(to, end, k));
    const last = { ...pose };
    yield* over(0.26, (t) => { pose.high = last.high * (1 - t) - 0.050 * size * sin(PI * t); pose.tip = last.tip * (1 - t) + 0.10 * sin(PI * t); pose.curl = last.curl * (1 - t); pose.ahead = last.ahead * (1 - t); });
  }

  /** Woof! Its whole chest says it. */
  *bark(times = 1): Script {
    for (let i = 0; i < times; i += 1) {
      this.barks = 1;
      const { pose } = this;
      const [high, tip] = [pose.high, pose.tip];
      yield* over(0.24, (t) => { const k = sin(PI * min(1, t * 1.3)); pose.high = high + 0.010 * k; pose.tip = tip - 0.09 * k; pose.ahead = 0.014 * k; }, curves.even);
      [pose.high, pose.tip, pose.ahead] = [high, tip, 0];
      yield* wait(0.10);
    }
  }

  /** Shakes the water out of its coat, from its head to its tail. */
  *shake(seconds = 1.1): Script {
    const { pose } = this;
    yield* over(0.14, (t) => { pose.high = -0.018 * t; pose.tip = 0.06 * t; });
    yield* over(seconds, (t) => {
      const much = min(1, t * 6, (1 - t) * 4);
      this.twist = 0.42 * much * sin(t * seconds * PI * 2 * 5.2);
      this.flap = much;
    }, curves.even);
    [this.twist, this.flap] = [0, 0];
    yield* over(0.16, (t) => { pose.high = -0.018 * (1 - t); pose.tip = 0.06 * (1 - t); });
  }

  // --- every picture ----------------------------------------------------------------------------------

  private set(name: string, turn: Quaternion): void {
    const joint = this.joints.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }

  update(dt: number, time: number): void {
    const { root, pose } = this;
    root.rotation.set(0, this.facing, 0);
    const now = root.position.clone().add(new Vector3(0, pose.high + 0.25, 0));
    const speed = now.clone().sub(this.was).divideScalar(max(dt, 1e-4)).clampLength(0, 6);
    this.was.copy(now);
    this.push.copy(speed).sub(this.speed).multiplyScalar(0.018 / max(dt, 1 / 120)).clampLength(0, 1.2).applyAxisAngle(Y, -this.facing);
    this.speed.copy(speed);
    this.body(dt, time);
    this.soft(dt, time);
    this.face(dt, time);
  }

  private body(dt: number, time: number): void {
    const { pose, tail, look } = this;
    const hips = this.joints.get('hips');
    if (!hips) return;
    tail.wag = ease(tail.wag, tail.goal, 6, dt);
    this.phase += dt * PI * 2 * (1.6 + 2.2 * tail.wag) * this.kind.tail.quick;
    const breath = this.sleep > 0.5 ? 3.2 * sin(time * 1.9) : sin(time * (this.panting > 0.3 ? 15 : 3.4));
    // A happy tail takes the back of the dog along.
    const sway = this.kind.pricked ? 0 : 0.10 * tail.wag ** 2 * sin(this.phase);
    // What it tips, it tips over the middle between its legs.
    const middle = new Vector3(0, 0.235, -0.02).multiplyScalar(this.kind.size);
    const Qh = turnOf(sway - pose.bend * 0.25, pose.tip + pose.curl * 0.5, pose.lean + this.twist * 0.8);
    const at = hips.at.clone().sub(middle).applyQuaternion(new Quaternion().setFromAxisAngle(X, pose.tip)).add(middle).add(new Vector3(pose.aside, pose.high + breath * 0.0008, pose.ahead));
    hips.bone.position.copy(hips.home).add(at).sub(hips.at);
    this.set('hips', Qh);
    const qs = turnOf(pose.bend * 0.55 - sway * 0.8, -pose.curl * 0.5, 0);
    this.set('spine', qs);
    const Qs = Qh.clone().multiply(qs);
    const qc = turnOf(pose.bend * 0.55 - sway * 0.3, -pose.curl * 0.5, this.twist * 0.5 - pose.lean * 0.4);
    this.set('chest', qc);
    const Qc = Qs.clone().multiply(qc);
    this.joints.get('spine')?.bone.scale.set(1 + breath * 0.010, 1 + breath * 0.008, 1);
    const spine = this.rest('spine').clone().sub(hips.at).applyQuaternion(Qh).add(at);
    const chest = this.rest('chest').clone().sub(this.rest('spine')).applyQuaternion(Qs).add(spine);
    for (const k of LEGS) this.leg(k, k.startsWith('fore') ? { at: chest, turn: Qc, name: 'chest' } : { at, turn: Qh, name: 'hips' });
    // It looks at what it wants to see, whatever its body does.
    const eye = this.joints.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.root.position;
    const to = look.goal.clone().sub(eye);
    const yaw = near(0, atan2(to.x, to.z) - this.facing);
    const pitch = -atan2(to.y, hypot(to.x, to.z));
    look.yaw = pull(look.yaw, clamp(yaw, -1.35, 1.35) * 0.88 * look.share, 11, 0.72, dt);
    look.pitch = pull(look.pitch, clamp(pitch, -0.85, 0.7) * 0.88, 11, 0.72, dt);
    look.roll = pull(look.roll, look.tilt * 0.38, 9, 0.6, dt);
    look.eyes[0] = ease(look.eyes[0], clamp(yaw - look.yaw.at, -0.35, 0.35), 26, dt);
    look.eyes[1] = ease(look.eyes[1], clamp(pitch - look.pitch.at, -0.3, 0.3), 26, dt);
    const lying = pose.tip;
    this.set('neck', turnOf(look.yaw.at * 0.45, look.pitch.at * 0.35 - lying * 0.45 + 0.80 * this.sleep, this.twist * 0.5));
    this.set('head', turnOf(look.yaw.at * 0.55, look.pitch.at * 0.65 - lying * 0.55 - 0.45 * this.sleep + 0.012 * sin(time * 0.9), look.roll.at - this.twist * 1.2 + 0.02 * sin(time * 0.6)));
    for (const s of SIDES) this.set(`eye${s}`, q.setFromAxisAngle(Y, look.eyes[0]).multiply(p.setFromAxisAngle(X, look.eyes[1])));
  }

  /** Its paw is where it is. The joints above it bend as much as that needs, and if that is not enough, it stands on its toes. */
  private leg(leg: Leg, from: { at: Vector3; turn: Quaternion; name: string }): void {
    const [end, side] = [leg.slice(0, 4) as End, leg.slice(-1) as Side];
    const [one, two, three] = NAMES[end];
    const { size } = this.kind;
    const [top0, mid0, low0] = [this.rest(one + side), this.rest(two + side), this.rest(three + side)];
    const paw = this.paws[leg];
    const top = top0.clone().sub(this.rest(from.name)).applyQuaternion(from.turn).add(from.at);
    // Where the ball of its paw is, and the joint above it.
    const ball0 = end === 'fore' ? low0.clone().setY(0.012 * size).add(new Vector3(0, 0, 0.022 * size)) : this.rest(`paw${side}`).clone().setY(0.012 * size).add(new Vector3(0, 0, 0.010 * size));
    const home = end === 'fore' ? low0 : this.rest(`paw${side}`);
    const ball = paw.at.clone().sub(this.root.position).applyAxisAngle(Y, -this.facing);
    ball.set(ball.x + ball0.x - home.x, ball.y + paw.up + ball0.y, ball.z + ball0.z - home.z);
    const sole = low0.clone().sub(ball0);
    const [long, short] = [top0.distanceTo(mid0), mid0.distanceTo(low0)];
    const reach = (long + short) * 0.995;
    let roll = paw.roll;
    const low = sole.clone().applyAxisAngle(X, roll).add(ball);
    while (low.distanceTo(top) > reach && roll < 1.3) { roll += 0.04; low.copy(sole).applyAxisAngle(X, roll).add(ball); }
    const line = low.clone().sub(top);
    const far = clamp(line.length(), Math.abs(long - short) + 0.004, reach);
    line.normalize();
    low.copy(top).addScaledVector(line, far);
    const along = (long * long - short * short + far * far) / (2 * far);
    // Elbows point back, and knees point forwards.
    const pole = new Vector3((side === 'L' ? 1 : -1) * (end === 'fore' ? 0.18 : 0.30), 0.1, end === 'fore' ? -1 : 1).applyQuaternion(from.turn);
    pole.addScaledVector(line, -pole.dot(line)).normalize();
    const mid = top.clone().addScaledVector(line, along).addScaledVector(pole, sqrt(max(0, long * long - along * along)));
    const turned = (a0: Vector3, b0: Vector3, a: Vector3, b: Vector3): Quaternion => new Quaternion().setFromUnitVectors(b0.clone().sub(a0).normalize(), b.clone().sub(a).normalize());
    const [upper, lower, flat] = [turned(top0, mid0, top, mid), turned(mid0, low0, mid, low), new Quaternion().setFromAxisAngle(X, roll)];
    this.set(one + side, from.turn.clone().invert().multiply(upper));
    this.set(two + side, upper.clone().invert().multiply(lower));
    this.set(three + side, lower.clone().invert().multiply(flat));
    if (end === 'hind') this.set(`paw${side}`, q.setFromAxisAngle(X, -max(0, roll) * (paw.up < 0.01 ? 0.8 : 0.2)));
  }

  /** Its ears and its tail: nothing pushes them but what they hang on. */
  private soft(dt: number, time: number): void {
    const { push, tail } = this;
    for (const s of SIDES) {
      const out = s === 'L' ? 1 : -1;
      const ear = this.ears[s];
      if (this.kind.pricked) {
        // They turn to what it hears, and go flat when it is not sure.
        const back = (this.kind.sweep ?? 0) * clamp(hypot(this.speed.x, this.speed.z) / 3) + 1.45 * this.sleep;
        ear.x = pull(ear.x, -0.7 * this.feel.cross - back + (this.kind.sweep ? push.y * -0.35 + push.z * 0.35 : 0) + clamp(sin(time * 0.7 + out * 1.3) * 5 - 4.3) * 0.22, 14, 0.5, dt);
        ear.z = pull(ear.z, clamp(sin(time * 0.53 + out * 2.1) * 4 - 3.2) * 0.45 * out * (1 - this.sleep * 0.6), 14, 0.5, dt);
        if (this.kind.sweep) this.set(`ear${s}1`, q.setFromAxisAngle(X, clamp(ear.x.speed * 0.045 + ear.x.at * 0.35, -0.8, 0.8)));
        this.set(`ear${s}0`, q.setFromAxisAngle(Y, ear.z.at).multiply(p.setFromAxisAngle(X, ear.x.at)));
        continue;
      }
      ear.x = pull(ear.x, push.z * 1.0 + this.pose.tip * 0.6 + 0.02 * sin(time * 0.9 + out), 12, 0.22, dt);
      ear.z = pull(ear.z, out * (-push.y * 0.9 + this.feel.wide * 0.18 + this.flap * (0.5 + 0.5 * sin(time * 33 + out))) - this.look.roll.at * 0.9 + push.x * 0.6, 12, 0.22, dt);
      // They cannot go through its cheeks.
      const z = clamp(ear.z.at * out, -0.10, 1.3) * out;
      this.set(`ear${s}0`, q.setFromAxisAngle(Z, z * 0.6).multiply(p.setFromAxisAngle(X, clamp(ear.x.at, -0.9, 0.9) * 0.5)));
      this.set(`ear${s}1`, q.setFromAxisAngle(Z, z * 0.6 + ear.z.speed * 0.012).multiply(p.setFromAxisAngle(X, clamp(ear.x.at, -0.9, 0.9) * 0.6 + ear.x.speed * 0.014)));
    }
    const { high, wide } = this.kind.tail;
    tail.lift = ease(tail.lift, tail.up + high, 7, dt);
    const swing = (late: number): number => wide * (0.16 + 0.62 * tail.wag) * min(1, tail.wag * 4) * sin(this.phase - late);
    for (let i = 0; i < 3; i += 1) this.set(`tail${i}`, q.setFromAxisAngle(Y, swing(0.35 + i * 0.55) * [0.62, 0.55, 0.5][i]!).multiply(p.setFromAxisAngle(X, [0.45, 0.25, 0.15][i]! * tail.lift + (i ? 0 : -this.pose.tip * 0.6) - push.y * 0.25)));
    this.coat?.push.set(-push.x * 0.006, -push.y * 0.005 - 0.0008, -push.z * 0.006);
  }

  private face(dt: number, time: number): void {
    const { feel, mood } = this;
    this.blink -= dt;
    if (this.blink < -0.13) this.blink = random() < 0.15 ? 0.12 : 1.8 + random() * 3.4;
    const shut = max(this.blink < 0 ? sin((-this.blink / 0.13) * PI) ** 0.7 : 0, this.flap, this.sleep, this.squint);
    for (const k of ['smile', 'open', 'wide', 'cross'] as const) feel[k] = ease(feel[k], mood[k], 11, dt);
    this.barks = max(0, this.barks - dt / 0.22);
    const jaw = clamp(max(feel.open, this.panting * (0.62 + 0.16 * sin(time * 15)), sin(PI * min(1, (1 - this.barks) * 1.1)) * (this.barks > 0 ? 1 : 0)));
    const lid = clamp(0.20 + feel.smile * 0.08 - feel.wide * 0.25 + feel.cross * 0.22 + this.look.eyes[1] * 0.4, -0.2, 0.4);
    for (const line of this.lashes) line.visible = this.sleep > 0.8;
    const side = this.kind.gaze ?? 0;
    for (const s of SIDES) {
      const hinge = side ? new Vector3(cos(side), 0, (s === 'L' ? -1 : 1) * sin(side)) : X;
      this.set(`upper${s}`, q.setFromAxisAngle(hinge, lid + shut * ((side ? 1.12 : 1) - lid)));
      this.set(`lower${s}`, q.setFromAxisAngle(hinge, -(feel.smile * 0.08 + shut * 0.34)));
    }
    this.set('jaw', q.setFromAxisAngle(X, jaw * (this.kind.jaw ?? 0.20) - this.panting * 0.05 * sin(time * 15)));
    const nose = clamp(sin(time * 0.8) * 3 - 1.2) * (0.5 + 0.5 * sin(time * 24));
    const ways: Record<string, number> = { shut: clamp(1 - jaw * 1.2), open: jaw, smile: max(feel.smile, this.panting * 0.7), sniff: nose, brows: feel.wide, cross: feel.cross };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) {
      if (names && much) for (const [k, value] of Object.entries(ways)) { const i = names[k]; if (i !== undefined) much[i] = value; }
    }
  }
}
