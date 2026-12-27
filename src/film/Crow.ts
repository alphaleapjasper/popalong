import { Bone, BufferAttribute, BufferGeometry, Color, DataTexture, DoubleSide, Group, InstancedMesh, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, MeshPhysicalMaterial, Quaternion, RepeatWrapping, SkinnedMesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { tame } from './look';
import { wet } from './skin';

const { PI, atan2, cos, floor, hypot, max, min, random, sin, sqrt } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const smooth = (t: number): number => { const k = clamp(t); return k * k * (3 - 2 * k); };
const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));
const frame = (out: Vector3, back: Vector3): Quaternion => { const c = back.clone().addScaledVector(out, -back.dot(out)).normalize(); return new Quaternion().setFromRotationMatrix(new Matrix4().makeBasis(out, c, out.clone().cross(c))); };

type Side = 'L' | 'R';
const SIDES = ['L', 'R'] as const;

/** One feather, a metre long and a metre wide: it hangs on its quill at the origin and points along +y. Its bright side looks along +z. */
function vane(): BufferGeometry {
  const [rows, cols] = [12, 4];
  const [at, uv, index]: [number[], number[], number[]] = [[], [], []];
  for (let i = 0; i <= rows; i += 1) for (let j = 0; j <= cols; j += 1) {
    const [t, u] = [i / rows, (j / cols) * 2 - 1];
    // Narrow where it begins, round where it ends, and one half is wider than the other.
    const half = 0.5 * min(1, 0.16 + 1.5 * t) * sqrt(max(0, 1 - max(0, (t - 0.70) / 0.30) ** 2.2));
    at.push(u * half * (u > 0 ? 1.12 : 0.88), t, -0.10 * u * u * half - 0.075 * t * t);
    uv.push(j / cols, t);
    if (i && j) { const k = i * (cols + 1) + j; index.push(k, k - 1, k - cols - 2, k, k - cols - 2, k - cols - 1); }
  }
  const shape = new BufferGeometry();
  shape.setAttribute('position', new BufferAttribute(new Float32Array(at), 3));
  shape.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
  shape.setIndex(index);
  shape.computeVertexNormals();
  return shape;
}

/** Barbs that run away from the shaft on both sides: which way they push the light, and how dark it is between them. */
function barbs(): { readonly normal: DataTexture; readonly shade: DataTexture } {
  const [wide, high] = [64, 256];
  const [n, s] = [new Uint8Array(wide * high * 4), new Uint8Array(wide * high * 4)];
  for (let y = 0; y < high; y += 1) for (let x = 0; x < wide; x += 1) {
    const u = (x + 0.5) / wide * 2 - 1;
    const shaft = clamp(1 - Math.abs(u) / 0.07);
    const wave = sin((y / high * 48 - Math.abs(u) * 9) * PI * 2 / 2);
    const k = (y * wide + x) * 4;
    n.set([round(0.5 + (shaft ? 0.35 * Math.sign(u) : -0.05 * Math.sign(u) * wave)), round(0.5 + (shaft ? 0 : 0.07 * wave)), 250, 255], k);
    const v = 0.84 + 0.05 * wave + 0.35 * shaft - 0.22 * Math.abs(u) ** 4;
    s.set([round(v), round(v), round(min(1, v * 1.04)), 255], k);
  }
  const made = (data: Uint8Array): DataTexture => { const t = new DataTexture(data, wide, high); t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t; };
  return { normal: made(n), shade: made(s) };
}
function round(v: number): number { return Math.round(clamp(v) * 255); }

/** Where a feather sits: on which bone of the wing, how far along it, how far behind it, how long and wide it is, and which way it points when the wing is shut, and when it is open. In degrees: 0 is out along the wing, 90 is back. */
interface Plume { readonly bone: 0 | 1 | 2; readonly t: number; readonly off: number; readonly long: number; readonly wide: number; readonly shut: number; readonly open: number; readonly high: number }
/** The bones of a wing, from the shoulder on: how long each is, and which way it points when the wing is shut, and when it is open. */
const ARM = [{ long: 0.060, shut: 84, open: 24 }, { long: 0.074, shut: -71, open: -16 }, { long: 0.062, shut: 93, open: 8 }] as const;
const PLUMES: readonly Plume[] = [
  // The ten that push the air: the first is at the very end of the wing.
  ...Array.from({ length: 10 }, (_, i): Plume => ({ bone: 2, t: 1 - i / 10, off: 0, long: [0.150, 0.172, 0.186, 0.192, 0.186, 0.174, 0.160, 0.148, 0.138, 0.130][i]!, wide: 0.027, shut: 96 + i * 0.5, open: 10 + i * 7.6, high: 0.0012 + i * 0.0007 })),
  // Those that carry it.
  ...Array.from({ length: 11 }, (_, i): Plume => ({ bone: 1, t: 1 - i / 11, off: 0, long: 0.122 + 0.006 * sin(i), wide: 0.034, shut: 91 + i * 1.0, open: 82 + i * 1.6, high: 0.0085 + i * 0.0006 })),
  // And those that cover them, row over row.
  ...Array.from({ length: 9 }, (_, i): Plume => ({ bone: 2, t: 1 - i / 9, off: -0.004, long: 0.066, wide: 0.022, shut: 95 + i * 0.5, open: 22 + i * 6.4, high: 0.0098 + i * 0.0004 })),
  ...Array.from({ length: 11 }, (_, i): Plume => ({ bone: 1, t: 1 - i / 11, off: -0.004, long: 0.064, wide: 0.028, shut: 90 + i, open: 80 + i * 1.6, high: 0.0155 + i * 0.0004 })),
  ...Array.from({ length: 10 }, (_, i): Plume => ({ bone: 1, t: 1.02 - i / 9.5, off: -0.010, long: 0.042, wide: 0.024, shut: 88 + i * 1.4, open: 78 + i * 1.8, high: 0.0190 + i * 0.0003 })),
  ...Array.from({ length: 9 }, (_, i): Plume => ({ bone: 1, t: 1.04 - i / 8.5, off: -0.016, long: 0.030, wide: 0.020, shut: 86 + i * 2, open: 76 + i * 2, high: 0.0212 + i * 0.0002 })),
  // Over the shoulder.
  ...Array.from({ length: 12 }, (_, i): Plume => ({ bone: 0, t: (i % 6) / 5.2, off: -0.012 + 0.012 * floor(i / 6), long: 0.050 + 0.012 * floor(i / 6), wide: 0.028, shut: 88 + (i % 6) * 2, open: 74 + (i % 6) * 3, high: 0.0225 - 0.003 * floor(i / 6) + (i % 6) * 0.0003 })),
];
const TAIL = 11;

interface Joint { readonly bone: Object3D; readonly rest: Quaternion; readonly home: Vector3; readonly at: Vector3 }

/** What its feathers are like: their colour, how they shine from the side, and what is below. */
export interface Plumage { readonly name: string; readonly base: readonly [number, number, number]; readonly sheen: readonly [number, number, number]; readonly belly?: readonly [number, number, number]; readonly bib?: readonly [number, number, number] }
const CROW: Plumage = { name: 'black', base: [0.0125, 0.0130, 0.0180], sheen: [0.020, 0.026, 0.070] };
/** A small blue bird is made like a crow. Only everything about it is friendlier. */
export const BLUEBIRD: Plumage = { name: 'blue', base: [0.018, 0.135, 0.60], sheen: [0.05, 0.16, 0.40], belly: [0.80, 0.72, 0.60] };
/** Round and brown, with a breast like a sunset. */
export const ROBIN: Plumage = { name: 'robin', base: [0.135, 0.088, 0.046], sheen: [0.05, 0.05, 0.05], belly: [0.72, 0.66, 0.56], bib: [0.72, 0.150, 0.020] };

/** The crow. It hops, it flaps, it bows when it caws, and it laughs at foxes. Its wings fold as wings do, bone by bone, and every feather goes along. */
export class Crow {
  readonly root = new Group();
  private readonly joints = new Map<string, Joint>();
  private readonly faces: Mesh[] = [];
  private readonly wings: Record<Side, { readonly root: Group; readonly mesh: InstancedMesh }>;
  private readonly fan: InstancedMesh;
  private facing = 0;
  /** Its body, away from how it stands: how high, tipped forwards, how far its feet hang down. */
  private readonly pose = { high: 0, tip: 0, legs: 0, ahead: 0 };
  /** How far its wings are open, how high they are held, and how wide its tail is. */
  private readonly wing = { open: 0, up: 0, late: 0 };
  private readonly spread = { at: 0, up: 0 };
  private readonly look = { goal: new Vector3(0, 0.5, 6), yaw: still(0) as Spring, pitch: still(0) as Spring, roll: still(0) as Spring, tilt: 0, hold: 0, held: [0, 0] as [number, number] };
  private readonly mood = { open: 0 };
  private jaw = 0;
  private blink = 1;
  private puff = 0;

  constructor({ scene }: GLTF, plumage: Plumage = CROW) {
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
      if (part.morphTargetInfluences) this.faces.push(part);
      if (name === 'wet') { part.material = wet(); part.castShadow = false; part.renderOrder = 2; return; }
      if (name === 'eye') part.castShadow = false;
      if (name === 'crow' && part instanceof SkinnedMesh) skin = part;
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      tame(from, 2.0);
    });
    if (skin) {
      this.small = this.sample(skin);
    }
    const shape = vane();
    const { normal, shade } = barbs();
    const black = Object.assign(new MeshPhysicalMaterial(), { name: `plume-${plumage.name}`, map: shade, normalMap: normal, roughness: 0.40, metalness: 0, side: DoubleSide, specularIntensity: 1, sheen: 0.5, sheenRoughness: 0.35 });
    black.color.setRGB(...(plumage.base as [number, number, number]));
    // Black, until the light falls on it from the side: then it is blue, and a little violet.
    black.specularColor.setRGB(0.72, 0.80, 1.0);
    black.sheenColor.setRGB(...(plumage.sheen as [number, number, number]));
    tame(black, 1.6);
    const many = (count: number): InstancedMesh => { const mesh = new InstancedMesh(shape, black, count); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; const c = new Color(); for (let i = 0; i < count; i += 1) mesh.setColorAt(i, c.setScalar(0.85 + 0.4 * ((i * 0.618) % 1))); return mesh; };
    const body = this.joints.get('body')?.bone;
    this.wings = Object.fromEntries(SIDES.map((s) => { const root = new Group(); const mesh = many(PLUMES.length); root.add(mesh); root.scale.x = s === 'L' ? 1 : -1; body?.add(root); return [s, { root, mesh }]; })) as unknown as Record<Side, { root: Group; mesh: InstancedMesh }>;
    this.fan = many(TAIL);
    this.joints.get('tail')?.bone.add(this.fan);
    this.root.updateMatrixWorld(true);
    // The wings are thought of as the bird itself sees them, wherever the bones have their axes.
    for (const s of SIDES) { const { root } = this.wings[s]; const joint = this.joints.get('body')!; root.quaternion.copy(this.worldTurn(joint.bone).invert()); }
    this.fan.quaternion.copy(this.worldTurn(this.joints.get('tail')!.bone).invert());
    // The small ones, all over its body.
    const cover = many(this.small.length);
    this.small.forEach((m, i) => {
      cover.setMatrixAt(i, m);
      if (!plumage.belly) return;
      // Pale below, and at its breast.
      const at = new Vector3().setFromMatrixPosition(m).add(this.rest('body'));
      const pale = clamp((0.205 - at.y) / 0.03) * clamp((at.z + 0.06) / 0.05) + clamp((at.z - 0.045) / 0.03) * clamp((0.262 - at.y) / 0.02);
      const c = new Color(1, 1, 1).multiplyScalar(0.85 + 0.4 * ((i * 0.618) % 1));
      if (pale > 0.05) c.lerp(new Color(plumage.belly[0] / plumage.base[0], plumage.belly[1] / plumage.base[1], plumage.belly[2] / plumage.base[2]), clamp(pale));
      if (plumage.bib) { const red = clamp((at.z - 0.050) / 0.016) * clamp((at.y - 0.168) / 0.016); if (red > 0.05) c.lerp(new Color(plumage.bib[0] / plumage.base[0], plumage.bib[1] / plumage.base[1], plumage.bib[2] / plumage.base[2]), red); }
      cover.setColorAt(i, c);
    });
    this.wings.L.root.add(cover);
    this.stand(new Vector3(), 0);
    this.plumes(0);
  }

  private readonly small: Matrix4[] = [];
  /** Places for small feathers on its body and round the foot of its neck, each pointing back and down along the skin, as the bird itself sees them from the middle of its body. */
  private sample(skin: SkinnedMesh): Matrix4[] {
    const { position, normal } = skin.geometry.attributes as { position: BufferAttribute; normal: BufferAttribute };
    const body = this.rest('body');
    const found: Matrix4[] = [];
    const taken: Vector3[] = [];
    const [at, up] = [new Vector3(), new Vector3()];
    for (let k = 0; k < position.count; k += 1) {
      const i = (k * 7919) % position.count;
      at.fromBufferAttribute(position, i);
      skin.applyBoneTransform(i, at);
      this.root.worldToLocal(skin.localToWorld(at));
      if (at.y < 0.118 || at.y > 0.285 || at.z > 0.120 || (at.y < 0.15 && at.z < -0.10)) continue;
      if (taken.some((other) => other.distanceToSquared(at) < 0.0095 ** 2)) continue;
      taken.push(at.clone());
      up.fromBufferAttribute(normal, i).normalize();
      const along = new Vector3(at.x * -1.5, -0.62, -0.80);
      along.addScaledVector(up, -along.dot(up)).normalize();
      const across = along.clone().cross(up);
      const neck = clamp((at.y - 0.22) / 0.06);
      const size = 1 - 0.45 * neck;
      found.push(new Matrix4().compose(at.clone().sub(body).addScaledVector(up, 0.0004).addScaledVector(along, -0.012 * size), new Quaternion().setFromRotationMatrix(new Matrix4().makeBasis(across, along, up)).multiply(q.setFromAxisAngle(X, 0.10)), new Vector3(0.022 * size, 0.032 * size, 0.030 * size)));
    }
    return found;
  }

  private worldTurn(bone: Object3D): Quaternion {
    return bone.getWorldQuaternion(new Quaternion());
  }

  private rest(name: string): Vector3 { return this.joints.get(name)?.at ?? new Vector3(); }
  private set(name: string, turn: Quaternion): void {
    const joint = this.joints.get(name);
    if (joint) joint.bone.quaternion.copy(turn).multiply(joint.rest);
  }

  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.facing = yaw;
    Object.assign(this.pose, { high: 0, tip: 0, legs: 0, ahead: 0 });
    Object.assign(this.wing, { open: 0, up: 0, late: 0 });
    Object.assign(this.spread, { at: 0, up: 0 });
  }

  get place(): Vector3 { return this.root.position; }
  get way(): number { return this.facing; }
  watch(at: Vector3): void { this.look.goal.copy(at); }
  tilt(much: number): void { this.look.tilt = much; }

  opens(much: number): void { this.mood.open = much; }

  // --- what it does -------------------------------------------------------------------------------------

  /** Caw! It bows, and its wings lift a little with every one. */
  *caw(times = 2, said?: (i: number) => void): Script {
    const { pose, wing } = this;
    for (let i = 0; i < times; i += 1) {
      yield* over(0.16, (t) => { pose.tip = -0.16 * t; pose.high = 0.004 * t; });
      said?.(i);
      yield* over(0.34, (t) => {
        const k = sin(PI * min(1, t * 1.15)) ** 0.7;
        pose.tip = mix(-0.16, 0.34, smooth(t * 2.6)) * (1 - 0.35 * smooth(t * 3 - 2));
        this.mood.open = k;
        [wing.open, wing.up] = [0.16 * k, 0.16 * k];
        this.spread.at = 0.6 * k;
        this.puff = k;
      }, curves.even);
      const from = pose.tip;
      yield* over(0.12, (t) => { pose.tip = from * (1 - t); pose.high = 0.004 * (1 - t); });
    }
    this.mood.open = 0;
  }

  /** Ha ha ha! Quick and short, with its beak in the air. */
  *laugh(times = 5, said?: (i: number) => void): Script {
    const { pose, wing } = this;
    yield* over(0.18, (t) => { pose.tip = -0.26 * t; });
    for (let i = 0; i < times; i += 1) {
      if (i % 2 === 0) said?.(i);
      yield* over(0.17, (t) => { const k = sin(PI * t); this.mood.open = 0.35 + 0.65 * k; pose.high = 0.012 * k; pose.tip = -0.26 + 0.12 * k; [wing.open, wing.up] = [0.22 * k, 0.24 * k]; this.puff = k; }, curves.even);
    }
    this.mood.open = 0;
    yield* over(0.2, (t) => { pose.tip = -0.26 * (1 - t); });
  }

  /** Turns round on the spot with a hop, as birds do. */
  *turn(yaw: number): Script {
    const [from, to] = [this.facing, near(this.facing, yaw)];
    const many = max(1, Math.ceil(Math.abs(to - from) / 1.3));
    for (let i = 0; i < many; i += 1) yield* this.hop(this.root.position.clone(), 0.035, mix(from, to, (i + 1) / many));
  }

  /** From here to there in one hop. If it is far, its wings help. */
  *hop(to: Vector3, high = 0.06, yaw = this.facing): Script {
    const { root, pose, wing, spread } = this;
    const [from, start, end] = [root.position.clone(), this.facing, near(this.facing, yaw)];
    const far = from.distanceTo(to);
    const helps = clamp((far - 0.25) / 0.4 + (high - 0.12) * 4);
    yield* over(0.10 + 0.05 * helps, (t) => { pose.high = -0.026 * t; pose.tip = 0.16 * t; wing.open = 0.3 * helps * t; wing.up = 0.5 * helps * t; });
    const top = max(from.y, to.y) + high;
    // Wings make it lighter than it is.
    const g = 9.81 * (1 - 0.45 * helps);
    const [rises, falls] = [sqrt((2 * (top - from.y)) / g), sqrt((2 * (top - to.y)) / g)];
    const long = rises + falls;
    const beats = max(1, Math.round(long / 0.17));
    yield* over(long, (t) => {
      const s = t * long;
      root.position.lerpVectors(from, to, t).setY(from.y + g * rises * s - (g * s * s) / 2);
      this.facing = mix(start, end, smooth(t * 1.1));
      pose.high = -0.026 * (1 - smooth(t * 6));
      pose.tip = mix(0.16, -0.30 * helps, smooth(t * 1.4 - 0.3));
      pose.legs = sin(PI * clamp(t * 1.05));
      const c = t * beats * PI * 2;
      wing.open = helps * smooth(min(t * 7, (1 - t) * 6 + 0.25)) * (0.86 + 0.14 * cos(c));
      wing.up = helps * (0.12 + 0.95 * cos(c));
      wing.late = helps * -sin(c);
      spread.at = max(0.1, helps) * smooth(t * 3);
      spread.up = 0.5 * helps * smooth(t * 2 - 1);
    }, curves.even);
    root.position.copy(to);
    this.facing = end;
    const last = { ...pose, open: wing.open, up: wing.up, at: spread.at, lift: spread.up };
    yield* over(0.24, (t) => {
      pose.legs = last.legs * (1 - t);
      pose.high = -0.024 * sin(PI * min(1, t * 1.2)) * (1 - t * 0.5);
      pose.tip = last.tip * (1 - t) + 0.12 * sin(PI * t);
      const k = smooth(t * 1.3);
      [wing.open, wing.up, wing.late, spread.at, spread.up] = [last.open * (1 - k), last.up * (1 - k), 0, last.at * (1 - k), last.lift * (1 - k)];
    });
  }

  /** Opens its wings and shuts them again: it only wants to know whether they are still there. */
  *stretch(): Script {
    const { pose, wing, spread } = this;
    yield* over(0.7, (t) => { const k = sin(PI * t) ** 0.6; wing.open = k; wing.up = 0.5 * k; spread.at = k; pose.tip = 0.12 * k; }, curves.even);
    [wing.open, wing.up, spread.at] = [0, 0, 0];
  }

  /** Takes something from below with its beak. */
  *pecks(times = 1): Script {
    const { pose } = this;
    for (let i = 0; i < times; i += 1) {
      yield* over(0.20, (t) => { pose.tip = 0.95 * t; pose.high = -0.012 * t; });
      this.mood.open = 0.5;
      yield* wait(0.07);
      this.mood.open = 0.12;
      yield* over(0.24, (t) => { pose.tip = 0.95 * (1 - t); pose.high = -0.012 * (1 - t); });
      yield* wait(0.12);
    }
    this.mood.open = 0;
  }

  /** Where the tip of its beak is. */
  get beak(): Vector3 {
    const head = this.joints.get('head');
    return head ? head.bone.localToWorld(new Vector3(0, 0.292, 0.205).sub(head.at).applyQuaternion(head.rest.clone().invert())) : this.root.position.clone();
  }

  // --- every picture ------------------------------------------------------------------------------------

  update(dt: number, time: number): void {
    const { root, pose, look } = this;
    root.rotation.set(0, this.facing, 0);
    const body = this.joints.get('body');
    if (!body) return;
    const breath = sin(time * 2.6);
    const middle = new Vector3(0, 0.135, 0.005);
    const at = body.at.clone().sub(middle).applyQuaternion(new Quaternion().setFromAxisAngle(X, pose.tip)).add(middle).add(new Vector3(0, pose.high + breath * 0.0006, pose.ahead));
    const turn = turnOf(0, pose.tip, 0);
    body.bone.position.copy(body.home).add(at).sub(body.at);
    this.set('body', turn);
    this.puff = ease(this.puff, 0, 5, dt);
    for (const s of SIDES) this.leg(s, at, turn);
    // A bird does not follow things smoothly. It looks, and keeps its head still, and looks again.
    const eye = this.joints.get('head')?.bone.getWorldPosition(new Vector3()) ?? root.position;
    const to = look.goal.clone().sub(eye);
    const [yaw, pitch] = [near(0, atan2(to.x, to.z) - this.facing), -atan2(to.y, hypot(to.x, to.z))];
    look.hold -= dt;
    if (look.hold < 0 || Math.abs(yaw - look.held[0]) > 0.5 || Math.abs(pitch - look.held[1]) > 0.35) {
      look.hold = 0.35 + random() * 1.5;
      // It has an eye on either side, so it often looks with one of them.
      look.held = [yaw, pitch];
      look.roll = { ...look.roll };
      this.aside = random() < 0.45 ? (random() < 0.5 ? 1 : -1) * (0.25 + 0.35 * random()) : 0;
    }
    look.yaw = pull(look.yaw, clamp(look.held[0] + this.aside, -1.9, 1.9), 30, 0.85, dt);
    look.pitch = pull(look.pitch, clamp(look.held[1], -0.8, 0.9), 30, 0.85, dt);
    look.roll = pull(look.roll, look.tilt * 0.5 + this.aside * 0.45, 24, 0.8, dt);
    this.set('neck', turnOf(look.yaw.at * 0.45, look.pitch.at * 0.3 - pose.tip * 0.35, 0));
    this.set('head', turnOf(look.yaw.at * 0.55, look.pitch.at * 0.7 - pose.tip * 0.45, look.roll.at));
    this.joints.get('neck')?.bone.scale.setScalar(1 + 0.10 * this.puff);
    this.joints.get('head')?.bone.scale.setScalar(1 / (1 + 0.10 * this.puff));
    this.jaw = ease(this.jaw, this.mood.open, 30, dt);
    this.set('jaw', q.setFromAxisAngle(X, 0.42 * this.jaw));
    this.blink -= dt;
    if (this.blink < -0.10) this.blink = 1.2 + random() * 3;
    const shut = this.blink < 0 ? sin((-this.blink / 0.10) * PI) : 0;
    for (const s of SIDES) { this.set(`upper${s}`, q.setFromAxisAngle(X, 0.55 * shut)); this.set(`lower${s}`, q.setFromAxisAngle(X, -0.75 * shut)); }
    this.set('tail', q.setFromAxisAngle(X, -0.20 * this.spread.up + pose.tip * -0.25 + 0.03 * sin(time * 1.1) + 0.10 * this.puff));
    this.plumes(time);
  }
  private aside = 0;

  /** Its feet stay where they are while its body moves, and hang down behind when it flies. */
  private leg(side: Side, at: Vector3, turn: Quaternion): void {
    const { pose } = this;
    const [hip0, heel0, foot0, body0] = [this.rest(`leg${side}`), this.rest(`shin${side}`), this.rest(`foot${side}`), this.rest('body')];
    const hip = hip0.clone().sub(body0).applyQuaternion(turn).add(at);
    const foot = foot0.clone().add(new Vector3(0, 0.030 * pose.legs, -0.045 * pose.legs));
    const [long, short] = [hip0.distanceTo(heel0), heel0.distanceTo(foot0)];
    const line = foot.clone().sub(hip);
    const far = clamp(line.length(), Math.abs(long - short) + 0.003, (long + short) * 0.998);
    line.normalize();
    foot.copy(hip).addScaledVector(line, far);
    const along = (long * long - short * short + far * far) / (2 * far);
    // What looks like its knee is its heel, and it points back.
    const pole = new Vector3(0, 0, -1).addScaledVector(line, line.z).normalize();
    const heel = hip.clone().addScaledVector(line, along).addScaledVector(pole, sqrt(max(0, long * long - along * along)));
    const turned = (a0: Vector3, b0: Vector3, a: Vector3, b: Vector3): Quaternion => new Quaternion().setFromUnitVectors(b0.clone().sub(a0).normalize(), b.clone().sub(a).normalize());
    const [upper, lower] = [turned(hip0, heel0, hip, heel), turned(heel0, foot0, heel, foot)];
    this.set(`leg${side}`, turn.clone().invert().multiply(upper));
    this.set(`shin${side}`, upper.clone().invert().multiply(lower));
    this.set(`foot${side}`, lower.clone().invert().multiply(q.setFromAxisAngle(X, 0.9 * pose.legs)));
  }

  /** Puts every feather where its wing is. */
  private plumes(time: number): void {
    const { wing, spread } = this;
    const body0 = this.rest('body');
    const open = smooth(wing.open);
    // Shut, a wing lies along its side. Open, it lies in the air.
    const shut = frame(new Vector3(0.26, -0.90, 0.38).normalize(), new Vector3(-0.07, -0.42, -0.90));
    const out = frame(new Vector3(cos(wing.up), sin(wing.up), 0.10).normalize(), new Vector3(0, -0.10 - 0.5 * wing.late, -1));
    const plane = shut.clone().slerp(out, open);
    const shoulder = new Vector3(mix(0.0375, 0.036, open), mix(0.246, 0.226, open), mix(0.030, 0.050, open)).sub(body0);
    const joints: { at: [number, number]; angle: number }[] = [];
    let at: [number, number] = [0, 0];
    for (const { long, shut: a, open: b } of ARM) {
      // The hand lags behind when the arm beats.
      const angle = mix(a, b, smooth(open * 1.05)) * PI / 180;
      joints.push({ at, angle });
      at = [at[0] + cos(angle) * long, at[1] + sin(angle) * long];
    }
    const m = new Matrix4();
    const [pos, turn, size] = [new Vector3(), new Quaternion(), new Vector3()];
    PLUMES.forEach((f, i) => {
      const bone = joints[f.bone]!;
      const { long } = ARM[f.bone];
      const [c, s] = [cos(bone.angle), sin(bone.angle)];
      const angle = mix(f.shut, f.open, open) * PI / 180 + 0.012 * sin(time * 1.3 + i);
      // In the plane of the wing: x is out, y is back, and z is away from the body.
      const bend = f.bone === 2 ? open * (0.10 - 0.55 * wing.late) * f.t : 0;
      pos.set(bone.at[0] + c * f.t * long, bone.at[1] + s * f.t * long + f.off, f.high * mix(0.62, 0.45, open));
      turn.setFromAxisAngle(Z, angle - PI / 2).multiply(p.setFromAxisAngle(X, 0.05 + bend));
      m.compose(pos.applyQuaternion(plane).add(shoulder), plane.clone().multiply(turn), size.set(f.wide * mix(1, 1.18, open), f.long, f.long * mix(0.5, 1, open)));
      for (const k of SIDES) this.wings[k].mesh.setMatrixAt(i, m);
    });
    for (const k of SIDES) this.wings[k].mesh.instanceMatrix.needsUpdate = true;
    // Its tail opens like a fan.
    const wide = 0.05 + 0.30 * spread.at;
    for (let i = 0; i < TAIL; i += 1) {
      const u = (i / (TAIL - 1)) * 2 - 1;
      const back = new Quaternion().setFromAxisAngle(Y, -u * wide).multiply(p.setFromAxisAngle(X, -PI / 2 - 0.24));
      m.compose(new Vector3(-u * 0.012, 0.004 - 0.0016 * Math.abs(i - 5) - 0.003 * u * u, 0.012), back.multiply(o.setFromAxisAngle(Y, u * -0.22)), size.set(0.030, 0.186 - 0.014 * u * u, 0.10));
      this.fan.setMatrixAt(i, m);
    }
    this.fan.instanceMatrix.needsUpdate = true;
  }
}
