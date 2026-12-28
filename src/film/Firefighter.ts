import { CatmullRomCurve3, Matrix4, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Quaternion, RepeatWrapping, SRGBColorSpace, Vector3, type Bone, type Object3D, type SkinnedMesh, type Texture } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { all, curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, smoothstep } from '../core/spring';
import type { Rungs } from './FireEngine';
import { along, bell, CLIMB, FOOT, gone, HAND, hipsAt, limbAt, soft, waves, weightAt } from './climbing';
import { aligned, faceAs, reach, turnBy } from './limbs';
import { tame } from './look';
import { Pip, type Hand, type Side } from './Pip';
import { knitting, porous, woven } from './weave';

const { abs, atan2, cos, floor, max, min, PI, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [v, w, goal, pole] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
const [q, p, r] = [new Quaternion(), new Quaternion(), new Quaternion()];
const SIDES = ['L', 'R'] as const;
/** From the ground up to the ankle in a boot, and how far the ankle is behind the middle of the foot. */
const [ANKLE, BEHIND] = [0.103, 0.045];

/** From the middle of a rung to where a sole is, how far the ankle is behind the rung, and where a rung lies in a hand. */
const [RUNG, ARCH] = [0.020, 0.085];
const PALM = { long: 0.078, thick: 0.045 } as const;
/** From her hip joints up to where her spine begins. */
const PELVIS = 0.028;
/** How far her fingers bend round a rung, and when they let go of it. */
const [CLOSED, OPEN] = [1.0, 0.22];

/** How far her head was turned each way when the hood was laid out for it, in radians. */
const LAID = { up: 0.593, down: 0.419, round: 0.733 } as const;

/** How many metres of skin the picture of her face shows from edge to edge. */
const FACE = 0.287;

/** How many metres of cloth the picture of the clothes shows from edge to edge. */
const CLOTHES = 3.86;

/** How far beside her nose the pole is. One wants to see her face. */
const ASIDE = 0.10;

/** Where a hand should be, which way its fingers point and its palm faces, and how much of that it does. */
interface Reach {
  readonly wrist: Vector3;
  readonly fingers: Vector3;
  readonly palm: Vector3;
  readonly elbow: Vector3;
  share: number;
  curl: number;
}

/** A way of moving on two legs. */
interface Gait {
  /** How far one gets with two steps, and which part of that time a foot is on the ground. */
  readonly stride: number;
  readonly stands: number;
  /** How high the feet come, how much the hips go up and down, how deep they are, and how far she leans forward. */
  readonly lift: number;
  readonly bob: number;
  readonly deep: number;
  readonly lean: number;
  readonly arms: number;
}
const RUN: Gait = { stride: 2.05, stands: 0.36, lift: 0.27, bob: 0.034, deep: 0.075, lean: 0.17, arms: 1 };
const WALK: Gait = { stride: 1.30, stands: 0.60, lift: 0.085, bob: 0.016, deep: 0.022, lean: 0.03, arms: 0.35 };

/** Somebody on their way: along a line, `gone` metres from where it starts. */
interface Trip {
  readonly line: CatmullRomCurve3;
  readonly long: number;
  readonly gait: Gait;
  gone: number;
  /** How much of the gait there is: she starts from standing, and stops again. */
  share: number;
}

/** Where somebody sits: her hips, which way she faces, and what her hands hold on to, if anything. */
export type Seated = () => { readonly hips: Vector3; readonly yaw: number; readonly hold?: ((s: Side) => Vector3) | undefined };

export type Held = () => { readonly at: Vector3; readonly way: Vector3 };

/** A firefighter in full gear. Underneath is Pip, with the way she stands and looks. This one also runs, slides down poles, and steps into boots. */
export class Firefighter extends Pip {
  /** What the visor does: 0 is down, and 1 is up. */
  visor = 0;
  private visorNow = 0;
  private readonly shade: Object3D;
  /** While nothing happens she stands at ease: her weight on one leg, one hand on her hip. 1 is on her left leg, -1 on the right one, and 0 is upright. */
  ease: -1 | 0 | 1 = 0;
  private eased = 0;
  /** What everything on her is made of, for whoever wears the same. */
  readonly suits = new Map<string, MeshStandardMaterial>();
  /** The cloth that came with the clothes. */
  printed: Texture | null = null;
  private readonly boots: Readonly<Record<Side, Object3D>>;
  readonly empty: Readonly<Record<Side, Mesh>>;
  private readonly grips: Readonly<Record<Side, Reach>>;
  /** Where the helmet sits on her head. */
  private readonly worn = { at: new Vector3(), turn: new Quaternion(), size: new Vector3() };
  /** Where the helmet is when it is not on her head, and how far it is on its way there. */
  readonly rack = { at: new Vector3(), turn: new Quaternion() };
  private off = 0;
  private trip: Trip | null = null;
  /** The pole, how much of her hangs on it, and how high up. */
  private readonly pole = { at: new Vector3(), share: 0, high: 0 };
  /** How each foot is tilted, on top of what its height says. */
  private readonly tilts: Record<Side, number> = { L: 0, R: 0 };

  constructor(file: GLTF, { cloth, like }: { readonly cloth?: Texture; readonly like?: Firefighter } = {}) {
    super(file);
    if (cloth) {
      // A picture inside a model starts at its top, and one that comes by itself at the bottom.
      cloth.colorSpace = SRGBColorSpace;
      cloth.wrapT = RepeatWrapping;
      cloth.repeat.y = -1;
    }
    const { scene } = file;
    const [shade, left, right] = ['visor', 'bootL', 'bootR'].map((n) => scene.getObjectByName(n) ?? this.root.getObjectByName(n));
    if (!shade || !left || !right) throw new Error('A part of the firefighter is missing.');
    [this.shade, this.boots] = [shade, { L: left, R: right }];
    this.root.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      if (o.morphTargetDictionary?.left !== undefined) this.hood = o;
      const from = o.material as MeshStandardMaterial;
      const same = like?.suits.get(from.name);
      if (same) { o.material = same; return; }
      if (from.name === 'turnout') {
        this.printed = from.map;
        const to = Object.assign(new MeshPhysicalMaterial(), { name: 'turnout', map: cloth ?? from.map, normalMap: from.normalMap, roughnessMap: from.roughnessMap, metalnessMap: from.metalnessMap, aoMap: from.aoMap, roughness: 1, metalness: 1, sheen: 0.35, sheenRoughness: 0.6 });
        to.sheenColor.setRGB(0.16, 0.17, 0.2);
        woven(to, CLOTHES);
        tame(to, 3.2);
        o.material = to;
      }
      if (from.name === 'skin') porous(from, FACE);
      if (from.name === 'hood') {
        const { slope, shade, wide } = knitting();
        for (const picture of [slope, shade]) picture.repeat.setScalar(1 / wide);
        const to = Object.assign(new MeshPhysicalMaterial(), { name: 'hood', color: from.color.clone(), map: shade, normalMap: slope, roughness: 0.92, metalness: 0, sheen: 0.55, sheenRoughness: 0.5, vertexColors: true });
        to.sheenColor.setRGB(0.13, 0.125, 0.12);
        tame(to, 2.4);
        o.material = to;
      }
      if (from.name === 'visor') { const to = Object.assign(new MeshPhysicalMaterial(), { name: 'visor', color: from.color, metalness: 1, roughness: 0.07, transparent: true, opacity: 0.90, side: 2, envMapIntensity: 1.25 }); tame(to, 12); o.material = to; }
      if (from.name === 'shell') tame(from, 9);
      if (from.name === 'glove') tame(from, 2.6);
      this.suits.set(from.name, o.material as MeshStandardMaterial);
    });
    // The same boots once more, for when nobody is in them.
    this.root.updateWorldMatrix(true, true);
    const empty = (s: Side): Mesh => {
      const worn = this.boots[s] as SkinnedMesh;
      const foot = this.part(`${s} Foot`);
      const bone = worn.skeleton.bones.indexOf(foot as Bone);
      const mesh = new Mesh(worn.geometry, worn.material);
      const ankle = new Vector3().setFromMatrixPosition(foot.matrixWorld);
      mesh.userData.own = new Matrix4().makeTranslation(-ankle.x, 0, -ankle.z - BEHIND).multiply(foot.matrixWorld).multiply(worn.skeleton.boneInverses[bone] as Matrix4);
      mesh.matrixAutoUpdate = false;
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.visible = false;
      return mesh;
    };
    this.empty = { L: empty('L'), R: empty('R') };
    for (const name of ['Spine2', 'Neck', 'Head']) this.upright.set(name, this.part(name).getWorldQuaternion(new Quaternion()));
    // The helmet goes where her head goes.
    const head = this.part('Head');
    head.attach(this.helmet);
    this.worn.at.copy(this.helmet.position);
    this.worn.turn.copy(this.helmet.quaternion);
    this.worn.size.copy(this.helmet.scale);
    const free = (): Reach => ({ wrist: new Vector3(), fingers: new Vector3(0, 0, 1), palm: new Vector3(0, -1, 0), elbow: new Vector3(0, -1, 0), share: 0, curl: 0 });
    this.grips = { L: free(), R: free() };
    this.wearHelmet();
  }

  /** Puts an empty boot somewhere. */
  leaveBoot(s: Side, x: number, z: number, yaw: number): void {
    const mesh = this.empty[s];
    mesh.matrix.makeRotationY(yaw).setPosition(x, 0, z).multiply(mesh.userData.own as Matrix4);
    mesh.matrixWorldNeedsUpdate = true;
  }

  /** Whether a boot is on her foot, or stands about empty. */
  wearsBoot(s: Side, yes: boolean): void {
    this.boots[s].visible = yes;
    this.empty[s].visible = !yes;
  }

  /** Whether she has her boots on. Without them she is in her socks. */
  set booted(yes: boolean) {
    for (const s of SIDES) this.boots[s].visible = yes;
  }

  boot(s: Side): Object3D {
    return this.boots[s];
  }

  /** Whoever wears a golden visor needs no eyes behind it. */
  hideEyes(): void {
    for (const face of this.faces) if (!['skin', 'cap', 'mouth'].includes((face.material as MeshStandardMaterial).name)) face.visible = false;
  }

  get isAway(): boolean {
    return this.trip !== null;
  }

  // --- what she does ----------------------------------------------------------------------------------

  /** Goes along a line, on foot. `speed` is what she gets to, in metres a second. */
  *go(line: readonly Vector3[], speed: number, { stops = false, starts = 0.45, step }: { readonly stops?: boolean; readonly starts?: number; readonly step?: () => void } = {}): Script {
    const curve = new CatmullRomCurve3([this.root.position.clone(), ...line.map((at) => at.clone())], false, 'centripetal');
    const trip: Trip = { line: curve, long: curve.getLength(), gait: speed > 2 ? RUN : WALK, gone: 0, share: 0 };
    this.trip = trip;
    let [fast, heard] = [0, 0];
    const last = line[line.length - 1] as Vector3;
    while (trip.gone < trip.long - 0.01) {
      const dt: number = yield;
      const left = trip.long - trip.gone;
      // Nobody starts or stops at once.
      const wants = stops ? min(speed, 0.25 + left * 2.1) : speed;
      fast += clamp(wants - fast, -6 * dt, (speed / starts) * dt);
      trip.gone = min(trip.long, trip.gone + fast * dt);
      trip.share = min(1, trip.gone / 0.35, stops ? left / 0.4 : 1);
      const steps = floor((trip.gone / trip.gait.stride) * 2 + 0.2);
      if (steps > heard) { heard = steps; step?.(); }
    }
    const way = curve.getTangentAt(1);
    this.trip = null;
    if (stops) this.stand(last.x, last.z, atan2(way.x, way.z));
  }

  /** Takes hold of a pole, at a height above the ground. */
  hang(at: Vector3, high: number, yaw: number): void {
    this.pole.at.copy(at);
    this.pole.share = 1;
    this.pole.high = high;
    this.air = high;
    this.beside(yaw);
  }

  /** The pole is right in front of her. */
  private beside(yaw: number): void {
    this.stand(this.pole.at.x - sin(yaw) * 0.27 - cos(yaw) * ASIDE, this.pole.at.z - cos(yaw) * 0.27 + sin(yaw) * ASIDE, yaw);
  }

  /** Slides down, lands with bent knees, and lets go. */
  *slide(yaw: number, land: () => void): Script {
    let [high, fall] = [this.pole.high, 0];
    const from = this.yaw;
    const top = high;
    while (high > 0) {
      const dt: number = yield;
      // It is a fall that hands and boots hold back, a little more towards the end.
      const brake = smoothstep(1.3, 0.2, high);
      fall = min(fall + (6.4 - fall * 1.25) * dt, 4.2 - 2.0 * brake);
      high = max(0, high - fall * dt);
      this.pole.high = this.air = high;
      // She comes round the pole a little on her way.
      this.beside(from + (yaw - from) * smoothstep(top, 0.3, high));
      if (high < 0.62) this.pole.share = max(0.001, smoothstep(0.06, 0.62, high)) * 0.5 + 0.5;
    }
    land();
    this.air = 0;
    this.sink(0.25);
    yield* wait(0.17);
    this.sink(0);
    yield* over(0.34, (t) => (this.pole.share = 0.5 * (1 - t)), curves.smooth);
    this.pole.share = 0;
  }

  /** Sits on something that may move. Null when she gets up. */
  sit(seat: Seated | null): void {
    this.seat = seat;
    if (!seat) this.air = 0;
  }
  private seat: Seated | null = null;
  get isSitting(): boolean {
    return this.seat !== null;
  }

  /** The middle of her face, and the top of her helmet. */
  get head(): Vector3 { return this.part('Head').getWorldPosition(new Vector3()).add(new Vector3(0, 0.09, 0)); }
  get crown(): Vector3 { const at = this.helmet.getWorldPosition(new Vector3()); return at.add(new Vector3(0, 0.135, 0)); }

  // --- her head ---

  /** How her chest, her neck and her head stood when she was modelled. */
  private readonly upright = new Map<string, Quaternion>();
  /** Where she looks by herself while she climbs, and for how long still. */
  private readonly gaze = { at: new Vector3(), next: 0, way: 'hand' as 'hand' | 'top' | 'rung', eyes: [0, 0] as [number, number] };
  /** How her head is turned against her chest, up, down, round to her left, and to her right. 1 is as far as the hood was laid out for: it falls as that asks. */
  private hood: Mesh | null = null;
  readonly turned = { up: 0, down: 0, left: 0, right: 0 };

  /** What somebody on a ladder looks at: the rung the next hand goes for, before it gets there, the one in front of her, and now and then the top. */
  private looks(dt: number): Vector3 {
    const { gaze, look, ladder, rung, flow } = this;
    if (!ladder || flow < 0.05) return look.goal;
    const place = ladder();
    gaze.next -= dt;
    const hands = [limbAt(rung + 0.10, 0, HAND, flow), limbAt(rung + 0.10, 1, HAND, flow)] as const;
    const i = hands.findIndex(({ t }) => t > 0 && t < 0.72);
    if (gaze.next <= 0) {
      gaze.way = gaze.way === 'top' || Math.random() < 0.72 ? (i >= 0 ? 'hand' : 'rung') : 'top';
      gaze.next = gaze.way === 'top' ? 0.8 + 0.5 * Math.random() : 0.45 + 0.7 * Math.random();
    }
    if (gaze.way === 'top') return look.goal;
    const hand = hands[i];
    if (hand) gaze.at.copy(place.at(hand.from + CLIMB.above + 1, (i === 0 ? 1 : -1) * 0.06));
    else if (gaze.way === 'rung') gaze.at.copy(place.at(floor(rung) + 6.6, 0));
    return gaze.at;
  }

  /**
   * Her eyes jump to what she looks at. When it is further away than a glance, her head follows, slower, and not all of the way; her neck bends for
   * half of it, and her chest only a little. Whatever her body does on its way up, her head stays level: that is how people see.
   */
  protected override glance(dt: number): void {
    const { look, gaze, upright, yaw: own } = this;
    const [chest, neck, head] = [this.part('Spine2'), this.part('Neck'), this.part('Head')];
    if (!upright.size) return super.glance(dt);
    const across = new Vector3(cos(own), 0, -sin(own));
    head.getWorldPosition(w);
    w.sub(this.looks(dt)).negate();
    const yaw = atan2(sin(atan2(w.x, w.z) - own), cos(atan2(w.x, w.z) - own));
    const pitch = -atan2(w.y - 0.08, Math.hypot(w.x, w.z));
    // What her eyes can do alone they do alone.
    const beyond = (x: number, alone: number): number => Math.sign(x) * max(0, abs(x) - alone);
    look.yaw = pull(look.yaw, clamp(beyond(yaw, 0.10) * 0.92, -1.15, 1.15), 6.2, 0.95, dt);
    look.pitch = pull(look.pitch, clamp(beyond(pitch, 0.12) * 0.88, -0.62, 0.55), 5.8, 0.95, dt);
    const [round, tips] = [look.yaw.at, look.pitch.at];
    const down = this.isSitting || this.ladder ? 0 : this.lean;
    for (const [name, share] of [['Spine1', 0.07], ['Spine2', 0.10]] as const) {
      turnBy(this.part(name), q.setFromAxisAngle(Y, round * share).multiply(p.setFromAxisAngle(across, tips * share * 0.5 + down)));
      this.part(name).updateWorldMatrix(false, true);
    }
    const rest = (name: string): Quaternion => upright.get(name) as Quaternion;
    // How far each of them is turned from how it was modelled.
    const body = chest.getWorldQuaternion(new Quaternion()).multiply(r.copy(rest('Spine2')).invert());
    const carried = head.getWorldQuaternion(new Quaternion()).multiply(r.copy(rest('Head')).invert());
    this.sways += dt;
    const t = this.sways;
    const alive = 0.006 * sin(t * 1.3) + 0.004 * sin(t * 2.9 + 1);
    const level = new Quaternion().setFromAxisAngle(Y, own + round + 0.005 * sin(t * 0.9 + 2)).multiply(p.setFromAxisAngle(X, tips + alive)).multiply(p.setFromAxisAngle(Z, -0.07 * round + 0.006 * sin(t * 0.7)));
    // A little of what her body does gets through to it.
    level.slerp(carried, 0.12);
    const between = body.clone().slerp(level, 0.45);
    faceAs(neck, between.multiply(rest('Neck')));
    neck.updateWorldMatrix(false, true);
    faceAs(head, q.copy(level).multiply(rest('Head')));
    head.updateWorldMatrix(false, true);
    // The hood is told how her head stands on her chest.
    w.set(0, 0, 1).applyQuaternion(body.copy(chest.getWorldQuaternion(new Quaternion())).multiply(r.copy(rest('Spine2')).invert()).invert().multiply(level));
    const [side, high] = [atan2(w.x, w.z), Math.asin(clamp(w.y, -1, 1))];
    Object.assign(this.turned, { up: max(0, high) / LAID.up, down: max(0, -high) / LAID.down, left: max(0, side) / LAID.round, right: max(0, -side) / LAID.round });
    const { morphTargetDictionary: ways, morphTargetInfluences: much } = this.hood ?? {};
    if (ways && much) for (const [name, share] of Object.entries(this.turned)) much[ways[name] as number] = min(1.25, share);
    // Eyes: they get there first, hold on to it while her head comes after, and are never quite still.
    const [ex, ey] = [clamp(yaw - round, -0.55, 0.55), clamp(pitch - tips, -0.24, 0.26)];
    if (Math.hypot(ex - gaze.eyes[0], ey - gaze.eyes[1]) > 0.30 && this.blink > 0.25 && Math.random() < 0.4) this.blink = 0.02;
    gaze.eyes = [ex, ey];
    look.eyes[0] = ease(look.eyes[0], ex, 34, dt);
    look.eyes[1] = ease(look.eyes[1], ey, 34, dt);
    for (const s of SIDES) {
      const eye = this.part(`${s}Eye`);
      eye.quaternion.copy(this.ahead.get(s) as Quaternion);
      turnBy(eye, q.setFromAxisAngle(Y, look.eyes[0]).multiply(p.setFromAxisAngle(across, look.eyes[1])));
    }
  }
  private sways = Math.random() * 9;

  /** A face is never quite still, and not the same on both sides. While she climbs one sees her breathe, and how she makes an effort with every step. */
  protected override express(dt: number): void {
    super.express(dt);
    const t = this.sways;
    const works = this.ladder ? this.flow : 0;
    this.effort = ease(this.effort, works, 2.2, dt);
    const step = this.rung - floor(this.rung);
    const push = this.effort * bell((step - 0.30) / 0.62, 0.5);
    const breath = this.effort * (0.5 + 0.5 * sin(t * 4.1));
    const [slow, other] = [sin(t * 0.83) * sin(t * 0.31 + 1), sin(t * 0.67 + 2) * sin(t * 0.23)];
    // Her lids go up and down with her eyes.
    const [lifts, lowers] = [max(0, -this.look.eyes[1]) * 1.9, max(0, this.look.eyes[1]) * 1.3];
    const more: Record<string, number> = {
      blinkL: lowers, blinkR: lowers, jaw: 0.035 * breath + 0.02 * push, squintL: 0.30 * push + 0.05 * slow, squintR: 0.36 * push + 0.05 * other, browL: 0.05 * slow, browR: 0.09 * other, browUp: 0.05 * other,
      smileL: 0.05 * slow, smileR: 0.03 * other, cheekL: 0.10 * push, cheekR: 0.13 * push, wideL: 0.05 * slow + lifts, wideR: 0.05 * slow + lifts,
    };
    for (const { morphTargetDictionary: names, morphTargetInfluences: much } of this.faces) if (names && much) for (const [name, value] of Object.entries(more)) { const i = names[name]; if (i !== undefined) much[i] = clamp((much[i] ?? 0) + value, 0, 1.4); }
  }
  private effort = 0;

  // --- on a ladder ---

  /** Stands on a ladder, `rung` rungs from its lower end. Null when she gets off. */
  climbs(ladder: (() => Rungs) | null, rung = 0): void {
    this.ladder = ladder;
    this.rung = rung;
  }
  private ladder: (() => Rungs) | null = null;
  private rung = 0;
  /** What a hand does that does not hold on: where it goes, and how much of that. */
  private readonly free = { at: new Vector3(), side: 'R' as Side, share: 0, wants: 0 };

  /** Up or down some rungs. `step` is told whenever a foot comes down on one. */
  *climb(rungs: number, pace = 0.8, step?: () => void): Script {
    const from = this.rung;
    const [many, way] = [abs(rungs), Math.sign(rungs)];
    const gets = 0.9 * pace;
    let heard = 0;
    yield* over(many * pace + gets, (t) => {
      const up = gone(t * (many * pace + gets), many, pace, gets);
      this.rung = from + way * up;
      this.flow = smoothstep(0, 0.9, up) * smoothstep(0, 0.9, many - up);
      if (floor(up + (way > 0 ? 1 - FOOT.to : FOOT.from)) > heard) { heard += 1; step?.(); }
    }, (t) => t);
    this.rung = from + rungs;
    this.flow = 0;
  }
  /** How much she is in the swing of it. */
  private flow = 0;

  /** One hand lets go, and reaches for something. Null when it goes back to its rung. */
  offers(at: Vector3 | null, side: Side = 'R'): void {
    if (at) { this.free.at.copy(at); this.free.side = side; }
    this.free.wants = at ? 1 : 0;
  }

  private ladders(ladder: Rungs): void {
    const { legs, rung, flow } = this;
    const { up, out } = ladder;
    const hips = this.part('Pelvis');
    this.yaw = atan2(up.x, up.z);
    const [ahead, across] = [new Vector3(sin(this.yaw), 0, cos(this.yaw)), new Vector3(cos(this.yaw), 0, -sin(this.yaw))];
    const feet = { R: limbAt(rung, 0, FOOT, flow), L: limbAt(rung, 1, FOOT, flow) };
    const hand = { L: limbAt(rung, 0, HAND, flow), R: limbAt(rung, 1, HAND, flow) };
    const [swing, grab] = [{ L: bell(feet.L.t, 0.45), R: bell(feet.R.t, 0.45) }, { L: bell(hand.L.t, 0.7), R: bell(hand.R.t, 0.7) }];
    // Her weight is over the foot that stands. The hip of the other leg comes up with its knee, and forward.
    const [over_, hike] = [weightAt(rung) * (0.4 + 0.6 * flow), swing.L - swing.R];
    // On a ladder that is less steep than the one it was worked out for, she leans further forward.
    const lean = CLIMB.lean + waves(CLIMB.nod, rung) + 0.85 * (CLIMB.steep - Math.asin(clamp(up.y, -1, 1)));
    const spine = new Vector3().addScaledVector(ahead, sin(lean)).addScaledVector(Y, cos(lean));
    const middle = ladder.at(hipsAt(rung) + waves(CLIMB.rise, 0)).addScaledVector(up, CLIMB.high).addScaledVector(out, CLIMB.off + waves(CLIMB.sway, rung));
    this.root.position.set(middle.x, 0, middle.z);
    this.root.updateWorldMatrix(true, true);
    turnBy(hips, q.setFromAxisAngle(ahead, 0.10 * hike + 0.02 * over_).multiply(r.setFromAxisAngle(across, lean * 0.80)).multiply(p.setFromAxisAngle(Y, this.yaw - 0.09 * hike)));
    w.copy(middle).addScaledVector(spine, PELVIS).addScaledVector(across, 0.030 * over_);
    hips.position.copy((hips.parent as Object3D).worldToLocal(w.clone()));
    hips.updateWorldMatrix(true, true);
    // The shoulder of the hand that reaches goes up and forward. The other hip is up at that moment, so her side on that side grows long.
    const reaches = grab.L - grab.R;
    for (const [name, share] of [['Spine', 0.30], ['Spine1', 0.38], ['Spine2', 0.32]] as const) {
      turnBy(this.part(name), q.setFromAxisAngle(ahead, share * (0.11 * reaches - 0.10 * hike)).multiply(r.setFromAxisAngle(across, lean * 0.20 * share)).multiply(p.setFromAxisAngle(Y, share * (0.09 * hike - 0.16 * reaches))));
      this.part(name).updateWorldMatrix(false, true);
    }
    for (const s of SIDES) {
      const leg = legs[s];
      const { from, t } = feet[s];
      const [from_, to] = [ladder.at(from, leg.sign * 0.115), ladder.at(from + 2, leg.sign * 0.115)];
      leg.yaw = this.yaw + 0.12 * leg.sign;
      // Back from its rung, up past the next one, and down on the one after that from above. It turns about the rung it stands on.
      const { foot } = CLIMB;
      const tip = -0.05 + foot.toe * bell(t, 0.32) - 0.16 * bell(t, 0.86) + foot.heel * this.stood(rung - from, t);
      goal.copy(from_).lerp(to, along(t, foot.late)).addScaledVector(out, foot.out * bell(t, foot.top));
      goal.addScaledVector(Y, (ANKLE + RUNG) * cos(tip) + ARCH * sin(tip)).addScaledVector(ahead, (ANKLE + RUNG) * sin(tip) - ARCH * cos(tip)).addScaledVector(across, leg.sign * 0.015 * bell(t, 0.5));
      leg.at.set(goal.x, 0, goal.z);
      pole.copy(ahead).multiplyScalar(0.55).addScaledVector(across, leg.sign * (0.16 + 0.14 * swing[s])).addScaledVector(Y, 0.25).normalize();
      reach(leg.thigh, leg.calf, leg.foot, goal, pole);
      // Its toes hang while it goes up, and come up before it lands. When it carries her, its heel sinks a little.
      this.flat(leg, tip);
    }
  }

  /** Holds something with both hands: where it is, and which way it points. One hand is at its back, and the other further along. Null when she lets go. */
  aims(what: Held | null): void {
    this.thing = what;
  }
  private thing: Held | null = null;
  private holding = 0;
  private lastHeld: { readonly at: Vector3; readonly way: Vector3 } | null = null;

  /** Keeps one hand on the pole while she waits. */
  holds(at: Vector3 | null): void {
    this.waits = at;
  }
  private waits: Vector3 | null = null;
  private waiting = 0;

  /** One foot goes up, over the edge of a boot, and down into it, or out of it again. */
  *stepTo(s: Side, x: number, z: number, high: number, seconds: number): Script {
    const leg = this.legs[s];
    const start = { x: leg.at.x, z: leg.at.z };
    // The weight goes over to the other foot first.
    this.sink(0.02);
    yield* over(seconds, (t) => {
      const go = smoothstep(0.30, 0.70, t);
      leg.at.x = start.x + (x - start.x) * go;
      leg.at.z = start.z + (z - start.z) * go;
      leg.lift = high * smoothstep(0, 0.36, t) * smoothstep(1, 0.64, t);
      this.tilts[s] = 0.35 * sin(PI * t);
    }, (t) => t);
    leg.lift = 0;
    this.tilts[s] = 0;
    this.sink(0);
  }

  /** Follows her feet with the rest of her. */
  *shiftTo(x: number, z: number, seconds: number): Script {
    const from = this.root.position.clone();
    yield* over(seconds, (t) => this.root.position.set(from.x + (x - from.x) * t, 0, from.z + (z - from.z) * t), curves.smooth);
  }

  /** The helmet is somewhere else when the page opens. */
  leaveHelmet(at: Vector3, turn: Quaternion): void {
    this.rack.at.copy(at);
    this.rack.turn.copy(turn);
    this.off = 1;
  }

  /** Takes the helmet from where it is, with both hands, and puts it on. */
  *takeHelmet(click: () => void): Script {
    yield* over(0.42, (t) => (this.both = t), curves.smooth);
    yield* over(1.05, (t) => (this.off = 1 - t), (t) => t * t * (3 - 2 * t));
    click();
    this.sink(0.02);
    yield* wait(0.1);
    this.sink(0);
    yield* over(0.4, (t) => (this.both = 1 - t), curves.smooth);
  }

  *putBack(): Script {
    yield* over(0.4, (t) => (this.both = t), curves.smooth);
    yield* over(1.0, (t) => (this.off = t), (t) => t * t * (3 - 2 * t));
    yield* over(0.4, (t) => (this.both = 1 - t), curves.smooth);
  }

  // --- every picture ----------------------------------------------------------------------------------

  protected override settle(): void {
    const { legs, trip } = this;
    const hips = this.part('Pelvis');
    if (this.ladder) { this.ladders(this.ladder()); return; }
    if (this.seat) {
      const { hips: at, yaw } = this.seat();
      this.yaw = yaw;
      this.root.position.set(at.x, 0, at.z);
      this.root.updateWorldMatrix(true, true);
      turnBy(hips, q.setFromAxisAngle(Y, yaw));
      hips.position.copy((hips.parent as Object3D).worldToLocal(w.copy(at)));
      hips.updateWorldMatrix(true, true);
      for (const s of SIDES) {
        const leg = legs[s];
        leg.yaw = yaw;
        goal.set(at.x + sin(yaw) * 0.46 + cos(yaw) * leg.sign * 0.12, at.y - 0.42, at.z + cos(yaw) * 0.46 - sin(yaw) * leg.sign * 0.12);
        pole.set(sin(yaw) * 0.7, 1, cos(yaw) * 0.7).normalize();
        reach(leg.thigh, leg.calf, leg.foot, goal, pole);
        this.flat(leg, 0);
      }
      return;
    }
    const wanted: Record<Side, { tilt: number }> = { L: { tilt: 0 }, R: { tilt: 0 } };
    let [lean, drop, twist, roll] = [0, this.dip.at, 0, 0];
    const cross = new Vector3();
    if (trip) {
      const { line, long, gait, gone, share } = trip;
      const spot = (s: number, into: Vector3): Vector3 => { const u = s / long; line.getPointAt(clamp(u, 0, 1), into); if (u > 1 || u < 0) into.addScaledVector(line.getTangentAt(clamp(u, 0, 1)), (u - clamp(u, 0, 1)) * long); return into; };
      const way = (s: number): Vector3 => line.getTangentAt(clamp(s / long, 0, 1));
      const heading = way(gone + 0.25);
      const yaw = atan2(heading.x, heading.z);
      const turn = atan2(sin(yaw - this.yaw), cos(yaw - this.yaw));
      this.yaw += turn * min(1, share * 0.35 + 0.05);
      spot(gone, v);
      this.root.position.set(v.x, 0, v.z);
      const phase = gone / gait.stride;
      // Where a foot stands does not depend on time, only on the way that lies behind her: so it never slides.
      for (const [s, late] of [['L', 0], ['R', 0.5]] as const) {
        const u = phase - late + 0.12;
        const n = floor(u);
        const f = u - n;
        const planted = (k: number, into: Vector3): number => { const at = (k + late - 0.12) * gait.stride + (gait.stands * gait.stride) / 2; spot(at, into); const t = way(at); const side = legs[s].sign * (gait === RUN ? 0.075 : 0.10); into.x += t.z * side; into.z -= t.x * side; return atan2(t.x, t.z); };
        const leg = legs[s];
        const turned = planted(n, v);
        let [lift, tilt] = [0, 0];
        if (f < gait.stands) {
          // Down on the heel, over the whole foot, and off with the toes.
          const g = f / gait.stands;
          tilt = g < 0.15 ? -(gait === RUN ? 0.10 : 0.26) * (1 - g / 0.15) : gait === RUN ? 0.75 * smoothstep(0.55, 1, g) : 0.5 * smoothstep(0.62, 1, g);
        } else {
          const g = (f - gait.stands) / (1 - gait.stands);
          planted(n + 1, w);
          v.lerp(w, g * g * (3 - 2 * g) * 0.55 + g * 0.45);
          lift = gait.lift * sin(PI * g ** 0.85) ** 1.2;
          tilt = gait === RUN ? 0.75 + 0.45 * sin(PI * min(1, g * 1.4)) - 0.85 * smoothstep(0.35, 1, g) : 0.5 * (1 - smoothstep(0, 0.55, g)) - 0.26 * smoothstep(0.5, 1, g);
        }
        leg.at.x += (v.x - leg.at.x) * share;
        leg.at.z += (v.z - leg.at.z) * share;
        leg.yaw += atan2(sin(turned - leg.yaw), cos(turned - leg.yaw)) * share;
        leg.lift = lift * share;
        wanted[s].tilt = tilt * share;
      }
      const beat = 2 * PI * (phase + 0.12);
      drop += (gait.deep + gait.bob * cos(2 * beat - gait.stands * 2 * PI)) * share;
      twist = 0.13 * cos(beat) * share * (gait === RUN ? 1 : 0.7);
      roll = 0.045 * sin(beat) * share;
      lean = gait.lean * share;
      this.stridesNow = { beat, share, gait };
    } else {
      drop += 0.018 * max(legs.L.lift, legs.R.lift) * 2;
      this.stridesNow = { ...this.stridesNow, share: 0 };
    }
    const { pole: on } = this;
    this.eased = ease(this.eased, trip || this.seat || this.isActing || on.share > 0 ? 0 : this.ease, 3.2, 1 / 60);
    roll += 0.055 * this.eased;
    turnBy(hips, q.setFromAxisAngle(Y, this.yaw + twist).multiply(p.setFromAxisAngle(new Vector3(0, 0, 1), roll)));
    const calm = trip ? 1 - trip.share : 1 - on.share;
    const { x, z } = this.root.position;
    hips.getWorldPosition(w);
    const [dx, dz] = [(w.x - x) * calm, (w.z - z) * calm];
    const lift = trip ? 0 : legs.L.lift - legs.R.lift;
    cross.set(cos(this.yaw), 0, -sin(this.yaw)).multiplyScalar(-lift * 0.24);
    w.set(x + dx * cos(this.yaw) + dz * sin(this.yaw) + cross.x, w.y + this.air - drop - 0.10 * on.share, z - dx * sin(this.yaw) + dz * cos(this.yaw) + cross.z);
    if (this.eased) w.add(v.set(cos(this.yaw), 0, -sin(this.yaw)).multiplyScalar(this.eased * 0.045)).setY(w.y - 0.006 * abs(this.eased));
    if (lean) w.add(v.set(sin(this.yaw), 0, cos(this.yaw)).multiplyScalar(-lean * 0.12));
    hips.position.copy((hips.parent as Object3D).worldToLocal(w));
    hips.updateWorldMatrix(true, true);
    const across = X.clone().applyAxisAngle(Y, this.yaw);
    if (lean || twist) for (const [name, much] of [['Spine', 0.45], ['Spine1', 0.35], ['Spine2', 0.2]] as const) { turnBy(this.part(name), q.setFromAxisAngle(across, lean * much).multiply(p.setFromAxisAngle(Y, -twist * 0.9))); this.part(name).updateWorldMatrix(false, true); }
    for (const s of SIDES) {
      const leg = legs[s];
      const tilt = wanted[s].tilt + this.tilts[s] + (trip ? 0 : leg.lift * 0.9);
      // The foot rolls over its ball or its heel, and the ankle goes along.
      const pivot = tilt > 0 ? 0.085 : -0.10;
      const [back, up] = [-BEHIND - pivot, ANKLE];
      const [ahead, high] = [pivot + back * cos(tilt) + up * sin(tilt), up * cos(tilt) - back * sin(tilt)];
      goal.set(leg.at.x + sin(leg.yaw) * ahead, high + leg.lift + this.air, leg.at.z + cos(leg.yaw) * ahead);
      pole.set(sin(leg.yaw), 0, cos(leg.yaw)).addScaledVector(across, leg.sign * 0.12);
      let point = tilt;
      if (on.share > 0) {
        // On the pole her knees are bent round it, with one boot in front of the other.
        const wraps = smoothstep(0.5, 0.85, on.share);
        const out = sin(this.yaw), front = cos(this.yaw);
        const to = new Vector3(on.at.x + out * (leg.sign > 0 ? 0.075 : -0.095) + across.x * leg.sign * -0.05, this.air + (leg.sign > 0 ? 0.30 : 0.36), on.at.z + front * (leg.sign > 0 ? 0.075 : -0.095) + across.z * leg.sign * -0.05);
        goal.lerp(to, wraps);
        pole.lerp(v.set(out, 0, front).addScaledVector(across, leg.sign * 0.85).normalize(), wraps);
        point = tilt + 0.75 * wraps;
      }
      reach(leg.thigh, leg.calf, leg.foot, goal, pole);
      this.flat(leg, point);
    }
  }
  private stridesNow: { beat: number; share: number; gait: Gait } = { beat: 0, share: 0, gait: WALK };

  /** A hand goes somewhere, and closes. */
  private put(h: Hand, to: Reach): void {
    if (to.share < 0.001) return;
    aligned(to.fingers, to.palm, r).multiply(h.own);
    reach(h.upper, h.fore, h.hand, to.wrist, to.elbow, to.share);
    faceAs(h.hand, r, to.share);
    h.hand.updateWorldMatrix(false, true);
    this.curl(h, to.curl * to.share, (this.ladder ? 0.24 : 0.25) * to.curl * to.share, to.share);
  }

  protected override handle(time: number): void {
    const { hands, pole: on, stridesNow: go } = this;
    const [ahead, out] = [new Vector3(sin(this.yaw), 0, cos(this.yaw)), new Vector3(cos(this.yaw), 0, -sin(this.yaw))];
    this.carry();
    this.visorNow = ease(this.visorNow, this.visor, 9, 1 / 60);
    this.shade.rotation.x = -1.28 * this.visorNow;
    this.waiting = ease(this.waiting, this.waits ? 1 : 0, 5, 1 / 60);
    this.holding = ease(this.holding, this.thing ? 1 : 0, 7, 1 / 60);
    if (this.thing) this.lastHeld = this.thing();
    for (const s of SIDES) {
      const h = hands[s];
      const to = this.grips[s];
      const shoulder = h.upper.getWorldPosition(new Vector3());
      to.share = 0;
      if (this.ladder) { this.rungs(h, s, this.ladder(), to); continue; }
      if (this.both > 0.001 && this.off < 2) {
        // On either side of the helmet there is a hand, at its lower edge.
        const at = this.helmet.getWorldPosition(new Vector3());
        const turn = this.helmet.getWorldQuaternion(new Quaternion());
        const side = X.clone().multiplyScalar(h.sign).applyQuaternion(turn);
        const front = new Vector3(0, 0, 1).applyQuaternion(turn);
        to.palm.copy(side).multiplyScalar(-1);
        to.fingers.copy(front).multiplyScalar(0.35).addScaledVector(Y, 0.94).normalize();
        to.wrist.copy(at).addScaledVector(side, 0.150).addScaledVector(front, 0.01).addScaledVector(Y, -0.165);
        to.elbow.copy(out).multiplyScalar(h.sign * 0.9).addScaledVector(Y, -0.55).addScaledVector(ahead, 0.25);
        to.share = this.both;
        to.curl = 0.18;
      } else if (on.share > 0.001) {
        const high = shoulder.y + (h.sign > 0 ? 0.20 : -0.06);
        to.palm.copy(out).multiplyScalar(-0.75 * h.sign).addScaledVector(ahead, 0.55).normalize();
        to.fingers.copy(ahead).multiplyScalar(0.62).addScaledVector(out, 0.55 * h.sign).addScaledVector(Y, 0.42).normalize();
        to.wrist.set(on.at.x, high, on.at.z).addScaledVector(to.fingers, -0.085).addScaledVector(to.palm, -0.055);
        to.elbow.copy(out).multiplyScalar(h.sign * 0.8).addScaledVector(Y, -0.75);
        to.share = min(1, on.share * 2);
        to.curl = 1.15;
      } else if (this.holding > 0.01 && this.lastHeld && !this.isActing) {
        const { at, way } = this.lastHeld;
        const across = new Vector3().crossVectors(Y, way).normalize();
        const over = new Vector3().crossVectors(way, across);
        const front = s === 'L';
        // From below on the left, and round the handle on the right.
        to.palm.copy(over).multiplyScalar(front ? 0.9 : 0.25).addScaledVector(across, front ? -0.35 : 0.9).normalize();
        to.fingers.copy(across).multiplyScalar(front ? -0.75 : 0.25).addScaledVector(way, 0.6).addScaledVector(over, front ? 0.1 : -0.35).normalize();
        to.wrist.copy(at).addScaledVector(way, front ? 0.13 : -0.12).addScaledVector(to.palm, -0.062).addScaledVector(to.fingers, -0.075);
        to.elbow.copy(out).multiplyScalar(h.sign * 0.7).addScaledVector(Y, -1).addScaledVector(ahead, -0.35);
        to.share = this.holding;
        to.curl = 1.0;
      } else if (this.waiting > 0.01 && s === 'L' && this.waits) {
        to.palm.copy(this.waits).sub(shoulder).setY(0).normalize();
        to.fingers.copy(Y).multiplyScalar(0.75).addScaledVector(ahead, 0.5).normalize();
        to.wrist.copy(this.waits).setY(1.28).addScaledVector(to.fingers, -0.085).addScaledVector(to.palm, -0.06);
        to.elbow.copy(Y).multiplyScalar(-1).addScaledVector(out, 0.4);
        to.share = this.waiting;
        to.curl = 1.05;
      } else if (this.seat && !this.isActing) {
        const hold = this.seat().hold;
        to.palm.copy(ahead).multiplyScalar(0.55).addScaledVector(Y, -0.6).addScaledVector(out, -0.35 * h.sign).normalize();
        to.fingers.copy(ahead).multiplyScalar(0.55).addScaledVector(Y, 0.55).addScaledVector(out, -0.5 * h.sign).normalize();
        if (hold) to.wrist.copy(hold(s)).addScaledVector(to.fingers, -0.07).addScaledVector(to.palm, -0.05);
        else { to.wrist.copy(this.root.position).setY(this.seat().hips.y + 0.17).addScaledVector(ahead, 0.34).addScaledVector(out, h.sign * 0.13); to.palm.set(0, -1, 0); to.fingers.copy(ahead).addScaledVector(out, -0.3 * h.sign).normalize(); }
        to.elbow.copy(out).multiplyScalar(h.sign * 0.6).addScaledVector(Y, -1);
        to.share = 1;
        to.curl = hold ? 1.05 : 0.3;
      } else if (abs(this.eased) > 0.01 && go.share <= 0.001) {
        const onHip = h.sign * this.eased < 0;
        const hip = this.part('Pelvis').getWorldPosition(new Vector3());
        if (onHip) {
          to.wrist.copy(hip).addScaledVector(out, h.sign * 0.235).addScaledVector(ahead, 0.045).addScaledVector(Y, 0.105 + 0.004 * sin(time * 1.1));
          to.palm.copy(out).multiplyScalar(-h.sign).addScaledVector(Y, -0.25).normalize();
          to.fingers.copy(ahead).multiplyScalar(0.75).addScaledVector(Y, -0.6).addScaledVector(out, -h.sign * 0.25).normalize();
          to.elbow.copy(out).multiplyScalar(h.sign * 1.0).addScaledVector(ahead, -0.42).addScaledVector(Y, 0.02);
          to.curl = 0.42;
        } else {
          to.wrist.copy(shoulder).addScaledVector(out, h.sign * 0.105).addScaledVector(ahead, 0.075 + 0.008 * sin(time * 0.7)).addScaledVector(Y, -0.505);
          to.palm.copy(out).multiplyScalar(-h.sign).addScaledVector(ahead, -0.35).normalize();
          to.fingers.copy(Y).multiplyScalar(-1).addScaledVector(ahead, 0.22).normalize();
          to.elbow.copy(ahead).multiplyScalar(-1).addScaledVector(out, h.sign * 0.35);
          to.curl = 0.32;
        }
        to.share = abs(this.eased);
      } else if (go.share > 0.001) {
        // Her arms swing the other way than her legs, with bent elbows when she runs.
        const { gait, beat } = go;
        const swing = -h.sign * sin(beat + 0.35) * gait.arms;
        const runs = gait === RUN;
        to.wrist.copy(shoulder).addScaledVector(out, h.sign * (runs ? 0.03 - 0.10 * max(0, swing) : 0.07)).addScaledVector(ahead, (runs ? 0.16 : 0.05) + (runs ? 0.27 : 0.6) * swing).addScaledVector(Y, runs ? -0.30 + 0.17 * swing : -0.50 + 0.06 * abs(swing));
        to.elbow.copy(ahead).multiplyScalar(-1).addScaledVector(out, h.sign * 0.28).addScaledVector(Y, -0.3);
        to.palm.copy(out).multiplyScalar(-h.sign);
        to.fingers.copy(ahead).multiplyScalar(runs ? 0.8 : 0.35).addScaledVector(Y, runs ? 0.35 + 0.5 * swing : -0.9).normalize();
        to.share = go.share;
        to.curl = runs ? 1.0 : 0.4;
      }
      if (to.share > 0.001) this.put(h, to);
      else this.curl(h, 0.14 + 0.03 * sin(time * 0.8 + h.sign), 0.06);
      if (s === 'R' && this.thumb > 0.001) this.thumbs(h, out, ahead);
    }
  }

  /** How far into the time that a foot stands she is: 0 when it has just come down and when it is about to leave, and 1 between them. */
  private stood(since: number, t: number): number {
    return t < 1 ? 0 : this.flow * bell((since - FOOT.to) / (2 - FOOT.to + FOOT.from), 0.5);
  }

  /** A hand on its rung, or on its way to the next but one. */
  private rungs(h: Hand, s: Side, { at, up, out }: Rungs, to: Reach): void {
    const { free } = this;
    const { from, t } = limbAt(this.rung, s === 'L' ? 0 : 1, HAND, this.flow);
    const across = new Vector3(cos(this.yaw), 0, -sin(this.yaw));
    const { above, hand } = CLIMB;
    const [here, there] = [at(from + above, h.sign * 0.165), at(from + above + 2, h.sign * 0.165)];
    // It opens before it goes anywhere, comes away from the ladder, and closes when it is there. It comes down on its rung from above.
    const hold = here.lerp(there, soft(0.05, 0.93, t ** Math.exp(hand.late))).addScaledVector(up, 0.030 * bell(t, 0.80)).addScaledVector(out, hand.out * bell(t, hand.top));
    const grip = 1 - soft(0, 0.18, t) + soft(0.80, 1, t);
    const shoulder = h.upper.getWorldPosition(new Vector3());
    // Hanging from a rung her hand lies over it. When she has come up to it, her wrist is above it and bends.
    const high = clamp((hold.y - shoulder.y + 0.05) / 0.45, 0, 1);
    const bend = 0.62 - 0.42 * high;
    to.fingers.copy(up).multiplyScalar(cos(bend)).addScaledVector(out, -sin(bend)).addScaledVector(across, -0.10 * h.sign).normalize();
    to.palm.copy(up).multiplyScalar(-sin(bend)).addScaledVector(out, -cos(bend)).normalize();
    to.wrist.copy(hold).addScaledVector(to.fingers, -PALM.long).addScaledVector(to.palm, -PALM.thick);
    to.elbow.copy(Y).multiplyScalar(-1).addScaledVector(across, 0.50 * h.sign).addScaledVector(out, 0.35);
    to.share = 1;
    to.curl = OPEN + (CLOSED - OPEN) * grip;
    // Her collarbone lifts the arm that is above her.
    // It goes up and forward, as it does when somebody reaches as far as they can, and does not drop at once when the hand has hold.
    turnBy(h.clavicle, q.setFromAxisAngle(new Vector3(sin(this.yaw), 0, cos(this.yaw)), h.sign * (0.10 + 0.50 * high)).multiply(p.setFromAxisAngle(Y, -h.sign * (0.08 + 0.42 * high))));
    h.clavicle.updateWorldMatrix(false, true);
    if (s === free.side) {
      free.share = ease(free.share, free.wants, 5, 1 / 60);
      if (free.share > 0.001) {
        const k = free.share;
        const shoulder = h.upper.getWorldPosition(new Vector3());
        const way = free.at.clone().sub(shoulder).normalize();
        // Its palm looks up a little, the way one offers something.
        to.palm.lerp(new Vector3(0, 0.75, 0).addScaledVector(across, -0.4 * h.sign), k).normalize();
        to.fingers.lerp(way, k).normalize();
        to.wrist.lerp(free.at.clone().addScaledVector(way, -0.15), k);
        to.curl = to.curl * (1 - k) + 0.12 * k;
      }
    }
    this.put(h, to);
  }

  /** The helmet: on her head, or on its way from where it was. */
  private carry(): void {
    const { helmet, off, worn, rack } = this;
    const head = this.part('Head');
    if (off <= 0) {
      if (helmet.parent !== head) head.add(helmet);
      helmet.position.copy(worn.at);
      helmet.quaternion.copy(worn.turn);
      helmet.scale.copy(worn.size);
      return;
    }
    const scene = this.root.parent;
    if (!scene) return;
    if (helmet.parent !== scene) scene.add(helmet);
    head.updateWorldMatrix(true, false);
    const [on, turn, size] = [worn.at.clone().applyMatrix4(head.matrixWorld), head.getWorldQuaternion(new Quaternion()).multiply(worn.turn), new Vector3()];
    helmet.scale.copy(size.setFromMatrixScale(head.matrixWorld).multiply(worn.size));
    // Up from where it lies, over her head, and straight down.
    const [t, above] = [1 - off, on.clone().addScaledVector(Y, 0.24)];
    const [a, b] = [smoothstep(0, 0.68, t), smoothstep(0.62, 1, t)];
    helmet.position.copy(rack.at).lerp(above, a).addScaledVector(Y, 0.10 * sin(PI * a)).addScaledVector(v.set(sin(this.yaw), 0, cos(this.yaw)), 0.20 * sin(PI * a)).lerp(on, b);
    helmet.quaternion.copy(rack.turn).slerp(turn, a);
  }

  /** Stands with one foot ahead of the other, so that nothing pushes her over. */
  *braces(far: number, seconds = 0.4): Script {
    const { root, yaw } = this;
    const to = (s: Side, along: number): readonly [number, number] => { const side = s === 'L' ? 0.115 : -0.115; return [root.position.x + sin(yaw) * along + cos(yaw) * side, root.position.z + cos(yaw) * along - sin(yaw) * side]; };
    yield* this.stepTo('L', ...to('L', far), 0.05, seconds);
    yield* this.stepTo('R', ...to('R', far ? -far * 0.8 : 0), 0.05, seconds);
    this.sink(far * 0.28);
  }

  /** Everything at once, when the page starts again. */
  rest(): void {
    this.thing = null;
    this.trip = null;
    [this.pole.share, this.air, this.both, this.waits, this.seat] = [0, 0, 0, null, null];
    this.ladder = null;
    this.free.share = this.free.wants = 0;
    this.sink(0);
    for (const s of SIDES) { this.legs[s].lift = 0; this.tilts[s] = 0; }
  }

  *cheerUp(): Script {
    yield* all(this.act('cheer', 1));
  }
}
