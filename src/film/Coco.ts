import { Bone, BufferAttribute, BufferGeometry, DynamicDrawUsage, Group, Mesh, MeshPhysicalMaterial, Quaternion, SkinnedMesh, Vector2, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { chase, faceAs, reach } from './limbs';
import { tame } from './look';

const { PI, abs, atan2, cos, floor, hypot, max, min, random, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const smooth = (t: number): number => { const k = clamp(t); return k * k * (3 - 2 * k); };

const SIDES = ['L', 'R'] as const;
type Side = (typeof SIDES)[number];
type Limb = `${'arm' | 'leg'}${Side}`;
const LIMBS: readonly Limb[] = ['armL', 'legR', 'armR', 'legL'];
const JOINTS = { arm: ['arm', 'fore', 'hand'], leg: ['leg', 'shin', 'foot'] } as const;
const TAIL = 11;
/** How much each piece of its tail bends when all of it is rolled up. */
const ROLL = [0.10, 0.26, 0.55, 0.85, 1.02, 1.14, 1.24, 1.32, 1.38, 1.42, 1.42];
/** Where its nose and the tip of its tail are, before anything is bent. */
const [NOSE, TIP] = [0.230, -0.484];
/** Where one of its eyes looks by itself, on its left side. */
const LOOK = new Vector3(0.88, 0.14, 0.42).normalize();
/** Where its tongue comes from, beside the joint of its jaw. */
const ROOT = new Vector3(0, -0.002, 0.052);

type Paint = readonly [number, number, number];
/** What most of it has, its bands, and its light spots. */
export const DRESSES = {
  /** What it wears when nobody has asked for anything. */
  own: [[0.022, 0.25, 0.225], [0.30, 0.030, 0.020], [0.92, 0.60, 0.17]],
  green: [[0.115, 0.36, 0.030], [0.012, 0.20, 0.105], [0.72, 0.72, 0.15]],
  red: [[0.56, 0.018, 0.014], [0.21, 0.004, 0.012], [0.95, 0.36, 0.11]],
  yellow: [[0.84, 0.50, 0.022], [0.70, 0.21, 0.010], [0.96, 0.86, 0.42]],
  blue: [[0.018, 0.125, 0.58], [0.010, 0.030, 0.26], [0.17, 0.64, 0.84]],
  orange: [[0.84, 0.205, 0.010], [0.48, 0.050, 0.008], [0.96, 0.64, 0.19]],
  purple: [[0.205, 0.030, 0.38], [0.070, 0.008, 0.17], [0.74, 0.38, 0.82]],
  pink: [[0.88, 0.185, 0.32], [0.62, 0.045, 0.18], [0.98, 0.68, 0.70]],
  rainbow: [[1, 1, 1], [0, 0, 0], [1, 1, 1]],
} as const satisfies Record<string, readonly [Paint, Paint, Paint]>;
export type Dress = keyof typeof DRESSES;

/** What it stands on: where its upper side is, so many metres along it. */
export type Bough = (along: number) => Vector3;

const PAINTS = /* glsl */ `
  uniform vec3 uWas[3]; uniform vec3 uIs[3]; uniform vec2 uRainbow; uniform vec3 uFront;
  varying float vAlong;
  vec3 bow(float t) {
    t = clamp(t, 0.0, 1.0) * 6.0;
    vec3 c = mix(vec3(0.60, 0.015, 0.015), vec3(0.86, 0.20, 0.010), smoothstep(0.55, 1.35, t));
    c = mix(c, vec3(0.86, 0.56, 0.025), smoothstep(1.55, 2.35, t));
    c = mix(c, vec3(0.10, 0.40, 0.035), smoothstep(2.55, 3.35, t));
    c = mix(c, vec3(0.015, 0.17, 0.60), smoothstep(3.55, 4.35, t));
    return mix(c, vec3(0.25, 0.030, 0.42), smoothstep(4.65, 5.45, t));
  }
  vec3 dressed(vec3 three[3], float isBow, vec3 told) {
    vec3 a = three[0], b = three[1], c = three[2];
    if (isBow > 0.5) { a = bow(vAlong * 1.28 - 0.02); b = a * a * 0.8 + a * 0.12; c = mix(a, vec3(1.0, 0.95, 0.85), 0.55); }
    return told.r < 0.5 ? mix(a, b, told.r * 2.0) : mix(b, c, told.r * 2.0 - 1.0);
  }
`;

interface Foot { readonly limb: Limb; along: number; up: number; roll: number }

/**
 * Coco. It holds on to its branch with four pairs of tongs, rocks to and fro before it takes a step, looks at two things at once, and turns the colour of
 * whatever it likes: scale by scale, from its nose to the tip of its tail. And its tongue is as long as itself.
 */
export class Coco {
  readonly root = new Group();
  readonly tongue: Mesh;
  private readonly bones = new Map<string, { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3; readonly at: Vector3 }>();
  private readonly faces: Mesh[] = [];
  private readonly paint = {
    uWas: { value: DRESSES.green.map((c) => new Vector3(...c)) }, uIs: { value: DRESSES.green.map((c) => new Vector3(...c)) }, uRainbow: { value: new Vector2() }, uFront: { value: new Vector3(9, 0, 0) },
  };
  private bough: Bough = (s) => new Vector3(s, 0, 0);
  private along = 0;
  private ahead: 1 | -1 = 1;
  private readonly feet: Foot[] = LIMBS.map((limb) => ({ limb, along: 0, up: 0, roll: 0 }));
  private readonly pose = { high: 0, ahead: 0, tip: 0, lean: 0, bend: 0, arch: 0 };
  private readonly gaze = { goal: new Vector3(0, 0, 9), yaw: still(0) as Spring, pitch: still(0) as Spring, roll: still(0) as Spring, tilt: 0 };
  private readonly eyes: Record<Side, { at: Vector3; now: Vector3; next: number }> = { L: { at: LOOK.clone(), now: LOOK.clone(), next: 0 }, R: { at: LOOK.clone(), now: LOOK.clone(), next: 0.6 } };
  /** Both eyes look at the same thing. That is how it knows how far away something is. */
  private isAiming = false;
  private readonly mood = { smile: 0.4, open: 0, puff: 0 };
  private readonly feel = { smile: 0.4, open: 0, puff: 0 };
  private curl = 1;
  private rolled = still(1) as Spring;
  private wave = 0;
  /** What its tail reaches for, and how much of the way it has come. */
  private readonly grasp = { at: new Vector3(), much: 0 };
  private blink = 2;
  private readonly tip = new Vector3();
  private isOut = false;
  private readonly rings = new Float32Array(TONGUE.many * TONGUE.round * 3);
  dress: Dress = 'green';

  constructor({ scene }: GLTF, readonly size = 1) {
    scene.scale.setScalar(size);
    this.root.add(scene);
    this.root.updateMatrixWorld(true);
    scene.traverse((part) => {
      if (part instanceof Bone) this.bones.set(part.name, { bone: part, rest: part.quaternion.clone(), home: part.position.clone(), at: part.getWorldPosition(new Vector3()) });
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      if (part.morphTargetInfluences) { part.morphTargetInfluences.fill(0); this.faces.push(part); }
      if (from.name.startsWith('chameleon') && part instanceof SkinnedMesh) { part.material = this.scaly(from, part); return; }
      part.castShadow = false;
      if (from.name.startsWith('bead')) part.material = tamed(Object.assign(new MeshPhysicalMaterial(), { name: 'bead', color: from.color, roughness: 0.04, clearcoat: 1, clearcoatRoughness: 0.03 }));
    });
    const shape = new BufferGeometry();
    shape.setAttribute('position', new BufferAttribute(this.rings, 3).setUsage(DynamicDrawUsage));
    const faces: number[] = [];
    for (let i = 0; i + 1 < TONGUE.many; i += 1) for (let j = 0; j < TONGUE.round; j += 1) {
      const [a, b] = [i * TONGUE.round + j, i * TONGUE.round + ((j + 1) % TONGUE.round)];
      faces.push(a, a + TONGUE.round, b, b, a + TONGUE.round, b + TONGUE.round);
    }
    shape.setIndex(faces);
    const pink = Object.assign(new MeshPhysicalMaterial(), { name: 'tongue', roughness: 0.28, clearcoat: 0.9, clearcoatRoughness: 0.12 });
    pink.color.setRGB(0.66, 0.13, 0.15);
    this.tongue = new Mesh(shape, tamed(pink));
    this.tongue.frustumCulled = false;
    this.tongue.castShadow = true;
    this.tongue.visible = false;
  }

  private scaly(from: MeshStandardMaterial, part: SkinnedMesh): MeshPhysicalMaterial {
    const material = Object.assign(new MeshPhysicalMaterial(), { name: 'scales', map: from.map, normalMap: from.normalMap, roughnessMap: null, aoMap: from.roughnessMap, aoMapIntensity: 1, roughness: 0.47, metalness: 0, specularIntensity: 0.8, sheen: 0.25, sheenRoughness: 0.5, normalScale: from.normalScale.clone().multiplyScalar(1.1) });
    material.sheenColor.setRGB(0.5, 0.6, 0.4);
    // Its shape is written down in small numbers of its own. This is how they become how far along its body something is.
    part.geometry.computeBoundingBox();
    const { min: low, max: high } = part.geometry.boundingBox!;
    const turns = high.z - low.z;
    const { paint } = this;
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, paint);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying float vAlong;').replace('#include <begin_vertex>', `#include <begin_vertex>\nvAlong = (${high.z.toFixed(6)} - position.z) / ${turns.toFixed(6)};`);
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${PAINTS}`).replace('#include <map_fragment>', /* glsl */ `
        vec3 told = texture2D(map, vMapUv).rgb;
        float own = (told.b - 0.22) / 0.74;
        float lag = uFront.x - mix(vAlong, 1.0 - vAlong, uFront.z) - (own - 0.5) * 0.10;
        float turned = smoothstep(-0.012, 0.012, lag);
        vec3 paint = mix(dressed(uWas, uRainbow.x, told), dressed(uIs, uRainbow.y, told), turned);
        // While they turn, its scales are a little brighter.
        paint *= 1.0 + 1.3 * exp(-lag * lag * 900.0) * uFront.y;
        // No two scales are quite the same.
        paint *= mix(vec3(1.0), vec3(0.82 + 0.36 * own, 0.86 + 0.28 * fract(own * 7.3), 0.80 + 0.40 * fract(own * 3.7)), 0.75);
        paint = mix(vec3(0.42, 0.085, 0.085), paint, smoothstep(0.05, 0.16, told.b));
        diffuseColor.rgb = paint * told.g * 1.75;`);
    };
    tame(material, 2.6);
    return material;
  }

  // --- where it is ------------------------------------------------------------------------------------

  /** On a branch, so far along it. `ahead` is 1 if its nose points to where the branch goes, and -1 if not. */
  sits(bough: Bough, along: number, ahead: 1 | -1 = 1): void {
    Object.assign(this, { bough, along, ahead });
    Object.assign(this.pose, { high: 0, ahead: 0, tip: 0, lean: 0, bend: 0, arch: 0 });
    for (const foot of this.feet) Object.assign(foot, { along: along + this.home(foot.limb), up: 0, roll: 0 });
    this.isOut = false;
  }
  private home(limb: Limb): number { return this.ahead * this.size * (this.bones.get(limb.startsWith('arm') ? `hand${limb.slice(-1)}` : `foot${limb.slice(-1)}`)?.at.z ?? 0) / this.size; }

  get place(): Vector3 { return this.bough(this.along); }
  /** Where its head is. */
  get head(): Vector3 { return this.bones.get('head')?.bone.getWorldPosition(new Vector3()) ?? this.place; }
  get mouth(): Vector3 { return this.bones.get('jaw')?.bone.localToWorld(ROOT.clone()) ?? this.place; }
  /** The tip of its nose. */
  get nose(): Vector3 { return this.bones.get('head')?.bone.localToWorld(new Vector3(0, 0.004, 0.092)) ?? this.place; }

  /** On top of its back, right behind its head. */
  get back(): Vector3 { return this.bones.get('chest')?.bone.localToWorld(new Vector3(0, 0.050, -0.012)) ?? this.place; }

  watch(at: Vector3): void { this.gaze.goal.copy(at); }
  aims(is: boolean): void { this.isAiming = is; }
  tilt(much: number): void { this.gaze.tilt = much; }
  show(mood: Partial<{ smile: number; open: number; puff: number }>): void { Object.assign(this.mood, mood); }
  /** 1 is rolled up, and 0 hangs down. */
  rolls(much: number): void { this.curl = much; }

  // --- its colours ------------------------------------------------------------------------------------

  /** At once. */
  wears(dress: Dress): void {
    this.dress = dress;
    const { paint } = this;
    for (const side of [paint.uWas, paint.uIs]) side.value = DRESSES[dress].map((c) => new Vector3(...c));
    paint.uRainbow.value.x = paint.uRainbow.value.y = dress === 'rainbow' ? 1 : 0;
    Object.assign(paint.uFront.value, { x: 9, y: 0, z: 0 });
  }

  /** From its nose to the tip of its tail, scale by scale. Or the other way round, if it was its tail that touched something. */
  *turns(dress: Dress, seconds = 1.5, fromTail = false): Script {
    const { paint } = this;
    paint.uWas.value = paint.uIs.value;
    paint.uRainbow.value.x = paint.uRainbow.value.y;
    Object.assign(paint.uFront.value, { x: -0.2, z: fromTail ? 1 : 0 });
    paint.uIs.value = DRESSES[dress].map((c) => new Vector3(...c));
    paint.uRainbow.value.y = dress === 'rainbow' ? 1 : 0;
    this.dress = dress;
    yield* over(seconds, (t) => { Object.assign(paint.uFront.value, { x: -0.08 + 1.2 * t, y: min(1, t * 8, (1 - t) * 5) }); }, (t) => t ** 0.85);
    paint.uFront.value.y = 0;
  }

  // --- what it does -----------------------------------------------------------------------------------

  /** Along its branch, as chameleons do it: one step ahead, half of one back, as if it were a leaf in the wind. */
  *creeps(to: number, speed = 0.16): Script {
    const { pose, feet, size } = this;
    const from = this.along;
    const far = to - from;
    const stride = 0.085 * size;
    const many = max(1, Math.round(abs(far) / stride));
    const step = far / many;
    const each = abs(step) / speed;
    const begin = feet.map((f) => f.along);
    const goal = feet.map((f) => to + this.home(f.limb));
    let t = 0;
    while (t < many) {
      t = min(many, t + (yield) / each);
      const i = min(many - 1, floor(t));
      const k = t - i;
      // It rocks: ahead, back, and ahead again.
      const rock = sin(k * PI * 4) * 0.13 * min(1, t * 3, (many - t) * 3);
      this.along = from + step * (i + k + rock);
      for (const [n, foot] of feet.entries()) {
        const v = smooth((k - n * 0.235) / 0.27);
        const v0 = clamp((k - n * 0.235) / 0.27);
        foot.along = begin[n]! + ((goal[n]! - begin[n]!) * (i + v)) / many;
        foot.up = 0.030 * size * sin(PI * v0);
        foot.roll = 0.5 * sin(PI * v0);
      }
      pose.lean = 0.07 * sin(t * PI * 2);
      pose.bend = 0.09 * sin(t * PI * 2 + 0.6);
      pose.high = -0.004 * size * abs(sin(t * PI * 2));
    }
    this.along = to;
    for (const [n, foot] of feet.entries()) Object.assign(foot, { along: goal[n], up: 0, roll: 0 });
    const last = { ...pose };
    yield* over(0.3, (k) => { for (const name of ['lean', 'bend', 'high'] as const) pose[name] = last[name] * (1 - k); });
  }

  protected *into(seconds: number, goal: Partial<Record<keyof Coco['pose'], number>>, curve = curves.smooth): Script {
    const from = { ...this.pose };
    yield* over(seconds, (t) => { for (const [name, value] of Object.entries(goal) as [keyof Coco['pose'], number][]) this.pose[name] = from[name] + (value - from[name]) * t; }, curve);
  }

  /** It is glad: it goes up and down on its bent legs, from one side to the other. */
  *dances(seconds = 1.6): Script {
    const { pose, size } = this;
    yield* over(seconds, (t) => {
      const much = min(1, t * 5, (1 - t) * 4);
      const c = t * seconds * PI * 2 * 1.7;
      pose.high = (-0.014 + 0.014 * cos(c * 2)) * size * much;
      pose.lean = 0.17 * sin(c) * much;
      pose.bend = 0.20 * sin(c + 0.5) * much;
      this.wave = 0.5 * much * sin(c - 0.8);
    }, (t) => t);
    Object.assign(pose, { high: 0, lean: 0, bend: 0 });
    this.wave = 0;
  }

  /** It leans ahead, as far as it can without letting go. */
  *leans(much = 1, seconds = 0.5): Script { yield* this.into(seconds, { ahead: 0.045 * much, tip: 0.12 * much, high: -0.006 * much }); }
  *nods(times = 2): Script {
    for (let i = 0; i < times; i += 1) yield* over(0.36, (t) => { this.pose.tip = 0.13 * sin(PI * t); this.pose.high = -0.007 * sin(PI * t); }, (t) => t);
    Object.assign(this.pose, { tip: 0, high: 0 });
  }
  *chews(times = 3): Script {
    for (let i = 0; i < times; i += 1) yield* over(0.30, (t) => { this.mood.open = 0.22 * sin(PI * t); this.mood.puff = 0.6 * sin(PI * t + 0.6); }, (t) => t);
    Object.assign(this.mood, { open: 0, puff: 0 });
  }

  /** Its tongue flies out faster than one can see, and comes back with whatever it has caught. */
  *shoots(at: () => Vector3, got: () => void, brings: (at: Vector3) => void = () => {}): Script {
    this.isAiming = true;
    this.show({ open: 0.55, smile: 0 });
    this.isOut = true;
    // It takes aim, and its tongue is already looking out.
    yield* over(0.42, (t) => { this.tip.copy(this.mouth).lerp(at(), 0.05 * t); });
    yield* over(0.10, (t) => { this.tip.lerpVectors(this.mouth, at(), 0.05 + 0.95 * t); }, (t) => t ** 0.7);
    const end = this.tip.clone();
    got();
    yield* wait(0.07);
    this.show({ open: 0.8 });
    yield* over(0.36, (t) => { this.tip.lerpVectors(end, this.mouth, t); this.tip.y -= 0.05 * sin(PI * t) * this.size; brings(this.tip); }, (t) => t * t * (2.2 - 1.2 * t));
    this.isOut = false;
    this.isAiming = false;
    this.show({ open: 0 });
  }

  /** Its tail unrolls and feels for something behind it. `there` is what happens when it has got there. */
  *feels(at: () => Vector3, there: () => void, stays = 0.5): Script {
    const { grasp } = this;
    this.rolls(0.12);
    yield* over(0.85, (t) => { grasp.at.copy(at()); grasp.much = t; });
    there();
    yield* over(stays, () => { grasp.at.copy(at()); }, (t) => t);
    this.rolls(1);
    yield* over(0.8, (t) => { grasp.much = 1 - t; });
  }

  // --- every picture ----------------------------------------------------------------------------------

  private set(name: string, turn: Quaternion): void {
    const joint = this.bones.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }

  update(dt: number, time: number): void {
    const { root, pose, size, gaze } = this;
    // It lies along its branch, however that is bent.
    const [here, front, back] = [this.bough(this.along), this.bough(this.along + 0.09 * size * this.ahead), this.bough(this.along - 0.09 * size * this.ahead)];
    const way = front.clone().sub(back);
    const facing = atan2(way.x, way.z);
    root.position.copy(here);
    root.quaternion.copy(turnOf(facing, -atan2(way.y, hypot(way.x, way.z))));
    const hips = this.bones.get('hips');
    if (!hips) return;
    const breath = sin(time * 1.9);
    // A breeze: it sways like a leaf even when it does nothing.
    const sway = 0.018 * sin(time * 0.83) + 0.010 * sin(time * 1.9 + 1);
    const middle = new Vector3(0, 0.02, 0);
    const turn = turnOf(-pose.bend * 0.35, pose.tip, pose.lean + sway);
    const at = hips.at.clone().divideScalar(size).sub(middle).applyQuaternion(turn).add(middle).add(new Vector3(0, pose.high + breath * 0.0008, pose.ahead + 0.003 * sin(time * 0.6)));
    hips.bone.position.copy(hips.home).add(at).sub(hips.at.clone().divideScalar(size));
    this.set('hips', turn);
    this.set('spine', turnOf(pose.bend * 0.5, -pose.arch * 0.5, -pose.lean * 0.2));
    this.set('chest', turnOf(pose.bend * 0.5, -pose.arch * 0.5, -pose.lean * 0.2));
    // Its head follows what it looks at, slowly. Its eyes are there long before.
    root.updateMatrixWorld(true);
    const inside = gaze.goal.clone().sub(this.head).applyQuaternion(root.quaternion.clone().invert());
    const [yaw, pitch] = [atan2(inside.x, inside.z), -atan2(inside.y, hypot(inside.x, inside.z))];
    gaze.yaw = pull(gaze.yaw, clamp(yaw, -1.0, 1.0) * 0.85, 6.5, 0.8, dt);
    gaze.pitch = pull(gaze.pitch, clamp(pitch, -0.7, 0.6) * 0.8, 6.5, 0.8, dt);
    gaze.roll = pull(gaze.roll, gaze.tilt * 0.34, 6, 0.7, dt);
    this.set('neck', turnOf(gaze.yaw.at * 0.5, gaze.pitch.at * 0.4 - pose.tip * 0.4, -pose.lean * 0.3));
    this.set('head', turnOf(gaze.yaw.at * 0.5, gaze.pitch.at * 0.6 - pose.tip * 0.6, gaze.roll.at - pose.lean * 0.3 - sway * 0.7));
    root.updateMatrixWorld(true);
    this.look(dt);
    this.stands();
    this.trails(dt, time);
    this.face(dt, breath);
    this.licks();
  }

  /** Each of its eyes minds its own business. */
  private look(dt: number): void {
    const head = this.bones.get('head');
    if (!head) return;
    const back = head.bone.getWorldQuaternion(new Quaternion()).invert();
    for (const s of SIDES) {
      const eye = this.eyes[s];
      const out = s === 'L' ? 1 : -1;
      const rest = LOOK.clone().setX(LOOK.x * out);
      const at = this.bones.get(`eye${s}`)!.bone.getWorldPosition(new Vector3());
      const to = this.gaze.goal.clone().sub(at).applyQuaternion(back).normalize();
      eye.next -= dt;
      if (this.isAiming || to.dot(rest) > 0.45) eye.at.copy(to);
      // The one that cannot see what the other one sees looks round for something else.
      else if (eye.next < 0) { eye.at.copy(rest).add(new Vector3((random() - 0.5) * 0.4, (random() - 0.5) * 1.1, (random() - 0.4) * 1.3)).normalize(); }
      if (eye.next < 0) eye.next = 0.5 + 1.7 * random();
      const most = this.isAiming ? 0.95 : 0.66;
      const angle = rest.angleTo(eye.at);
      const goal = angle > most ? rest.clone().lerp(eye.at, most / angle).normalize() : eye.at;
      eye.now.lerp(goal, 1 - Math.exp(-15 * dt)).normalize();
      this.set(`eye${s}`, q.setFromUnitVectors(rest, eye.now));
    }
  }

  /** Its hands and feet are where they hold on. Its arms and legs do the rest. */
  private stands(): void {
    const { root, size } = this;
    const flat = root.quaternion;
    for (const { limb, along, up, roll } of this.feet) {
      const [kind, side] = [limb.slice(0, 3) as 'arm' | 'leg', limb.slice(-1) as Side];
      const names = JOINTS[kind].map((name) => `${name}${side}`);
      const [upper, lower, end] = names.map((name) => this.bones.get(name)!);
      const out = side === 'L' ? 1 : -1;
      const goal = new Vector3(end!.at.x, end!.at.y, 0).add(new Vector3(out * up * 0.6, up, 0)).applyQuaternion(flat).add(this.bough(along));
      const pole = new Vector3(out, 0.35, kind === 'arm' ? 0.25 : -0.25).applyQuaternion(flat);
      for (const part of [upper!, lower!]) part.bone.quaternion.copy(part.rest);
      reach(upper!.bone, lower!.bone, end!.bone, goal, pole);
      faceAs(end!.bone, flat.clone().multiply(turnOf(0, roll * 0.6, -out * roll * 0.5)));
    }
    void size;
  }

  /** Its tail is a spring, wound up tight. */
  private trails(dt: number, time: number): void {
    this.rolled = pull(this.rolled, this.curl, 5.5, 0.55, dt);
    const { at } = this.rolled;
    for (let i = 0; i < TAIL; i += 1) {
      const loose = (1 - at) * (i < 4 ? -0.10 : 0.10 + 0.05 * sin(time * 1.3 - i * 0.5));
      const bend = -ROLL[i]! * at - loose + 0.02 * sin(time * 0.9 - i * 0.4);
      const aside = (i < 2 ? 0.10 : 0.012) + this.wave * 0.16 + 0.012 * sin(time * 0.7 - i * 0.5);
      this.set(`tail${i}`, q.setFromAxisAngle(Y, aside).multiply(p.setFromAxisAngle(X, bend)));
    }
    const { grasp } = this;
    if (grasp.much < 0.001) return;
    // Every joint turns a little, until the last but one is where it wants to be. The very tip bends round whatever is there.
    const chain = Array.from({ length: TAIL }, (_, i) => this.bones.get(`tail${i}`)!.bone);
    chase(chain.slice(0, TAIL - 1), chain[TAIL - 2]!, grasp.at, (i) => smooth(grasp.much * 1.6 - (i / TAIL) * 0.6));
  }

  private face(dt: number, breath: number): void {
    const { mood, feel, faces } = this;
    for (const name of ['smile', 'open', 'puff'] as const) feel[name] = ease(feel[name], mood[name], name === 'open' ? 22 : 9, dt);
    this.blink -= dt;
    if (this.blink < -0.24) this.blink = 1.6 + 3.5 * random();
    const shut = this.blink < 0 ? sin((-this.blink / 0.24) * PI) : 0;
    const now: Record<string, number> = { shut: 1 - clamp(feel.open * 5), open: feel.open, smile: feel.smile * (1 - feel.open), blink: this.isAiming ? 0 : shut, puff: feel.puff, breath: 0.5 + 0.5 * breath };
    for (const part of faces) for (const [name, i] of Object.entries(part.morphTargetDictionary ?? {})) if (name in now) part.morphTargetInfluences![i] = now[name]!;
  }

  private licks(): void {
    const { tongue, tip, rings, size } = this;
    tongue.visible = this.isOut;
    if (!this.isOut) return;
    const from = this.mouth;
    const line = tip.clone().sub(from);
    const long = max(1e-3, line.length());
    const turn = new Quaternion().setFromUnitVectors(Z, line.clone().normalize());
    const { many, round } = TONGUE;
    const at = new Vector3();
    for (let i = 0; i < many; i += 1) {
      // Thin, and at its end a cup that holds on to things.
      const u = i / (many - 1);
      const left = (1 - u) * long;
      const k = clamp(1 - left / (0.030 * size));
      const thick = size * (u === 1 ? 0.0008 : 0.0042 + 0.0062 * sin(PI * clamp(k * 0.86 + 0.02)) ** 0.8);
      const sag = -0.03 * long * sin(PI * u);
      for (let j = 0; j < round; j += 1) {
        const a = (j / round) * PI * 2;
        at.set(cos(a) * thick, sin(a) * thick, 0).applyQuaternion(turn).addScaledVector(line, u).add(from);
        at.y += sag;
        at.toArray(rings, (i * round + j) * 3);
      }
    }
    tongue.geometry.attributes.position!.needsUpdate = true;
    tongue.geometry.computeVertexNormals();
  }
}
const TONGUE = { many: 34, round: 10 } as const;
const tamed = <T extends MeshPhysicalMaterial>(material: T): T => { tame(material, 2.4); return material; };
void [NOSE, TIP];
