import { BufferGeometry, Color, Float32BufferAttribute, Group, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, type Curve, type Script } from '../core/script';
import { clamp, pull, still, type Spring } from '../core/spring';
import { tame } from './look';
import { CLOSE } from './Pip';

const { acos, atan2, cos, hypot, max, min, PI, sin, sqrt } = Math;
/** As far ahead of the middle that it turns round, and as high. */
export type Point = readonly [number, number];

/** Its pins, in metres (see studio/shots/digger.py). */
export const PINS = {
  boom: [0.158, 1.903], stick: [5.746, 3.213], bucket: [7.289, 0.661], rocker: [7.081, 1.039], joint: [7.245, 1.613], hook: [7.528, 1.096], teeth: [8.48, -0.55],
  lowA: [0.769, 1.273], lowB: [2.117, 3.377], topA: [2.974, 3.805], topB: [5.582, 4.051], endA: [6.502, 3.238],
} as const satisfies Record<string, Point>;
/** How short and how long each ram can be. */
export const RAMS = { low: [1.70, 3.16], top: [1.92, 3.58], end: [1.49, 2.75] } as const;

/** How far each of its joints is bent from the way it was built: the boom, the stick and the bucket, and how far round it has turned. All in radians. */
export interface Bent { readonly boom: number; readonly stick: number; readonly bucket: number; readonly slew: number }
/** Where the pin of its bucket is, and how the bucket is held: at 0 its teeth point straight down, and at -PI / 2 it lies open to the sky. */
export interface Hold { readonly ahead: number; readonly high: number; readonly scoop: number }

const turned = ([x, y]: Point, [cx, cy]: Point, a: number): Point => [cx + (x - cx) * cos(a) - (y - cy) * sin(a), cy + (x - cx) * sin(a) + (y - cy) * cos(a)];
const far = (a: Point, b: Point): number => hypot(a[0] - b[0], a[1] - b[1]);
const angle = (a: Point, b: Point): number => atan2(b[1] - a[1], b[0] - a[0]);
const [LONG, SHORT] = [far(PINS.boom, PINS.stick), far(PINS.stick, PINS.bucket)];

/** Bends boom, stick and bucket so that the bucket is held where it should be. */
export function bend({ ahead, high, scoop }: Hold): Omit<Bent, 'slew'> {
  const to: Point = [ahead, high];
  const d = clamp(far(PINS.boom, to), LONG - SHORT + 0.35, LONG + SHORT - 0.02);
  const way = angle(PINS.boom, to);
  const up = way + acos((LONG * LONG + d * d - SHORT * SHORT) / (2 * LONG * d));
  const knee: Point = [PINS.boom[0] + LONG * cos(up), PINS.boom[1] + LONG * sin(up)];
  const boom = up - angle(PINS.boom, PINS.stick);
  const down = angle(knee, [PINS.boom[0] + d * cos(way), PINS.boom[1] + d * sin(way)]);
  const stick = down - angle(PINS.stick, PINS.bucket) - boom;
  return { boom, stick, bucket: scoop - boom - stick };
}

/** Where its pins are when it is bent like this. The links between the stick and the bucket go where they have to. */
export function pinned({ boom, stick, bucket }: Omit<Bent, 'slew'>): { [K in keyof typeof PINS]: Point } {
  // The bucket turns on the stick, the stick on the boom, and the boom on the house.
  const hook = turned(PINS.hook, PINS.bucket, bucket);
  const [r, l] = [far(PINS.rocker, PINS.joint), far(PINS.joint, PINS.hook)];
  const d = clamp(far(PINS.rocker, hook), 0.02, r + l - 0.002);
  const a = angle(PINS.rocker, hook) + acos(clamp((r * r + d * d - l * l) / (2 * r * d), -1, 1));
  const joint: Point = [PINS.rocker[0] + r * cos(a), PINS.rocker[1] + r * sin(a)];
  const onBoom = (p: Point): Point => turned(p, PINS.boom, boom);
  const onStick = (p: Point): Point => onBoom(turned(p, PINS.stick, stick));
  const { boom: foot, lowA, lowB, topA, topB, endA, rocker, stick: knee, bucket: wrist, teeth } = PINS;
  return { boom: foot, lowA, lowB: onBoom(lowB), topA: onBoom(topA), topB: onStick(topB), endA: onStick(endA), rocker: onStick(rocker), stick: onBoom(knee), bucket: onStick(wrist), joint: onStick(joint), hook: onStick(hook), teeth: onStick(turned(teeth, wrist, bucket)) };
}

/** Earth in the bucket: a round heap from the teeth to the back. */
function mound(material: MeshStandardMaterial): Mesh<BufferGeometry, MeshStandardMaterial> {
  const [n, m] = [22, 26];
  const [at, uv, colour, faces]: [number[], number[], number[], number[]] = [[], [], [], []];
  for (let j = 0; j <= m; j += 1) for (let i = 0; i <= n; i += 1) {
    const [u, v] = [(i / n) * 2 - 1, (j / m) * 2 - 1];
    const lumpy = 0.5 * sin(u * 7 + 2 * sin(v * 5)) * sin(v * 9 + 1) + 0.35 * sin(u * 17 + v * 5) * sin(v * 21 + 2 * sin(u * 9)) + 0.2 * sin(u * 39) * sin(v * 47 + u * 11);
    const edge = (1 - u ** 4) * (1 - v ** 6);
    // Along the opening, out of it, and across it.
    at.push(v * 0.80, edge * (0.27 + lumpy * 0.075) - 0.10 * (1 - edge), u * 0.60);
    uv.push(v * 0.5, u * 0.36);
    const dark = 0.60 + 0.12 * lumpy;
    colour.push(dark, dark * 0.96, dark * 0.90);
  }
  for (let j = 0; j < m; j += 1) for (let i = 0; i < n; i += 1) { const a = j * (n + 1) + i; faces.push(a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1); }
  const shape = new BufferGeometry();
  shape.setAttribute('position', new Float32BufferAttribute(at, 3)).setAttribute('uv', new Float32BufferAttribute(uv, 2)).setAttribute('color', new Float32BufferAttribute(colour, 3));
  shape.setIndex(faces);
  shape.computeVertexNormals();
  const mesh = new Mesh(shape, material);
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}

/** A digger on tracks. Oil pushes its rams, its rams push its arms, and twenty tonnes rock when they stop. */
export class Digger {
  readonly root = new Group();
  readonly tall = 5.4;
  private readonly house: Object3D;
  private readonly parts: Record<'boom' | 'stick' | 'bucket' | 'arms' | 'links', Object3D>;
  private readonly rams: { readonly barrel: Object3D; readonly rod: Object3D; readonly from: keyof typeof PINS; readonly to: keyof typeof PINS }[] = [];
  private readonly load: Mesh<BufferGeometry, MeshStandardMaterial>;
  private lamp: MeshStandardMaterial | null = null;
  private facing = 0;
  /** What its driver wants, and what the oil has done so far. */
  private want: Bent;
  private joints: Record<keyof Bent, Spring>;
  private rock: Spring = still(0);
  private roll: Spring = still(0);
  /** How hard its engine works: 1 is standing still. */
  engine = 1;
  /** How full its bucket is. */
  fill = 0;
  /** How far its load has slid to the teeth, in metres. */
  private slides = 0;
  /** How fast its arms and its house are moving, for whoever listens. */
  haste = 0;

  constructor({ scene }: GLTF, earth: MeshStandardMaterial) {
    const find = (name: string): Object3D => { const o = scene.getObjectByName(name); if (!o) throw new Error(`The digger has no ${name}`); return o; };
    scene.traverse((part) => {
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      const from = part.material as MeshStandardMaterial;
      const name = from.name.replace(/\.\d+$/, '');
      if (name === 'glass') { part.material = Object.assign(new MeshPhysicalMaterial(), { name, color: new Color(0.42, 0.50, 0.48), roughness: 0.05, metalness: 0, transparent: true, opacity: 0.20, depthWrite: false }); part.castShadow = false; part.renderOrder = 4; part.layers.set(CLOSE); return; }
      if (name === 'beacon') { this.lamp = part.material = Object.assign(new MeshStandardMaterial(), { name, color: new Color(0.75, 0.22, 0.01), roughness: 0.2, emissive: new Color(1, 0.30, 0.02), emissiveIntensity: 0 }); return; }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      tame(from, 9);
    });
    this.house = find('house-joint');
    this.parts = { boom: find('boom-joint'), stick: find('stick-joint'), bucket: find('bucket-joint'), arms: find('arms-joint'), links: find('links-joint') };
    for (const [name, from, to] of [['low', 'lowA', 'lowB'], ['top', 'topA', 'topB'], ['end', 'endA', 'joint']] as const) {
      const [barrel, rod] = [find(`${name}-ram`), find(`${name}-rod-joint`)];
      this.house.add(barrel, rod);
      this.rams.push({ barrel, rod, from, to });
    }
    this.load = mound(earth);
    this.load.visible = false;
    this.parts.bucket.add(this.load);
    this.root.add(scene);
    this.want = { ...bend({ ahead: 6, high: 2, scoop: 0 }), slew: 0 };
    this.joints = this.at(this.want);
    this.pose();
  }

  private at(b: Bent): Record<keyof Bent, Spring> {
    return { boom: still(b.boom), stick: still(b.stick), bucket: still(b.bucket), slew: still(b.slew) };
  }

  /** Stands at a place, with its tracks one way, and what it holds as it holds it. */
  stand(at: Vector3, yaw: number, hold: Hold, slew: number): void {
    this.root.position.copy(at);
    this.root.rotation.y = this.facing = yaw;
    this.want = { ...bend(hold), slew };
    this.joints = this.at(this.want);
    [this.rock, this.roll, this.fill] = [still(0), still(0), 0];
    this.pose();
  }

  get place(): Vector3 { return this.root.position; }

  /** How far it has to turn to look at a place, the shorter way round. */
  towards(at: Vector3): number {
    const a = atan2(at.x - this.place.x, at.z - this.place.z) - this.facing;
    return atan2(sin(a), cos(a));
  }

  /** As seen from its cab: metres to its left, up and ahead of the middle. */
  inHouse(x: number, y: number, z: number): Vector3 {
    this.root.updateWorldMatrix(true, true);
    return this.house.localToWorld(new Vector3(x, y - this.house.position.y, z));
  }

  /** The way its house looks. */
  get way(): number { return this.facing + this.joints.slew.at; }

  /** Where one of its pins is, or a place on the line between them. */
  pin(name: keyof typeof PINS, aside = 0): Vector3 {
    const [ahead, high] = pinned(this.now)[name];
    return this.inHouse(aside, high, ahead);
  }

  private get now(): Omit<Bent, 'slew'> {
    return { boom: this.joints.boom.at, stick: this.joints.stick.at, bucket: this.joints.bucket.at };
  }

  /** Which way its bucket opens, as a direction in the world. */
  get opens(): Vector3 {
    const a = PI + 0.64 + this.joints.boom.at + this.joints.stick.at + this.joints.bucket.at;
    return new Vector3(0, sin(a), cos(a)).applyAxisAngle(new Vector3(0, 1, 0), this.way);
  }

  /** The middle of the opening of its bucket. */
  get mouth(): Vector3 {
    const { teeth, bucket } = pinned(this.now);
    const a = this.joints.boom.at + this.joints.stick.at + this.joints.bucket.at;
    const [ahead, high] = turned([bucket[0] + 0.83, bucket[1] - 0.72], bucket, a);
    return this.inHouse(0, (high * 3 + teeth[1]) / 4, (ahead * 3 + teeth[0]) / 4);
  }

  /** Its driver moves the levers: from one way of holding the bucket to another, all joints at the same time. */
  *move(hold: Hold, slew: number | null, seconds: number, curve: Curve = curves.smooth): Script {
    const [from, to] = [this.want, { ...bend(hold), slew: slew ?? this.want.slew }];
    for (let t = 0; t < seconds;) {
      t += yield;
      const k = curve(min(1, t / seconds));
      this.want = { boom: from.boom + (to.boom - from.boom) * k, stick: from.stick + (to.stick - from.stick) * k, bucket: from.bucket + (to.bucket - from.bucket) * k, slew: from.slew + (to.slew - from.slew) * k };
    }
  }

  /** The bucket follows a line that is given in metres, not in angles: this is how one digs. */
  *follow(seconds: number, hold: (t: number) => Hold, slew: (t: number) => number = () => this.want.slew): Script {
    for (let t = 0; t < seconds;) {
      t += yield;
      const k = min(1, t / seconds);
      this.want = { ...bend(hold(k)), slew: slew(k) };
    }
  }

  /** Something pushes against it. */
  push(ahead: number, aside = 0): void {
    this.rock = { at: this.rock.at, speed: this.rock.speed + ahead };
    this.roll = { at: this.roll.at, speed: this.roll.speed + aside };
  }

  update(dt: number, time: number): void {
    const { joints, want } = this;
    const before = { boom: joints.boom.speed, slew: joints.slew.speed };
    // Oil gives a little: whatever is heavy goes on for a moment when its driver lets go of the lever, and comes back.
    joints.boom = pull(joints.boom, want.boom, 11, 0.62, dt);
    joints.stick = pull(joints.stick, want.stick, 12, 0.66, dt);
    joints.bucket = pull(joints.bucket, want.bucket, 15, 0.70, dt);
    joints.slew = pull(joints.slew, want.slew, 8, 0.60, dt);
    const step = max(dt, 1e-3);
    const [lifts, turns] = [(joints.boom.speed - before.boom) / step, (joints.slew.speed - before.slew) / step];
    this.haste = Math.abs(joints.boom.speed) + Math.abs(joints.stick.speed) * 0.7 + Math.abs(joints.bucket.speed) * 0.4 + Math.abs(joints.slew.speed) * 1.2;
    // Whatever its arms do, the machine under them feels: it rocks on its tracks.
    this.rock = pull(this.rock, clamp(lifts * 0.0022, -0.02, 0.02) + this.fill * 0.0016, 11, 0.24, dt);
    this.roll = pull(this.roll, clamp(turns * 0.0016, -0.014, 0.014), 12, 0.24, dt);
    const shiver = 0.00055 * this.engine;
    const [a, s] = [this.way - this.facing, sin(time * 118) * shiver + sin(time * 71) * shiver * 0.6];
    this.root.rotation.set(this.rock.at * cos(a) + this.roll.at * sin(a), this.facing, -this.rock.at * sin(a) + this.roll.at * cos(a), 'YXZ');
    this.house.position.x = s;
    if (this.lamp) this.lamp.emissiveIntensity = 9 * max(0, sin(time * 5.2)) ** 8;
    // Once it is tipped, its load slides along the bucket to the teeth, and over them.
    this.slides += ((this.fill > 0 && this.opens.y < 0 ? 0.26 * (1 - this.fill) : 0) - this.slides) * min(1, dt * 9);
    this.pose();
  }

  private pose(): void {
    const { joints, parts } = this;
    const now = pinned(this.now);
    this.house.rotation.y = joints.slew.at;
    parts.boom.rotation.x = -joints.boom.at;
    parts.stick.rotation.x = -joints.stick.at;
    parts.bucket.rotation.x = -joints.bucket.at;
    const arm = joints.boom.at + joints.stick.at;
    // The links hang on the stick, so their angles are as seen from there.
    parts.arms.rotation.x = -(angle(now.rocker, now.joint) - arm - angle(PINS.rocker, PINS.joint));
    const home = turned(now.joint, now.stick, -arm);
    parts.links.position.set(0, home[1] - now.stick[1], home[0] - now.stick[0]);
    parts.links.rotation.x = -(angle(now.joint, now.hook) - arm - angle(PINS.joint, PINS.hook));
    for (const { barrel, rod, from, to } of this.rams) {
      const [p, q] = [now[from], now[to]];
      const a = PI / 2 - angle(p, q);
      for (const [part, at] of [[barrel, p], [rod, q]] as const) { part.position.set(0, at[1] - this.house.position.y, at[0]); part.rotation.set(a, 0, 0); }
    }
    this.load.visible = this.fill > 0.02;
    if (this.load.visible) {
      // It lies against the back of the bucket when there is little of it, and stands out of it when there is much.
      const out = 0.62 * (sqrt(clamp(this.fill)) - 1);
      const [c, w] = [cos(PI + 0.64), sin(PI + 0.64)];
      this.load.position.set(0, -0.72 + w * out + c * this.slides, 0.83 + c * out - w * this.slides);
      this.load.rotation.x = PI / 2 - (PI + 0.64);
      this.load.scale.set(1, 0.30 + 0.70 * this.fill, 0.45 + 0.55 * this.fill);
    }
  }
}
