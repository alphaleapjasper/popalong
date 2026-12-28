import { DataTexture, InstancedBufferAttribute, InstancedBufferGeometry, LinearFilter, LinearMipmapLinearFilter, MeshStandardMaterial, PerspectiveCamera, RepeatWrapping, RGBAFormat, SkinnedMesh, Vector3, type BufferGeometry } from 'three';
import { tame } from './look';
import { CLOSE } from './Pip';

const { hypot, max, min, round, sqrt } = Math;
/** Hairs from one side of the pattern to the other. */
const HAIRS = 34;

/** Hairs seen from above: how high the skin is covered at every point, and a shade for every hair. The pattern goes on for ever. */
function pattern(): DataTexture {
  const size = 256;
  const data = new Uint8Array(size * size * 4);
  let seed = 7;
  const random = (): number => (seed = (seed * 48271) % 2147483647) / 2147483647;
  const cell = size / HAIRS;
  const high = new Float32Array(size * size);
  const shade = new Float32Array(size * size).fill(0.5);
  for (let i = 0; i < HAIRS * HAIRS; i += 1) {
    const [x, y] = [((i % HAIRS) + random()) * cell, (Math.floor(i / HAIRS) + random()) * cell];
    const [tall, tone, wide] = [0.45 + 0.55 * sqrt(random()), random(), cell * (0.62 + 0.25 * random())];
    for (let v = round(y - wide); v <= y + wide; v += 1) for (let u = round(x - wide); u <= x + wide; u += 1) {
      const h = tall * (1 - hypot(u - x, v - y) / wide);
      const k = (((v % size) + size) % size) * size + (((u % size) + size) % size);
      if (h > (high[k] as number)) { high[k] = h; shade[k] = tone; }
    }
  }
  for (let k = 0; k < size * size; k += 1) data.set([round((high[k] as number) * 255), round((shade[k] as number) * 255), 0, 255], k * 4);
  const texture = new DataTexture(data, size, size, RGBAFormat);
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = 4;
  texture.needsUpdate = true;
  return texture;
}

export interface Pelt {
  /** Metres from one hair to the next, and how many layers it is drawn in. */
  readonly apart?: number;
  readonly layers?: number;
  /** How far hair stands off, and how far it lies down. */
  readonly stands?: number;
  readonly lies?: number;
  readonly soft?: number;
  /** How light it is between the hairs. In a short coat there is hardly any room for a shadow. */
  readonly deep?: number;
  /** How much darker it is at the skin than at the tips, and how far one tuft differs from the next: from 0 to 1. */
  readonly wild?: number;
}

/**
 * Fur. It is drawn as many thin layers, one over the other, each with a hole wherever there is no hair at that height. Every point of the
 * skin knows how long its hair is and which way it was combed (see studio/shots/flesh.py), and the tips lag behind when the animal moves.
 */
export class Coat {
  readonly mesh: SkinnedMesh;
  /** Which way the tips are pushed, in metres, as the animal itself sees it. */
  readonly push = new Vector3();

  constructor(skin: SkinnedMesh, { apart = 0.0021, layers = 15, stands = 0.55, lies = 1.15, soft = 0.5, deep = 0.30, wild = 0 }: Pelt = {}) {
    const from: BufferGeometry = skin.geometry;
    const shape = new InstancedBufferGeometry();
    for (const [name, attribute] of Object.entries(from.attributes)) shape.setAttribute(name, attribute);
    shape.setIndex(from.index);
    shape.morphAttributes = from.morphAttributes;
    shape.morphTargetsRelative = from.morphTargetsRelative;
    shape.instanceCount = layers;
    shape.setAttribute('number', new InstancedBufferAttribute(Float32Array.from({ length: layers }, (_, i) => i + 1), 1));
    // The numbers in a file are packed: this is how many metres one of them is.
    const inverse = skin.skeleton.boneInverses[0];
    const metre = inverse ? new Vector3().setFromMatrixColumn(inverse, 0).length() : 1;
    const hide = skin.material as MeshStandardMaterial;
    const material = Object.assign(new MeshStandardMaterial(), { name: `coat-${hide.name}`, map: hide.map, roughness: 0.94, alphaToCoverage: true, transparent: false });
    const uniforms = { uHairs: { value: this.repeats(from, metre) / (apart * HAIRS) }, uPattern: { value: pattern() }, uPush: { value: this.push }, uLayers: { value: layers } };
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nattribute float number, _hair; attribute vec3 _comb; uniform vec3 uPush; uniform float uLayers; varying float vHigh, vHair;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>\nfloat layer = number / uLayers; vHigh = layer; vHair = _hair;\ntransformed += (normalize(objectNormal) * (layer * ${stands.toFixed(3)} + 0.02) * _hair + normalize(_comb + 1e-5) * (layer * layer * ${lies.toFixed(3)}) * _hair + uPush * layer * layer * smoothstep(0.002, 0.012, _hair)) / ${metre.toFixed(8)};`);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform sampler2D uPattern; uniform float uHairs; varying float vHigh, vHair;')
        .replace('#include <map_fragment>', /* glsl */ `#include <map_fragment>
          if (vHair < 0.0004) discard;
          vec4 hair = texture2D(uPattern, vMapUv * uHairs); vec4 tuft = texture2D(uPattern, vMapUv * uHairs * 0.13 + 0.37);
          float covered = hair.r * (0.72 + 0.62 * tuft.r);
          diffuseColor.a = clamp((covered - vHigh) / max(fwidth(covered), 0.05) + 0.5, 0.0, 1.0);
          if (diffuseColor.a < 0.04) discard;
          // Dark between the hairs, a darker band below the tips, and pale at the very end.
          // Short down hides nothing, so it looks like the skin under it.
          // Light comes through the tips from the other side, most of all at the edge of the animal.
          diffuseColor.rgb *= 1.0 + ${soft.toFixed(2)} * vHigh * pow(1.0 - abs(dot(normalize(vNormal), normalize(vViewPosition))), 3.0);
          diffuseColor.rgb *= mix(1.0, mix(${deep.toFixed(2)}, 1.0, pow(vHigh, 0.75)) * (${(deep > 0.5 ? 0.9 : 0.8).toFixed(3)} + ${(deep > 0.5 ? 0.2 : 0.4).toFixed(3)} * hair.g) * (1.0 - 0.22 * smoothstep(0.45, 0.62, vHigh) * smoothstep(0.86, 0.70, vHigh)) * 1.14, smoothstep(0.0012, 0.0055, vHair));${wild ? `
          vec4 lock = texture2D(uPattern, vMapUv * uHairs * 0.047 + 0.71);
          diffuseColor.rgb *= mix(vec3(1.0), mix(vec3(0.42, 0.36, 0.31), vec3(1.16, 1.08, 0.96), clamp(vHigh * 0.75 + (tuft.r - 0.5) * 0.9 + (lock.r - 0.5) * 0.8 + 0.08, 0.0, 1.0)), ${wild.toFixed(2)});` : ''}`);
    };
    material.customProgramCacheKey = () => `coat-${stands}-${lies}-${deep}-${wild}-${metre.toFixed(8)}`;
    tame(material, 2.2);
    this.mesh = new SkinnedMesh(shape, material);
    this.mesh.bind(skin.skeleton, skin.bindMatrix);
    if (skin.morphTargetInfluences) this.mesh.morphTargetInfluences = skin.morphTargetInfluences;
    if (skin.morphTargetDictionary) this.mesh.morphTargetDictionary = skin.morphTargetDictionary;
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
    this.mesh.renderOrder = 1;
    // From far away one sees fewer layers, so that is how many are drawn. A part of a layer counts too: nothing jumps when somebody comes closer.
    const hairs = from.getAttribute('_hair');
    let long = 0;
    for (let i = 0; i < (hairs?.count ?? 0); i += 7) long = max(long, hairs?.getX(i) ?? 0);
    const root = new Vector3();
    this.mesh.onBeforeRender = (renderer, _, camera) => {
      const bone = skin.skeleton.bones[0];
      if (!bone || !(camera instanceof PerspectiveCamera)) return;
      const far = root.setFromMatrixPosition(bone.matrixWorld).distanceTo(camera.position);
      const high = renderer.getRenderTarget()?.height ?? renderer.domElement.height;
      const pixels = (long * bone.matrixWorld.getMaxScaleOnAxis() * high * camera.zoom) / (2 * max(0.1, far) * Math.tan((camera.fov * Math.PI) / 360));
      uniforms.uLayers.value = min(layers, max(4, 2 + pixels * 1.3));
      shape.instanceCount = Math.ceil(uniforms.uLayers.value);
    };
    // Nobody can count its hairs in a puddle.
    this.mesh.layers.set(CLOSE);
  }

  /** How many metres of skin there are in the whole picture of it, from one side to the other. */
  private repeats(shape: BufferGeometry, metre: number): number {
    const [at, uv, index] = [shape.getAttribute('position'), shape.getAttribute('uv'), shape.index];
    if (!at || !uv || !index) return 1;
    let [real, flat] = [0, 0];
    const [a, b, c] = [new Vector3(), new Vector3(), new Vector3()];
    for (let i = 0; i < index.count; i += 3 * max(1, Math.floor(index.count / 9000))) {
      const [p, q, r] = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
      a.fromBufferAttribute(at, p);
      real += b.fromBufferAttribute(at, q).sub(a).cross(c.fromBufferAttribute(at, r).sub(a)).length();
      flat += Math.abs((uv.getX(q) - uv.getX(p)) * (uv.getY(r) - uv.getY(p)) - (uv.getX(r) - uv.getX(p)) * (uv.getY(q) - uv.getY(p)));
    }
    return min(50, sqrt(real / max(flat, 1e-9)) * metre);
  }
}
