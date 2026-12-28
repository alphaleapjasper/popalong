import { Color, DoubleSide, Matrix4, MeshPhysicalMaterial, MeshStandardMaterial, Object3D, Quaternion, Vector3, Mesh } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { Beacon } from './Beacon';
import { Glow } from './Glow';
import { tame } from './look';
import { CLOSE } from './Pip';
import { Vehicle, type Frame } from './Vehicle';

const { atan2, cos, hypot, sin, sqrt } = Math;
const X = new Vector3(1, 0, 0);
/** Fifteen tonnes with a ladder on top. The numbers are in studio/shots/engine.py. */
const FRAME: Frame = { front: 2.86, back: -2.856, side: [1.035, 1.035], hub: 0.506, radius: 0.508, tall: 3.1, long: 9.6, springs: { quick: 5.4, damp: 0.2, nods: 0.011, sways: 0.017 }, idles: 1.2 };
/** Its pins, in metres: the middle of the turntable, the foot of the ladder, both ends of the rams that lift it, and its tip while it lies on the roof. As high, and as far ahead. */
const TABLE = [2.015, -3.527] as const;
const HEEL = [2.568, -4.12] as const;
const RAM = [[2.173, -3.626], [2.331, -2.145]] as const;
const TIP = [2.362, 5.538] as const;
/** The rungs of its uppermost part, counted from the lower end: how far the first one is from the foot of the ladder, from one to the next, how far they lie below a line through that foot, and half of what is between the rails. */
export const RUNGS = { first: 0.76, apart: 0.3002, below: 0.111, half: 0.25, many: 30 } as const;
/** Along the ladder from its foot to its tip, and how far the tip is below a line through its foot. */
const [LONG, DROP] = [TIP[1] - HEEL[1], HEEL[0] - TIP[0]];
/** Where its driver sits, and the middle of the steering wheel. */
const [SEAT, HELM] = [new Vector3(0.672, 1.215, 3.56), new Vector3(0.672, 1.446, 4.049)];
const [RIM, LEAN] = [0.221, 0.437];
const LAMPS = ['blueL', 'redL', 'redR', 'blueR'] as const;
const INSIDE = new Set(['bulb', 'amber', 'stop', 'front-lamp', 'glass']);

/** How far round the turntable has turned, how far up the ladder is, and how far it is run out: radians, radians and metres. */
export interface Reach { readonly round: number; readonly up: number; readonly out: number }
export interface Rungs { readonly at: (n: number, across?: number) => Vector3; readonly up: Vector3; readonly out: Vector3 }
export const FOLDED: Reach = { round: 0, up: 0, out: 0 };
/** What the ladder can do. */
export const LIMITS = { up: 1.25, out: 7.2, ram: [1.45, 2.75] } as const;

/** How far up and how far out the ladder has to be for its tip to be this far from its foot, and this much higher. */
export function lift(far: number, high: number): { readonly up: number; readonly out: number } {
  const long = sqrt(far * far + high * high - DROP * DROP);
  return { up: atan2(high, far) + atan2(DROP, long), out: long - LONG };
}

/** Where the tip is then: as far from the foot, and as much higher. */
export const tipOf = ({ up, out }: { readonly up: number; readonly out: number }): readonly [number, number] => [(LONG + out) * cos(up) + DROP * sin(up), (LONG + out) * sin(up) - DROP * cos(up)];

/** How long the rams are when the ladder is so far up, and which way they point. As seen from the side. */
export function rammed(up: number): { readonly from: readonly [number, number]; readonly to: readonly [number, number]; readonly long: number } {
  const [from, home] = RAM;
  const [y, z] = [home[0] - HEEL[0], home[1] - HEEL[1]];
  const to = [HEEL[0] + y * cos(up) + z * sin(up), HEEL[1] - y * sin(up) + z * cos(up)] as const;
  return { from, to, long: hypot(to[0] - from[0], to[1] - from[1]) };
}

/** An old fire engine with a ladder. The ladder stands on a turntable: it turns, two rams lift it, and it slides out in three parts. The cage at its tip always stays level. */
export class FireEngine extends Vehicle {
  private readonly parts: Record<'table' | 'ladder' | 'mid' | 'fly' | 'cage' | 'gun' | 'ram' | 'rod' | 'bell', Object3D>;
  private readonly legs: { readonly beam: Object3D; readonly foot: Object3D; readonly side: number; readonly x: number; readonly y: number }[] = [];
  readonly beacons: Beacon[];
  private readonly glows: Glow[] = [];
  private readonly found: Lit;
  private reach: Reach = FOLDED;
  private was: Reach = FOLDED;
  /** The ladder is long and gives a little: it lags behind, and swings after it has stopped. */
  private flex: readonly [Spring, Spring] = [still(0), still(0)];
  /** How far its legs are out, from 0 to 1. Then it does not rock on its wheels any more. */
  private braced = 0;
  private rings: Spring = still(0);
  private winks = 0;
  private stops = 0;
  /** How the water gun points, as the cage sees it. */
  readonly gun = { yaw: 0, pitch: 0 };

  // What somebody needs to know who sits in it (see `Seat`).
  readonly sprung = this.body;
  readonly seat = SEAT;
  readonly bar = new Quaternion().setFromAxisAngle(X, -0.35);
  get tilt(): number { return -this.pushes.aside * 0.05; }
  grip(side: number): Vector3 {
    const a = side * 0.95 + this.steer * 0.35;
    return new Vector3(HELM.x + sin(a) * RIM, HELM.y + sin(LEAN) * cos(a) * RIM + 0.04, HELM.z + cos(LEAN) * cos(a) * RIM - 0.065);
  }

  /** `rain` is for an evening after rain: water stands on its paint, and the road has splashed it. It says where in the street the sun shines, as a piece of a shader: from 0 to 1, for a place `p`. */
  constructor(file: GLTF, rain: string | null = null) {
    const stands = { value: new Matrix4() };
    let wet: MeshPhysicalMaterial | undefined;
    const found: Lit = { bulbs: [], stops: [], amber: [], domes: new Map() };
    super(file, FRAME, (mesh, material, name) => { if (rain && name === 'machine') mesh.material = (wet ??= rained(material, rain, stands)); else dress(mesh, material, name, found); });
    this.found = found;
    stands.value = this.root.matrixWorld;
    const find = (name: string): Object3D => { const o = this.body.getObjectByName(name); if (!o) throw new Error(`The fire engine has no ${name}`); return o; };
    this.parts = { table: find('table-joint'), ladder: find('ladder-joint'), mid: find('mid-joint'), fly: find('fly-joint'), cage: find('cage-joint'), gun: find('gun-joint'), ram: find('lift-ram'), rod: find('lift-rod-joint'), bell: find('bell-joint') };
    this.parts.table.add(this.parts.ram, this.parts.rod);
    this.parts.gun.rotation.order = 'YXZ';
    for (const which of ['jackFL', 'jackFR', 'jackBL', 'jackBR']) { const beam = find(which); this.legs.push({ beam, foot: find(`${which}-foot`), side: which.endsWith('L') ? 1 : -1, x: beam.position.x, y: beam.position.y }); }
    this.beacons = LAMPS.flatMap((name) => {
      const dome = found.domes.get(name);
      const mirror = find(`spin-${name}`);
      // The two on the left flash together, and then the two on the right.
      return dome ? [new Beacon(dome.mesh, dome.material, name.startsWith('blue') ? BLUE : RED, mirror.position.clone().add(new Vector3(0, 0.08, 0)), this.body, mirror, name.endsWith('L') ? 0 : 0.5)] : [];
    });
    for (const x of [0.68, -0.68]) { const glow = new Glow(new Color(1, 0.90, 0.70), 1.2, 0.4); glow.mesh.position.set(x, 0.75, 4.22); this.glows.push(glow); this.body.add(glow.mesh); }
    this.pose(0);
  }

  set siren(isOn: boolean) {
    for (const beacon of this.beacons) beacon.isOn = isOn;
  }

  /** Ding, ding! Somebody has pulled the cord of its bell. */
  ring(): void {
    this.rings = { at: this.rings.at, speed: this.rings.speed + 9 };
  }

  /** Its legs slide out at the sides, and stand on the ground. Or they go back to where they were. */
  *brace(yes: boolean, seconds = 1.1): Script {
    const from = this.braced;
    yield* over(seconds, (t) => { this.braced = from + ((yes ? 1 : 0) - from) * t; });
    if (yes) this.shove(-0.015);
  }

  /** Moves the ladder, all of it at once. */
  *move(to: Reach, seconds: number): Script {
    const from = this.reach;
    yield* over(seconds, (t) => { this.reach = { round: from.round + (to.round - from.round) * t, up: from.up + (to.up - from.up) * t, out: from.out + (to.out - from.out) * t }; });
  }

  get reached(): Reach {
    return this.reach;
  }

  /** The foot of the ladder, in the world. */
  get heel(): Vector3 {
    return this.root.localToWorld(new Vector3(0, HEEL[0], HEEL[1]));
  }

  /** How the ladder has to stand for the cage to be at this place. */
  towards(place: Vector3): Reach {
    // It turns about the middle of the turntable, and its foot is a little behind that.
    const back = HEEL[1] - TABLE[1];
    const at = this.root.worldToLocal(place.clone());
    const [x, z] = [at.x, at.z - TABLE[1]];
    return { round: atan2(x, z), ...lift(hypot(x, z) - back, at.y - HEEL[0]) };
  }

  /** Everything of the ladder that whoever climbs it has to know: where a rung is (from side to side, in metres), which way is up along it, and which side of it one climbs on. */
  get rungs(): Rungs {
    const { fly } = this.parts;
    fly.updateWorldMatrix(true, false);
    const turn = fly.getWorldQuaternion(new Quaternion());
    return {
      at: (n, across = 0) => fly.localToWorld(new Vector3(across, -RUNGS.below, RUNGS.first + n * RUNGS.apart)),
      up: new Vector3(0, 0, 1).applyQuaternion(turn),
      out: new Vector3(0, 1, 0).applyQuaternion(turn),
    };
  }

  /** For climbing: no cage at its tip, and only its uppermost part has a rail for hands. So one sees who is on it. */
  bare(): void {
    this.parts.cage.visible = false;
    for (const [name, high] of [['ladder', -0.14], ['mid', -0.09]] as const) {
      const joint = this.parts[name];
      joint.updateWorldMatrix(true, true);
      const inner = joint.matrixWorld.clone().invert();
      const next = name === 'ladder' ? this.parts.mid : this.parts.fly;
      joint.traverse((part) => {
        if (!(part instanceof Mesh)) return;
        for (let up: Object3D | null = part; up && up !== joint; up = up.parent) if (up === next) return;
        const shape = part.geometry.clone();
        const [at, index] = [shape.getAttribute('position'), shape.getIndex()];
        if (!index) return;
        const to = inner.clone().multiply(part.matrixWorld);
        const v = new Vector3();
        const isRail = (i: number): boolean => { v.fromBufferAttribute(at, i).applyMatrix4(to); return v.y > high && v.z > 3.2; };
        const keep: number[] = [];
        for (let i = 0; i < index.count; i += 3) { const [a, b, c] = [index.getX(i), index.getX(i + 1), index.getX(i + 2)]; if (!isRail(a) && !isRail(b) && !isRail(c)) keep.push(a, b, c); }
        shape.setIndex(keep);
        part.geometry = shape;
      });
    }
  }

  /** A place in the cage: from side to side, above its joint, and ahead of that. */
  inCage(x: number, y: number, z: number): Vector3 {
    return this.parts.cage.localToWorld(new Vector3(x, y, z));
  }

  /** Which way the cage looks. */
  get cageWay(): number {
    return this.facing + this.body.rotation.y + this.reach.round + this.flex[0].at;
  }

  /** The mouth of the gun, or its handles: 1 is the left one. */
  onGun(what: 'mouth' | 1 | -1): Vector3 {
    return this.parts.gun.localToWorld(what === 'mouth' ? new Vector3(0, 0.02, 0.23) : new Vector3(0.046 * what, 0.032, -0.095));
  }

  /** Brakes, and then some: its lamps at the back light up. */
  *signal(seconds: number): Script {
    this.winks = seconds;
    yield* wait(seconds);
  }

  /** It has always stood like this: nothing of the ladder swings any more. */
  settled(): void {
    this.was = this.reach;
    this.flex = [still(0), still(0)];
    this.pose(0);
  }

  private pose(dt: number): void {
    const { parts, reach, was, legs } = this;
    if (dt > 0) {
      // While it speeds up its tip stays behind. When it stops, the tip goes on for a moment.
      const [turning, rising] = [(reach.round - was.round) / dt, (reach.up - was.up) / dt];
      const soft = 0.35 + reach.out / 9;
      this.flex = [pull(this.flex[0], -turning * 0.045 * soft, 5.5 - reach.out * 0.25, 0.16, dt), pull(this.flex[1], -rising * 0.040 * soft, 6.5 - reach.out * 0.3, 0.16, dt)];
    }
    this.was = reach;
    const up = reach.up + this.flex[1].at;
    parts.table.rotation.y = reach.round + this.flex[0].at;
    parts.ladder.rotation.x = -up;
    parts.mid.position.z = parts.fly.position.z = reach.out / 2;
    parts.cage.rotation.x = up;
    parts.gun.rotation.set(-this.gun.pitch, this.gun.yaw, 0);
    const { from, to } = rammed(up);
    const turn = atan2(to[1] - from[1], to[0] - from[0]);
    for (const [part, [y, z]] of [[parts.ram, from], [parts.rod, to]] as const) { part.position.set(0, y - TABLE[0], z - TABLE[1]); part.rotation.x = turn; }
    for (const { beam, foot, side, x, y } of legs) {
      beam.position.x = x + side * 0.42 * clamp(this.braced * 2);
      // Its foot stands on the ground, however high the body is.
      foot.position.y = -clamp(this.braced * 2 - 1) * (y - 0.205 + this.body.position.y);
    }
  }

  override update(dt: number, time: number): void {
    super.update(dt, time);
    const { body, braced, found } = this;
    // On its legs it stands like a house.
    body.position.y = body.position.y * (1 - braced) + 0.02 * clamp(braced * 2 - 1);
    body.rotation.x *= 1 - 0.93 * braced;
    body.rotation.z *= 1 - 0.93 * braced;
    this.rings = pull(this.rings, this.pushes.ahead * 0.06, 8, 0.05, dt);
    this.parts.bell.rotation.x = this.rings.at;
    this.pose(dt);
    this.winks -= dt;
    this.stops = ease(this.stops, this.pushes.ahead < -0.6 ? 1 : 0, 12, dt);
    const shines = this.beacons[0]?.strength ?? 0;
    for (const material of found.bulbs) material.emissiveIntensity = 0.10 + shines * 8;
    for (const material of found.amber) material.emissiveIntensity = this.winks > 0 && time % 0.72 < 0.4 ? 5 : 0.06;
    for (const material of found.stops) material.emissiveIntensity = 0.10 + this.stops * 5 + shines * 0.6;
    for (const glow of this.glows) glow.strength = 0.06 + shines * 0.9;
  }

  /** Its lamps, for whoever looks at them from `eye`. */
  flash(dt: number, eye: Vector3, isCalm: boolean): void {
    for (const beacon of this.beacons) beacon.update(dt, this.facing, eye, isCalm);
  }
}

export const BLUE = new Color(0.05, 0.20, 1);
export const RED = new Color(1, 0.03, 0.015);

export interface Lit {
  readonly bulbs: MeshStandardMaterial[];
  readonly stops: MeshStandardMaterial[];
  readonly amber: MeshStandardMaterial[];
  readonly domes: Map<string, { readonly mesh: Mesh; readonly material: MeshStandardMaterial }>;
}

/** Paint after rain: a skin of water over everything, and mud that the wheels have thrown up, most of it far down. */
function rained({ map, normalMap, roughnessMap, metalnessMap, side }: MeshStandardMaterial, sunny: string, stands: { readonly value: Matrix4 }): MeshPhysicalMaterial {
  const wet = Object.assign(new MeshPhysicalMaterial(), { name: 'machine-wet', map, normalMap, roughnessMap, metalnessMap, aoMap: roughnessMap, roughness: 0.92, metalness: 1, side, clearcoat: 0.8, clearcoatRoughness: 0.10, envMapIntensity: 1.15 });
  wet.color.setRGB(0.70, 0.68, 0.68);
  wet.onBeforeCompile = (shader) => {
    shader.uniforms.uStands = stands;
    shader.vertexShader = shader.vertexShader.replace('void main() {', 'uniform mat4 uStands; varying vec3 vPlace, vOwn;\nvoid main() {').replace('#include <project_vertex>', '#include <project_vertex>\n  vPlace = (modelMatrix * vec4(transformed, 1.0)).xyz; vOwn = (inverse(uStands) * vec4(vPlace, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader.replace('void main() {', `varying vec3 vPlace, vOwn;
      float sunny(vec3 p) { ${sunny} }
      float speck(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1, 0), vec2(127.1, 311.7)), dot(i + vec2(0, 1), vec2(127.1, 311.7)), dot(i + 1.0, vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
      float mud() { float n = speck(vMapUv * 260.0) * 0.5 + speck(vMapUv * 700.0) * 0.3 + speck(vMapUv * 1900.0) * 0.2; float low = smoothstep(1.55, 0.25, vPlace.y); return clamp(low * 1.15 - 0.62 + n * 0.75, 0.0, 1.0) * smoothstep(0.0, 0.25, low) + 0.10 * n; }
      void main() {`)
      .replace('#include <map_fragment>', '#include <map_fragment>\n  float soil = mud();\n  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.055, 0.043, 0.031), soil * 0.82);\n  // Its frame is black with old grease.\n  float grease = smoothstep(0.72, 0.58, vOwn.y) * smoothstep(1.06, 0.98, abs(vOwn.x));\n  diffuseColor.rgb *= 1.0 - 0.80 * grease;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n  roughnessFactor = mix(roughnessFactor, 0.85, soil * 0.8);')
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n  metalnessFactor *= 1.0 - soil * 0.85;')
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n  float lit = sunny(vPlace);\n  reflectedLight.directDiffuse *= lit; reflectedLight.directSpecular *= lit; clearcoatSpecularDirect *= lit;\n  float under = 1.0 - 0.88 * smoothstep(0.15, 0.75, -inverseTransformDirection(normal, viewMatrix).y) * smoothstep(1.7, 0.9, vPlace.y);\n  reflectedLight.indirectDiffuse *= under; reflectedLight.indirectSpecular *= under; clearcoatSpecularIndirect *= under;')
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n  material.clearcoat *= 1.0 - soil * 0.7;');
  };
  tame(wet, 9);
  return wet;
}

/** What each material of a vehicle with lamps on its roof is made of. */
export function dress(mesh: Mesh, material: MeshStandardMaterial, name: string, found: Lit): void {
  if (INSIDE.has(name)) { mesh.castShadow = false; mesh.layers.set(CLOSE); }
  if (name === 'glass') {
    mesh.material = Object.assign(new MeshPhysicalMaterial(), { name, color: new Color(0.02, 0.03, 0.03), roughness: 0.03, metalness: 0, transparent: true, opacity: 0.22, depthWrite: false, envMapIntensity: 1.5, specularIntensity: 1, side: DoubleSide });
    mesh.renderOrder = 3;
    return;
  }
  if (name === 'blue' || name === 'red') {
    const dome = Object.assign(new MeshStandardMaterial(), { name: 'dome', color: material.color.clone().multiplyScalar(0.7), roughness: 0.06, metalness: 0, transparent: true, opacity: 0.66, envMapIntensity: 1.6 });
    tame(dome, 30);
    mesh.castShadow = false;
    mesh.renderOrder = 4;
    found.domes.set(mesh.name.replace(/[^a-zA-Z]/g, ''), { mesh, material: dome });
    return;
  }
  for (const [kind, colour, all] of [['bulb', new Color(1, 0.88, 0.66), found.bulbs], ['amber', new Color(1, 0.36, 0.02), found.amber], ['stop', new Color(1, 0.03, 0.02), found.stops]] as const) {
    // While they are off, one sees the mirror behind their glass.
    if (name === kind) { material.emissive = colour; material.color.multiplyScalar(0.34); material.roughness = 0.10; material.envMapIntensity = 1.6; all.push(material); tame(material, 30); return; }
  }
  if (material.roughnessMap) material.aoMap = material.roughnessMap;
  material.envMapIntensity = 1.15;
  tame(material, 9);
}
