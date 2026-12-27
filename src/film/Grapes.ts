import { CatmullRomCurve3, Color, DataTexture, Group, InstancedBufferAttribute, InstancedMesh, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, Quaternion, RepeatWrapping, SphereGeometry, TubeGeometry, Vector3 } from 'three';
import { clamp, pull, still, type Spring } from '../core/spring';
import { tame } from './look';

const { cos, max, PI, sin, sqrt } = Math;

/** Numbers that only look as if they were thrown: the same bunch hangs there every time. */
export function dice(seed: number): () => number {
  let s = seed;
  return () => (s = (s * 48271) % 2147483647) / 2147483647;
}

/** The dust on a ripe grape: thin and uneven, and rubbed off here and there. */
function dust(): DataTexture {
  const size = 128;
  const next = dice(91);
  const data = new Uint8Array(size * size * 4);
  const waves = Array.from({ length: 26 }, (_, i) => ({ a: Math.round((next() - 0.5) * (4 + i * 0.9)), b: Math.round((next() - 0.5) * (4 + i * 0.9)), c: next() * PI * 2, d: 1 / (1 + i * 0.13) }));
  for (let y = 0; y < size; y += 1) for (let x = 0; x < size; x += 1) {
    let v = 0;
    for (const { a, b, c, d } of waves) v += sin(((a * x + b * y) / size) * PI * 2 + c) * d;
    const much = clamp(0.5 + v * 0.13);
    // Colour, and how rough it is.
    data.set([much * 255, much * 255, much * 255, 255], (y * size + x) * 4);
  }
  const t = new DataTexture(data, size, size);
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
}

/** Skin like a plum, dusty, and juice behind it that glows when the sun is on the other side. */
function juicy(): MeshPhysicalMaterial {
  const material = Object.assign(new MeshPhysicalMaterial(), { name: 'grape', roughness: 0.30, metalness: 0, specularIntensity: 1, clearcoat: 0.35, clearcoatRoughness: 0.18 });
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uDust = { value: dust() };
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vOwn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOwn = uv + vec2(float(gl_InstanceID) * 0.37, float(gl_InstanceID) * 0.61);');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform sampler2D uDust; varying vec2 vOwn;')
      .replace('#include <color_fragment>', '#include <color_fragment>\nfloat dusty = smoothstep(0.10, 0.95, texture2D(uDust, vOwn).r) * 0.55 + 0.04; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.105, 0.085, 0.20), dusty * 0.42);')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness + 0.30 * dusty;')
      .replace('#include <lights_fragment_end>', /* glsl */ `#include <lights_fragment_end>
        // Each has others beside it: of the sky it sees less than half.
        reflectedLight.indirectSpecular *= 0.42; reflectedLight.indirectDiffuse *= 0.62;
        #ifdef USE_CLEARCOAT
          clearcoatSpecularIndirect *= 0.42;
        #endif
        #if NUM_DIR_LIGHTS > 0
          // Light that has gone through the grape, and has become red on its way.
          float through = pow(clamp(0.5 - 0.5 * dot(normal, directionalLights[0].direction), 0.0, 1.0), 1.5) * pow(clamp(dot(-directionalLights[0].direction, geometryViewDir) * 0.5 + 0.5, 0.0, 1.0), 3.0);
          reflectedLight.directDiffuse += directionalLights[0].color * vec3(0.0056, 0.0006, 0.0020) * through * (1.0 - 0.6 * dusty);
        #endif`);
  };
  tame(material, 2.4);
  return material;
}

let skin: MeshPhysicalMaterial | null = null;
let ball: SphereGeometry | null = null;
/** One skin for all the grapes on a page. */
export const grape = (): { readonly shape: SphereGeometry; readonly material: MeshPhysicalMaterial } => ({ shape: (ball ??= new SphereGeometry(1, 22, 15)), material: (skin ??= juicy()) });
export const forget = (): void => { skin = null; ball = null; };
export const purple = (t: number): Color => new Color().setRGB(0.040 + 0.045 * t, 0.007 + 0.004 * t, 0.052 - 0.014 * t);

interface Berry { readonly at: Vector3; readonly size: number }
/** Each pushes the others away until it has its own room. The bunches in the picture grew by the same rule (studio/shots/vineyard.py). */
function grow(seed: number, many: number, long: number, thick: number): Berry[] {
  const next = dice(seed);
  const all = Array.from({ length: many }, (_, i) => {
    const t = ((i + next()) / many) ** 0.85;
    const a = i * 2.39996 + next() * 0.6;
    const wide = 0.066 * (thick / 0.0128) * sin(PI * clamp(0.30 + 0.62 * t)) ** 0.8 * (1 - 0.42 * t) * (i % 4 ? 1 : 0.35);
    return { at: new Vector3(cos(a) * wide, -0.035 - t * long, sin(a) * wide), size: thick * (0.86 + 0.26 * next()) };
  });
  const push = all.map(() => new Vector3());
  const gap = new Vector3();
  for (let k = 0; k < 90; k += 1) {
    for (const p of push) p.set(0, 0, 0);
    for (let i = 0; i < many; i += 1) for (let j = 0; j < i; j += 1) {
      const [a, b] = [all[i]!, all[j]!];
      const far = gap.copy(a.at).sub(b.at).length();
      const want = (a.size + b.size) * 0.965 - far;
      if (want <= 0) continue;
      gap.multiplyScalar((want / max(far, 1e-5)) * 0.32);
      push[i]!.add(gap);
      push[j]!.sub(gap);
    }
    all.forEach(({ at }, i) => { at.add(push[i]!); at.x *= 0.995; at.z *= 0.995; });
  }
  return all;
}

/** A bunch of grapes on its stalk. It swings when somebody touches what it hangs on, and every grape trembles a little by itself. */
export class Grapes {
  /** Where its stalk is held. */
  readonly root = new Group();
  private readonly body = new Group();
  private readonly berries: readonly Berry[];
  private readonly mesh: InstancedMesh;
  private readonly swing = { x: still(0) as Spring, z: still(0) as Spring };
  private readonly spin = { at: still(0) as Spring };
  private readonly gone = new Set<number>();
  private jolt = 0;
  readonly long: number;

  constructor(seed = 5, { many = 112, long = 0.26, thick = 0.0150 } = {}) {
    this.long = long + 0.06;
    this.berries = grow(seed, many, long, thick);
    const { shape, material } = grape();
    this.mesh = new InstancedMesh(shape, material, many);
    this.mesh.instanceColor = new InstancedBufferAttribute(new Float32Array(many * 3), 3);
    const next = dice(seed + 3);
    for (let i = 0; i < many; i += 1) this.mesh.setColorAt(i, purple(next()));
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    this.body.add(this.mesh);
    const green = tamed(new MeshStandardMaterial({ name: 'stalk', color: new Color(0.17, 0.20, 0.055), roughness: 0.7 }));
    const tube = (points: Vector3[], r: number): void => { const m = new Mesh(new TubeGeometry(new CatmullRomCurve3(points), 10, r, 6), green); m.castShadow = m.receiveShadow = true; this.body.add(m); };
    tube([new Vector3(0, 0.012, 0), new Vector3(0.004, -0.02, 0.002), new Vector3(-0.002, -0.05, 0), new Vector3(0, -0.035 - long * 0.9, 0)], 0.0030);
    // A little stalk for each of the upper ones.
    this.berries.slice(0, 26).forEach(({ at }) => tube([new Vector3(0, at.y + 0.022, 0), at.clone().multiply(new Vector3(0.5, 1, 0.5)).add(new Vector3(0, 0.014, 0)), at.clone()], 0.0011));
    this.root.add(this.body);
    this.place(0);
  }

  /** Something pushes it: to the right, and towards us. */
  nudge(x: number, z: number, twist = 0): void {
    this.swing.x = { at: this.swing.x.at, speed: this.swing.x.speed + x };
    this.swing.z = { at: this.swing.z.at, speed: this.swing.z.speed + z };
    this.spin.at = { at: this.spin.at.at, speed: this.spin.at.speed + twist };
    this.jolt = 1;
  }

  /** The middle of it. */
  get middle(): Vector3 { return this.body.localToWorld(new Vector3(0, -this.long * 0.5, 0)); }
  get tip(): Vector3 { return this.body.localToWorld(new Vector3(0, -this.long, 0)); }

  /** Somebody eats one of those at the bottom. Says where it was. */
  loses(): Vector3 | null {
    let [best, low] = [-1, 1];
    this.berries.forEach(({ at }, i) => { if (!this.gone.has(i) && at.y < low) [best, low] = [i, at.y]; });
    if (best < 0) return null;
    this.gone.add(best);
    this.place(0);
    return this.body.localToWorld(this.berries[best]!.at.clone());
  }
  whole(): void { this.gone.clear(); this.place(0); }

  private place(time: number): void {
    const m = new Matrix4();
    const turn = new Quaternion();
    const size = new Vector3();
    const at = new Vector3();
    this.berries.forEach((b, i) => {
      const k = this.jolt * 0.0022;
      at.copy(b.at).add(size.set(sin(time * 31 + i * 1.7) * k, sin(time * 37 + i * 2.3) * k, sin(time * 29 + i * 0.9) * k));
      turn.set(sin(i * 1.3), cos(i * 2.1), sin(i * 0.7), 1).normalize();
      const s = this.gone.has(i) ? 0 : b.size;
      this.mesh.setMatrixAt(i, m.compose(at, turn, size.set(s, s * (1.02 + 0.08 * ((i * 0.618) % 1)), s)));
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  update(dt: number, time: number): void {
    // As slow as something of that length swings: the square root of g / l.
    const rate = sqrt(9.81 / (this.long * 0.62));
    const wind = 0.010 * sin(time * 0.9) + 0.006 * sin(time * 1.7 + 1);
    this.swing.x = pull(this.swing.x, wind, rate, 0.045, dt);
    this.swing.z = pull(this.swing.z, wind * 0.5, rate, 0.045, dt);
    this.spin.at = pull(this.spin.at, 0.05 * sin(time * 0.5), 2.4, 0.08, dt);
    this.body.rotation.set(-clamp(this.swing.z.at, -1.1, 1.1), this.spin.at.at, clamp(this.swing.x.at, -1.1, 1.1));
    if (this.jolt > 0.01) { this.jolt = max(0, this.jolt - dt * 1.1); this.place(time); }
  }
}
const tamed = <T extends MeshStandardMaterial>(material: T): T => { tame(material, 2.0); return material; };
