import { Color, CylinderGeometry, DynamicDrawUsage, InstancedMesh, Matrix4, MeshStandardMaterial, Quaternion, SphereGeometry, Vector3 } from 'three';
import { tame } from './look';

const { max, min, sqrt } = Math;
/** Something round that is under the net: a head, a back, a knee. */
export interface Lump { readonly at: Vector3; readonly r: number }

/** A net of rope that has fallen on somebody. Every knot has a weight, every piece of rope has a length, and nothing goes through what is under it. A tooth can cut it. */
export class Net {
  readonly ropes: InstancedMesh;
  readonly knots: InstancedMesh;
  private readonly at: Float32Array;
  private readonly was: Float32Array;
  /** Two knots, and how long the rope between them is. A rope that is cut has no length. */
  private readonly lines: { readonly a: number; readonly b: number; readonly long: number; whole: boolean }[] = [];
  private readonly held = new Map<number, Vector3>();
  private lumps: readonly Lump[] = [];
  /** How still it lies. When nothing has moved for a while there is nothing to work out. */
  private calm = 0;

  constructor(readonly across = 15, readonly along = 13, readonly mesh = 0.155, private readonly thick = 0.0085) {
    const many = across * along;
    this.at = new Float32Array(many * 3);
    this.was = new Float32Array(many * 3);
    const add = (a: number, b: number): void => { this.lines.push({ a, b, long: mesh, whole: true }); };
    for (let j = 0; j < along; j += 1) for (let i = 0; i < across; i += 1) { const k = j * across + i; if (i + 1 < across) add(k, k + 1); if (j + 1 < along) add(k, k + across); }
    const rope = new MeshStandardMaterial({ color: new Color(0.40, 0.27, 0.14), roughness: 0.92 });
    tame(rope, 1.6);
    // Three strands, twisted round each other.
    rope.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vRope;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRope = uv;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vRope;').replace('#include <color_fragment>', '#include <color_fragment>\nfloat strand = 0.5 + 0.5 * cos(6.2832 * (vRope.x * 3.0 + vRope.y * 5.0)); diffuseColor.rgb *= mix(0.42, 1.22, pow(strand, 0.7));');
    };
    rope.customProgramCacheKey = () => 'rope';
    this.ropes = new InstancedMesh(new CylinderGeometry(1, 1, 1, 9, 1, true), rope, this.lines.length);
    this.knots = new InstancedMesh(new SphereGeometry(1, 10, 8), rope, many);
    for (const mesh_ of [this.ropes, this.knots]) { mesh_.instanceMatrix.setUsage(DynamicDrawUsage); mesh_.castShadow = mesh_.receiveShadow = true; mesh_.frustumCulled = false; }
  }

  private index(i: number, j: number): number { return min(this.along - 1, max(0, j)) * this.across + min(this.across - 1, max(0, i)); }
  /** Spread out in the air over a place, before it falls. */
  hang(over: Vector3, high = 1.5): void {
    for (let j = 0; j < this.along; j += 1) for (let i = 0; i < this.across; i += 1) {
      const k = this.index(i, j) * 3;
      this.at.set([over.x + (i - (this.across - 1) / 2) * this.mesh * 0.98, over.y + high + 0.02 * Math.sin(i * 1.7 + j), over.z + (j - (this.along - 1) / 2) * this.mesh * 0.98], k);
    }
    this.was.set(this.at);
    for (const line of this.lines) line.whole = true;
    this.held.clear();
    this.calm = 0;
  }
  under(lumps: readonly Lump[]): void { this.lumps = lumps; }
  knot(i: number, j: number): Vector3 { return new Vector3().fromArray(this.at, this.index(i, j) * 3); }
  /** The knot nearest to a place. */
  nearest(to: Vector3): number { let [best, far] = [0, 1e9]; const p = new Vector3(); for (let k = 0; k < this.across * this.along; k += 1) { const d = p.fromArray(this.at, k * 3).distanceToSquared(to); if (d < far) [best, far] = [k, d]; } return best; }
  where(k: number): Vector3 { return new Vector3().fromArray(this.at, k * 3); }
  /** Somebody pulls at a knot. */
  hold(k: number, at: Vector3 | null): void { if (at) this.held.set(k, at); else this.held.delete(k); this.wake(); }
  wake(): void { this.calm = 0; }
  /** Snap! All the ropes of a knot. */
  cut(k: number): void { for (const line of this.lines) if (line.a === k || line.b === k) line.whole = false; this.wake(); }
  /** Two halves: the row of knots that is cut is gone. */
  split(i: number, upto: number): void { for (const line of this.lines) { const [a, b] = [line.a % this.across, line.b % this.across]; if (a === i && b === i + 1 && Math.floor(line.a / this.across) <= upto) line.whole = false; } this.wake(); }
  mend(): void { for (const line of this.lines) line.whole = true; }
  /** Everybody pulls at once: the whole of it moves that way. */
  push(by: Vector3): void { for (let k = 0; k < this.at.length; k += 3) { this.was[k]! -= by.x; this.was[k + 1]! -= by.y; this.was[k + 2]! -= by.z; } this.wake(); }

  private step(dt: number): number {
    const { at, was, lines, held, lumps } = this;
    const n = at.length;
    let moved = 0;
    const g = 9.81 * dt * dt;
    for (let k = 0; k < n; k += 3) {
      const wet = at[k + 1]! < 0.016 ? 0.55 : 0.985;
      for (let c = 0; c < 3; c += 1) { const now = at[k + c]!; const v = (now - was[k + c]!) * wet; was[k + c] = now; at[k + c] = now + v - (c === 1 ? g : 0); moved = max(moved, Math.abs(v)); }
    }
    for (let round = 0; round < 7; round += 1) {
      for (const { a, b, long, whole } of lines) {
        if (!whole) continue;
        const [i, j] = [a * 3, b * 3];
        const [x, y, z] = [at[j]! - at[i]!, at[j + 1]! - at[i + 1]!, at[j + 2]! - at[i + 2]!];
        const d = sqrt(x * x + y * y + z * z) || 1e-6;
        // A rope pulls, but it does not push.
        if (d <= long) continue;
        const s = (d - long) / d / 2;
        at[i]! += x * s; at[i + 1]! += y * s; at[i + 2]! += z * s;
        at[j]! -= x * s; at[j + 1]! -= y * s; at[j + 2]! -= z * s;
      }
      for (let k = 0; k < n; k += 3) {
        for (const { at: c, r } of lumps) {
          const [x, y, z] = [at[k]! - c.x, at[k + 1]! - c.y, at[k + 2]! - c.z];
          const d2 = x * x + y * y + z * z;
          if (d2 >= r * r) continue;
          const d = sqrt(d2) || 1e-6;
          const s = r / d;
          at[k] = c.x + x * s; at[k + 1] = c.y + y * s; at[k + 2] = c.z + z * s;
          // Fur holds it.
          for (let q = 0; q < 3; q += 1) was[k + q]! += (at[k + q]! - was[k + q]!) * 0.5;
        }
        if (at[k + 1]! < 0.010) at[k + 1] = 0.010;
      }
      for (const [k, to] of held) at.set([to.x, to.y, to.z], k * 3);
    }
    return moved;
  }

  update(dt: number): void {
    if (this.calm < 1.2) {
      const steps = min(4, max(1, Math.round(dt * 120)));
      let moved = 0;
      for (let i = 0; i < steps; i += 1) moved = this.step(1 / 120);
      this.calm = moved > 0.0006 || this.held.size ? 0 : this.calm + dt;
    }
    const [m, q, a, b, way, size] = [M, Q, A_, B_, W, S_];
    this.lines.forEach(({ a: i, b: j, whole }, k) => {
      a.fromArray(this.at, i * 3); b.fromArray(this.at, j * 3);
      way.copy(b).sub(a);
      const long = way.length();
      if (whole) q.setFromUnitVectors(UP, way.divideScalar(long || 1)); 
      this.ropes.setMatrixAt(k, m.compose(a.lerp(b, 0.5), q, whole ? size.set(this.thick, long, this.thick) : size.setScalar(0)));
    });
    q.identity();
    for (let k = 0; k < this.across * this.along; k += 1) this.knots.setMatrixAt(k, m.compose(a.fromArray(this.at, k * 3), q, size.setScalar(this.thick * 1.75)));
    this.ropes.instanceMatrix.needsUpdate = this.knots.instanceMatrix.needsUpdate = true;
  }
}
const [M, Q, A_, B_, W, S_] = [new Matrix4(), new Quaternion(), new Vector3(), new Vector3(), new Vector3(), new Vector3()];
const UP = new Vector3(0, 1, 0);
