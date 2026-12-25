import { Bone, Box3, Euler, Group, Quaternion, Skeleton, SkinnedMesh, Vector3, type Material, type Object3D } from 'three';
import { furFor } from './Fur';
import { glassFor } from './Glass';
import { haloFor } from './Halo';
import { mistFor } from './Puffs';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import { armAt, dipAt, HALF_ROUND, spreadOf, stepAt } from '../core/stride';
import { Carriage, type Carried } from './Carriage';
import { Person } from './Person';
import { Crawler } from './Crawler';
import { Scuttler } from './Scuttler';
import { Swimmer } from './Swimmer';
import type { BonePose, Model, PoseName } from './models';

const RADIANS = Math.PI / 180;
const FULL_TURN = Math.PI * 2;
/** Parts of the face. They swap in an instant, where anything else pops in and out. */
const FEATURE = /^(eye|shut|arch|mouth|worry|cross)/;
const GONE = 0.0001;
const BLINK_SECONDS = 0.17;
/** How far an upper lid travels, in radians. */
const LID_TRAVEL = 1.43;
/** How far a head turns to look at something, in radians. */
const LOOK = { side: 0.5, up: 0.3 };

/** What a toy is up to, apart from its pose. */
export interface Doing {
  /** Turns, a second, of whatever goes round when it travels. */
  readonly rolling: number;
  /** 0 standing still, 1 at full tilt. */
  readonly walking: number;
  /** For real bodies: steps a second, and how long each one is, as a share of their height. */
  readonly steps?: { readonly often: number; readonly long: number } | null;
  /** Where to look: sideways and up, each from -1 to 1. */
  readonly gaze: readonly [number, number];
  /** 0 holds perfectly still, for readers who prefer less movement. */
  readonly liveliness: number;
  /** For animals on real legs: where the body is on the page. */
  readonly carried?: Carried | null;
  /** Whether it has to be on its feet. */
  readonly isUp?: boolean;
  /** How fast it goes through the air or the water, in its own lengths a second, and which way it faces. */
  readonly pace?: number;
  readonly facing?: number;
}

export const IDLE: Doing = { rolling: 0, walking: 0, gaze: [0, 0], liveliness: 1 };

/** What a scene is doing with one part of a toy, on top of its pose. */
export interface Limb {
  /** Radians, about each axis. */
  readonly turn: Vector3;
  /** In model units. */
  readonly shift: Vector3;
  /** 0 hides it. */
  readonly size: Vector3;
}

/** A part that points at something, such as a ladder at a kitten. */
export interface Aim {
  /** The way it points when it is at rest, in its own space. */
  readonly axis: Vector3;
  /** What it points at, in the room. */
  readonly at: Vector3;
  weight: number;
}

interface Joint {
  readonly bone: Bone;
  readonly name: string;
  readonly home: Vector3;
  readonly a: { readonly t: Vector3; readonly q: Quaternion; readonly s: Vector3 };
  readonly b: { readonly t: Vector3; readonly q: Quaternion; readonly s: Vector3 };
  readonly shownIn: { readonly a: boolean; readonly b: boolean };
  readonly isFeature: boolean;
  readonly blinks: boolean;
  /** For an eyelid: the line it turns about, and how far it can still close in each pose. */
  readonly lid: { readonly axis: Vector3; readonly a: number; readonly b: number } | null;
  /** Which way its stance turns it, on the model, and its two poses without that: how it is when its owner is up. */
  readonly stance: { readonly turned: Quaternion; readonly a: Quaternion; readonly b: Quaternion } | null;
}

/** How an animal rests: which way each bone is turned from standing up, in degrees, and how far its body is moved. */
interface Stance {
  readonly turn: Readonly<Record<string, readonly [number, number, number]>>;
  readonly shift: readonly [number, number, number];
}
/** Whatever carries it. Up on its feet, that is for the legs to say. */
const FRAME = /^(root|body|hips|torso|ribs|blade|arm|elbow|wrist|paw|leg|knee|hock|toe)/;

const euler = new Euler();
const extra = new Quaternion();
const frame = new Quaternion();
const STILL = new Quaternion();
const spare = new Vector3();
const X = new Vector3(1, 0, 0);
const Y = new Vector3(0, 1, 0);
const Z = new Vector3(0, 0, 1);

function readPose(pose: BonePose | undefined): Joint['a'] {
  const [x = 0, y = 0, z = 0] = pose?.r ?? [];
  return {
    t: new Vector3(...(pose?.t ?? [0, 0, 0])),
    q: new Quaternion().setFromEuler(euler.set(x * RADIANS, y * RADIANS, z * RADIANS)),
    s: new Vector3(...(pose?.s ?? [1, 1, 1])),
  };
}

/** How much further a lid can close from here. */
const lidLeft = ({ w }: Quaternion): number => Math.max(0, LID_TRAVEL - 2 * Math.acos(Math.min(1, Math.abs(w))));

/** What a pose is without the stance it was sculpted in. */
function standing(bone: Bone, a: Quaternion, b: Quaternion, turns: ReadonlyMap<string, Quaternion>): Joint['stance'] {
  const turned = turns.get(bone.name);
  if (!turned) return null;
  let up = bone.parent;
  while (up && !turns.has(up.name)) up = up.parent;
  const above = up ? turns.get(up.name) ?? STILL : STILL;
  if (FRAME.test(bone.name)) return { turned, a: new Quaternion(), b: new Quaternion() };
  const without = (pose: Quaternion): Quaternion => above.clone().multiply(pose).multiply(turned.clone().invert());
  return { turned, a: without(a), b: without(b) };
}

/** A copy of a model that breathes, blinks, looks about and moves between its two poses. */
export class Toy {
  readonly root = new Group();
  readonly mesh: SkinnedMesh;
  readonly model: Model;
  /** Its fur, if it has any. */
  readonly coat: SkinnedMesh | null;
  /** Parts a scene has hold of. */
  readonly limbs = new Map<string, Limb>();
  readonly aims = new Map<string, Aim>();
  private readonly joints: readonly Joint[];
  private readonly named = new Map<string, Joint>();
  private readonly halo: ReturnType<typeof haloFor>;
  private readonly phase = Math.random() * 10;
  private readonly traits: Readonly<Record<string, unknown>>;
  /** 0 is the resting pose, 1 the tapped one. It overshoots both. */
  private blend: Spring = still(0);
  private goal: 0 | 1 = 0;
  private look: [number, number] = [0, 0];
  private sway: Spring = still(0);
  /** For vehicles: what their springs and wheels are doing. */
  ride: { readonly pitch: number; readonly roll: number; readonly heave: number; readonly steer: number } | null = null;
  /** For animals on real legs. */
  readonly carriage: Carriage | null;
  /** For people. */
  readonly person: Person | null;
  /** For crabs, and for whatever swims. */
  readonly scuttler: Scuttler | null;
  readonly crawler: Crawler | null;
  readonly swimmer: Swimmer | null;
  /** What it takes along in its mouth, and where that is. */
  private readonly carries: readonly (readonly [string, Vector3])[];
  private readonly shift: Vector3 | null;
  /** 0 is resting in its stance, 1 is up on its feet. */
  private risen: Spring;
  private turned = 0;
  /** How far the stand of a scooter is folded away. */
  private folded = 0;
  /** How far the wings of a beetle are out. */
  private unfolded: Spring = still(0);
  private stride = 0;
  private blinkIn = 1 + Math.random() * 4;
  private glanceIn = 1 + Math.random() * 3;
  private glance: [number, number] = [0, 0];

  constructor(model: Model, material: Material) {
    const { mesh, notes } = model;
    if (!(mesh instanceof SkinnedMesh) || !model.bones) throw new Error('This model has no bones to move.');
    this.model = model;
    this.traits = notes as unknown as Record<string, unknown>;
    const top = model.bones.clone(true);
    const bones = new Map<string, Bone>();
    top.traverse((thing: Object3D) => {
      if (thing instanceof Bone) bones.set(thing.name, thing);
    });
    const inOrder = mesh.skeleton.bones.map((bone) => bones.get(bone.name) ?? top);
    this.mesh = new SkinnedMesh(mesh.geometry, material);
    this.mesh.bind(new Skeleton(inOrder, mesh.skeleton.boneInverses), mesh.bindMatrix);
    this.mesh.castShadow = true;
    this.mesh.receiveShadow = true;
    // It moves about too much for its resting outline to say whether it can be seen.
    this.mesh.frustumCulled = false;
    const lids = (this.traits.lids ?? {}) as Readonly<Record<string, readonly [number, number, number]>>;
    const stance = this.traits.stance as Stance | undefined;
    const turns = new Map<string, Quaternion>();
    for (const [name, [x, y, z]] of Object.entries(stance?.turn ?? {})) turns.set(name, new Quaternion().setFromEuler(euler.set(x * RADIANS, y * RADIANS, z * RADIANS)));
    this.carries = Object.entries((this.traits.carries ?? {}) as Readonly<Record<string, readonly [number, number, number]>>).map(([name, at]) => [name, new Vector3(...at)] as const);
    this.shift = stance ? new Vector3(...stance.shift) : null;
    this.risen = still(stance ? 0 : 1);
    this.joints = inOrder.map((bone) => {
      const [a, b] = [readPose(notes.poses.a[bone.name]), readPose(notes.poses.b[bone.name])];
      const axis = lids[bone.name];
      const joint: Joint = {
        bone,
        name: bone.name,
        home: bone.position.clone(),
        a,
        b,
        shownIn: { a: !notes.hidden.a.includes(bone.name), b: !notes.hidden.b.includes(bone.name) },
        isFeature: FEATURE.test(bone.name),
        blinks: notes.blinks?.includes(bone.name) ?? false,
        lid: axis ? { axis: new Vector3(...axis), a: lidLeft(a.q), b: lidLeft(b.q) } : null,
        stance: standing(bone, a.q, b.q, turns),
      };
      this.named.set(bone.name, joint);
      return joint;
    });
    this.carriage = Carriage.for(this.named, this.traits.habit, (name, by) => this.turn(name, by));
    if (this.carriage) this.carriage.up = this.risen.at;
    this.person = Person.for(this.named, this.traits);
    this.scuttler = Scuttler.for(this.named, this.traits.scuttles);
    this.crawler = Crawler.for(this.named, this.traits.crawls);
    this.swimmer = Swimmer.for(this.named, this.traits.strokes, (name, by) => this.turn(name, by));
    this.root.add(top, this.mesh);
    this.coat = furFor(model, this.mesh);
    if (this.coat) this.root.add(this.coat);
    const mist = mistFor(model, this.mesh);
    if (mist) this.root.add(mist);
    const glass = glassFor(model, this.mesh);
    if (glass) this.root.add(glass);
    this.halo = haloFor(this.traits.halo);
    if (this.halo) {
      (this.named.get('body')?.bone ?? this.root).add(this.halo);
      this.mesh.castShadow = false;
    }
  }

  /** Whatever carries it over the ground by itself, if it has that. */
  get legs(): { readonly unhurried: number } | null {
    return this.carriage ?? this.person ?? this.scuttler ?? this.crawler;
  }

  has(trait: string): boolean {
    return trait in this.traits;
  }

  /** A number the sculptor gave for a habit, or 0 if the model does not have it. */
  trait(name: string): number {
    const value = this.traits[name];
    return typeof value === 'number' ? value : 0;
  }

  /** What sort of thing it is in some way, as its sculptor wrote down, or nothing. */
  kind(name: string): string {
    const value = this.traits[name];
    return typeof value === 'string' ? value : '';
  }

  get pose(): PoseName {
    return this.goal ? 'b' : 'a';
  }

  /** Moves to a pose, or jumps straight there. */
  strike(pose: PoseName, atOnce = false): void {
    this.goal = pose === 'b' ? 1 : 0;
    if (atOnce) this.blend = still(this.goal);
  }

  /** `sideways` is how fast it is being moved, which leaves ears and tails trailing behind. */
  update(dt: number, time: number, doing: Doing, sideways = 0): void {
    const t = time + this.phase;
    this.blend = pull(this.blend, this.goal, 13, 0.46, dt);
    this.sway = pull(this.sway, clamp(sideways * 0.16, -0.7, 0.7), 11, 0.3, dt);
    this.turned += doing.rolling * FULL_TURN * dt;
    this.folded = ease(this.folded, Math.abs(doing.rolling) > 0.02 ? 1 : 0, 5, dt);
    this.stride += doing.steps ? doing.steps.often * HALF_ROUND * dt : doing.walking * dt * 11;
    this.lookAbout(dt, doing);
    const k = clamp(this.blend.at, -0.25, 1.25);
    const { carriage } = this;
    if (carriage) {
      if (this.shift) this.risen = pull(this.risen, doing.isUp ? 1 : 0, 8.5, 0.86, dt);
      if (this.shift && !doing.isUp && this.risen.at < 0.004) this.risen = still(0);
      carriage.up = clamp(this.risen.at);
    }
    for (const joint of this.joints) this.place(joint, k);
    carriage?.update(dt, doing.carried ?? null);
    this.person?.update(dt, doing.carried ?? null);
    this.scuttler?.update(dt, doing.carried ?? null);
    this.crawler?.update(dt, doing.carried ?? null);
    this.unfolded = pull(this.unfolded, this.airborne ? 1 : 0, 13, 0.85, dt);
    this.swimmer?.update(dt, doing.pace ?? 0, doing.facing ?? null);
    this.animate(t, doing, clamp(this.blend.at));
    for (const [name, limb] of this.limbs) this.pull(name, limb);
    for (const [name, at] of this.carries) this.carriage?.hold(name, at);
    for (const [name, aim] of this.aims) this.point(name, aim);
  }

  /** The part to move with a scene. It starts out doing nothing. */
  limb(name: string): Limb {
    const known = this.limbs.get(name);
    if (known) return known;
    const limb: Limb = { turn: new Vector3(), shift: new Vector3(), size: new Vector3(1, 1, 1) };
    this.limbs.set(name, limb);
    return limb;
  }

  hasPart(name: string): boolean {
    return this.named.has(name);
  }

  /** Where a part is in the room. `on` is a point on that part, measured on the model as it was sculpted. */
  whereIs(name: string, on?: Vector3): Vector3 | null {
    const bone = this.named.get(name)?.bone;
    if (!bone) return null;
    bone.updateWorldMatrix(true, false);
    const { skeleton } = this.mesh;
    const inverse = skeleton.boneInverses[skeleton.bones.indexOf(bone)];
    const at = on && inverse ? on.clone().applyMatrix4(inverse) : new Vector3();
    return at.applyMatrix4(bone.matrixWorld);
  }

  private pull(name: string, { turn, shift, size }: Limb): void {
    const bone = this.named.get(name)?.bone;
    if (!bone) return;
    bone.position.add(shift);
    this.turn(name, extra.setFromEuler(euler.set(turn.x, turn.y, turn.z)));
    bone.scale.multiply(spare.set(Math.max(GONE, size.x), Math.max(GONE, size.y), Math.max(GONE, size.z)));
  }

  private point(name: string, { axis, at, weight }: Aim): void {
    const bone = this.named.get(name)?.bone;
    if (!bone?.parent || weight <= 0) return;
    bone.updateMatrix();
    bone.parent.updateWorldMatrix(true, false);
    const towards = bone.parent.worldToLocal(at.clone()).sub(bone.position).normalize();
    bone.quaternion.slerp(extra.setFromUnitVectors(axis, towards), Math.min(1, weight));
  }

  private lookAbout(dt: number, { gaze, liveliness }: Doing): void {
    this.glanceIn -= dt;
    if (this.glanceIn < 0) {
      this.glanceIn = 1.6 + Math.random() * 3.4;
      this.glance = Math.random() < 0.45 ? [0, 0] : [Math.random() * 1.1 - 0.55, Math.random() * 0.6 - 0.2];
    }
    const [side, up] = gaze[0] || gaze[1] ? gaze : this.glance;
    this.look = [ease(this.look[0], side * liveliness, 5, dt), ease(this.look[1], up * liveliness, 5, dt)];
    this.blinkIn -= dt;
    if (this.blinkIn < -BLINK_SECONDS) this.blinkIn = Math.random() < 0.2 ? 0.12 : 1.8 + Math.random() * 3.6;
  }

  private place({ bone, name, home, a, b, shownIn, isFeature, blinks, lid, stance }: Joint, k: number): void {
    bone.position.lerpVectors(a.t, b.t, k).add(home);
    bone.quaternion.slerpQuaternions(a.q, b.q, k);
    if (stance) {
      const up = clamp(this.risen.at);
      bone.quaternion.slerp(frame.slerpQuaternions(stance.a, stance.b, k), up);
      if (name === 'body' && this.shift) bone.position.addScaledVector(this.shift, -up);
    }
    bone.scale.lerpVectors(a.s, b.s, k);
    let shown = 1;
    if (shownIn.a !== shownIn.b) {
      if (isFeature) shown = k > 0.5 === shownIn.b ? 1 : GONE;
      else shown = Math.max(GONE, shownIn.b ? smoothstep(0.25, 1, k) * (1 + Math.max(0, k - 1)) : smoothstep(0.6, 0, k));
    } else if (!shownIn.a) shown = GONE;
    if (shown !== 1) bone.scale.multiplyScalar(shown);
    if (this.blinkIn >= 0) return;
    if (blinks) bone.scale.y *= 0.12;
    if (lid) bone.quaternion.multiply(extra.setFromAxisAngle(lid.axis, (lid.a + (lid.b - lid.a) * clamp(k)) * Math.sin((-this.blinkIn / BLINK_SECONDS) * Math.PI)));
  }

  private twist(name: string, axis: Vector3, angle: number): void {
    this.turn(name, extra.setFromAxisAngle(axis, angle));
  }

  /** Turns a part about the lines of the model as it was sculpted. An animal that sits is turned back for it first. */
  private turn(name: string, by: Quaternion): void {
    const joint = this.named.get(name);
    if (!joint) return;
    if (!joint.stance || this.risen.at > 0.999) joint.bone.quaternion.multiply(by);
    else joint.bone.quaternion.multiply(frame.copy(joint.stance.turned).slerp(STILL, clamp(this.risen.at)).invert()).multiply(by).multiply(frame.invert());
  }

  /** Everything that happens without being asked. */
  private animate(t: number, { liveliness: alive, walking, steps }: Doing, tapped: number): void {
    const { sin } = Math;
    const torso = this.named.get('torso')?.bone;
    // A car rocks on its wheels. What flies, floats or rides on two wheels leans over as a whole.
    const borne = this.has('craft') || this.has('bike') ? this.named.get('body')?.bone : torso;
    if (borne && this.ride) {
      const { pitch, roll, heave } = this.ride;
      borne.position.y -= heave;
      borne.quaternion.multiply(extra.setFromEuler(euler.set(pitch, 0, roll)));
    } else if (this.carriage) {
      const chest = this.named.get('ribs')?.bone;
      const breath = sin(t * (2.1 + 3 * walking)) * 0.014 * alive;
      chest?.scale.multiply(spare.set(1 + breath, 1 + breath * 0.7, 1));
    } else if (this.person) {
      this.person.apply(t, alive);
    } else if (torso) {
      const breath = sin(t * 2.1) * 0.012 * alive;
      torso.scale.x *= 1 - breath * 0.6;
      torso.scale.y *= 1 + breath;
      torso.scale.z *= 1 + breath * 0.8;
    }
    this.twist('head', Y, this.look[0] * LOOK.side);
    this.twist('head', X, -this.look[1] * LOOK.up + sin(t * 2.1 + 0.6) * 0.012 * alive);
    this.twist('head', Z, sin(t * 0.9) * 0.022 * alive - this.sway.at * 0.25);

    const flick = Math.max(0, sin(t * 0.83) - 0.94) * 5;
    for (const [side, sign] of [['L', 1], ['R', -1]] as const) {
      this.twist(`ear${side}`, Z, -this.sway.at * 0.8 + sin(t * 26) * flick * 0.4 * alive * (sign > 0 ? 1 : 0));
      if (!this.traits.flutters) this.twist(`wing${side}`, Z, sign * (0.03 + 0.03 * sin(t * 2.1)) * alive);
      if (!this.legs && !this.swimmer) this.twist(`arm${side}`, Z, sign * sin(t * 2.1 + 0.4) * 0.025 * alive);
    }
    const wag = this.has('swims') ? 0.34 : 0.13 + 0.42 * tapped;
    const beat = this.has('swims') ? 3.2 : 2.4 + 7 * tapped;
    if (this.carriage) this.carriage.apply(t, alive, tapped, this.lifted());
    else if (this.swimmer) this.swimmer.apply(t, alive);
    else {
      this.twist('tail1', Y, sin(t * beat) * wag * alive + this.sway.at);
      this.twist('tail2', Y, sin(t * beat - 0.9) * wag * 1.2 * alive + this.sway.at);
    }
    this.scuttler?.apply(this.named.get('body')?.bone, t);
    this.crawler?.apply(t, alive, tapped);
    if (this.has('beetle')) this.unfold(t, alive);
    if (this.legs) this.stride = 0;
    else if (steps) this.stepOut(walking, spreadOf(steps.long));
    else this.walk(walking);
    this.habits(t, alive, tapped);
    // Nobody can fly with folded wings.
    if (this.airborne && this.traits.opens) for (const side of ['L', 'R']) this.named.get(`wing${side}`)?.bone.scale.setScalar(1);
    if (this.has('bike')) this.named.get('stand')?.bone.rotateX(this.folded * 1.45);
    for (const { bone, name } of this.joints) {
      if (!name.startsWith('wheel')) continue;
      if (this.ride && name.startsWith('wheel0')) bone.rotateY(this.ride.steer);
      bone.rotateX(this.turned);
    }
    if (this.has('swims') && !this.swimmer)
      for (const [side, sign] of [['L', 1], ['R', -1]] as const) this.twist(`arm${side}`, Z, sign * sin(t * 2.8) * 0.28 * alive);

  }

  /** A beetle keeps its wings folded up under two hard cases. They have to open before it can fly, and it does not close them until it has landed. */
  private unfold(t: number, alive: number): void {
    const { max, sin } = Math;
    const open = clamp(this.unfolded.at, 0, 1.08);
    const out = smoothstep(0.45, 1, open);
    const beat = sin(t * 61);
    for (const [side, sign] of [['L', 1], ['R', -1]] as const) {
      this.twist(`wing${side}`, Y, sign * -0.92 * open);
      this.twist(`wing${side}`, Z, sign * (0.46 * open + 0.03 * beat * out * alive));
      this.named.get(`fly${side}`)?.bone.scale.setScalar(max(0.001, out));
      this.twist(`fly${side}`, Y, sign * 1.15 * (1 - out));
      this.twist(`fly${side}`, Z, sign * (0.25 + 0.75 * beat * alive) * out);
    }
  }

  /** How far a scene has lifted both its front paws, from 0 to 1. Nobody can do that without standing up. */
  private lifted(): number {
    const [left, right] = ['armL', 'armR'].map((name) => this.limbs.get(name)?.turn.length() ?? 0);
    return smoothstep(0.35, 1, Math.min(left ?? 0, right ?? 0));
  }

  /** Turns a part about the line through both hips, whatever way it is pointing. */
  private hinge(name: string, angle: number): void {
    const joint = this.named.get(name);
    if (joint) joint.bone.quaternion.premultiply(extra.setFromAxisAngle(X, angle));
  }

  /** The way a real body walks or runs. */
  private stepOut(walking: number, spread: number): void {
    if (walking < 0.01) return;
    const { stride } = this;
    const onTwoLegs = this.has('folk');
    const half = HALF_ROUND;
    const holding = this.traits.holds;
    for (const [side, late] of [['L', 0], ['R', half]] as const) {
      const [near, far] = [stepAt(stride + late, spread), stepAt(stride + late + half, spread)];
      for (const [leg, knee, foot, step] of [[`leg${side}`, `knee${side}`, `foot${side}`, near], [`legB${side}`, `kneeB${side}`, '', near], [`legF${side}`, `kneeF${side}`, '', far]] as const) {
        this.hinge(leg, step.upper * walking);
        this.twist(knee, X, step.lower * walking);
        if (foot) this.twist(foot, X, step.foot * walking);
      }
      if (onTwoLegs) {
        const arm = armAt(stride + late, spread);
        if (typeof holding === 'string' && holding.includes(side)) continue;
        this.hinge(`arm${side}`, arm.upper * walking);
        this.twist(`elbow${side}`, X, arm.lower * walking);
      } else {
        this.hinge(`arm${side}`, far.upper * walking);
        this.twist(`elbow${side}`, X, -far.lower * 0.6 * walking);
      }
    }
    const body = this.named.get('body')?.bone;
    if (body) {
      body.position.y -= dipAt(stride, spread) * 0.42 * walking;
      if (onTwoLegs) body.quaternion.multiply(extra.setFromEuler(euler.set(0.05 * walking * spread * 2, Math.sin(stride) * 0.1 * walking, 0)));
      if (onTwoLegs) this.twist('head', Y, -Math.sin(stride) * 0.08 * walking);
    }
    if (!onTwoLegs) this.twist('head', X, Math.abs(Math.cos(stride)) * 0.05 * walking);
  }

  private walk(walking: number): void {
    if (walking < 0.01) return;
    const swing = Math.sin(this.stride) * 0.62 * walking;
    for (const [leg, way] of [['legL', 1], ['legR', -1], ['legFL', 1], ['legBR', 1], ['legFR', -1], ['legBL', -1]] as const)
      this.twist(leg, X, swing * way);
    if (this.named.has('legL') && !this.has('swims'))
      for (const [arm, way] of [['armL', -1], ['armR', 1]] as const) this.twist(arm, X, swing * way * 0.8);
    this.twist('head', X, Math.abs(Math.cos(this.stride)) * 0.07 * walking);
  }

  /** Habits that only some toys have, written on the model by its sculptor. */
  private habits(t: number, alive: number, tapped: number): void {
    const { sin } = Math;
    const flutters = this.trait('flutters');
    if (flutters && alive) {
      const beat = t * flutters * 2.2;
      // Down with force, and up again at leisure.
      const flap = sin(beat + 0.4 * sin(beat)) * (flutters > 20 ? 0.45 : 0.75);
      const isFeathered = this.has('opens');
      for (const [side, sign] of [['L', 1], ['R', -1]] as const) {
        // Butterflies fold their wings together. Everybody else beats them up and down.
        if (this.trait('flutters') === 9) this.twist(`wing${side}`, Y, -sign * (0.35 + flap * 0.9));
        else {
          const much = this.airborne ? 1 : tapped;
          this.twist(`wing${side}`, Z, sign * (flap * (isFeathered ? 1.15 : 1) + (isFeathered ? 0.12 : 0)) * much);
          // The front edge leads on the way down, and the wing is drawn in on the way up.
          if (isFeathered) this.twist(`wing${side}`, X, Math.cos(beat) * 0.3 * much);
          if (isFeathered) this.twist(`wing${side}`, Y, sign * Math.max(0, Math.cos(beat)) * 0.35 * much);
        }
      }
      // Every beat throws the body up a little.
      const flown = this.named.get('body')?.bone;
      if (flown && this.airborne && flutters < 20) flown.position.y -= flap * (this.trait('flutters') === 9 ? 0.05 : 0.025) * alive;
    }
    for (const { bone, name } of this.joints) {
      const how = name.startsWith('spin') ? this.traits[name] : undefined;
      if (how) bone.rotateOnAxis(axisOf(how), (t * spinSpeed(name) * (1 + tapped * 1.2)) % FULL_TURN);
    }
    // Balloons on their strings nod in the wind, each in its own time, and are slow to follow.
    if (this.has('floats'))
      for (let i = 0; this.named.has(`arm${i}`); i += 1) this.turn(`arm${i}`, extra.setFromEuler(euler.set(sin(t * 0.8 + i * 1.9) * 0.07 * alive, 0, sin(t * 0.66 + i * 2.7) * 0.09 * alive - this.sway.at * (0.5 + 0.12 * i))));
    const body = this.named.get('body')?.bone;
    if (body && this.has('shivers')) body.rotateZ(sin(t * 47) * 0.02 * (0.35 + tapped) * alive);
    if (body && this.has('rumbles')) body.position.x += sin(t * 60) * 0.008 * tapped;
    if (this.has('flickers')) this.puff('fire', 1 + (sin(t * 11) * 0.05 + sin(t * 17.3) * 0.04) * alive, 1 + (sin(t * 9.1) * 0.09 + sin(t * 23) * 0.04) * alive);
    else this.puff('fire', 1 + sin(t * 31) * 0.07 * alive, 1 + sin(t * 23) * 0.14 * alive);
    this.puff('smoke', 1 + sin(t * 3.1) * 0.06 * alive, 1 + sin(t * 2.3) * 0.08 * alive);
    this.puff('gust', 1 + sin(t * 7) * 0.05 * alive, 1);
    if (this.has('flashes')) this.puff('beacon', 1 + 0.16 * Math.max(0, sin(t * 9)) * tapped, 1 + 0.16 * Math.max(0, sin(t * 9)) * tapped);
    if (this.has('rains')) {
      const rain = this.named.get('rain')?.bone;
      if (rain) rain.position.y -= ((t * 0.9) % 1) * 0.16;
    }
  }

  /** Whether it is off the ground, so its wings should be beating. */
  airborne = false;

  private puff(name: string, wide: number, high: number): void {
    const bone = this.named.get(name)?.bone;
    if (!bone) return;
    bone.scale.x *= wide;
    bone.scale.y *= high;
    bone.scale.z *= wide;
  }

  dispose(): void {
    this.mesh.skeleton.dispose();
    this.halo?.material.dispose();
    this.root.removeFromParent();
  }
}

function axisOf(how: unknown): Vector3 {
  if (Array.isArray(how)) return new Vector3(...(how as [number, number, number])).normalize();
  return how === 'x' ? X : how === 'z' ? Z : Y;
}

function spinSpeed(name: string): number {
  const speeds: Readonly<Record<string, number>> = { spinblades: 13, spinback: 20, spinprop: 22, spindrum: 1.1, spinpump: 1.6, spinsails: 1.5, spinstars: 3, spinseeds: 1.2, spinrays: 0.22, spinsky: 0.16 };
  return speeds[name] ?? 1;
}

/** Height and width of a model in a pose, before it is scaled, as measured by the sculptor. */
export interface Measure {
  readonly low: readonly [number, number, number];
  readonly high: readonly [number, number, number];
}

export function boxOf({ low, high }: Measure): Box3 {
  return new Box3(new Vector3(...low), new Vector3(...high));
}
