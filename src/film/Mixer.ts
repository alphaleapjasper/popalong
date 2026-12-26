import { BufferAttribute, BufferGeometry, Color, DynamicDrawUsage, Group, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Quaternion, RepeatWrapping, SphereGeometry, Vector2, Vector3, type Object3D, type Texture } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { tame } from './look';
import { Soil } from './Soil';

const { abs, cos, max, min, PI, sin, sqrt } = Math;
const G = 9.81;
const Y = new Vector3(0, 1, 0);
/** Its yoke turns round this height, its drum looks up as far as this when nobody tips it, and its mouth is as far from the middle and as wide (see studio/shots/mixer.py). */
const [SHAFT, UP, MOUTH, LIP] = [1.040, 0.502, 0.435, 0.185];
/** The end of the black grip of the lever on its yoke: aside, above the shaft, and ahead of it. From there it goes back at an angle. */
const LEVER = new Vector3(0.607, 0.305, 0.545);
/** How far it has to be tipped to pour. */
export const POURS = 0.86;

/** How far up the side of the wheelbarrow a place is: 0 is on its bottom, and 1 at its rim. Across, and ahead of its middle. */
const side = (x: number, z: number): number => max(0, (abs(z + 0.04) - 0.26) / 0.24, (abs(x) + 0.61 * max(0, z - 0.30) + 0.40 * max(0, -z - 0.36) - 0.20) / 0.13);
export const tray = (x: number, z: number): number => 0.350 + 0.215 * min(side(x, z), 1);

/** Wet concrete. */
export function concrete(normal: Texture): MeshPhysicalMaterial {
  const map = normal.clone();
  map.wrapS = map.wrapT = RepeatWrapping;
  return Object.assign(new MeshPhysicalMaterial({ normalMap: map, normalScale: new Vector2(0.5, 0.5) }), { name: 'concrete', color: new Color(0.27, 0.262, 0.245), roughness: 0.48, metalness: 0, clearcoat: 0.18, clearcoatRoughness: 0.4, vertexColors: true });
}

/** What runs out of the drum: it leaves the lip slowly, falls faster and faster, and gets thinner as it does. */
class Pour {
  readonly mesh: Mesh<BufferGeometry, MeshPhysicalMaterial>;
  private readonly at: Float32Array;
  private readonly facing: Float32Array;
  private static readonly RINGS = 22;
  private static readonly ROUND = 14;
  /** Where its first drop is by now, and where its last one is, in seconds of falling. */
  private head = -1;
  private tail = -1;
  /** Whether more is coming. */
  runs = false;

  constructor(material: MeshPhysicalMaterial) {
    const { RINGS: n, ROUND: m } = Pour;
    [this.at, this.facing] = [new Float32Array(n * m * 3), new Float32Array(n * m * 3)];
    const [uv, colour, faces] = [new Float32Array(n * m * 2), new Float32Array(n * m * 3).fill(0.8), [] as number[]];
    for (let j = 0; j < n; j += 1) for (let i = 0; i < m; i += 1) {
      uv.set([i / m, j / 6], (j * m + i) * 2);
      if (j < n - 1) { const [a, b] = [j * m + i, j * m + ((i + 1) % m)]; faces.push(a, a + m, b, b, a + m, b + m); }
    }
    const shape = new BufferGeometry();
    for (const [name, list, each] of [['position', this.at, 3], ['normal', this.facing, 3], ['uv', uv, 2], ['color', colour, 3]] as const) shape.setAttribute(name, new BufferAttribute(list, each).setUsage(DynamicDrawUsage));
    shape.setIndex(faces);
    this.mesh = new Mesh(shape, material);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
  }

  /** Whether it is hitting what is below. */
  get lands(): boolean { return this.mesh.visible && this.head >= 1; }

  update(dt: number, time: number, lip: Vector3, way: Vector3, down: number): Vector3 {
    // As seen from the ground: how long a drop needs to fall that far.
    const drop = max(0.02, lip.y - down);
    const [first, pace] = [0.25, 0.42];
    const long = (-first + sqrt(first * first + 2 * G * drop)) / G;
    if (this.runs && this.tail >= 0) [this.head, this.tail] = [this.head < 1 ? this.head : 1, -1];
    if (this.runs && this.head < 0) this.head = 0;
    if (this.head >= 0) this.head = min(1, this.head + dt / long);
    if (!this.runs && this.head >= 0) this.tail = max(0, this.tail) + dt / long;
    if (this.tail >= 1) [this.head, this.tail] = [-1, -1];
    this.mesh.visible = this.head > 0;
    const end = new Vector3(lip.x + way.x * pace * long, down, lip.z + way.z * pace * long);
    if (!this.mesh.visible) return end;
    const { RINGS: n, ROUND: m } = Pour;
    const aside = new Vector3().crossVectors(Y, way).normalize();
    for (let j = 0; j < n; j += 1) {
      const u = max(0, this.tail) + (this.head - max(0, this.tail)) * (j / (n - 1));
      const t = u * long;
      const fast = first + G * t;
      const [x, y, z] = [lip.x + way.x * pace * t, lip.y - first * t - 0.5 * G * t * t, lip.z + way.z * pace * t];
      // The same amount goes through everywhere, so where it is faster it is thinner. It wobbles, and both of its ends are blunt.
      const flow = time * 2.6 - u * 5;
      const ends = sqrt(clamp(j === 0 && this.tail < 0 ? 1 : min(j / 2.2, 1))) * (this.head < 1 ? sqrt(clamp((n - 1 - j) / 3)) : 1);
      const thick = 0.052 * (sqrt(first / fast) * 0.75 + 0.30) * (1 + 0.16 * sin(flow * 3.1) + 0.10 * sin(flow * 7.3)) * max(0.02, ends);
      const wide = 1 + 1.35 * Math.exp(-u * 3.2);
      const sway = 0.008 * sin(flow * 2.3) * u;
      for (let i = 0; i < m; i += 1) {
        const a = (i / m) * PI * 2;
        const lump = 1 + 0.10 * sin(a * 3 + flow * 4) + 0.07 * sin(a * 5 - flow * 6);
        const [across, out] = [cos(a) * wide, sin(a)];
        const k = (j * m + i) * 3;
        this.at[k] = x + aside.x * (across * thick * lump + sway) + way.x * out * thick * lump;
        this.at[k + 1] = y;
        this.at[k + 2] = z + aside.z * (across * thick * lump + sway) + way.z * out * thick * lump;
        const [p, q] = [cos(a) / wide, sin(a)];
        const l = 1 / sqrt(p * p + q * q);
        this.facing[k] = (aside.x * p + way.x * q) * l;
        this.facing[k + 1] = 0.16 * sin(flow * 5 + a * 2);
        this.facing[k + 2] = (aside.z * p + way.z * q) * l;
      }
    }
    for (const name of ['position', 'normal']) (this.mesh.geometry.getAttribute(name) as BufferAttribute).needsUpdate = true;
    return end;
  }
}

/** A cement mixer. Its drum turns all day, and when somebody pulls its lever, it tips and pours what is in it into a wheelbarrow. */
export class Mixer {
  readonly root = new Group();
  readonly barrow = new Group();
  readonly tall = 1.62;
  readonly pour: Pour;
  /** What is in the wheelbarrow. */
  readonly load: Soil;
  private readonly yoke: Object3D;
  private readonly drum: Object3D;
  private readonly rest: Quaternion;
  private readonly wet: Mesh<SphereGeometry, MeshPhysicalMaterial>;
  private turned = 0;
  /** Turns a second: how fast it is, and how fast it should be. */
  pace = 0.42;
  spin = 0.42;
  /** How far its yoke should be tipped, in radians. */
  goal = 0;
  private tip: Spring = still(0);
  private rattle = 0;

  constructor({ scene }: GLTF, wet: MeshPhysicalMaterial) {
    const find = (name: string): Object3D => { const o = scene.getObjectByName(name); if (!o) throw new Error(`The mixer has no ${name}`); return o; };
    scene.traverse((part) => {
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      const from = part.material as MeshStandardMaterial;
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      tame(from, 9);
    });
    [this.yoke, this.drum] = [find('yoke-joint'), find('drum-joint')];
    this.rest = this.drum.quaternion.clone();
    this.barrow.add(find('barrow-joint'));
    // What is in the drum lies at its bottom, whichever way that is.
    this.wet = new Mesh(new SphereGeometry(1, 28, 18), wet);
    const shape = this.wet.geometry;
    // Hardly any light gets in there. And it is a mess, not a ball.
    const points = shape.getAttribute('position') as BufferAttribute;
    shape.setAttribute('color', new BufferAttribute(new Float32Array(points.count * 3).fill(0.26), 3));
    for (let i = 0; i < points.count; i += 1) {
      const [x, y, z] = [points.getX(i), points.getY(i), points.getZ(i)];
      const k = 1 + 0.10 * sin(x * 5 + 2 * sin(z * 4)) * sin(z * 6 + y * 3) + 0.05 * sin(x * 13 + z * 11) * sin(y * 12);
      points.setXYZ(i, x * k, y * k, z * k);
    }
    shape.computeVertexNormals();
    this.wet.receiveShadow = true;
    this.yoke.add(this.wet);
    this.load = new Soil({ wide: 0.60, deep: 0.96, step: 0.032, hides: 0.006, runs: 3, low: tray, high: () => 0.425, out: (x, z) => side(x, z) > 0.98, rough: 0.004, tile: 0.5 }, wet);
    this.load.steep = 0.13;
    this.barrow.add(this.load.mesh);
    this.pour = new Pour(wet);
    this.root.add(scene);
  }

  /** Stands at a place with its mouth one way. The wheelbarrow is under it, and stands across. */
  stand(at: Vector3, yaw: number, across: number): void {
    this.root.position.copy(at);
    this.root.rotation.y = yaw;
    this.barrow.position.copy(this.at(0, 0, 0.72));
    this.barrow.rotation.y = yaw + across;
    [this.tip, this.goal, this.spin, this.pace] = [still(0), 0, 0.42, 0.42];
    this.pour.runs = false;
  }

  get place(): Vector3 { return this.root.position; }

  /** Metres to its left, up, and ahead, where its mouth is. */
  at(x: number, y: number, z: number): Vector3 {
    this.root.updateWorldMatrix(true, false);
    return this.root.localToWorld(new Vector3(x, y, z));
  }

  /** Where the grip of its lever is. `along` goes from one end of the grip to the other. */
  lever(along = 0): Vector3 {
    const a = this.tip.at;
    const [y, z] = [LEVER.y + along * 0.50, LEVER.z + along * 0.866];
    return this.at(LEVER.x, SHAFT + y * cos(a) - z * sin(a), y * sin(a) + z * cos(a));
  }

  get tipped(): number { return this.tip.at; }

  update(dt: number, time: number): void {
    this.spin = ease(this.spin, this.pace, 1.6, dt);
    this.turned = (this.turned + this.spin * PI * 2 * dt) % (PI * 200);
    this.tip = pull(this.tip, this.goal, 6.5, 0.72, dt);
    // It shakes on its thin legs, once for every time that a paddle throws the gravel over.
    this.rattle = 0.0035 * min(1.6, this.spin) * (sin(this.turned * 3) + 0.4 * sin(time * 63));
    this.root.rotation.z = this.rattle;
    this.yoke.rotation.x = this.tip.at;
    this.drum.quaternion.setFromAxisAngle(Y, this.turned).premultiply(this.rest);
    const rise = UP - this.tip.at;
    // The heap inside is dragged up on one side, falls back, and comes to the lip when the drum is tipped.
    const out = clamp((0.25 - rise) / 0.7);
    this.wet.quaternion.setFromAxisAngle(new Vector3(1, 0, 0), -this.tip.at + 0.30 * out + 0.06 * sin(this.turned * 3)).multiply(new Quaternion().setFromAxisAngle(new Vector3(0, 0, 1), 0.24 * min(1.4, this.spin) + 0.05 * sin(this.turned * 3 + 1)));
    this.wet.scale.set(0.30 - 0.13 * out, 0.11 + 0.01 * sin(this.turned * 3), 0.27 - 0.03 * out);
    const down = new Vector3(0, -0.20 - 0.055 * out, 0.02 + out * 0.095).applyAxisAngle(new Vector3(1, 0, 0), -this.tip.at);
    this.wet.position.copy(down);
    // Over the lowest point of its mouth.
    const lip = this.at(0, SHAFT + 0.039 * cos(this.tip.at) + sin(rise) * MOUTH - cos(rise) * LIP, cos(rise) * MOUTH + sin(rise) * LIP);
    const way = new Vector3(sin(this.root.rotation.y), 0, cos(this.root.rotation.y));
    this.barrow.updateWorldMatrix(true, true);
    const under = this.load.mesh.worldToLocal(lip.clone().addScaledVector(way, 0.1));
    const level = this.load.height(under.x, under.z) ?? 0.35;
    const hits = this.pour.update(dt, time, lip.setY(lip.y + 0.012), way, level);
    if (this.pour.lands) {
      const p = this.load.mesh.worldToLocal(hits);
      this.load.pour(p.x, p.z, 0.021 * dt, 0.085);
    } else if (!this.pour.mesh.visible) this.load.sink(dt * 0.006);
    this.load.update(dt);
  }
}
