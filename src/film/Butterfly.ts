import { CapsuleGeometry, CatmullRomCurve3, Color, CylinderGeometry, DataTexture, DoubleSide, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshPhysicalMaterial, Quaternion, Shape, ShapeGeometry, SphereGeometry, SRGBColorSpace, Vector2, Vector3 } from 'three';
import { wait, type Script } from '../core/script';
import { clamp, ease } from '../core/spring';
import { tame } from './look';

const { PI, atan2, cos, exp, hypot, max, min, pow, round, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p] = [new Quaternion(), new Quaternion()];
const smooth = (a: number, b: number, x: number): number => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };

/** The edge of its wings, from the joint on its back round to the joint again: how far out, and how far ahead. */
const FORE = [[0, 0.02], [0.14, 0.17], [0.42, 0.40], [0.74, 0.58], [0.97, 0.62], [1.02, 0.54], [0.93, 0.36], [0.82, 0.16], [0.70, 0.02], [0.46, -0.05], [0.18, -0.05]] as const;
const HIND = [[0, 0.02], [0.20, 0.03], [0.46, 0.00], [0.68, -0.06], [0.76, -0.22], [0.72, -0.42], [0.58, -0.60], [0.40, -0.68], [0.24, -0.60], [0.11, -0.36], [0.03, -0.12]] as const;
type Edge = readonly (readonly [number, number])[];
const line = (edge: Edge): Vector2[] => new CatmullRomCurve3(edge.map(([x, y]) => new Vector3(x, y, 0)), true, 'catmullrom', 0.5).getPoints(90).map(({ x, y }) => new Vector2(x, y));

/** Its colours: orange between black veins, and white dots along a black edge. Every wing is painted, not photographed. */
function painted(edge: Vector2[], veins: readonly number[], size = 256): DataTexture {
  const data = new Uint8Array(size * size * 4);
  const [warm, deep, black, white] = [new Color(0.86, 0.205, 0.008), new Color(0.52, 0.075, 0.004), new Color(0.012, 0.008, 0.007), new Color(0.90, 0.86, 0.78)];
  const c = new Color();
  for (let j = 0; j < size; j += 1) for (let i = 0; i < size; i += 1) {
    const [x, y] = [(i / (size - 1)) * 1.2 - 0.1, (j / (size - 1)) * 1.5 - 0.8];
    let near = 9;
    let along = 0;
    for (let k = 0; k < edge.length; k += 1) { const d = hypot(x - edge[k]!.x, y - edge[k]!.y); if (d < near) [near, along] = [d, k]; }
    const [r, a] = [hypot(x, y), atan2(y, x)];
    c.copy(warm).lerp(deep, smooth(0.30, 0.0, r) * 0.8 + 0.16 * sin(a * 90 + r * 20) * 0.5);
    let dark = 0;
    for (const v of veins) { const bent = v + 0.10 * r * r * (v > 0 ? 1 : -1); dark = max(dark, exp(-((((a - bent) * r) / (0.0085 + 0.006 * r)) ** 2)) * smooth(0.06, 0.16, r)); }
    // A cell in the middle of it, closed by a bow.
    dark = max(dark, exp(-(((r - 0.44) / 0.014) ** 2)) * smooth(veins[0]!, veins[0]! + 0.02, a) * smooth(veins.at(-1)!, veins.at(-1)! - 0.02, a));
    const rim = smooth(0.105, 0.075, near) * smooth(0.18, 0.34, r);
    dark = clamp(max(dark * 0.94, rim));
    c.lerp(black, dark);
    const dot = pow(max(0, cos((along / edge.length) * PI * 2 * 15)), 3) * exp(-(((near - 0.045) / 0.016) ** 2)) * smooth(0.40, 0.55, r);
    c.lerp(white, clamp(dot * 1.5));
    c.convertLinearToSRGB();
    data.set([round(clamp(c.r) * 255), round(clamp(c.g) * 255), round(clamp(c.b) * 255), 255], (j * size + i) * 4);
  }
  const map = new DataTexture(data, size, size);
  Object.assign(map, { colorSpace: SRGBColorSpace, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 4, needsUpdate: true });
  return map;
}

/** An orange butterfly. It does not know how to fly in a straight line, and every beat of its wings throws it up a little. */
export class Butterfly {
  readonly root = new Group();
  private readonly body = new Group();
  private readonly wings: { readonly joint: Group; readonly out: 1 | -1; readonly late: number }[] = [];
  private readonly goal = new Vector3();
  private readonly speed = new Vector3();
  private facing = 0;
  private wantFacing: number | null = null;
  private phase = 0;
  private beating = 1;
  private pitch = 0;
  haste = 0.5;
  /** It sits. It opens and shuts its wings slowly, as if it were breathing with them. */
  isResting = false;
  /** Whatever it sits on turns, and it goes along. */
  readonly tilt = new Quaternion();

  constructor(readonly size = 0.085) {
    this.root.add(this.body);
    this.body.scale.setScalar(size);
    for (const [edge, veins, late, high] of [[FORE, [0.62, 0.54, 0.42, 0.28, 0.13, 0.0], 0, 0.012], [HIND, [-0.08, -0.32, -0.56, -0.82, -1.08, -1.32], 0.35, 0]] as const) {
      const rim = line(edge);
      const map = painted(rim, veins);
      const flat = new ShapeGeometry(new Shape(rim), 1);
      const { position, uv } = flat.attributes as unknown as Record<'position' | 'uv', { count: number; getX(i: number): number; getY(i: number): number; setXYZ(i: number, x: number, y: number, z: number): void; setXY(i: number, x: number, y: number): void }>;
      for (let i = 0; i < position.count; i += 1) {
        const [x, y] = [position.getX(i), position.getY(i)];
        uv.setXY(i, (x + 0.1) / 1.2, (y + 0.8) / 1.5);
        position.setXYZ(i, x, -0.05 * x * x + high, y);
      }
      flat.computeVertexNormals();
      const material = Object.assign(new MeshPhysicalMaterial(), { name: 'wing', map, side: DoubleSide, roughness: 0.62, metalness: 0, sheen: 0.6, sheenRoughness: 0.4, emissiveMap: map });
      material.sheenColor.setRGB(0.6, 0.35, 0.15);
      // The sun shines through them.
      material.emissive.setRGB(0.20, 0.17, 0.13);
      tame(material, 2.2);
      for (const out of [1, -1] as const) {
        const joint = new Group();
        const wing = new Mesh(flat, material);
        wing.castShadow = true;
        wing.scale.x = out;
        joint.add(wing);
        joint.position.set(out * 0.035, 0.03, late ? 0.02 : 0.10);
        this.body.add(joint);
        this.wings.push({ joint, out, late });
      }
    }
    const fur = Object.assign(new MeshPhysicalMaterial(), { name: 'butterfly', roughness: 0.9, metalness: 0, sheen: 1, sheenRoughness: 0.5 });
    fur.color.setRGB(0.020, 0.014, 0.012);
    fur.sheenColor.setRGB(0.30, 0.22, 0.16);
    const part = (shape: CapsuleGeometry | SphereGeometry | CylinderGeometry, at: readonly [number, number, number], tip = PI / 2): Mesh => { const mesh = new Mesh(shape, fur); mesh.position.set(...at); mesh.rotation.x = tip; mesh.castShadow = true; this.body.add(mesh); return mesh; };
    part(new CapsuleGeometry(0.058, 0.13, 6, 14), [0, 0, 0.08]);
    part(new CapsuleGeometry(0.040, 0.34, 6, 14), [0, -0.012, -0.22], PI / 2 - 0.06);
    part(new SphereGeometry(0.052, 14, 10), [0, 0.008, 0.215]);
    for (const out of [1, -1]) {
      const feeler = part(new CylinderGeometry(0.0035, 0.0045, 0.34, 5), [out * 0.075, 0.085, 0.36], 0);
      feeler.quaternion.setFromUnitVectors(Y, new Vector3(out * 0.42, 0.42, 0.85).normalize());
      part(new SphereGeometry(0.014, 8, 6), [out * 0.148, 0.158, 0.505]);
    }
  }

  get place(): Vector3 { return this.root.position; }
  get way(): number { return this.facing; }
  stand(at: Vector3, facing = 0): void {
    this.root.position.copy(at);
    this.goal.copy(at);
    this.speed.set(0, 0, 0);
    this.facing = facing;
    this.wantFacing = facing;
    this.isResting = false;
  }
  heads(at: Vector3, facing: number | null = null): void { this.goal.copy(at); this.wantFacing = facing; }

  *fly(places: readonly Vector3[], haste = 0.6, facing: number | null = null, near = 0.06): Script {
    this.isResting = false;
    this.haste = haste;
    for (const at of places) {
      this.heads(at, null);
      for (let t = 0; t < 4 && this.root.position.distanceTo(at) > near; ) t += yield;
    }
    this.wantFacing = facing;
  }
  /** Comes down on something, wherever that is by then. */
  *lands(on: () => Vector3, facing: () => number): Script {
    this.isResting = false;
    for (let t = 0; t < 1.6 && this.root.position.distanceTo(on()) > 0.02; ) { t += yield; this.heads(on(), facing()); this.haste = 0.25 + 2 * this.root.position.distanceTo(on()); }
    this.isResting = true;
    yield* wait(0.05);
  }

  update(dt: number, time: number): void {
    const { root, speed, goal, body, size } = this;
    this.beating = ease(this.beating, this.isResting ? 0 : 1, 10, dt);
    this.phase += dt * PI * 2 * (this.isResting ? 0.42 : 7.5 + 1.5 * sin(time * 2.1) + 3 * max(0, goal.y - root.position.y));
    const beat = sin(this.phase);
    if (this.isResting) {
      root.position.lerp(goal, 1 - exp(-16 * dt));
      speed.set(0, 0, 0);
    } else {
      // It never goes straight to where it wants to be.
      const stray = new Vector3(sin(time * 2.7) + 0.6 * sin(time * 4.9 + 1), 0.8 * sin(time * 3.3 + 2) + 0.4 * sin(time * 6.1), sin(time * 2.2 + 4)).multiplyScalar(0.045);
      const way = goal.clone().add(stray).sub(root.position);
      const far = way.length();
      speed.lerp(way.multiplyScalar(min(this.haste, far * 4.5) / max(far, 1e-4)), 1 - exp(-6 * dt));
      root.position.addScaledVector(speed, dt);
    }
    const fast = hypot(speed.x, speed.z);
    const want = fast > 0.14 ? atan2(speed.x, speed.z) : this.wantFacing ?? this.facing;
    const turn = atan2(sin(want - this.facing), cos(want - this.facing));
    this.facing += turn * (1 - exp(-6 * dt));
    this.pitch = ease(this.pitch, this.isResting ? 0 : -0.35 + 0.25 * min(1, fast), 6, dt);
    root.quaternion.setFromAxisAngle(Y, this.facing);
    if (this.isResting) root.quaternion.premultiply(this.tilt);
    root.quaternion.multiply(q.setFromAxisAngle(X, this.pitch + 0.16 * this.beating * cos(this.phase))).multiply(p.setFromAxisAngle(Z, clamp(-turn * fast * 1.5, -0.6, 0.6)));
    body.position.y = this.beating * -0.22 * size * beat;
    for (const { joint, out, late } of this.wings) {
      const flap = 0.35 + 0.98 * sin(this.phase - late * this.beating);
      const calm = 0.62 + 0.52 * sin(this.phase);
      joint.rotation.z = out * (flap * this.beating + calm * (1 - this.beating));
    }
  }
}
