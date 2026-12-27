import { BufferAttribute, BufferGeometry, CapsuleGeometry, CatmullRomCurve3, Color, DataTexture, DoubleSide, Group, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Object3D, Quaternion, SphereGeometry, SRGBColorSpace, TubeGeometry, Vector3 } from 'three';
import { curves, over, wait, type Script } from '../core/script';
import { clamp, ease } from '../core/spring';
import { tame } from './look';

const { PI, atan2, cos, floor, hypot, max, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
const [q, p, o] = [new Quaternion(), new Quaternion(), new Quaternion()];
const turnOf = (yaw: number, pitch = 0, roll = 0): Quaternion => new Quaternion().setFromAxisAngle(Y, yaw).multiply(p.setFromAxisAngle(X, pitch)).multiply(o.setFromAxisAngle(Z, roll));
const near = (from: number, to: number): number => from + atan2(sin(to - from), cos(to - from));
const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
const LONG = 48;
const ROUND = 24;

/** Half a wing case: `u` goes from its front to its back, and `v` from the middle to its rim. */
function half(side: 1 | -1): BufferGeometry {
  const [at, uv, index]: [number[], number[], number[]] = [[], [], []];
  for (let i = 0; i <= LONG; i += 1) for (let j = 0; j <= ROUND; j += 1) {
    const [u, v] = [i / LONG, j / ROUND];
    const wide = sin(PI * (0.06 + 0.94 * u) ** 0.86) ** 0.62;
    const a = v * PI * 0.54;
    at.push(side * sin(a) * wide * 0.0245, cos(a) * wide * 0.0230 * (1 - 0.18 * u) + 0.004, 0.013 - u * 0.047);
    uv.push(v, u);
  }
  for (let i = 0; i < LONG; i += 1) for (let j = 0; j < ROUND; j += 1) { const k = i * (ROUND + 1) + j; const quad = [k, k + 1, k + ROUND + 2, k, k + ROUND + 2, k + ROUND + 1]; index.push(...(side > 0 ? quad : quad.reverse())); }
  const shape = new BufferGeometry();
  shape.setAttribute('position', new BufferAttribute(new Float32Array(at), 3));
  shape.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
  shape.setIndex(index);
  shape.computeVertexNormals();
  return shape;
}

/** Red, with three and a half black spots, and two white ones at its shoulder. */
function spots(): DataTexture {
  const [w, h] = [128, 192];
  const data = new Uint8Array(w * h * 4);
  const red = new Color(0.60, 0.022, 0.006);
  const c = new Color();
  for (let y = 0; y < h; y += 1) for (let x = 0; x < w; x += 1) {
    const [v, u] = [(x + 0.5) / w, (y + 0.5) / h];
    let black = 0;
    for (const [a, b, r] of [[0, 0.10, 0.13], [0.50, 0.28, 0.125], [0.30, 0.56, 0.14], [0.72, 0.66, 0.11]] as const) black = max(black, 1 - clamp((hypot((v - a) * 0.8, u - b) - r * 0.72) / 0.020 + 0.5));
    const seam = clamp(1 - (v - 0.012) / 0.010);
    const white = clamp(1 - (hypot((v - 0.24) * 0.8, (u - 0.015) * 1.4) - 0.055) / 0.02);
    c.copy(red).multiplyScalar(0.90 + 0.2 * u).lerp(new Color(0.75, 0.70, 0.60), white).lerp(new Color(0.004, 0.004, 0.005), max(black, seam)).convertLinearToSRGB();
    data.set([c.r * 255, c.g * 255, c.b * 255, 255], (y * w + x) * 4);
  }
  const t = new DataTexture(data, w, h);
  t.colorSpace = SRGBColorSpace;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}

/** A ladybird. It walks up to the end of whatever it is on, opens its red cases, and is gone. */
export class Ladybird {
  readonly root = new Group();
  private readonly body = new Group();
  private readonly cases: Object3D[] = [];
  private readonly wings: Object3D[] = [];
  private readonly legs: { readonly hip: Object3D; readonly shin: Object3D; readonly side: number; readonly row: number }[] = [];
  private readonly feelers: Object3D[] = [];
  private facing = 0;
  private open = 0;
  private wants = 0;
  private beat = 0;
  private pace = 0;
  private phase = 0;
  private tip = 0;

  constructor(readonly size = 1) {
    const lacquer = Object.assign(new MeshPhysicalMaterial(), { map: spots(), roughness: 0.30, clearcoat: 1, clearcoatRoughness: 0.06, side: DoubleSide });
    const black = new MeshPhysicalMaterial({ color: new Color(0.006, 0.006, 0.007), roughness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.2 });
    const cream = new MeshStandardMaterial({ color: new Color(0.72, 0.68, 0.58), roughness: 0.4 });
    const glass = new MeshPhysicalMaterial({ color: new Color(0.35, 0.28, 0.20), roughness: 0.25, transparent: true, opacity: 0.34, side: DoubleSide, depthWrite: false });
    for (const m of [lacquer, black, cream]) tame(m, 2.0);
    const add = (shape: BufferGeometry, material: MeshStandardMaterial, to: Object3D, at?: Vector3, size?: Vector3): Mesh => { const m = new Mesh(shape, material); if (at) m.position.copy(at); if (size) m.scale.copy(size); m.castShadow = material !== glass; m.receiveShadow = true; to.add(m); return m; };
    const ball = new SphereGeometry(1, 24, 16);
    add(ball, black, this.body, new Vector3(0, 0.006, -0.010), new Vector3(0.0225, 0.0100, 0.0255));
    add(ball, black, this.body, new Vector3(0, 0.0085, 0.0150), new Vector3(0.0170, 0.0110, 0.0085));
    add(ball, black, this.body, new Vector3(0, 0.0060, 0.0225), new Vector3(0.0105, 0.0078, 0.0070));
    for (const s of [1, -1] as const) {
      add(ball, cream, this.body, new Vector3(s * 0.0125, 0.0105, 0.0185), new Vector3(0.0040, 0.0040, 0.0034));
      add(ball, cream, this.body, new Vector3(s * 0.0052, 0.0110, 0.0268), new Vector3(0.0018, 0.0014, 0.0013));
      const hinge = new Group();
      hinge.position.set(s * 0.002, 0.018, 0.010);
      add(half(s), lacquer, hinge, new Vector3(-s * 0.002, -0.018, -0.010));
      this.body.add(hinge);
      this.cases.push(hinge);
      const wing = new Group();
      wing.position.set(s * 0.004, 0.017, 0.006);
      const flat = new SphereGeometry(1, 20, 10);
      add(flat, glass, wing, new Vector3(s * 0.026, 0, -0.006), new Vector3(0.030, 0.0004, 0.0125));
      this.body.add(wing);
      this.wings.push(wing);
      const feeler = new Group();
      feeler.position.set(s * 0.0045, 0.0085, 0.0280);
      add(new TubeGeometry(new CatmullRomCurve3([new Vector3(), new Vector3(s * 0.0035, 0.0030, 0.0035), new Vector3(s * 0.0080, 0.0030, 0.0070)]), 10, 0.00045, 6), black, feeler);
      add(ball, black, feeler, new Vector3(s * 0.0083, 0.0030, 0.0072), new Vector3(0.0009, 0.0009, 0.0012));
      this.body.add(feeler);
      this.feelers.push(feeler);
      for (let row = 0; row < 3; row += 1) {
        const hip = new Group();
        hip.position.set(s * 0.0115, 0.0030, 0.0085 - row * 0.0125);
        const thigh = add(new CapsuleGeometry(0.0013, 0.0100, 4, 8), black, hip, new Vector3(s * 0.0050, 0, 0));
        thigh.rotation.z = PI / 2;
        const shin = new Group();
        shin.position.set(s * 0.0110, 0, 0);
        const low = add(new CapsuleGeometry(0.0008, 0.0100, 4, 8), black, shin, new Vector3(s * 0.0040, -0.0030, 0));
        low.rotation.z = s * 0.95;
        hip.add(shin);
        this.body.add(hip);
        this.legs.push({ hip, shin, side: s, row });
      }
    }
    this.body.position.y = 0.0075;
    this.root.add(this.body);
    this.root.scale.setScalar(size);
    this.root.traverse((part) => { part.frustumCulled = false; });
  }

  stand(at: Vector3, yaw: number): void { this.root.position.copy(at); this.facing = yaw; this.open = this.wants = this.beat = this.pace = this.tip = 0; }
  get place(): Vector3 { return this.root.position; }
  get way(): number { return this.facing; }

  /** On six legs, along some places. `up` says which way is up there. */
  *walks(points: readonly Vector3[], speed = 0.10): Script {
    const line = new CatmullRomCurve3([this.place.clone(), ...points.map((at) => at.clone())], false, 'centripetal');
    const total = line.getLength();
    let s = 0;
    while (s < total) {
      const dt = yield;
      this.pace = ease(this.pace, 1, 8, dt);
      s += speed * this.pace * dt;
      const u = clamp(s / total);
      const way = line.getTangentAt(u);
      this.root.position.copy(line.getPointAt(u));
      const goal = atan2(way.x, way.z);
      this.facing += (near(this.facing, goal) - this.facing) * (1 - Math.exp(-9 * dt));
      this.tip = ease(this.tip, -atan2(way.y, hypot(way.x, way.z)), 8, dt);
    }
    this.pace = 0;
  }

  /** First the red cases open, then the wings under them, and off it goes. */
  *flies(points: readonly Vector3[], seconds = 1.8, yaw?: number): Script {
    this.wants = 1;
    yield* wait(0.28);
    this.beat = 1;
    yield* wait(0.18);
    const line = new CatmullRomCurve3([this.place.clone(), ...points.map((at) => at.clone())], false, 'centripetal');
    const from = this.facing;
    yield* over(seconds, (t) => {
      const way = line.getTangentAt(t);
      this.root.position.copy(line.getPointAt(t)).add(new Vector3(0.012 * sin(t * 31), 0.010 * sin(t * 23), 0).multiplyScalar(sin(PI * t)));
      const goal = near(from, atan2(way.x, way.z));
      this.facing = mix(from, goal, clamp(t * 3));
      if (yaw !== undefined) this.facing = mix(this.facing, near(this.facing, yaw), curves.smooth(clamp(t * 4 - 3)));
      this.tip = -0.35 * sin(PI * t);
    });
    this.beat = 0;
    this.wants = 0;
    this.tip = 0;
    yield* wait(0.25);
  }
  /** Its cases open and shut again: shall I? */
  *thinks(): Script { this.wants = 0.45; yield* wait(0.35); this.wants = 0; yield* wait(0.25); }

  update(dt: number, time: number): void {
    this.open = ease(this.open, this.wants, 12, dt);
    this.phase += dt * PI * 2 * 5.5 * this.pace;
    this.root.quaternion.copy(turnOf(this.facing, this.tip));
    this.body.position.y = 0.0075 + 0.0006 * sin(time * 3) + 0.0008 * sin(this.phase * 2) * this.pace;
    for (const [i, hinge] of this.cases.entries()) { const s = i ? -1 : 1; hinge.quaternion.copy(turnOf(s * 0.75 * this.open, 0.62 * this.open, s * 0.50 * this.open)); }
    for (const [i, wing] of this.wings.entries()) {
      const s = i ? -1 : 1;
      wing.visible = this.open > 0.3;
      wing.quaternion.copy(turnOf(s * mix(1.35, 0.15, clamp(this.open * 1.4 - 0.4)), 0, s * (0.25 + this.beat * 0.85 * sin(floor(time * 60) * 2.2))));
    }
    for (const { hip, shin, side, row } of this.legs) {
      const c = this.phase + ((row + (side > 0 ? 1 : 0)) % 2) * PI;
      const fan = [0.75, 0.05, -0.75][row]! * -side;
      const up = max(0, cos(c)) * this.pace;
      const fold = this.beat * 0.5;
      hip.quaternion.copy(turnOf(fan - side * 0.32 * sin(c) * this.pace, 0, side * (0.20 + 0.40 * up - fold)));
      shin.quaternion.copy(q.setFromAxisAngle(Z, side * (-0.50 - 0.25 * up - fold)));
    }
    for (const [i, feeler] of this.feelers.entries()) feeler.quaternion.copy(turnOf(0.25 * sin(time * 2.3 + i * 2), 0.25 * sin(time * 3.1 + i), 0));
  }
}
