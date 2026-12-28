import { CatmullRomCurve3, Matrix4, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Quaternion, RepeatWrapping, SRGBColorSpace, Vector3, type Bone, type Object3D, type SkinnedMesh, type Texture } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { all, curves, over, wait, type Script } from '../core/script';
import { clamp, ease, smoothstep } from '../core/spring';
import type { Rungs } from './FireEngine';
import { aligned, faceAs, reach, turnBy } from './limbs';
import { tame } from './look';
import { Pip, type Hand, type Side } from './Pip';

const { abs, atan2, cos, floor, max, min, PI, sin } = Math;
const [X, Y] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0)];
const [v, w, goal, pole] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
const [q, p, r] = [new Quaternion(), new Quaternion(), new Quaternion()];
const SIDES = ['L', 'R'] as const;
/** From the ground up to the ankle in a boot, and how far the ankle is behind the middle of the foot. */
const [ANKLE, BEHIND] = [0.103, 0.045];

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
      const from = o.material as MeshStandardMaterial;
      const same = like?.suits.get(from.name);
      if (same) { o.material = same; return; }
      if (from.name === 'turnout') {
        this.printed = from.map;
        const to = Object.assign(new MeshPhysicalMaterial(), { name: 'turnout', map: cloth ?? from.map, normalMap: from.normalMap, roughnessMap: from.roughnessMap, metalnessMap: from.metalnessMap, aoMap: from.aoMap, roughness: 1, metalness: 1, sheen: 0.35, sheenRoughness: 0.6 });
        to.sheenColor.setRGB(0.16, 0.17, 0.2);
        tame(to, 3.2);
        o.material = to;
      }
      if (from.name === 'visor') { const to = Object.assign(new MeshPhysicalMaterial(), { name: 'visor', color: from.color, metalness: 1, roughness: 0.07, transparent: true, opacity: 0.90, side: 2, envMapIntensity: 1.25 }); tame(to, 12); o.material = to; }
      if (from.name === 'shell') tame(from, 9);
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

  /** Up or down some rungs. One hand and the foot across from it go together, and the other two hold on. */
  *climb(rungs: number, pace = 0.5, step?: () => void): Script {
    const from = this.rung;
    let heard = 0;
    yield* over(Math.abs(rungs) * pace, (t) => {
      const gone = Math.abs(rungs) * t;
      this.rung = from + Math.sign(rungs) * gone;
      if (floor(gone + 0.25) > heard) { heard += 1; step?.(); }
    }, (t) => t);
    this.rung = from + rungs;
  }

  /** One hand lets go, and reaches for something. Null when it goes back to its rung. */
  offers(at: Vector3 | null, side: Side = 'R'): void {
    if (at) { this.free.at.copy(at); this.free.side = side; }
    this.free.wants = at ? 1 : 0;
  }

  /** Which rung a pair is on: the left hand and the right foot are one, and the others are the other. Also how far it is on its way to the next one. */
  private onRung(first: boolean): { readonly n: number; readonly air: number } {
    const u = this.rung / 2 + (first ? 0 : 0.5);
    const k = floor(u);
    const f = u - k;
    // It moves in the first half of its time, and stands still in the other.
    const g = min(1, f * 2);
    return { n: (first ? 2 * k : 2 * k - 1) + 2 * smoothstep(0.08, 0.92, g), air: sin(PI * g) };
  }

  private ladders(ladder: Rungs): void {
    const { legs } = this;
    const { up, out } = ladder;
    const hips = this.part('Pelvis');
    this.yaw = atan2(up.x, up.z);
    const [ahead, across] = [new Vector3(sin(this.yaw), 0, cos(this.yaw)), new Vector3(cos(this.yaw), 0, -sin(this.yaw))];
    // She does not lean as far as the ladder does.
    const stands = up.clone().multiplyScalar(0.62).addScaledVector(Y, 0.42).normalize();
    const tilt = Math.acos(clamp(stands.y, -1, 1));
    const beat = PI * this.rung;
    const middle = ladder.at(this.rung + 0.5);
    this.root.position.set(middle.x, 0, middle.z);
    this.root.updateWorldMatrix(true, true);
    turnBy(hips, q.setFromAxisAngle(across, tilt * 0.72).multiply(p.setFromAxisAngle(Y, this.yaw + 0.05 * sin(beat))));
    w.copy(middle).addScaledVector(stands, 0.80).addScaledVector(out, 0.20).addScaledVector(across, 0.028 * sin(beat));
    hips.position.copy((hips.parent as Object3D).worldToLocal(w.clone()));
    hips.updateWorldMatrix(true, true);
    for (const [name, much] of [['Spine1', 0.16], ['Spine2', 0.12]] as const) { turnBy(this.part(name), q.setFromAxisAngle(across, tilt * much)); this.part(name).updateWorldMatrix(false, true); }
    for (const s of SIDES) {
      const leg = legs[s];
      const { n, air } = this.onRung(s === 'R');
      const rung = ladder.at(n, leg.sign * 0.115);
      leg.yaw = this.yaw + 0.10 * leg.sign;
      goal.copy(rung).addScaledVector(Y, ANKLE + 0.022 + 0.05 * air).addScaledVector(ahead, -0.095).addScaledVector(out, 0.10 * air);
      leg.at.set(goal.x, 0, goal.z);
      pole.copy(ahead).multiplyScalar(0.55).addScaledVector(across, leg.sign * 0.55).addScaledVector(Y, 0.25).normalize();
      reach(leg.thigh, leg.calf, leg.foot, goal, pole);
      this.flat(leg, 0.10 + 0.35 * air);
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
    this.curl(h, to.curl * to.share, 0.25 * to.curl * to.share, to.share);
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

  /** A hand on its rung, or on its way to the next one. */
  private rungs(h: Hand, s: Side, { at, up, out }: Rungs, to: Reach): void {
    const { free } = this;
    const { n, air } = this.onRung(s === 'L');
    const across = new Vector3(cos(this.yaw), 0, -sin(this.yaw));
    to.palm.copy(out).multiplyScalar(-1);
    to.fingers.copy(up).multiplyScalar(0.8).addScaledVector(out, -0.35).addScaledVector(across, -0.12 * h.sign).normalize();
    to.wrist.copy(at(n + 4, h.sign * 0.17)).addScaledVector(to.fingers, -0.082).addScaledVector(to.palm, -0.050).addScaledVector(out, 0.09 * air);
    to.elbow.copy(Y).multiplyScalar(-1).addScaledVector(across, 0.55 * h.sign).addScaledVector(out, 0.2);
    to.share = 1;
    to.curl = 1.15 - 0.75 * air;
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
