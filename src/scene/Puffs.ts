import {
  BufferAttribute,
  Color,
  DataTexture,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  Quaternion,
  RGFormat,
  SkinnedMesh,
  UnsignedByteType,
  Vector3,
  type BufferGeometry,
  type IUniform,
  type Object3D,
} from 'three';
import table from '../data/surfaces.json';
import { drawing, toyUniforms, TO_LINEAR } from './matter';
import { allFaces, type Model } from './models';

/** The longest hair there can be, in model units. Cloud keeps the size of its puffs where fur keeps its length. */
const HAIR_MOST = 0.25;
/** Most puffs on one model. */
const MOST = 420;

/** Four soft tufts of mist, side by side in one picture. */
function makeTufts(): DataTexture {
  const tile = 128;
  const size = tile * 2;
  const data = new Uint8Array(size * size * 2);
  let seed = 11;
  const random = (): number => (seed = (seed * 48271) % 2147483647) / 2147483647;
  for (let n = 0; n < 4; n += 1) {
    const layers = ([[4, 0.5], [9, 0.28], [19, 0.15], [37, 0.07]] as const).map(([cells, power]) => ({ cells, power, grid: Float32Array.from({ length: (cells + 1) ** 2 }, random) }));
    for (let y = 0; y < tile; y += 1)
      for (let x = 0; x < tile; x += 1) {
        const [u, v] = [(x + 0.5) / tile, (y + 0.5) / tile];
        const noise = layers.reduce((sum, { cells, power, grid }) => {
          const [i, j] = [Math.floor(u * cells), Math.floor(v * cells)];
          const [a, b] = [u * cells - i, v * cells - j].map((t) => t * t * (3 - 2 * t)) as [number, number];
          const at = (p: number, q: number): number => grid[q * (cells + 1) + p] ?? 0;
          return sum + power * ((at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b);
        }, 0);
        const far = Math.hypot(u - 0.5, v - 0.5) * 2;
        const thick = Math.max(0, Math.min(1, (1 - far) * 2.1 + (noise - 0.5) * 1.9 - 0.12)) * Math.max(0, Math.min(1, (1 - far) * 6));
        const k = ((y + (n >> 1) * tile) * size + x + (n & 1) * tile) * 2;
        data[k] = Math.round(255 * thick * thick * (3 - 2 * thick));
        data[k + 1] = Math.round(255 * noise);
      }
  }
  const texture = new DataTexture(data, size, size, RGFormat, UnsignedByteType);
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

interface Puffs {
  readonly count: number;
  readonly root: Float32Array;
  readonly up: Float32Array;
  readonly coat: Float32Array;
  readonly joint: Float32Array;
  readonly weight: Float32Array;
  /** How brightly each puff burns. Mist does not. */
  readonly fire: Float32Array;
}

/** Finds where mist should hang on a model: all over anything made of vapour. */
function gather(source: BufferGeometry): Puffs | null {
  const list = (name: string, size: number): Float32Array | null => {
    const from = source.getAttribute(name);
    if (!from) return null;
    return Float32Array.from({ length: from.count * size }, (_, i) => from.getComponent(Math.floor(i / size), i % size));
  };
  const index = allFaces(source);
  const kind = source.getAttribute('_kind');
  if (!index || !kind) return null;
  const misty = (i: number): boolean => table[Math.round(kind.getX(i)) % 64]?.name === 'vapour';
  let any = false;
  for (let i = 0; i < kind.count && !any; i += 7) any = misty(i);
  if (!any) return null;
  const [at, facing, hair, base, joints, weights] = [list('position', 3), list('normal', 3), list('_hair', 4), list('_base', 4), list('skinIndex', 4), list('skinWeight', 4)];
  const surf = source.getAttribute('_surf');
  if (!at || !facing || !hair || !base) return null;

  const count = index.count / 3;
  const upTo = new Float32Array(count);
  let total = 0;
  for (let t = 0; t < count; t += 1) {
    const [a, b, c] = [index.getX(t * 3), index.getX(t * 3 + 1), index.getX(t * 3 + 2)];
    const size = (hair[a * 4 + 3] ?? 0) * HAIR_MOST;
    if (size > 0.004 && misty(a)) {
      const p = (i: number, j: number): number => at[i * 3 + j] ?? 0;
      const [ux, uy, uz, vx, vy, vz] = [p(b, 0) - p(a, 0), p(b, 1) - p(a, 1), p(b, 2) - p(a, 2), p(c, 0) - p(a, 0), p(c, 1) - p(a, 1), p(c, 2) - p(a, 2)];
      total += (Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2) / Math.max(size * size, 0.0004);
    }
    upTo[t] = total;
  }
  const wanted = Math.min(MOST, Math.round(total * 3.4));
  if (wanted < 6) return null;
  let seed = index.count + 3;
  const random = (): number => (seed = (seed * 48271) % 2147483647) / 2147483647;
  const puffs: Puffs = { count: wanted, root: new Float32Array(wanted * 3), up: new Float32Array(wanted * 4), coat: new Float32Array(wanted * 4), joint: new Float32Array(wanted * 4), weight: new Float32Array(wanted * 4), fire: new Float32Array(wanted) };
  let t = 0;
  for (let k = 0; k < wanted; k += 1) {
    const mark = ((k + random()) / wanted) * total;
    while (t < count - 1 && (upTo[t] ?? 0) < mark) t += 1;
    const i = index.getX(t * 3 + Math.floor(random() * 3));
    for (let j = 0; j < 3; j += 1) {
      puffs.root[k * 3 + j] = at[i * 3 + j] ?? 0;
      puffs.up[k * 4 + j] = facing[i * 3 + j] ?? 0;
      puffs.coat[k * 4 + j] = base[i * 4 + j] ?? 1;
    }
    puffs.up[k * 4 + 3] = random();
    puffs.fire[k] = (surf?.getZ(i) ?? 0) > 0.5 ? 1 : 0;
    puffs.coat[k * 4 + 3] = (hair[i * 4 + 3] ?? 0) * HAIR_MOST * (0.75 + 0.5 * random());
    for (let j = 0; j < 4; j += 1) {
      puffs.joint[k * 4 + j] = joints?.[i * 4 + j] ?? 0;
      puffs.weight[k * 4 + j] = weights?.[i * 4 + j] ?? (j ? 0 : 1);
    }
  }
  return puffs;
}

function shapeOf(puffs: Puffs, drift: Float32Array | null): InstancedBufferGeometry {
  const geometry = new InstancedBufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
  geometry.setAttribute('normal', new BufferAttribute(new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]), 3));
  geometry.setIndex([0, 1, 2, 0, 2, 3]);
  geometry.setAttribute('aRoot', new InstancedBufferAttribute(puffs.root, 3));
  geometry.setAttribute('aUp', new InstancedBufferAttribute(puffs.up, 4));
  geometry.setAttribute('aCoat', new InstancedBufferAttribute(puffs.coat, 4));
  geometry.setAttribute('aFire', new InstancedBufferAttribute(puffs.fire, 1));
  if (drift) geometry.setAttribute('aDrift', new InstancedBufferAttribute(drift, 3));
  else {
    geometry.setAttribute('skinIndex', new InstancedBufferAttribute(puffs.joint, 4));
    geometry.setAttribute('skinWeight', new InstancedBufferAttribute(puffs.weight, 4));
  }
  geometry.instanceCount = puffs.count;
  return geometry;
}

const still: IUniform<number> = { value: 1 };
let tufts: DataTexture | null = null;

/** Mist: soft scraps that always face the reader, each one lit as if it were round. */
function puffMaterial(planted: boolean, rise: IUniform<number>, fades = false): MeshStandardMaterial {
  const material = new MeshStandardMaterial({ transparent: true, depthWrite: false, roughness: 1, metalness: 0 });
  tufts ??= makeTufts();
  const picture = tufts;
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { uTime: toyUniforms.uTime, uTufts: { value: picture }, uRise: rise });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\nattribute vec3 aRoot;\nattribute vec4 aUp;\nattribute vec4 aCoat;\nattribute float aFire;\nvarying float vFire;\n${planted ? 'attribute vec3 aDrift;\nuniform float uRise;' : ''}\nuniform float uTime;\nvarying vec2 vCorner;\nvarying vec2 vTuft;\nvarying vec4 vMist;\n${fades ? 'attribute float aFade;' : ''}`)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normalize(aUp.xyz);')
      .replace('#include <begin_vertex>', planted
        ? 'vec3 transformed = aRoot;\ntransformed.y += sin(uTime * 0.7 + aDrift.y) * aDrift.z;'
        : 'vec3 transformed = aRoot;\nvec3 ahead = aRoot + objectNormal * 0.02;')
      .replace('#include <skinning_vertex>', planted ? '' : `#ifdef USE_SKINNING
          vec4 next = bindMatrix * vec4(ahead, 1.0);
          ahead = (bindMatrixInverse * (boneMatX * next * skinWeight.x + boneMatY * next * skinWeight.y + boneMatZ * next * skinWeight.z + boneMatW * next * skinWeight.w)).xyz;
        #endif
        #include <skinning_vertex>`)
      .replace('#include <project_vertex>', `vec4 mvPosition = modelViewMatrix * vec4(transformed, 1.0);
        float size = aCoat.w * ${planted ? 'smoothstep(0.0, 1.0, uRise * 2.6 - aDrift.x)' : 'length(modelMatrix[1].xyz) * min(3.0, distance(ahead, transformed) / 0.02)'};
        float turn = aUp.w * 6.283 + uTime * (aUp.w - 0.5) * 0.16;
        mat2 spin = mat2(cos(turn), sin(turn), -sin(turn), cos(turn));
        vCorner = spin * position.xy;
        vTuft = (position.xy * 0.98 * 0.5 + 0.5 + vec2(mod(floor(aUp.w * 4.0), 2.0), floor(aUp.w * 2.0))) * 0.5;
        // Flames climb, thin out and are gone, over and over again.
        float life = fract(uTime * (0.9 + 0.7 * aUp.w) + aUp.w * 7.0);
        vMist = vec4(aCoat.rgb, step(0.002, size) * mix(1.0, smoothstep(0.0, 0.16, life) * (1.0 - life) * 1.7, aFire));
        ${fades ? 'vMist.a *= aFade;' : ''}
        vFire = aFire;
        mvPosition.xyz += aFire * mat3(modelViewMatrix) * vec3(sin(uTime * 5.0 + aUp.w * 40.0) * 0.012, life * life * aCoat.w * 2.3, 0.0);
        size *= mix(1.0, 1.15 - 0.75 * life, aFire);
        mvPosition.xy += vCorner * size;
        mvPosition.z += size * 0.35;
        gl_Position = projectionMatrix * mvPosition;`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${TO_LINEAR}\nuniform sampler2D uTufts;\nvarying vec2 vCorner;\nvarying vec2 vTuft;\nvarying vec4 vMist;\nvarying float vFire;`)
      .replace('#include <color_fragment>', `vec2 tuft = texture2D(uTufts, vTuft).rg;
        diffuseColor.rgb = unpainted(vMist.rgb) * (0.9 + 0.2 * tuft.g);
        diffuseColor.a = tuft.r * mix(0.62, 0.42, vFire) * vMist.a;
        if (diffuseColor.a < 0.004) discard;`)
      .replace('#include <normal_fragment_begin>', `vec3 round_ = vec3(vCorner, sqrt(max(0.05, 1.0 - dot(vCorner, vCorner))));
        vec3 normal = normalize(normalize(vNormal) * 0.9 + round_ * 0.7 + normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz) * 0.35);
        vec3 nonPerturbedNormal = normal;`)
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
        // Light goes a long way into a cloud before it comes out again, so there is no hard line between day and night on it.
        void RE_Direct_Mist(const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight) {
          float round_ = saturate((dot(geometryNormal, directLight.direction) + 0.75) / 1.75);
          float ahead = pow(saturate(dot(-geometryViewDir, directLight.direction)), 6.0);
          reflectedLight.directDiffuse += directLight.color * material.diffuseColor * RECIPROCAL_PI * (round_ * round_ * 0.95 + ahead * 0.8);
        }
        #undef RE_Direct
        #define RE_Direct RE_Direct_Mist`)
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += vFire * diffuseColor.rgb * (2.6 + 5.0 * tuft.g * tuft.g * tuft.r);\ndiffuseColor.rgb *= 1.0 - vFire;')
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.directSpecular *= 0.0;\nreflectedLight.indirectSpecular *= 0.0;\nreflectedLight.indirectDiffuse *= 1.12;');
  };
  material.customProgramCacheKey = () => (fades ? 'mist-loose' : planted ? 'mist-many' : 'mist');
  return material;
}

const found = new WeakMap<Model, Puffs | null>();

function puffsOf(model: Model): Puffs | null {
  let puffs = found.get(model);
  if (puffs === undefined) {
    puffs = gather(model.mesh.geometry);
    found.set(model, puffs);
  }
  return puffs;
}

let paint: MeshStandardMaterial | null = null;

/** The mist of a model that has bones, if it has any. It moves with the same bones as the body under it. */
export function mistFor(model: Model, body: SkinnedMesh): SkinnedMesh | null {
  if (drawing.byHand) return null;
  const puffs = puffsOf(model);
  if (!puffs) return null;
  paint ??= puffMaterial(false, still);
  const mist = new SkinnedMesh(shapeOf(puffs, null), paint);
  mist.bind(body.skeleton, body.bindMatrix);
  mist.frustumCulled = false;
  mist.renderOrder = 3;
  model.mesh.geometry.addEventListener('dispose', () => mist.geometry.dispose());
  return mist;
}

export interface Hung {
  readonly matrix: Matrix4;
  readonly delay: number;
  readonly phase: number;
  /** How far it drifts up and down. */
  readonly bob: number;
}

/** The mist of a prop that is planted in several places at once. */
export function mistOver(model: Model, places: readonly Hung[], rise: IUniform<number>): Mesh | null {
  if (drawing.byHand) return null;
  const one = puffsOf(model);
  if (!one || !places.length) return null;
  const count = one.count * places.length;
  const all: Puffs = { count, root: new Float32Array(count * 3), up: new Float32Array(count * 4), coat: new Float32Array(count * 4), joint: new Float32Array(0), weight: new Float32Array(0), fire: new Float32Array(count) };
  const drift = new Float32Array(count * 3);
  const [p, n, scale, turn, spare] = [new Vector3(), new Vector3(), new Vector3(), new Quaternion(), new Vector3()];
  places.forEach(({ matrix, delay, phase, bob }, i) => {
    matrix.decompose(spare, turn, scale);
    for (let k = 0; k < one.count; k += 1) {
      const to = i * one.count + k;
      p.fromArray(one.root, k * 3).applyMatrix4(matrix).toArray(all.root, to * 3);
      n.fromArray(one.up, k * 4).applyQuaternion(turn).toArray(all.up, to * 4);
      all.up[to * 4 + 3] = ((one.up[k * 4 + 3] ?? 0) + i * 0.37) % 1;
      all.coat.set(one.coat.subarray(k * 4, k * 4 + 3), to * 4);
      all.coat[to * 4 + 3] = (one.coat[k * 4 + 3] ?? 0) * scale.y;
      drift.set([delay, phase, bob], to * 3);
      all.fire[to] = one.fire[k] ?? 0;
    }
  });
  const mist = new Mesh(shapeOf(all, drift), puffMaterial(true, rise));
  mist.frustumCulled = false;
  mist.renderOrder = 3;
  return mist;
}

/** Smoke, dust and steam that a scene lets go. Every scrap can be put somewhere else each frame. */
export class LooseMist {
  readonly mesh: Mesh<InstancedBufferGeometry, MeshStandardMaterial>;
  private readonly puffs: Puffs;
  private readonly fade: Float32Array;
  private readonly spare = new Color();

  constructor(private readonly most: number) {
    const many = most * 2;
    this.puffs = { count: many, root: new Float32Array(many * 3), up: new Float32Array(many * 4), coat: new Float32Array(many * 4), joint: new Float32Array(0), weight: new Float32Array(0), fire: new Float32Array(many) };
    for (let i = 0; i < many; i += 1) this.puffs.up.set([0, 1, 0.3, (i * 0.6180339) % 1], i * 4);
    this.fade = new Float32Array(many);
    const shape = shapeOf(this.puffs, new Float32Array(many * 3));
    shape.setAttribute('aFade', new InstancedBufferAttribute(this.fade, 1));
    shape.instanceCount = 0;
    this.mesh = new Mesh(shape, puffMaterial(true, still, true));
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.mesh.renderOrder = 4;
  }

  /** Two tufts make one puff, so that no two look the same. */
  set(i: number, at: Vector3, turn: number, size: number, colour: Color, thick: number): void {
    if (i >= this.most) return;
    const { root, coat } = this.puffs;
    const { r, g, b } = this.spare.copy(colour).convertLinearToSRGB();
    for (const side of [0, 1]) {
      const k = i * 2 + side;
      const [a, off] = [turn + side * Math.PI, size * 0.42];
      root.set([at.x + Math.cos(a) * off, at.y + Math.sin(a) * off * 0.7, at.z + (side - 0.5) * off], k * 3);
      coat.set([r, g, b, size * (side ? 0.8 : 1)], k * 4);
      this.fade[k] = thick;
    }
  }

  show(count: number): void {
    const { geometry } = this.mesh;
    geometry.instanceCount = Math.min(count, this.most) * 2;
    this.mesh.visible = count > 0;
    for (const name of ['aRoot', 'aCoat', 'aFade']) (geometry.getAttribute(name) as InstancedBufferAttribute).needsUpdate = true;
  }
}

/** Takes a mist off the graphics chip. */
export function clearMist(mist: Object3D): void {
  if (mist instanceof Mesh) (mist.geometry as BufferGeometry).dispose();
}
