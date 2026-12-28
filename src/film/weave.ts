import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGBAFormat, UnsignedByteType, type MeshStandardMaterial } from 'three';

const [WIDE, YARNS] = [256, 32];

/** A piece of cloth against fire, three centimetres wide: a twill of thick yarn, with a stronger thread every few millimetres. Red and green are its slope, blue is how much light gets in. */
function cloth(): DataTexture {
  const high = new Float32Array(WIDE * WIDE);
  const wrap = (i: number): number => (i + WIDE) % WIDE;
  const yarn = WIDE / YARNS;
  // Every yarn is a little thicker or thinner than the next one.
  const own = (i: number, seed: number): number => { const n = Math.sin(i * 127.1 + seed * 311.7) * 43758.5453; return n - Math.floor(n); };
  for (let y = 0; y < WIDE; y++) for (let x = 0; x < WIDE; x++) {
    const [a, b] = [Math.floor(x / yarn), Math.floor(y / yarn)];
    const [u, w] = [(x / yarn - a) * 2 - 1, (y / yarn - b) * 2 - 1];
    const over = (a + b) % 4 < 2;
    const strong = a % 8 === 0 || b % 8 === 0 ? 0.45 : 0;
    const round = (t: number): number => Math.sqrt(Math.max(0, 1 - t * t * 0.92));
    high[y * WIDE + x] = (over ? round(u) * (0.75 + 0.25 * round(w)) + own(a, 1) * 0.25 : round(w) * (0.75 + 0.25 * round(u)) + own(b, 2) * 0.25) + strong * (a % 8 === 0 && over ? 1 : b % 8 === 0 && !over ? 1 : 0.2);
  }
  const at = (x: number, y: number): number => high[wrap(y) * WIDE + wrap(x)] ?? 0;
  const data = new Uint8Array(WIDE * WIDE * 4);
  for (let y = 0; y < WIDE; y++) for (let x = 0; x < WIDE; x++) {
    const i = (y * WIDE + x) * 4;
    data[i] = 127.5 + 127.5 * Math.max(-1, Math.min(1, (at(x - 1, y) - at(x + 1, y)) * 0.9));
    data[i + 1] = 127.5 + 127.5 * Math.max(-1, Math.min(1, (at(x, y - 1) - at(x, y + 1)) * 0.9));
    data[i + 2] = 255 * Math.min(1, 0.32 + 0.52 * at(x, y));
    data[i + 3] = 255;
  }
  const picture = new DataTexture(data, WIDE, WIDE, RGBAFormat, UnsignedByteType);
  Object.assign(picture, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 4, needsUpdate: true });
  return picture;
}

let one: DataTexture | null = null;

/**
 * One picture for everything somebody wears has no room for single threads. They are added when one comes close, wherever it is rough
 * enough to be cloth. `wide` is how many metres of cloth the picture of the clothes shows from edge to edge.
 */
export function woven(material: MeshStandardMaterial, wide: number): void {
  one ??= cloth();
  const before = material.onBeforeCompile.bind(material);
  const threads = one;
  material.onBeforeCompile = (shader, renderer) => {
    before(shader, renderer);
    shader.uniforms.uThreads = { value: threads };
    const swap = (from: string, to: string): void => {
      if (!shader.fragmentShader.includes(from)) throw new Error(`There is no place for threads: ${from}`);
      shader.fragmentShader = shader.fragmentShader.replace(from, to);
    };
    swap('#include <common>', '#include <common>\nuniform sampler2D uThreads;');
    swap('#include <map_fragment>', `#include <map_fragment>
      vec3 thread = texture2D(uThreads, vMapUv * ${(wide / 0.030).toFixed(2)}).xyz;
      float isCloth = smoothstep(0.70, 0.80, texture2D(roughnessMap, vRoughnessMapUv).g);
      diffuseColor.rgb *= mix(1.0, 0.62 + 0.56 * thread.z, isCloth);`);
    swap('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      normal = normalize(normal + (tbn[0] * (thread.x * 2.0 - 1.0) + tbn[1] * (thread.y * 2.0 - 1.0)) * 0.42 * isCloth);`);
  };
}
