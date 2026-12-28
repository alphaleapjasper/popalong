import { AnimationMixer, Bone, Group, LoopOnce, Matrix4, Mesh, MeshPhysicalMaterial, Quaternion, Vector3, type AnimationAction, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { all, curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import { aligned, faceAs, reach, turnBy } from './limbs';
import { tame } from './look';
import { skin, wet } from './skin';

const { PI, atan2, cos, max, min, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [v, w, goal, pole] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
const [q, p, r] = [new Quaternion(), new Quaternion(), new Quaternion()];
const m = new Matrix4();
export type Side = 'L' | 'R';
const SIDES = ['L', 'R'] as const;

/** How bright each of her materials may get. The visor and metal may flash, and so may a wet eye. Cloth, skin and hair may not. */
const BRIGHTEST: Readonly<Record<string, number>> = { suit: 2.6, cap: 2.0, patch: 2.4, skin: 3.0, lash: 0.6, gear: 3.4, mouth: 2.0, flesh: 2.2, lining: 1.0, black: 2.0 };

/** What is too small to throw a shadow or to be seen in a puddle. */
const SMALL = ['eye', 'wet', 'lash', 'flesh', 'mouth'];
/** The layer for what only the camera itself sees. */
export const CLOSE = 1;

/** Where the middle of her helmet is, seen from her own feet, and how it is turned. */
interface Held {
  readonly at: Vector3;
  readonly turn: Quaternion;
}
const turned = (pitch: number, yaw: number, roll: number): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(q.setFromAxisAngle(X, pitch)).multiply(p.setFromAxisAngle(Z, roll)).clone();

/** The way the helmet goes: from under her arm, up in front of her, over her head and down on to the ring. */
const CARRIED: Held = { at: new Vector3(0.305, 1.0, 0.12), turn: turned(0.1, 0.42, -0.06) };
const LOOKED_AT: Held = { at: new Vector3(0.015, 1.2, 0.385), turn: turned(-0.62, 0.05, 0.02) };
const RAISED: Held = { at: new Vector3(0.0, 1.74, 0.31), turn: turned(-0.3, 0, 0) };
const OVER: Held = { at: new Vector3(0, 1.88, 0.085), turn: turned(0.1, 0, 0) };

/** One bone of a finger, how much of the bending it does, and the hinge it turns about, as the bone itself sees it. */
export interface Finger {
  readonly bone: Object3D;
  readonly hinge: Vector3;
  /** How it lies in the glove when nobody does anything with it. */
  readonly rest: Quaternion;
  readonly share: number;
  readonly isThumb: boolean;
}
export interface Hand {
  readonly clavicle: Object3D;
  readonly upper: Object3D;
  readonly fore: Object3D;
  readonly hand: Object3D;
  readonly fingers: readonly Finger[];
  /** The way its fingers point and the way its palm faces, as the hand itself sees them. */
  readonly own: Quaternion;
  readonly sign: 1 | -1;
}
export interface Leg {
  readonly thigh: Object3D;
  readonly calf: Object3D;
  readonly foot: Object3D;
  /** Where it stands, in the world. */
  readonly at: Vector3;
  yaw: number;
  lift: number;
  readonly sign: 1 | -1;
}

/** An astronaut. A person whose movements were recorded moves underneath; on top of that she looks, blinks, breathes, keeps her feet where they are, and holds things. */
export class Pip {
  readonly root = new Group();
  protected readonly mixer: AnimationMixer;
  protected readonly clips = new Map<string, AnimationAction>();
  protected readonly parts = new Map<string, Object3D>();
  protected readonly faces: Mesh[] = [];
  protected readonly helmet: Object3D;
  /** The middle of the helmet, as it sees itself. */
  protected readonly core = new Vector3(0, 0.05, 0.755);
  protected readonly fits = new Matrix4();
  protected readonly hands: Readonly<Record<Side, Hand>>;
  protected readonly legs: Readonly<Record<Side, Leg>>;
  protected yaw = 0;
  /** What she does with the helmet: 0 it hangs under her arm, 1 to 4 on its way, 5 locked. */
  private stage = 0;
  private twist = 0;
  protected both = 0;
  private isOn = false;
  protected readonly look = { goal: new Vector3(0, 1.2, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, eyes: [0, 0] as [number, number] };
  protected readonly mood = { smile: 0.5, brows: 0, wide: 0, jaw: 0 };
  protected readonly feel = { smile: 0.5, brows: 0, wide: 0, jaw: 0 };
  protected blink = 1.6;
  /** Which way her eyes look when they look straight ahead. */
  protected readonly ahead = new Map<Side, Quaternion>();
  protected dip: Spring = still(0);
  protected dipGoal = 0;
  protected lean = 0;
  private stiff = 0;
  protected thumb = 0;
  /** How high she is above the ground, how far she has drawn up her legs, and how much her arms float. */
  air = 0;
  tuck = 0;
  float = 0;
  private playing: AnimationAction | null = null;

  constructor({ scene, animations }: GLTF) {
    this.root.add(scene);
    scene.traverse((o) => {
      if (o instanceof Bone) this.parts.set(o.name.replace(/_/g, ' '), o);
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      o.morphTargetInfluences?.fill(0);
      const material = this.finish(o.material as MeshStandardMaterial);
      // The visor and the metal may flash. Cloth, skin and hair may not.
      if (material.name !== 'wet') tame(material, BRIGHTEST[material.name] ?? 14);
      o.material = material;
      if (SMALL.includes(material.name)) { o.castShadow = false; o.layers.set(CLOSE); }
      if ([...SMALL, 'skin', 'cap', 'black'].includes(material.name)) this.faces.push(o);
    });
    this.helmet = scene.getObjectByName('helmet') as Object3D;
    scene.updateWorldMatrix(true, true);
    // It locks on to the ring of the suit, so it goes where her shoulders go. Inside it, her head can turn by itself.
    const chest = this.part('Spine2');
    this.fits.copy(chest.matrixWorld).invert().multiply(this.helmet.matrixWorld);
    // The middle of the helmet, on the outside, was measured on the suit as it was modelled.
    this.core.set(0.001, 0.806, -0.01);
    this.hands = { L: this.handOf('L'), R: this.handOf('R') };
    this.legs = { L: this.legOf('L'), R: this.legOf('R') };
    for (const s of SIDES) this.ahead.set(s, this.part(`${s}Eye`).quaternion.clone());
    this.mixer = new AnimationMixer(scene);
    for (const clip of animations) {
      const action = this.mixer.clipAction(clip);
      if (clip.name !== 'idle') { action.setLoop(LoopOnce, 1); action.clampWhenFinished = true; }
      this.clips.set(clip.name, action);
    }
    this.clips.get('idle')?.play();
    this.root.attach(this.helmet);
  }

  private finish(from: MeshStandardMaterial): MeshStandardMaterial {
    // Blender numbers things that have the same name.
    const name = (from.name = from.name.replace(/\.\d+$/, ''));
    if (name === 'skin') return skin(from);
    if (name === 'wet') return wet();
    if (from.roughnessMap) { from.aoMap = from.roughnessMap; from.aoMapIntensity = 1; }
    // Cloth has a little fluff on it that catches the light along its edges.
    if (name === 'suit' || name === 'cap' || name === 'patch') {
      const cloth = Object.assign(new MeshPhysicalMaterial(), { name, map: from.map, normalMap: from.normalMap, roughnessMap: from.roughnessMap, metalnessMap: name === 'suit' ? from.metalnessMap : null, aoMap: from.aoMap, roughness: from.roughnessMap ? 1 : 0.8, metalness: name === 'suit' ? 1 : 0, sheen: name === 'cap' ? 0.55 : 0.4, sheenRoughness: 0.55, normalScale: from.normalScale.clone() });
      if (name === 'cap') cloth.sheenColor.setRGB(0.3, 0.22, 0.17);
      else cloth.sheenColor.setRGB(0.5, 0.48, 0.45);
      return cloth;
    }
    if (name === 'visor') { from.envMapIntensity = 1.1; from.side = 2; }
    // What shines on an eye is the water on it, and that is a part of its own.
    if (name === 'eye') return Object.assign(new MeshPhysicalMaterial(), { name, map: from.map, roughness: 0.6, metalness: 0, specularIntensity: 0.15 });
    return from;
  }

  protected part(name: string): Object3D {
    const found = this.parts.get(name);
    if (!found) throw new Error(`Pip has no ${name}.`);
    return found;
  }

  private handOf(s: Side): Hand {
    const hand = this.part(`${s} Hand`);
    const at = (name: string): Vector3 => hand.worldToLocal(new Vector3().setFromMatrixPosition(this.part(name).matrixWorld));
    const way = at(`${s} Finger2`);
    const flat = new Vector3().crossVectors(way, at(`${s} Finger1`).sub(at(`${s} Finger4`))).multiplyScalar(s === 'L' ? 1 : -1);
    // A finger bends towards the palm. Which way that is, the hand has to say.
    const palm = flat.clone().transformDirection(hand.matrixWorld);
    const place = (name: string): Vector3 => new Vector3().setFromMatrixPosition(this.part(name).matrixWorld);
    const fingers = [0, 1, 2, 3, 4].flatMap((i) => ['', '1', '2'].map((joint, k): Finger => {
      const [name, base] = [`${s} Finger${i}${joint}`, `${s} Finger${i}`];
      const bone = this.part(name);
      const along = k < 2 ? place(`${base}${k + 1}`).sub(place(name)) : place(name).sub(place(`${base}1`));
      const hinge = along.normalize().cross(palm).normalize().applyQuaternion(bone.getWorldQuaternion(new Quaternion()).invert());
      return { bone, hinge, rest: bone.quaternion.clone(), share: [0.72, 1.15, 0.85][k] as number, isThumb: i === 0 };
    }));
    return { clavicle: this.part(`${s} Clavicle`), upper: this.part(`${s} UpperArm`), fore: this.part(`${s} Forearm`), hand, fingers, own: aligned(way, flat, new Quaternion()).invert(), sign: s === 'L' ? 1 : -1 };
  }

  private legOf(s: Side): Leg {
    const sign = s === 'L' ? 1 : -1;
    return { thigh: this.part(`${s} Thigh`), calf: this.part(`${s} Calf`), foot: this.part(`${s} Foot`), at: new Vector3(), yaw: 0, lift: 0, sign };
  }

  /** Puts her somewhere, facing a way. */
  stand(x: number, z: number, yaw: number): void {
    this.root.position.set(x, 0, z);
    this.yaw = yaw;
    for (const s of SIDES) this.plant(this.legs[s], yaw);
  }

  protected plant(leg: Leg, yaw: number): void {
    const { x, z } = this.root.position;
    const out = 0.135 * leg.sign;
    leg.at.set(x + cos(yaw) * out + sin(yaw) * (leg.sign > 0 ? 0.03 : -0.01), 0, z - sin(yaw) * out + cos(yaw) * (leg.sign > 0 ? 0.03 : -0.01));
    leg.yaw = yaw + 0.13 * leg.sign;
  }

  /** Her helmet has been on for a while when the page opens. */
  wearHelmet(): void {
    this.stage = 4;
    this.isOn = true;
    this.both = 0;
  }

  /** Something that she carries on her back. */
  wear(thing: Object3D): void {
    const chest = this.part('Spine2');
    const suit = this.part('Pelvis').parent as Object3D;
    chest.updateWorldMatrix(true, false);
    suit.updateWorldMatrix(true, false);
    thing.applyMatrix4(new Matrix4().copy(chest.matrixWorld).invert().multiply(suit.matrixWorld));
    chest.add(thing);
  }

  /** All of her moves, feet and all. */
  shift(x: number, z: number): void {
    this.root.position.x += x;
    this.root.position.z += z;
    for (const s of SIDES) { this.legs[s].at.x += x; this.legs[s].at.z += z; }
  }

  get facing(): number {
    return this.yaw;
  }

  /** Turns all of her at once. That only works in the air. */
  spin(yaw: number): void {
    this.yaw = yaw;
    for (const s of SIDES) this.plant(this.legs[s], yaw);
  }

  /** Sinks down a little, or straightens up. */
  sink(deep: number): void {
    this.dipGoal = deep;
  }

  get helmetIsOn(): boolean {
    return this.isOn;
  }

  /** From her feet to the top of her, for whoever wants to tap her. */
  get tall(): number {
    return 1.72;
  }

  /** Where one of her boots is. */
  foot(side: Side): { readonly at: Vector3; readonly yaw: number; readonly up: number } {
    const { at, yaw, lift } = this.legs[side];
    return { at, yaw, up: lift + this.air };
  }

  watch(at: Vector3): void {
    this.look.goal.copy(at);
  }

  show(mood: Partial<{ smile: number; brows: number; wide: number; jaw: number }>): void {
    Object.assign(this.mood, mood);
  }

  // --- what she does ----------------------------------------------------------------------------------

  /** Turns round on the spot, one foot after the other. */
  *turnTo(yaw: number, steps = 4, pace = 0.42): Script {
    const from = this.yaw;
    const way = Math.sign(yaw - from) || 1;
    // The foot on the side she is turning to goes first.
    const order: readonly Side[] = way > 0 ? ['L', 'R'] : ['R', 'L'];
    const body = over(steps * pace + 0.15, (t) => (this.yaw = from + (yaw - from) * t), (t) => t * t * (3 - 2 * t));
    const { legs } = this;
    const feet = (function* (self: Pip): Script {
      for (let i = 0; i < steps; i += 1) {
        const leg = legs[order[i % 2] as Side];
        const start = { x: leg.at.x, z: leg.at.z, yaw: leg.yaw };
        const last = i >= steps - 2;
        self.plant(leg, last ? yaw : from + ((yaw - from) * (i + 1.35)) / steps);
        const end = { x: leg.at.x, z: leg.at.z, yaw: leg.yaw };
        self.dipGoal = 0.012;
        yield* over(pace * 0.86, (t) => {
          leg.at.x = start.x + (end.x - start.x) * t;
          leg.at.z = start.z + (end.z - start.z) * t;
          leg.yaw = start.yaw + (end.yaw - start.yaw) * t;
          leg.lift = 0.085 * sin(PI * min(1, t * 1.02)) ** 0.9;
        }, (t) => t * t * t * (t * (t * 6 - 15) + 10));
        leg.lift = 0;
        self.dipGoal = 0;
        yield* wait(pace * 0.14);
      }
    })(this);
    yield* all(body, feet);
  }

  /** Takes the helmet from under her arm and puts it on. `rise` is when she lifts it, and `click` when it locks. */
  *putOn({ camera, rise, click }: { readonly camera: Vector3; readonly rise: () => void; readonly click: () => void }): Script {
    const eye = (at: Vector3): void => this.watch(this.root.localToWorld(at.clone()));
    this.show({ smile: 0.55, brows: 0.25 });
    // First her eyes go to it, then her hand, then the rest of her.
    eye(new Vector3(0.35, 1.0, 0.55));
    yield* wait(0.28);
    yield* all(over(0.55, (t) => (this.both = t)), over(1.0, (t) => (this.stage = t)), over(1.0, (t) => (this.lean = 0.05 * sin(PI * t))));
    eye(new Vector3(0.0, 1.16, 0.5));
    yield* over(0.42, (t) => { this.stage = 1; this.twist = 0.10 * sin(PI * t); });
    // She looks up, straight at you, and cannot help smiling.
    this.watch(camera);
    yield* wait(0.22);
    this.show({ smile: 1.4, brows: 0.45, jaw: 0.13 });
    yield* over(1.25, (t) => (this.twist = -0.05 * sin(PI * t)));
    rise();
    // Bends her knees a little, because it is heavy, and up it goes.
    this.dipGoal = 0.032;
    yield* wait(0.12);
    this.show({ smile: 0.9, jaw: 0.03 });
    this.dipGoal = -0.012;
    yield* over(0.72, (t) => (this.stage = 1 + t));
    yield* over(0.34, (t) => (this.stage = 2 + t));
    this.dipGoal = 0.022;
    yield* over(0.62, (t) => (this.stage = 3 + t), (t) => t * t * (2.2 - 1.2 * t));
    this.dipGoal = 0;
    this.stage = 4;
    // A quarter turn until it locks.
    yield* over(0.16, (t) => (this.twist = 0.24 * t), curves.out);
    yield* over(0.26, (t) => (this.twist = 0.24 * (1 - t)), curves.in);
    this.isOn = true;
    click();
    yield* wait(0.22);
    yield* over(0.62, (t) => (this.both = 1 - t));
  }

  *thumbsUp(): Script {
    this.show({ smile: 0.9 });
    yield* over(0.5, (t) => (this.thumb = t), curves.over);
    yield* wait(0.85);
    yield* over(0.5, (t) => (this.thumb = 1 - t));
  }

  /** Does something that was recorded, and goes back to standing. */
  *act(name: string, rate = 0.92, share = 1): Script {
    const action = this.clips.get(name);
    const idle = this.clips.get('idle');
    if (!action || !idle) return;
    action.reset().setEffectiveTimeScale(rate).setEffectiveWeight(share).fadeIn(0.35).play();
    idle.fadeOut(0.35);
    this.playing = action;
    yield* wait(max(0.4, action.getClip().duration / rate - 0.5));
    idle.reset().fadeIn(0.5).play();
    action.fadeOut(0.5);
    yield* wait(0.5);
    this.playing = null;
  }

  /** Breaks off whatever she was doing, and lets her stand again. */
  stop(): void {
    this.playing?.fadeOut(0.3);
    this.clips.get('idle')?.reset().fadeIn(0.3).play();
    this.playing = null;
  }

  get isActing(): boolean {
    return this.playing !== null;
  }

  // --- every picture ----------------------------------------------------------------------------------

  update(dt: number, time: number): void {
    this.mixer.update(dt);
    this.root.rotation.y = 0;
    this.dip = pull(this.dip, this.dipGoal, 11, 0.55, dt);
    this.root.updateWorldMatrix(true, true);
    this.settle();
    this.glance(dt);
    this.handle(time);
    this.express(dt);
  }

  /** The body stands between its feet, and the feet stay where they are. */
  protected settle(): void {
    const { legs } = this;
    const hips = this.part('Pelvis');
    turnBy(hips, q.setFromAxisAngle(Y, this.yaw));
    const drop = this.dip.at + 0.018 * max(legs.L.lift, legs.R.lift) * 6;
    // The weight goes over the foot that is on the ground.
    const lift = legs.L.lift - legs.R.lift;
    v.set(cos(this.yaw), 0, -sin(this.yaw)).multiplyScalar(-lift * 0.62);
    hips.getWorldPosition(w).add(v);
    w.y += this.air - drop;
    // She turns about her own middle, not about the place where she was modelled.
    const { x, z } = this.root.position;
    const [dx, dz] = [w.x - v.x - x, w.z - v.z - z];
    w.x += dx * cos(this.yaw) + dz * sin(this.yaw) - dx;
    w.z += -dx * sin(this.yaw) + dz * cos(this.yaw) - dz;
    hips.position.copy((hips.parent as Object3D).worldToLocal(w));
    hips.updateWorldMatrix(true, true);
    for (const s of SIDES) {
      const leg = legs[s];
      leg.foot.getWorldQuaternion(r);
      // How the foot would be turned by itself, brought round to where it points.
      const ankle = 0.103;
      // In the air her legs hang down, and then come forward to meet the ground.
      const [up, back] = [this.tuck * (s === 'L' ? 0.17 : 0.10), this.tuck * (s === 'L' ? 0.16 : 0.05)];
      goal.set(leg.at.x - sin(leg.yaw) * back, ankle + leg.lift + this.air + up, leg.at.z - cos(leg.yaw) * back);
      const tip = leg.lift * 3.2 + this.tuck * 0.55;
      goal.x -= sin(leg.yaw) * 0.045;
      goal.z -= cos(leg.yaw) * 0.045;
      pole.set(sin(leg.yaw), 0, cos(leg.yaw));
      reach(leg.thigh, leg.calf, leg.foot, goal, pole);
      this.flat(leg, tip);
    }
  }

  protected readonly soles = new Map<Side, Quaternion>();

  /** Its sole on the ground, whatever the leg above it does. */
  protected flat(leg: Leg, tip: number): void {
    const s = leg.sign > 0 ? 'L' : 'R';
    let sole = this.soles.get(s);
    if (!sole) {
      // As it was modelled, the boot stood flat, pointing towards the reader.
      sole = (leg.foot as Bone).getWorldQuaternion(new Quaternion());
      const bone = leg.foot as Bone & { bind?: Quaternion };
      sole = bone.bind ?? sole;
      this.soles.set(s, sole.clone());
    }
    p.setFromAxisAngle(Y, leg.yaw).multiply(r.setFromAxisAngle(X, tip)).multiply(sole);
    faceAs(leg.foot, p);
    leg.foot.updateWorldMatrix(false, true);
  }

  /** Remembers how the boots stood when she was modelled. Has to be called before anything moves her. */
  measure(): void {
    this.root.updateWorldMatrix(true, true);
    for (const s of SIDES) this.soles.set(s, this.legs[s].foot.getWorldQuaternion(new Quaternion()));
  }

  /** Eyes first, then the head, then a little of the chest. */
  protected glance(dt: number): void {
    const { look } = this;
    const head = this.part('Head');
    head.getWorldPosition(v);
    w.copy(look.goal).sub(v);
    const yaw = atan2(sin(atan2(w.x, w.z) - this.yaw), cos(atan2(w.x, w.z) - this.yaw));
    const pitch = -atan2(w.y - 0.08, Math.hypot(w.x, w.z));
    const [far, up] = [clamp(yaw, -1.25, 1.25), clamp(pitch, -0.75, 0.62)];
    look.yaw = pull(look.yaw, far, 7.5, 0.86, dt);
    look.pitch = pull(look.pitch, up, 7.5, 0.86, dt);
    const across = X.clone().applyAxisAngle(Y, this.yaw);
    // With her helmet on she cannot look round without turning her shoulders.
    this.stiff = ease(this.stiff, this.stage > 3 ? 1 : 0, 3, dt);
    const back = 0.22 * this.stiff;
    for (const [name, share] of [['Spine1', 0.1 + back], ['Spine2', 0.14 + back], ['Neck', 0.3], ['Head', 0.42]] as const) {
      const bone = this.part(name);
      q.setFromAxisAngle(Y, look.yaw.at * share).multiply(p.setFromAxisAngle(across, look.pitch.at * share * (name.startsWith('Spine') ? 0.4 : 1.15) + (name.startsWith('Spine') ? this.lean : 0)));
      turnBy(bone, q);
      bone.updateWorldMatrix(false, true);
    }
    look.eyes[0] = ease(look.eyes[0], clamp(yaw - look.yaw.at, -0.5, 0.5), 28, dt);
    look.eyes[1] = ease(look.eyes[1], clamp(pitch - look.pitch.at, -0.3, 0.3), 28, dt);
    for (const s of SIDES) this.part(`${s}Eye`).quaternion.copy(this.ahead.get(s) as Quaternion);
    for (const s of SIDES) turnBy(this.part(`${s}Eye`), q.setFromAxisAngle(Y, look.eyes[0]).multiply(p.setFromAxisAngle(across, look.eyes[1])));
  }

  /** Where the helmet is now. */
  private held(): Held {
    const chest = this.part('Spine2');
    chest.updateWorldMatrix(true, false);
    m.multiplyMatrices(chest.matrixWorld, this.fits);
    const worn = { at: this.core.clone().applyMatrix4(m), turn: new Quaternion().setFromRotationMatrix(m.clone().scale(v.setScalar(1 / 0.94))) };
    const around = new Quaternion().setFromAxisAngle(Y, this.yaw);
    const own = ({ at, turn }: Held, follow = 0): Held => {
      const chest = this.part('Spine2').getWorldPosition(new Vector3());
      const sway = new Vector3(chest.x - this.root.position.x, 0, chest.z - this.root.position.z).multiplyScalar(follow);
      return { at: at.clone().applyQuaternion(around).add(this.root.position).add(sway).setY(at.y - this.dip.at), turn: around.clone().multiply(turn) };
    };
    const way = [own(CARRIED, 0.9), own(LOOKED_AT, 0.8), own(RAISED, 0.5), own(OVER, 1), worn];
    const i = min(3, Math.floor(this.stage));
    const t = this.stage - i;
    const at = (k: number): Held => way[clamp(k, 0, 4)] as Held;
    // Through all of them in one smooth line.
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    const place = new Vector3();
    for (const axis of ['x', 'y', 'z'] as const) {
      const [pa, pb, pc, pd] = [a.at[axis], b.at[axis], c.at[axis], d.at[axis]];
      // Over her head it stops, and then it comes straight down, or it would go through her face.
      const [ma, mb] = [i === 0 ? 0 : i === 3 ? (axis === 'y' ? (pc - pb) * 0.6 : 0) : (pc - pa) * 0.42, i === 3 ? 0 : i === 2 ? 0 : (pd - pb) * 0.42];
      place[axis] = (2 * t ** 3 - 3 * t ** 2 + 1) * pb + (t ** 3 - 2 * t ** 2 + t) * ma + (-2 * t ** 3 + 3 * t ** 2) * pc + (t ** 3 - t ** 2) * mb;
    }
    const turn = b.turn.clone().slerp(c.turn, smoothstep(0, 1, t));
    if (this.twist) turn.multiply(q.setFromAxisAngle(Y, this.twist));
    return { at: place, turn };
  }

  protected handle(time: number): void {
    const { hands, helmet } = this;
    const held = this.held();
    helmet.visible = true;
    // Its middle goes where it is held.
    helmet.scale.setScalar(0.94);
    helmet.quaternion.copy(held.turn);
    helmet.position.copy(held.at).sub(v.copy(this.core).multiplyScalar(0.94).applyQuaternion(held.turn)).sub(this.root.position);
    helmet.updateWorldMatrix(true, true);
    const out = new Vector3(cos(this.yaw), 0, -sin(this.yaw));
    const ahead = new Vector3(sin(this.yaw), 0, cos(this.yaw));
    const busy = this.isOn ? this.both : 1;
    // Her elbows go up with it, and come down again when it is on.
    const high = smoothstep(1.2, 2.6, this.stage) * (1 - 0.9 * smoothstep(3.05, 3.9, this.stage));
    for (const s of SIDES) {
      const h = hands[s];
      const share = s === 'L' ? busy : this.both;
      if (share > 0.001) {
        if (high) { turnBy(h.clavicle, q.setFromAxisAngle(ahead, h.sign * 0.3 * high * share)); h.clavicle.updateWorldMatrix(false, true); }
        const front = smoothstep(0, 0.8, this.stage);
        // Under her arm it lies on her wrist, with her hand round the front of it. In front of her there is a hand on either side.
        const under = new Vector3(0.05, -0.135, 0.13);
        // Once it is on, she holds it by the front of its rim, where there is room for her elbows.
        const late = smoothstep(2.7, 3.7, this.stage);
        const beside = new Vector3((0.106 + 0.02 * late) * h.sign, -0.072 - 0.035 * late, 0.012 + 0.075 * late);
        const spot = (s === 'L' ? under.lerp(beside, front) : beside).applyQuaternion(held.turn).add(held.at);
        const inward = v.copy(held.at).sub(spot).normalize().clone();
        const fingers = new Vector3().copy(ahead).multiplyScalar(0.55 + 0.45 * (1 - front) - 1.15 * late).addScaledVector(Y, 0.65 * front + 0.1 - 0.1 * late).addScaledVector(out, s === 'L' ? -0.6 * (1 - front) : 0);
        aligned(fingers, inward, r).multiply(h.own);
        const wrist = w.copy(spot).addScaledVector(fingers.normalize(), -0.082).addScaledVector(inward, -0.02).clone();
        pole.copy(out).multiplyScalar(h.sign * (0.9 + 0.35 * high)).addScaledVector(Y, (-0.75 + 0.35 * high) * (1 - late) - 1.1 * late).addScaledVector(ahead, (-0.45 + 0.75 * high) * (1 - late) + 0.1 * late);
        reach(h.upper, h.fore, h.hand, wrist, pole, share);
        faceAs(h.hand, r, share);
        h.hand.updateWorldMatrix(false, true);
        // A glove full of air keeps its fingers bent. Round something as large as this they have to open a little.
        this.curl(h, (s === 'L' ? -0.16 - 0.10 * front : -0.26) * share, -0.12 * share, share);
      } else if (this.float > 0.001) {
        // Nothing pulls her arms down, so they come up by themselves.
        turnBy(h.upper, q.setFromAxisAngle(ahead, h.sign * 0.72 * this.float).multiply(p.setFromAxisAngle(out, -0.42 * this.float)));
        h.upper.updateWorldMatrix(false, true);
        turnBy(h.fore, q.setFromAxisAngle(out, -0.62 * this.float));
        h.fore.updateWorldMatrix(false, true);
        this.curl(h, 0.06, 0.04);
      } else this.curl(h, 0.06 + 0.03 * sin(time * 0.8 + h.sign), 0.04);
      if (s === 'R' && this.thumb > 0.001) this.thumbs(h, out, ahead);
    }
    for (const face of this.faces) face.visible = this.stage < 3.62;
  }

  protected thumbs(h: Hand, out: Vector3, ahead: Vector3): void {
    const at = this.part('Spine2').getWorldPosition(new Vector3()).addScaledVector(out, -0.25).addScaledVector(ahead, 0.40).addScaledVector(Y, 0.05);
    pole.copy(out).multiplyScalar(-0.55).addScaledVector(Y, -1).addScaledVector(ahead, -0.35);
    const share = clamp(this.thumb, 0, 1.06);
    reach(h.upper, h.fore, h.hand, at, pole, min(1, share));
    // Fingers across, palm to the side: that leaves the thumb on top.
    aligned(new Vector3().copy(out).multiplyScalar(0.8).addScaledVector(ahead, 0.6).addScaledVector(Y, 0.8), new Vector3().copy(ahead).multiplyScalar(-1).addScaledVector(out, 0.75), r).multiply(h.own);
    faceAs(h.hand, r, min(1, share));
    h.hand.updateWorldMatrix(false, true);
    this.curl(h, 1.05 * min(1, share), 0, min(1, share));
    h.hand.updateWorldMatrix(false, true);
    // And that one goes straight up.
    const [a, b, c] = ['0', '01', '02'].map((n) => h.fingers.find(({ bone }) => bone.name.endsWith(`Finger${n}`))?.bone as Object3D) as [Object3D, Object3D, Object3D];
    for (const [bone, next, tilt] of [[a, b, 0.55], [b, c, 0.12], [c, null, -0.12]] as const) {
      const from = bone.getWorldPosition(new Vector3());
      const way = next ? next.getWorldPosition(new Vector3()).sub(from).normalize() : from.clone().sub(b.getWorldPosition(new Vector3())).normalize();
      const up = Y.clone().addScaledVector(out, tilt).normalize();
      turnBy(bone, new Quaternion().slerp(q.setFromUnitVectors(way, up), min(1, share)));
      bone.updateWorldMatrix(false, true);
    }
  }

  /** Closes a hand, as far as it says in radians. The thumb goes its own way. */
  protected curl(h: Hand, much: number, thumb: number, holds = 0): void {
    // Whoever holds something does not play with their fingers, as the one who was recorded did.
    for (const { bone, hinge, rest, share, isThumb } of h.fingers) bone.quaternion.slerp(rest, holds).multiply(q.setFromAxisAngle(hinge, isThumb ? thumb * share : much * share));
  }

  protected express(dt: number): void {
    this.blink -= dt;
    if (this.blink < -0.16) this.blink = Math.random() < 0.16 ? 0.12 : 1.8 + Math.random() * 3.4;
    const shut = this.blink < 0 ? sin((-this.blink / 0.16) * PI) ** 0.7 : 0;
    const { feel, mood } = this;
    for (const k of ['smile', 'brows', 'wide', 'jaw'] as const) feel[k] = ease(feel[k], mood[k], 6.5, dt);
    const values: Record<string, number> = {
      blinkL: shut, blinkR: shut, smileL: feel.smile * 0.85, smileR: feel.smile * 0.8, squintL: feel.smile * 0.3, squintR: feel.smile * 0.3, cheekL: feel.smile * 0.35, cheekR: feel.smile * 0.35,
      browUp: feel.brows * 0.6, browL: feel.brows * 0.35, browR: feel.brows * 0.35, wideL: feel.wide, wideR: feel.wide, jaw: feel.jaw,
    };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) if (names && much) for (const [name, value] of Object.entries(values)) { const i = names[name]; if (i !== undefined) much[i] = value; }
  }
}
