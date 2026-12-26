import { BufferAttribute, BufferGeometry, DynamicDrawUsage, Mesh, Vector3, type MeshStandardMaterial } from 'three';
import { clamp, smoothstep } from '../core/spring';

const { abs, cos, max, min, PI, random, sign, sin, sqrt } = Math;
const G = 9.81;
const [ROWS, ROUND, LONG] = [44, 26, 1.1];

/** What came over the edge at one moment. */
interface Slice {
  readonly at: Vector3;
  readonly across: Vector3;
  readonly speed: Vector3;
  /** Metres from side to side, and square metres every second for each of them. */
  wide: number;
  much: number;
  /** How thick it is at least, in metres, when a lot of it comes. */
  deep: number;
  age: number;
  readonly seed: number;
}

/** Loose earth that comes over an edge all together. It falls as everything falls: the lower it is, the faster it goes, and the thinner it gets. */
export class Fall {
  readonly mesh: Mesh<BufferGeometry, MeshStandardMaterial>;
  private readonly at = new Float32Array(ROWS * ROUND * 3);
  private readonly shade = new Float32Array(ROWS * ROUND * 4);
  private readonly uv = new Float32Array(ROWS * ROUND * 2);
  private slices: Slice[] = [];
  private gone = 0;

  constructor(earth: MeshStandardMaterial) {
    const own = earth.clone();
    own.vertexColors = true;
    own.transparent = false;
    // It is torn at its edges, where it is thin.
    own.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n  if (vColor.a * (0.35 + 7.0 * dot(sampledDiffuseColor.rgb, vec3(0.3333))) < 0.42) discard;');
    };
    own.customProgramCacheKey = () => 'fall';
    const faces: number[] = [];
    for (let j = 0; j < ROWS - 1; j += 1) for (let i = 0; i < ROUND; i += 1) { const [a, b] = [j * ROUND + i, j * ROUND + ((i + 1) % ROUND)]; faces.push(a, a + ROUND, b, b, a + ROUND, b + ROUND); }
    const shape = new BufferGeometry();
    for (const [name, list, each] of [['position', this.at, 3], ['normal', new Float32Array(ROWS * ROUND * 3), 3], ['color', this.shade, 4], ['uv', this.uv, 2]] as const) shape.setAttribute(name, new BufferAttribute(list, each).setUsage(DynamicDrawUsage));
    shape.setIndex(faces);
    this.mesh = new Mesh(shape, own);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
  }

  /** What comes over the edge in this moment: cubic metres, where its middle is, which way the edge goes, and how fast it leaves. */
  pour(much: number, at: Vector3, across: Vector3, speed: Vector3, wide: number, dt: number, deep = 0): void {
    const flow = much / max(dt, 1e-3) / wide;
    if (flow < 0.004 && !this.slices.length) return;
    const last = this.slices[0];
    // It does not begin and end from one picture to the next.
    const eased = last && last.age < 0.12 ? last.much + (flow - last.much) * min(1, dt * 14) : flow * 0.3;
    this.slices.unshift({ at: at.clone(), across: across.clone(), speed: speed.clone(), wide, much: eased, deep, age: 0, seed: random() });
  }

  update(dt: number, down: number): void {
    this.gone += dt;
    for (const s of this.slices) s.age += dt;
    this.slices = this.slices.filter((s, i) => i < ROWS && s.age < LONG);
    this.mesh.visible = this.slices.length > 1;
    if (!this.mesh.visible) return;
    const p = new Vector3();
    const ahead = new Vector3();
    for (let j = 0; j < ROWS; j += 1) {
      const s = this.slices[min(j, this.slices.length - 1)] as Slice;
      const fast = sqrt(s.speed.x ** 2 + s.speed.z ** 2 + (s.speed.y - G * s.age) ** 2);
      p.copy(s.at).addScaledVector(s.speed, s.age);
      p.y -= (G * s.age * s.age) / 2;
      ahead.set(-s.across.z, 0, s.across.x);
      if (ahead.dot(s.speed) < 0) ahead.negate();
      const thick = max(s.much / max(0.7, fast), s.deep * sqrt(clamp(s.much / 0.45)) * (1 - 0.4 * (s.age / LONG)));
      const left = p.y > down ? 1 : 0;
      p.y = max(p.y, down);
      // What left at the same time stays together, so its lumps belong to the moment when it left.
      const born = this.gone - s.age;
      const wide = s.wide * (0.62 + 0.38 * clamp(thick / 0.05)) * (1 + 0.10 * s.age);
      for (let i = 0; i < ROUND; i += 1) {
        const a = (i / ROUND) * PI * 2;
        const [x, z] = [sign(cos(a)) * abs(cos(a)) ** 0.7, sign(sin(a)) * abs(sin(a)) ** 0.8];
        const lump = 0.45 * sin(x * 5 + born * 13) * sin(born * 31 + x * 3) + 0.40 * sin(x * 13 - born * 23 + z * 2) * sin(born * 63 + x * 7 + z * 2) + 0.30 * sin(x * 27 + born * 41 + z * 5) * sin(born * 97 - x * 11);
        const deep = z * (thick * 0.5 + 0.015) + z * lump * min(0.11, 0.02 + thick * 0.35);
        const side = x * wide * 0.5 * (1 + lump * 0.05);
        const k = j * ROUND + i;
        this.at[k * 3] = p.x + s.across.x * side + ahead.x * deep;
        this.at[k * 3 + 1] = p.y + (lump * 0.06 + 0.10 * sin(x * 4 + born * 9) * sin(z * 3 + born * 5)) * left;
        this.at[k * 3 + 2] = p.z + s.across.z * side + ahead.z * deep;
        this.uv[k * 2] = side * 0.6 + z * thick * 0.5;
        this.uv[k * 2 + 1] = born * 2.3 + 0.12 * lump;
        const dark = 0.60 + 0.16 * lump;
        const solid = left * smoothstep(0.004, 0.045, thick) * smoothstep(0.01, 0.20, s.much) * (1 - 0.55 * abs(x) ** 6) * (1 - smoothstep(0.5, 1, s.age / LONG) * 0.5) + lump * 0.30 * left;
        this.shade.set([dark, dark * 0.95, dark * 0.88, j >= this.slices.length - 1 ? 0 : solid], k * 4);
      }
    }
    const { geometry } = this.mesh;
    for (const name of ['position', 'color', 'uv']) (geometry.getAttribute(name) as BufferAttribute).needsUpdate = true;
    geometry.computeVertexNormals();
  }

  /** Nothing is falling any more. */
  clear(): void {
    this.slices = [];
    this.mesh.visible = false;
  }
}
