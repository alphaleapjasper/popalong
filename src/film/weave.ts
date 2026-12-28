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

/** Two centimetres of fine knitting: sixteen rows of stitches side by side, each a small V. The first picture is its slope, the second how much light gets in. */
export function knitting(): { readonly slope: DataTexture; readonly shade: DataTexture; readonly wide: number } {
  const [wales, courses] = [16, 20];
  const high = new Float32Array(WIDE * WIDE);
  const wrap = (i: number): number => (i + WIDE) % WIDE;
  for (let y = 0; y < WIDE; y++) for (let x = 0; x < WIDE; x++) {
    const u = (x / WIDE) * wales;
    const across = (u - Math.floor(u)) * 2 - 1;
    // Each side of the V is a thread that leans outwards, and lies on the one below it.
    const along = (y / WIDE) * courses + Math.abs(across) * 0.85;
    const t = along - Math.floor(along);
    const thread = Math.sqrt(Math.max(0, 1 - (Math.abs(across) * 2 - 1) ** 2));
    high[y * WIDE + x] = thread * (0.62 + 0.38 * Math.sin(Math.PI * t) ** 0.7);
  }
  const at = (x: number, y: number): number => high[wrap(y) * WIDE + wrap(x)] ?? 0;
  const [slope, shade] = [new Uint8Array(WIDE * WIDE * 4), new Uint8Array(WIDE * WIDE * 4)];
  for (let y = 0; y < WIDE; y++) for (let x = 0; x < WIDE; x++) {
    const i = (y * WIDE + x) * 4;
    slope.set([127.5 + 127.5 * Math.max(-1, Math.min(1, (at(x - 1, y) - at(x + 1, y)) * 0.8)), 127.5 + 127.5 * Math.max(-1, Math.min(1, (at(x, y - 1) - at(x, y + 1)) * 0.8)), 220, 255], i);
    shade.fill(255 * (0.42 + 0.58 * at(x, y)), i, i + 3);
    shade[i + 3] = 255;
  }
  const picture = (data: Uint8Array): DataTexture => {
    const made = new DataTexture(data as Uint8Array<ArrayBuffer>, WIDE, WIDE, RGBAFormat, UnsignedByteType);
    return Object.assign(made, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true });
  };
  return { slope: picture(slope), shade: picture(shade), wide: 0.021 };
}

let pits: DataTexture | null = null;

/** Eight millimetres of skin: pores, each a small pit, and the fine lines between them. Red and green are its slope, blue is how deep it is. */
function pores(): DataTexture {
  const [cells, high] = [11, new Float32Array(WIDE * WIDE)];
  const own = (i: number, k: number, seed: number): number => { const n = Math.sin(((i + cells) % cells) * 127.1 + ((k + cells) % cells) * 269.5 + seed * 311.7) * 43758.5453; return n - Math.floor(n); };
  for (let y = 0; y < WIDE; y++) for (let x = 0; x < WIDE; x++) {
    const [u, w] = [(x / WIDE) * cells, (y / WIDE) * cells];
    let [first, second, deep] = [9, 9, 0];
    for (let i = Math.floor(u) - 1; i <= Math.floor(u) + 1; i++) for (let k = Math.floor(w) - 1; k <= Math.floor(w) + 1; k++) {
      const far = Math.hypot(i + 0.15 + 0.7 * own(i, k, 1) - u, k + 0.15 + 0.7 * own(i, k, 2) - w);
      if (far < first) { second = first; first = far; deep = own(i, k, 3); } else if (far < second) second = far;
    }
    high[y * WIDE + x] = 1 - (0.35 + 0.65 * deep) * Math.exp(-((first / 0.17) ** 2)) - 0.30 * Math.exp(-(((second - first) / 0.07) ** 2));
  }
  const at = (x: number, y: number): number => high[((y + WIDE) % WIDE) * WIDE + ((x + WIDE) % WIDE)] ?? 0;
  const data = new Uint8Array(WIDE * WIDE * 4);
  for (let y = 0; y < WIDE; y++) for (let x = 0; x < WIDE; x++) data.set([127.5 + 127.5 * Math.max(-1, Math.min(1, (at(x + 1, y) - at(x - 1, y)) * 3)), 127.5 + 127.5 * Math.max(-1, Math.min(1, (at(x, y + 1) - at(x, y - 1)) * 3)), 255 * Math.max(0, at(x, y)), 255], (y * WIDE + x) * 4);
  const picture = new DataTexture(data, WIDE, WIDE, RGBAFormat, UnsignedByteType);
  return Object.assign(picture, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, magFilter: LinearFilter, minFilter: LinearMipmapLinearFilter, generateMipmaps: true, anisotropy: 8, needsUpdate: true });
}

/**
 * Skin from close by: pores, blood under it that is not the same everywhere, and here and there a little sweat. `wide` is how many metres of skin its
 * picture shows from edge to edge.
 */
export function porous(material: MeshStandardMaterial, wide: number): void {
  const picture = (pits ??= pores());
  const before = material.onBeforeCompile.bind(material);
  // This comes before whatever else is done to the material, because that may already have written everything out.
  material.onBeforeCompile = (shader, renderer) => {
    shader.uniforms.uPores = { value: picture };
    const swap = (from: string, to: string): void => {
      if (!shader.fragmentShader.includes(from)) throw new Error(`There is no place for pores: ${from}`);
      shader.fragmentShader = shader.fragmentShader.replace(from, to);
    };
    swap('#include <common>', `#include <common>
      uniform sampler2D uPores;
      float blotch(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 n = fract(sin(vec4(dot(i, vec2(12.99, 78.23)), dot(i + vec2(1.0, 0.0), vec2(12.99, 78.23)), dot(i + vec2(0.0, 1.0), vec2(12.99, 78.23)), dot(i + 1.0, vec2(12.99, 78.23)))) * 43758.5); return mix(mix(n.x, n.y, f.x), mix(n.z, n.w, f.x), f.y); }`);
    swap('#include <map_fragment>', `#include <map_fragment>
      vec3 pore = texture2D(uPores, vMapUv * ${(wide / 0.0095).toFixed(2)}).xyz;
      vec2 skinAt = vMapUv * ${wide.toFixed(3)};
      float blood = 0.55 * blotch(skinAt * 90.0) + 0.30 * blotch(skinAt * 230.0 + 7.0) + 0.15 * blotch(skinAt * 700.0 + 3.0) - 0.5;
      diffuseColor.rgb *= (0.80 + 0.21 * pore.z) * (1.0 + blood * vec3(0.02, -0.30, -0.34));`);
    swap('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor * (1.0 - 0.34 * blood) + (1.0 - pore.z) * 0.25, 0.2, 1.0);');
    swap('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      normal = normalize(normal + (tbn[0] * (pore.x * 2.0 - 1.0) + tbn[1] * (pore.y * 2.0 - 1.0)) * 0.34);`);
    before(shader, renderer);
  };
  material.customProgramCacheKey = () => 'skin-with-pores';
}
