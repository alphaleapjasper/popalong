import {
  BufferAttribute,
  Color,
  DoubleSide,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  MeshStandardMaterial,
  SkinnedMesh,
  type BufferGeometry,
  type IUniform,
} from 'three';
import table from '../data/surfaces.json';
import { drawing, toyUniforms, TO_LINEAR } from './matter';
import { allFaces, type Model } from './models';

/** The longest hair there can be, in model units. The same number is in studio/bake.py. */
const HAIR_MOST = 0.25;
/** Hairs in a square one model unit across, and the most on one animal. */
const DENSITY = 19000;
const MOST = 36000;
/** How thick a hair is at its root: a little, and more for long ones. The thinnest one that is drawn, in pixels. */
const THICK = { least: 0.0012, more: 0.017 };
const THINNEST = 0.55;
/** However small an animal is, this share of its hairs is drawn. */
const FEWEST = 0.22;
/** Joints along each hair. */
const STEPS = 3;

/** Shared by every coat, so that changing one changes them all. */
export const furUniforms: { readonly uPixel: IUniform<number>; readonly uGloss: IUniform<number> } = {
  /** Size of one pixel, one unit away. No hair is drawn thinner than that. */
  uPixel: { value: 0.0008 },
  uGloss: { value: 1 },
};

/** Share of the hairs that are drawn. Slower devices leave some out. */
export const furThickness = { value: 1 };

const FLUFFY = new Set(['fleece', 'cloth', 'knit']);
/** What people have on their heads: finer than fur, much closer together, and combed. */
const SLEEK = 'tress';
const SLEEK_SHARE = 5;

/** One hair: a ribbon that narrows to a point and always turns its flat side to the reader. */
function hairShape(): { readonly place: Float32Array; readonly faces: number[] } {
  const place: number[] = [];
  const faces: number[] = [];
  for (let i = 0; i <= STEPS; i += 1) {
    const up = i / STEPS;
    if (i === STEPS) place.push(0, up, 0);
    else place.push(-1, up, 0, 1, up, 0);
    if (i < STEPS - 1) faces.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    else if (i === STEPS - 1) faces.push(i * 2, i * 2 + 1, i * 2 + 2);
  }
  return { place: new Float32Array(place), faces };
}

const read = (geometry: BufferGeometry, name: string, size: number): Float32Array | null => {
  const from = geometry.getAttribute(name);
  if (!from) return null;
  const to = new Float32Array(from.count * size);
  for (let i = 0; i < from.count; i += 1) for (let j = 0; j < size; j += 1) to[i * size + j] = from.getComponent(i, j);
  return to;
};

/** Combs hairs out of every furry part of a model. The same model always gets the same coat. */
function growCoat(source: BufferGeometry): InstancedBufferGeometry | null {
  const hair = read(source, '_hair', 4);
  const [at, facing, base, over, kind] = [read(source, 'position', 3), read(source, 'normal', 3), read(source, '_base', 4), read(source, '_over', 4), read(source, '_kind', 4)];
  const [joints, weights] = [read(source, 'skinIndex', 4), read(source, 'skinWeight', 4)];
  const index = allFaces(source);
  if (!hair || !at || !facing || !base || !over || !kind || !joints || !weights || !index) return null;
  const named = (i: number): string => table[Math.round(kind[i * 4] ?? 0) % 64]?.name ?? '';
  let seed = index.count;
  const random = (): number => (seed = (seed * 48271) % 2147483647) / 2147483647;

  // How much room each triangle has, so that hairs are spread evenly.
  const count = index.count / 3;
  const upTo = new Float32Array(count);
  let total = 0;
  for (let t = 0; t < count; t += 1) {
    const [a, b, c] = [index.getX(t * 3), index.getX(t * 3 + 1), index.getX(t * 3 + 2)];
    // Cloud keeps the size of its puffs in the same place.
    const long = named(a) === 'vapour' ? 0 : Math.max(hair[a * 4 + 3] ?? 0, hair[b * 4 + 3] ?? 0, hair[c * 4 + 3] ?? 0);
    if (long > 0.012) {
      const p = (i: number, j: number): number => at[i * 3 + j] ?? 0;
      const [ux, uy, uz, vx, vy, vz] = [p(b, 0) - p(a, 0), p(b, 1) - p(a, 1), p(b, 2) - p(a, 2), p(c, 0) - p(a, 0), p(c, 1) - p(a, 1), p(c, 2) - p(a, 2)];
      // Long hair hides more, so there can be a little less of it.
      total += (Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2) * (long > 0.4 ? 0.8 : 1) * (named(a) === SLEEK ? SLEEK_SHARE : 1);
    }
    upTo[t] = total;
  }
  const wanted = Math.min(MOST, Math.round(total * DENSITY));
  if (wanted < 40) return null;

  const root = new Float32Array(wanted * 3);
  const up = new Float32Array(wanted * 4);
  const lie = new Float32Array(wanted * 4);
  const coat = new Float32Array(wanted * 4);
  const joint = new Uint16Array(wanted * 4);
  const weight = new Float32Array(wanted * 4);
  // Shuffled, so that leaving out the last ones thins the coat evenly.
  const order = Uint32Array.from({ length: wanted }, (_, i) => i);
  for (let i = wanted - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1));
    [order[i], order[j]] = [order[j] ?? 0, order[i] ?? 0];
  }
  let t = 0;
  for (let i = 0; i < wanted; i += 1) {
    const mark = ((i + random()) / wanted) * total;
    while (t < count - 1 && (upTo[t] ?? 0) < mark) t += 1;
    const k = order[i] ?? 0;
    const corners = [index.getX(t * 3), index.getX(t * 3 + 1), index.getX(t * 3 + 2)] as const;
    let [u, v] = [random(), random()];
    if (u + v > 1) [u, v] = [1 - u, 1 - v];
    const share = [1 - u - v, u, v] as const;
    const mix = (list: Float32Array, size: number, j: number): number => corners.reduce((sum, corner, n) => sum + (list[corner * size + j] ?? 0) * (share[n] ?? 0), 0);
    for (let j = 0; j < 3; j += 1) {
      root[k * 3 + j] = mix(at, 3, j);
      up[k * 4 + j] = mix(facing, 3, j);
      lie[k * 4 + j] = mix(hair, 4, j) * 2 - 1;
    }
    up[k * 4 + 3] = random();
    lie[k * 4 + 3] = mix(hair, 4, 3) * HAIR_MOST;
    // Where two colours meet, hairs of both are mixed.
    const past = mix(over, 4, 3) * 2 - 1 + (random() - 0.5) * 0.7;
    const from = past > 0 ? over : base;
    const shade = 0.86 + random() * 0.28;
    for (let j = 0; j < 3; j += 1) coat[k * 4 + j] = mix(from, 4, j) * shade;
    coat[k * 4 + 3] = mix(base, 4, 3);
    // Hairs follow the bones of the nearest corner.
    const near = corners[share.indexOf(Math.max(...share))] ?? corners[0];
    for (let j = 0; j < 4; j += 1) {
      joint[k * 4 + j] = joints[near * 4 + j] ?? 0;
      weight[k * 4 + j] = weights[near * 4 + j] ?? 0;
    }
    const surface = named(near);
    // Marks wool, which curls, and people's hair, which lies flat.
    if (FLUFFY.has(surface)) up[k * 4 + 3] = (up[k * 4 + 3] ?? 0) + 2;
    else if (surface === SLEEK) up[k * 4 + 3] = (up[k * 4 + 3] ?? 0) + 4;
  }
  const { place, faces } = hairShape();
  const geometry = new InstancedBufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(place, 3));
  // Only there because a shape without normals is drawn with flat faces.
  geometry.setAttribute('normal', new BufferAttribute(new Float32Array(place.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  geometry.setIndex(faces);
  for (const [name, list, size] of [['aRoot', root, 3], ['aUp', up, 4], ['aLie', lie, 4], ['aCoat', coat, 4], ['skinIndex', joint, 4], ['skinWeight', weight, 4]] as const)
    geometry.setAttribute(name, new InstancedBufferAttribute(list, size));
  geometry.instanceCount = wanted;
  geometry.userData.all = wanted;
  let long = 0;
  for (let i = 0; i < wanted; i += 1) long += (lie[i * 4 + 3] ?? 0) / wanted;
  geometry.userData.thick = THICK.least + long * THICK.more;
  return geometry;
}

const HEAD = /* glsl */ `
#include <common>
attribute vec3 aRoot;
attribute vec4 aUp;
attribute vec4 aLie;
attribute vec4 aCoat;
uniform float uPixel;
uniform float uTime;
uniform float uBreeze;
varying vec4 vCoat;
varying float vAlong;
varying float vDeep;
varying vec3 vStrand;
vec3 strand(float t) {
  float sleek = step(3.5, aUp.w), fluffy = step(1.5, aUp.w) - sleek, luck = fract(aUp.w);
  vec3 up = normalize(aUp.xyz), lie = normalize(aLie.xyz + 1e-4);
  // Hairs lean together in tufts.
  vec3 tuft = sin(aRoot.yzx * 43.0 + sin(aRoot.zxy * 29.0) * 2.0) * 0.26 + sin(aRoot.zxy * 131.0 + luck * 6.0) * 0.16;
  float len = aLie.w * (0.62 + 0.62 * luck);
  // Short coats lie flat. Manes and tails hang.
  float hangs = smoothstep(0.06, 0.13, aLie.w) * (1.0 - fluffy);
  float flat_ = smoothstep(0.03, 0.012, aLie.w) * (1.0 - fluffy);
  vec3 out_ = normalize(mix(up * mix(0.9, 0.42, flat_) + lie * 0.85, up, fluffy * 0.6) * (1.0 - hangs) + hangs * (lie + up * 0.5) + tuft * mix(0.55, 1.6, fluffy));
  vec3 over = normalize(lie * 1.25 + up * 0.18 + tuft * 0.8);
  vec3 p = aRoot + up * len * 0.02 + len * (out_ * t * (1.0 - 0.42 * t) + over * t * t * mix(0.72, 0.1, fluffy));
  p.y -= len * t * t * (0.12 + 0.42 * hangs);
  p += fluffy * len * 0.34 * vec3(sin(t * 9.0 + luck * 40.0), cos(t * 8.0 + luck * 60.0), sin(t * 7.0 + luck * 20.0)) * t;
  if (sleek > 0.5) {
    // Combed: along the head first, and then falling, in locks that part a little at their ends.
    vec3 lock_ = sin(aRoot.yzx * 61.0 + sin(aRoot.zxy * 37.0) * 2.0);
    p = aRoot + up * len * (0.05 + 0.2 * luck) * t * (1.35 - t) + len * t * normalize(lie + up * 0.1 + lock_ * 0.13 * t + (luck - 0.5) * 0.16 * lock_.zxy);
    p.y -= len * t * t * 0.2;
  }
  p.x += uBreeze * len * t * t * 0.1 * sin(uTime * 1.7 + aRoot.x * 5.0 + aRoot.y * 3.0);
  return p;
}
`;

/** Draws the coat. Light runs along each hair, and roots are darker than tips. */
export function furMaterial(): MeshStandardMaterial {
  const material = new MeshStandardMaterial({ side: DoubleSide, roughness: 0.62, color: new Color('#ffffff') });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, furUniforms, { uTime: toyUniforms.uTime, uBreeze: toyUniforms.uBreeze, uRim: toyUniforms.uRim });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', HEAD)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normalize(aUp.xyz);')
      .replace('#include <begin_vertex>', 'vec3 transformed = strand(position.y);\nvec3 ahead = strand(position.y + 0.08);\nvCoat = aCoat;\nvAlong = position.y;\nvDeep = smoothstep(0.01, 0.04, aLie.w);')
      .replace(
        '#include <skinning_vertex>',
        `#ifdef USE_SKINNING
          vec4 next = bindMatrix * vec4(ahead, 1.0);
          ahead = (bindMatrixInverse * (boneMatX * next * skinWeight.x + boneMatY * next * skinWeight.y + boneMatZ * next * skinWeight.z + boneMatW * next * skinWeight.w)).xyz;
        #endif
        #include <skinning_vertex>`,
      )
      .replace(
        '#include <project_vertex>',
        `vec4 mvPosition = modelViewMatrix * vec4(transformed, 1.0);
        vec3 along = (modelViewMatrix * vec4(ahead, 1.0)).xyz - mvPosition.xyz;
        float size = length(modelMatrix[1].xyz);
        // Hidden parts are shrunk to nothing, and so is their hair.
        float here = smoothstep(0.02, 0.2, length(along) / max(aLie.w * size * 0.08, 1e-6));
        float wide = max((${THICK.least} + aLie.w * ${THICK.more}) * (aUp.w > 3.5 ? 0.42 : 1.0) * size, -mvPosition.z * uPixel * ${THINNEST}) * (1.0 - 0.75 * position.y * position.y) * here;
        mvPosition.xyz += normalize(cross(along, mvPosition.xyz) + 1e-6) * position.x * wide;
        vStrand = normalize(along + 1e-6);
        gl_Position = here > 0.0 ? projectionMatrix * mvPosition : vec4(2.0, 2.0, 2.0, 1.0);`,
      );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${TO_LINEAR}\nuniform vec3 uRim;\nuniform float uGloss;\nvarying vec4 vCoat;\nvarying float vAlong;\nvarying float vDeep;\nvarying vec3 vStrand;\nvec3 coat;`)
      .replace('#include <color_fragment>', 'coat = unpainted(vCoat.rgb) * mix(mix(0.9, 0.6, vDeep), 1.1, smoothstep(0.0, 0.85, vAlong));\ndiffuseColor.rgb *= coat;')
      // A ribbon has no thickness, so it takes its shading from the body it grows on.
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;')
      .replace(
        '#include <aomap_fragment>',
        `#include <aomap_fragment>
        {
          float open = vCoat.a * mix(mix(0.85, 0.55, vDeep), 1.0, vAlong);
          reflectedLight.indirectDiffuse *= open;
          reflectedLight.indirectSpecular *= open * 0.5;
          reflectedLight.directSpecular *= 0.35;
          vec3 seen = normalize(vViewPosition), run = normalize(vStrand);
          #if NUM_DIR_LIGHTS > 0
            // Kajiya and Kay: a hair is a tiny shining rod.
            vec3 half_ = normalize(directionalLights[0].direction + seen);
            float shine = pow(max(0.0, 1.0 - pow(dot(run, half_), 2.0)), 26.0);
            float lit = saturate(dot(normal, directionalLights[0].direction) + 0.25);
            reflectedLight.directSpecular += directionalLights[0].color * shine * lit * (coat * 0.6 + 0.025) * 0.34 * open * uGloss;
            // Light from behind sets the edge of the coat aglow.
            float back = pow(saturate(1.0 - dot(normal, seen)), 2.0) * saturate(dot(-seen, directionalLights[0].direction) + 0.6);
            reflectedLight.directDiffuse += directionalLights[0].color * coat * back * 0.12 * open;
          #endif
          reflectedLight.indirectDiffuse += uRim * coat * pow(1.0 - saturate(dot(normal, seen)), 2.4) * open * 0.4;
        }`,
      );
  };
  material.customProgramCacheKey = () => 'fur';
  return material;
}

let paint: MeshStandardMaterial | null = null;
const coats = new WeakMap<Model, InstancedBufferGeometry | null>();

/** The coat of a model, if it has one. It moves with the same bones as the body under it. */
export function furFor(model: Model, body: SkinnedMesh): SkinnedMesh | null {
  if (drawing.byHand) return null;
  let geometry = coats.get(model);
  if (geometry === undefined) {
    geometry = growCoat(model.mesh.geometry);
    coats.set(model, geometry);
    // It is thrown away with the model it grew on.
    const grown = geometry;
    if (grown) model.mesh.geometry.addEventListener('dispose', () => grown.dispose());
  }
  if (!geometry) return null;
  paint ??= furMaterial();
  const coat = new SkinnedMesh(geometry, paint);
  coat.bind(body.skeleton, body.bindMatrix);
  coat.receiveShadow = true;
  coat.frustumCulled = false;
  const shared = geometry;
  coat.onBeforeRender = (_renderer, _scene, camera) => {
    // Far away, hairs would be thinner than a pixel, and are drawn thicker than they are. So it takes fewer of them to cover the skin.
    const { elements } = coat.matrixWorld;
    const size = Math.hypot(elements[4], elements[5], elements[6]);
    const eye = camera.matrixWorld.elements;
    const away = Math.hypot(elements[12] - eye[12], elements[13] - eye[13], elements[14] - eye[14]);
    const enough = ((shared.userData.thick as number) * size) / (away * furUniforms.uPixel.value * THINNEST);
    shared.instanceCount = Math.round((shared.userData.all as number) * furThickness.value * Math.min(1, Math.max(FEWEST, enough)));
  };
  return coat;
}
