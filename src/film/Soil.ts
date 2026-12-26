import { BufferAttribute, BufferGeometry, DynamicDrawUsage, Mesh, MeshStandardMaterial, RepeatWrapping, SRGBColorSpace, Vector2, type Texture } from 'three';
import { clamp } from '../core/spring';

const { abs, floor, max, min, PI, round, sign, sin, tan } = Math;

/** Earth from the building site, near enough to touch. Where it has just been moved it is darker, because it was damp inside. */
export function earthen(colour: Texture, normal: Texture): MeshStandardMaterial {
  colour.colorSpace = SRGBColorSpace;
  for (const map of [colour, normal]) { map.wrapS = map.wrapT = RepeatWrapping; map.anisotropy = 8; }
  return new MeshStandardMaterial({ name: 'earth', map: colour, normalMap: normal, normalScale: new Vector2(1.25, 1.25), roughness: 0.96, metalness: 0, vertexColors: true });
}

/** Lumps of every size. They are always the same at the same place. */
const lumps = (x: number, z: number): number =>
  0.5 * sin(x * 5.1 + 1.7 * sin(z * 3.3)) * sin(z * 4.3 + 1.1 * sin(x * 2.7 + 2)) + 0.32 * sin(x * 11.3 + 2.1 * sin(z * 7.9 + 1)) * sin(z * 12.7 + sin(x * 9.1)) + 0.22 * sin(x * 26.9 + 3 * sin(z * 15.1)) * sin(z * 23.3 + 2 * sin(x * 17.7));

export interface Bed {
  /** Metres from side to side, and from the back to the front, and how far apart its points are. */
  readonly wide: number;
  readonly deep: number;
  readonly step: number;
  /** What it lies on, and how high it is to begin with. */
  readonly low: (x: number, z: number) => number;
  readonly high: (x: number, z: number) => number;
  /** Where there can never be any of it: outside of what holds it. */
  readonly out?: (x: number, z: number) => boolean;
  /** How large its lumps are. */
  readonly rough: number;
  /** Whether it can run out over its front edge. */
  readonly open?: boolean;
  /** How far it hides under what it lies on where there is none of it, and how easily it runs. */
  readonly hides?: number;
  readonly runs?: number;
  /** Metres of the picture that repeats. */
  readonly tile?: number;
}

/**
 * A heap of loose earth. Nowhere is it steeper than earth can be: whatever is too steep slides down, and none of it is ever lost. When what it lies
 * on is tipped, it holds for a while, and then all of it goes.
 */
export class Soil {
  readonly mesh: Mesh<BufferGeometry, MeshStandardMaterial>;
  readonly high: Float32Array;
  private readonly low: Float32Array;
  private readonly lump: Float32Array;
  private readonly damp: Float32Array;
  private readonly across: number;
  private readonly along: number;
  private readonly at: Float32Array;
  private readonly facing: Float32Array;
  private readonly shade: Float32Array;
  /** All of its triangles, and those that are drawn: where there is no earth, there is nothing to be seen of it. */
  private readonly all: readonly number[] = [];
  private readonly shown: BufferAttribute | null = null;
  /** How far what it lies on is tipped forwards, in radians. */
  tilt = 0;
  /** How steep it can be, in radians. */
  steep = 0.63;
  /** How fast all of it slides forwards together, in metres every second. */
  private slips = 0;
  /** Seconds until it is quite at rest. */
  private awake = 1;

  constructor(readonly bed: Bed, material: MeshStandardMaterial) {
    const { wide, deep, step, low, high, rough, tile = 1.7 } = bed;
    this.across = round(wide / step) + 1;
    this.along = round(deep / step) + 1;
    const [n, m] = [this.across, this.along];
    const many = n * m;
    [this.high, this.low, this.lump, this.damp] = [new Float32Array(many), new Float32Array(many), new Float32Array(many), new Float32Array(many)];
    [this.at, this.facing, this.shade] = [new Float32Array(many * 3), new Float32Array(many * 3), new Float32Array(many * 3)];
    const picture = new Float32Array(many * 2);
    for (let j = 0; j < m; j += 1) for (let i = 0; i < n; i += 1) {
      const k = j * n + i;
      const [x, z] = [this.x(i), this.z(j)];
      this.low[k] = low(x, z);
      this.high[k] = max(this.low[k] as number, high(x, z));
      this.lump[k] = lumps(x + 3.7, z + 1.9) * rough;
      this.damp[k] = 0.12;
      picture.set([x / tile, -z / tile], k * 2);
      this.at.set([x, 0, z], k * 3);
    }
    const faces: number[] = [];
    for (let j = 0; j < m - 1; j += 1) for (let i = 0; i < n - 1; i += 1) {
      const a = j * n + i;
      if (bed.out && [[0, 0], [1, 0], [0, 1], [1, 1]].some(([p = 0, q = 0]) => bed.out?.(this.x(i + p), this.z(j + q)))) continue;
      // Cut the other way every other time, so that no direction is favoured.
      if ((i + j) % 2) faces.push(a, a + n, a + 1, a + 1, a + n, a + n + 1);
      else faces.push(a, a + n, a + n + 1, a, a + n + 1, a + 1);
    }
    const geometry = new BufferGeometry();
    for (const [name, list, each] of [['position', this.at, 3], ['normal', this.facing, 3], ['color', this.shade, 3], ['uv', picture, 2]] as const) geometry.setAttribute(name, new BufferAttribute(list, each).setUsage(DynamicDrawUsage));
    geometry.setIndex(faces);
    if (bed.out) [this.all, this.shown] = [faces, new BufferAttribute(new Uint16Array(faces), 1).setUsage(DynamicDrawUsage)];
    if (this.shown) geometry.setIndex(this.shown);
    this.mesh = new Mesh(geometry, material);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    this.show();
  }

  private x(i: number): number { return (i - (this.across - 1) / 2) * this.bed.step; }
  private z(j: number): number { return (j - (this.along - 1) / 2) * this.bed.step; }

  /** All there is of it, in cubic metres. */
  get much(): number {
    let sum = 0;
    for (let k = 0; k < this.high.length; k += 1) sum += (this.high[k] as number) - (this.low[k] as number);
    return sum * this.bed.step ** 2;
  }

  /** How high it is at a place, or nothing if that is not on it. */
  height(x: number, z: number): number | null {
    const [i, j] = [round(x / this.bed.step + (this.across - 1) / 2), round(z / this.bed.step + (this.along - 1) / 2)];
    return i < 0 || j < 0 || i >= this.across || j >= this.along ? null : (this.high[j * this.across + i] as number);
  }

  /** Everything within reach of a place. `run` is told how near it is, from 0 to 1. */
  private around(x: number, z: number, wide: number, deep: number, run: (k: number, near: number) => void): void {
    const { across: n, along: m, bed: { step } } = this;
    const [ci, cj] = [x / step + (n - 1) / 2, z / step + (m - 1) / 2];
    for (let j = max(0, floor(cj - deep / step)); j <= min(m - 1, cj + deep / step + 1); j += 1) for (let i = max(0, floor(ci - wide / step)); i <= min(n - 1, ci + wide / step + 1); i += 1) {
      const far = (((i - ci) * step) / wide) ** 2 + (((j - cj) * step) / deep) ** 2;
      if (far < 1) run(j * n + i, 1 - far);
    }
  }

  /** Something falls on it: cubic metres of earth. */
  pour(x: number, z: number, much: number, wide: number, deep = wide): void {
    let sum = 0;
    this.around(x, z, wide, deep, (_, near) => (sum += near));
    if (!sum) return;
    this.around(x, z, wide, deep, (k, near) => {
      const more = (much * near) / sum / this.bed.step ** 2;
      this.high[k] = (this.high[k] as number) + more;
      this.damp[k] = min(1, (this.damp[k] as number) + more * 14);
    });
    this.awake = 1.5;
  }

  /** A blade goes through it: whatever is above `down(x, z)` at that place is taken away. Says how much that was. */
  cut(x: number, z: number, wide: number, deep: number, down: (x: number, z: number) => number): number {
    let sum = 0;
    this.around(x, z, wide, deep, (k) => {
      const [i, j] = [k % this.across, floor(k / this.across)];
      const goal = max(this.low[k] as number, down(this.x(i), this.z(j)));
      const was = this.high[k] as number;
      if (was <= goal) return;
      sum += was - goal;
      this.high[k] = goal;
      this.damp[k] = min(1, (this.damp[k] as number) + (was - goal) * 9);
    });
    if (sum) this.awake = 1.5;
    return sum * this.bed.step ** 2;
  }

  /** Lets go of a share of everything, evenly: this is how a load settles. */
  sink(share: number): void {
    for (let k = 0; k < this.high.length; k += 1) this.high[k] = (this.low[k] as number) + ((this.high[k] as number) - (this.low[k] as number)) * (1 - share);
    this.awake = max(this.awake, 0.1);
  }

  /** Earth slides. Tells how much ran out over the front edge, and where that was from side to side. */
  update(dt: number, out?: (x: number, much: number) => void): void {
    if (this.awake <= 0 && abs(this.tilt) < 0.02) return;
    this.awake -= dt;
    const { across: n, along: m, high, low, damp, bed: { step, open = false } } = this;
    const most = (angle: number): number => (angle > 1.35 ? 9 : step * tan(angle));
    const [side, ahead, back] = [most(this.steep), most(this.steep - this.tilt), most(this.steep + this.tilt)];
    const rounds = max(1, min(4, round(dt * 130))) * (this.bed.runs ?? 1) * (this.tilt > 0.4 ? 2 : 1);
    let moved = 0;
    for (let round_ = 0; round_ < rounds; round_ += 1) {
      const slide = (from: number, to: number, limit: number): void => {
        const over = (high[from] as number) - (high[to] as number) - limit;
        if (over <= 0.0004) return;
        const much = min(over * 0.24, (high[from] as number) - (low[from] as number), 0.07);
        if (much <= 0) return;
        high[from] = (high[from] as number) - much;
        high[to] = (high[to] as number) + much;
        damp[to] = min(1, (damp[to] as number) + much * 5);
        moved += much;
      };
      for (let j = 0; j < m; j += 1) for (let i = 0; i < n; i += 1) {
        const k = j * n + i;
        if (i + 1 < n) { slide(k, k + 1, side); slide(k + 1, k, side); }
        if (j + 1 < m) { slide(k, k + n, ahead); slide(k + n, k, back); }
        else if (open && this.tilt > this.steep * 0.7) {
          const much = min(((high[k] as number) - (low[k] as number)) * 0.5, 0.06);
          if (much > 0.0005) { high[k] = (high[k] as number) - much; moved += much; out?.(this.x(i), much * step ** 2); }
        }
      }
    }
    if (open) moved += this.slip(dt, out);
    if (moved > 0.004) this.awake = max(this.awake, 0.4);
    for (let k = 0; k < damp.length; k += 1) damp[k] = max(0.1, (damp[k] as number) - dt * 0.012);
    this.show();
  }

  /** What it lies on is tipped so far that it lets go of it. All of it comes at once, faster and faster, and leaves over the front edge. */
  private slip(dt: number, out?: (x: number, much: number) => void): number {
    const { across: n, along: m, high, low, damp, bed: { step } } = this;
    this.slips = this.tilt < this.steep ? 0 : clamp(this.slips + 9.81 * (sin(this.tilt) - 0.72 * Math.cos(this.tilt)) * 0.55 * dt, 0, 2.4);
    if (!this.slips) return 0;
    const times = Math.ceil((this.slips * dt) / step / 0.8);
    const share = (this.slips * dt) / step / times;
    let moved = 0;
    for (let round_ = 0; round_ < times; round_ += 1) for (let j = m - 1; j >= 0; j -= 1) for (let i = 0; i < n; i += 1) {
      const k = j * n + i;
      const much = ((high[k] as number) - (low[k] as number)) * share;
      if (much < 1e-5) continue;
      high[k] = (high[k] as number) - much;
      moved += much;
      if (j === m - 1) { out?.(this.x(i), much * step ** 2); continue; }
      // It cannot climb the walls. There it turns towards the middle.
      const to = k + n + ((low[k + n] as number) > (low[k] as number) + 0.10 ? sign((n - 1) / 2 - i) : 0);
      high[to] = (high[to] as number) + much;
      damp[to] = min(1, (damp[to] as number) + much);
    }
    return moved;
  }

  private show(): void {
    const { across: n, along: m, high, low, lump, at, facing, shade, damp, bed: { step, hides = 0.03 } } = this;
    for (let k = 0; k < high.length; k += 1) {
      const thick = (high[k] as number) - (low[k] as number);
      // Where there is none of it, it hides under whatever it lies on.
      at[k * 3 + 1] = thick < 0.004 ? (low[k] as number) - hides : (high[k] as number) + (lump[k] as number) * clamp(thick / 0.12);
    }
    for (let j = 0; j < m; j += 1) for (let i = 0; i < n; i += 1) {
      const k = j * n + i;
      const y = (a: number, b: number): number => at[(min(m - 1, max(0, j + b)) * n + min(n - 1, max(0, i + a))) * 3 + 1] as number;
      const [dx, dz] = [(y(-1, 0) - y(1, 0)) / (2 * step), (y(0, -1) - y(0, 1)) / (2 * step)];
      const long = 1 / Math.sqrt(dx * dx + dz * dz + 1);
      facing[k * 3] = dx * long;
      facing[k * 3 + 1] = long;
      facing[k * 3 + 2] = dz * long;
      // The hollows between the lumps are darker, and so is whatever is damp.
      const dark = (1 - 0.38 * (damp[k] as number)) * (0.94 + clamp((lump[k] as number) / max(0.001, this.bed.rough), -1, 1) * 0.16);
      shade[k * 3] = dark;
      shade[k * 3 + 1] = dark * (1 - 0.05 * (damp[k] as number));
      shade[k * 3 + 2] = dark * (1 - 0.12 * (damp[k] as number));
    }
    if (this.shown) {
      let many = 0;
      const { all, shown } = this;
      const thick = (k: number): boolean => (high[k] as number) - (low[k] as number) >= 0.004;
      for (let f = 0; f < all.length; f += 3) {
        const [a, b, c] = [all[f] as number, all[f + 1] as number, all[f + 2] as number];
        if (thick(a) || thick(b) || thick(c)) { shown.setXYZ(many, a, b, c); many += 3; }
      }
      shown.needsUpdate = true;
      this.mesh.geometry.setDrawRange(0, many);
    }
    for (const name of ['position', 'normal', 'color']) (this.mesh.geometry.getAttribute(name) as BufferAttribute).needsUpdate = true;
  }
}

/** The steepest that a heap of a height and a width can be is a cone with a round top. */
export const cone = (tall: number, wide: number, long = wide) => (x: number, z: number): number => {
  const far = Math.hypot(x / wide, z / long) * (1 + 0.10 * sin(Math.atan2(z, x) * 3 + 1) + 0.05 * sin(Math.atan2(z, x) * 5));
  return tall * (1 - Math.sqrt(far * far + 0.012) + 0.05) + (far > 0.9 ? -0.35 * (far - 0.9) : 0) * tall * (PI / 3);
};
