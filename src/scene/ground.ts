import { BufferAttribute, BufferGeometry, CanvasTexture, Color, MeshStandardMaterial, SRGBColorSpace, Vector4, type IUniform } from 'three';
import type { BookFormat } from '../core/layout';
import { curveThrough, PAGE_MARGIN, pondEdge, type Terrain } from '../core/terrain';
import type { GroundKind, SetDef } from '../data/scenery';
import { CURL, curlUniforms, FINISH, FRAGMENT_COMMON, grain, toyUniforms, type Curl } from './clay';

interface Paint {
  readonly base: string;
  /** Dabbed over the base, so that it looks hand painted. */
  readonly dabs: readonly string[];
  readonly path: string;
  readonly pathEdge: string;
  readonly rim: string;
  readonly fuzz: number;
}

const paint = (base: string, dabs: readonly string[], path: string, pathEdge: string, rim: string, fuzz = 0.9): Paint => ({ base, dabs, path, pathEdge, rim, fuzz });

const PAINTS: Readonly<Record<GroundKind, Paint>> = {
  grass: paint('#6fb84a', ['#7dc556', '#62ab41', '#88cf60'], '#f2dcae', '#d9b982', '#6bb046'),
  meadow: paint('#7cc250', ['#8acd5e', '#6eb346', '#98d86c'], '#f5e2b8', '#dcc08c', '#74ba4a'),
  jungle: paint('#5dbb5a', ['#6cc866', '#4eac4e', '#7ed474'], '#d9b888', '#b8935f', '#419a48'),
  dusk: paint('#6a9a8c', ['#78a89a', '#5b8a80', '#86b4a2'], '#c9b0c4', '#a48aa8', '#4f7d78'),
  night: paint('#467c90', ['#54899c', '#3a6c82', '#6699aa'], '#a9a6d0', '#837fb4', '#315c74'),
  autumn: paint('#c9b04e', ['#d8bf5c', '#b89f40', '#e6cd6e'], '#f2dcae', '#d9b57c', '#a58c38'),
  savannah: paint('#ebc05c', ['#f4cf72', '#deb04c', '#f9da8a'], '#fbe6b8', '#e0b878', '#cc9c3e'),
  dino: paint('#74b450', ['#82c05c', '#65a445', '#92cb6a'], '#e8c896', '#c79f68', '#66a548'),
  sand: paint('#f7dca4', ['#fde6b6', '#eccf92', '#fff0cc'], '#fff0cc', '#e8c98c', '#e2be7e', 0.6),
  soil: paint('#a56e48', ['#b57c54', '#94603e', '#c18a60'], '#c99a6c', '#8a5a38', '#7f5032', 0.7),
  moon: paint('#bfc0ce', ['#cccddb', '#b0b1c1', '#d8d9e4'], '#d8d9e4', '#a3a5b6', '#9294a6', 0.6),
  space: paint('#2c3a86', ['#34459a', '#263274', '#3f52ac'], '#4a5cc0', '#2f3f90', '#1d2760', 0.5),
  nebula: paint('#7a4aa8', ['#8a58ba', '#693c96', '#a066c8'], '#c07ad0', '#8a4fb0', '#4f2c7c', 0.5),
  sea: paint('#38b2dc', ['#45c0e8', '#2ca2ce', '#5accf0'], '#8fe0f8', '#45c0e8', '#2690bc', 0),
  'sunset-sea': paint('#3fb0c4', ['#ffc08a', '#38a2ba', '#ffd2a0'], '#ffd9a8', '#ffb67a', '#2c8aa4', 0),
  seabed: paint('#f6dcae', ['#fde8c2', '#eacb98', '#fff1d4'], '#fff1d4', '#e4c48e', '#dcb882', 0.6),
  deep: paint('#3c55a4', ['#4862b4', '#324990', '#5872c4'], '#6a84d4', '#40589c', '#28386f', 0.6),
  street: paint('#74bb52', ['#80c65d', '#68ad48', '#8dd06a'], '#7d8296', '#e6e2d6', '#6fb04c'),
  cobbles: paint('#d9c3ae', ['#e4d0bd', '#cbb49e', '#efdecd'], '#e9d6c4', '#bfa68e', '#b39a82', 0.4),
  yard: paint('#e9c98e', ['#f2d59e', '#dcba7c', '#f8e0b0'], '#d9ae6e', '#c49858', '#cda566', 0.6),
  boards: paint('#d39a62', ['#dba670', '#c98e56'], '#c58850', '#a86f3e', '#a96f40', 0.2),
  carpet: paint('#5a6fb8', ['#6379c2', '#5064aa'], '#fff3dc', '#8fa4e6', '#43559a', 1),
  rainy: paint('#77b57c', ['#84c088', '#69a870', '#94cc98'], '#cbb99a', '#a8946f', '#57935e'),
};

/** What you see at the edge of the land, where it has been cut like a slice of cake. */
const EARTH: Readonly<Partial<Record<GroundKind, string>>> = {
  grass: '#9a6238', meadow: '#a56b3c', jungle: '#7a4c30', dusk: '#5a4660', night: '#3a3560', autumn: '#8a5630', savannah: '#b87838',
  dino: '#94582f', street: '#9a6238', rainy: '#6c5444', sand: '#d9b06c', soil: '#6e4428', seabed: '#cfa766', moon: '#8486a0',
};

const PIXELS_PER_UNIT = 210;

/** Repeatable, so that a page always looks the same. */
export function dice(seed: number): () => number {
  let state = Math.max(1, Math.floor(seed * 7919) % 2147483647);
  return () => ((state = (state * 48271) % 2147483647) - 1) / 2147483646;
}

export const seedOf = (name: string): number => [...name].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 100003, 7);

/** Shade under a piece of scenery, baked into the ground. Measured in world units. */
export interface Shade {
  readonly x: number;
  readonly z: number;
  readonly r: number;
}

/** Paints the ground of one spread, like a set painter with a big brush. */
export function paintGround(set: SetDef, format: BookFormat, seed: number, shades: readonly Shade[], detail: number): CanvasTexture {
  const { base, dabs, path, pathEdge } = PAINTS[set.ground];
  const scale = PIXELS_PER_UNIT * detail;
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(format.pageWidth * 2 * scale);
  canvas.height = Math.round(format.pageDepth * scale);
  const pen = canvas.getContext('2d');
  if (!pen) throw new Error('This browser cannot paint the pages.');
  const random = dice(seed);
  const [w, d] = [format.pageWidth, format.pageDepth / 2];
  // Work in world units, with the gutter in the middle.
  pen.setTransform(scale, 0, 0, scale, canvas.width / 2, canvas.height / 2);
  pen.fillStyle = base;
  pen.fillRect(-w, -d, w * 2, d * 2);
  const daub = (count: number, size: number, alpha: number): void => {
    pen.globalAlpha = alpha;
    for (let i = 0; i < count; i += 1) {
      pen.fillStyle = dabs[i % dabs.length] ?? base;
      pen.beginPath();
      const r = size * (0.5 + random());
      pen.ellipse((random() * 2 - 1) * w, (random() * 2 - 1) * d, r, r * (0.35 + random() * 0.3), random() * 3, 0, Math.PI * 2);
      pen.fill();
    }
  };
  if (set.ground === 'boards') planks(pen, w, d, dabs, pathEdge);
  else {
    daub(70, 0.42, 0.3);
    daub(240, 0.14, 0.32);
    if (set.ground !== 'carpet') daub(420, 0.045, 0.42);
  }
  pen.globalAlpha = 1;
  if (set.ground === 'cobbles' || set.ground === 'yard') cobbles(pen, w, d, random, dabs, pathEdge, set.ground === 'cobbles');
  if (set.ground === 'space' || set.ground === 'nebula') heavens(pen, w, d, random, set.ground === 'nebula');
  if (set.ground === 'carpet') rug(pen, path, pathEdge, dabs);
  if (set.path) road(pen, set, format, path, pathEdge, random);
  // Shade is cut out of the alpha channel, so that it can fade away with the scenery when the page is turned.
  pen.globalCompositeOperation = 'destination-out';
  for (const { x, z, r } of shades) {
    const shade = pen.createRadialGradient(x, z, r * 0.2, x, z, r * 1.5);
    shade.addColorStop(0, 'rgba(0, 0, 0, 0.42)');
    shade.addColorStop(0.55, 'rgba(0, 0, 0, 0.17)');
    shade.addColorStop(1, 'rgba(0, 0, 0, 0)');
    pen.fillStyle = shade;
    pen.fillRect(x - r * 1.5, z - r * 1.5, r * 3, r * 3);
  }
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

function road(pen: CanvasRenderingContext2D, set: SetDef, format: BookFormat, path: string, pathEdge: string, random: () => number): void {
  if (!set.path) return;
  const line = curveThrough(set.path.points, 40).map(([x, z]) => [x * format.pageWidth, (z * format.pageDepth) / 2] as const);
  const stroke = (colour: string, width: number, dash: readonly number[] = []): void => {
    pen.strokeStyle = colour;
    pen.lineWidth = width;
    pen.lineCap = dash.length ? 'butt' : 'round';
    pen.lineJoin = 'round';
    pen.setLineDash([...dash]);
    pen.beginPath();
    line.forEach(([x, z], i) => (i ? pen.lineTo(x, z) : pen.moveTo(x, z)));
    pen.stroke();
    pen.setLineDash([]);
  };
  const { width } = set.path;
  stroke(pathEdge, width * 1.16);
  stroke(path, width);
  if (set.ground === 'street') {
    stroke('#fff6df', width * 0.045, [0.2, 0.15]);
    return;
  }
  pen.globalAlpha = 0.5;
  for (let i = 0; i < 130; i += 1) {
    const [x, z] = line[Math.floor(random() * line.length)] ?? [0, 0];
    const r = 0.012 + random() * 0.028;
    pen.fillStyle = random() < 0.5 ? pathEdge : '#ffffff';
    pen.beginPath();
    pen.ellipse(x + (random() - 0.5) * width * 0.8, z + (random() - 0.5) * width * 0.8, r, r * 0.7, random() * 3, 0, Math.PI * 2);
    pen.fill();
  }
  pen.globalAlpha = 1;
}

function planks(pen: CanvasRenderingContext2D, w: number, d: number, dabs: readonly string[], gap: string): void {
  const deep = 0.29;
  for (let row = 0, z = -d; z < d; z += deep, row += 1) {
    for (let x = -w - ((row * 0.7) % 1.4); x < w; x += 1.4) {
      pen.fillStyle = dabs[Math.floor((row * 3 + x * 5 + 50) % dabs.length)] ?? '#d39a62';
      pen.fillRect(x, z, 1.4, deep);
      pen.fillStyle = gap;
      pen.globalAlpha = 0.65;
      pen.fillRect(x, z, 0.014, deep);
      pen.globalAlpha = 0.16;
      for (let i = 1; i < 5; i += 1) pen.fillRect(x + 0.1 * i, z + deep * (0.18 * i), 0.9 - 0.12 * i, 0.008);
      pen.globalAlpha = 1;
    }
    pen.fillStyle = gap;
    pen.fillRect(-w, z, w * 2, 0.015);
  }
}

function cobbles(pen: CanvasRenderingContext2D, w: number, d: number, random: () => number, dabs: readonly string[], gap: string, neat: boolean): void {
  if (!neat) return;
  const size = 0.2;
  for (let row = 0, z = -d; z < d; z += size * 0.8, row += 1)
    for (let x = -w + (row % 2) * size * 0.5; x < w; x += size) {
      pen.fillStyle = dabs[Math.floor(random() * dabs.length)] ?? '#e4d0bd';
      pen.strokeStyle = gap;
      pen.lineWidth = 0.014;
      pen.beginPath();
      pen.roundRect(x + 0.01, z + 0.01, size * 0.92, size * 0.7, 0.05);
      pen.fill();
      pen.stroke();
    }
}

function heavens(pen: CanvasRenderingContext2D, w: number, d: number, random: () => number, bright: boolean): void {
  const clouds = bright ? ['#ff8ac8', '#c07af0', '#6a6af0', '#ffb0a0'] : ['#5a6ae0', '#8a5ad0', '#3f8ad8', '#6a4ab8'];
  for (let i = 0; i < 22; i += 1) {
    const [x, z, r] = [(random() * 2 - 1) * w, (random() * 2 - 1) * d, 0.4 + random() * 0.8];
    const glow = pen.createRadialGradient(x, z, 0, x, z, r);
    glow.addColorStop(0, `${clouds[i % clouds.length] ?? '#5a6ae0'}88`);
    glow.addColorStop(1, `${clouds[i % clouds.length] ?? '#5a6ae0'}00`);
    pen.fillStyle = glow;
    pen.fillRect(x - r, z - r, r * 2, r * 2);
  }
  for (let i = 0; i < 260; i += 1) {
    pen.fillStyle = i % 5 ? '#ffffff' : '#ffe89a';
    pen.globalAlpha = 0.4 + random() * 0.6;
    pen.beginPath();
    pen.arc((random() * 2 - 1) * w, (random() * 2 - 1) * d, 0.006 + random() ** 3 * 0.026, 0, Math.PI * 2);
    pen.fill();
  }
  pen.globalAlpha = 1;
}

function rug(pen: CanvasRenderingContext2D, light: string, middle: string, dabs: readonly string[]): void {
  const rings = [light, middle, light, dabs[0] ?? middle, light, middle];
  rings.forEach((colour, i) => {
    pen.fillStyle = colour;
    pen.beginPath();
    pen.ellipse(0, 0.42, 1.75 - i * 0.28, 0.95 - i * 0.152, 0, 0, Math.PI * 2);
    pen.fill();
  });
}

/** Squeezes square corners into round ones. */
function rounded(x: number, z: number, halfWidth: number, halfDepth: number, corner: number): readonly [number, number] {
  const [ax, az] = [Math.abs(x) - (halfWidth - corner), Math.abs(z) - (halfDepth - corner)];
  if (ax <= 0 || az <= 0) return [x, z];
  const [a, b] = [ax / corner, az / corner];
  return [Math.sign(x) * (halfWidth - corner + a * Math.sqrt(1 - (b * b) / 2) * corner), Math.sign(z) * (halfDepth - corner + b * Math.sqrt(1 - (a * a) / 2) * corner)];
}

/** Closer together near the edges, where the ground curves down to the page. */
const spread = (count: number): number[] => {
  const edge = [0, 0.004, 0.012, 0.024, 0.04];
  const middle = Array.from({ length: count }, (_, i) => 0.04 + ((i + 1) / (count + 1)) * 0.92);
  return [...edge, ...middle, ...edge.map((e) => 1 - e).reverse()];
};

/** The land on one page. Points past the edge are tucked down to the paper. */
export function landGeometry(side: 'left' | 'right', { halfWidth, halfDepth, height, wetness }: Terrain, detail: number): BufferGeometry {
  const us = [...Array.from({ length: Math.round(34 * detail) }, (_, i) => i / Math.round(34 * detail)).map((u) => u * 0.96), 0.96, 0.976, 0.988, 0.996, 1];
  const vs = spread(Math.round(38 * detail));
  const points = new Float32Array(us.length * vs.length * 3);
  const uvs = new Float32Array(us.length * vs.length * 2);
  const shore = new Float32Array(us.length * vs.length);
  const way = side === 'left' ? -1 : 1;
  const [w, d] = [halfWidth + PAGE_MARGIN, halfDepth + PAGE_MARGIN];
  us.forEach((u, i) =>
    vs.forEach((v, j) => {
      const [x, z] = rounded(way * u * halfWidth, (v * 2 - 1) * halfDepth, halfWidth, halfDepth, 0.2);
      const k = i * vs.length + j;
      const isEdge = i === us.length - 1 || j === 0 || j === vs.length - 1;
      points.set([x, isEdge ? 0 : height(x, z), z], k * 3);
      uvs.set([0.5 + x / (2 * w), 0.5 - z / (2 * d)], k * 2);
      shore[k] = Math.max(wetness(x, z), 0);
    }),
  );
  const faces: number[] = [];
  for (let i = 0; i < us.length - 1; i += 1)
    for (let j = 0; j < vs.length - 1; j += 1) {
      const [a, b, c, e] = [i * vs.length + j, i * vs.length + j + 1, (i + 1) * vs.length + j, (i + 1) * vs.length + j + 1];
      faces.push(...(way > 0 ? [a, b, c, b, e, c] : [a, c, b, b, c, e]));
    }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(points, 3));
  geometry.setAttribute('uv', new BufferAttribute(uvs, 2));
  geometry.setAttribute('aShore', new BufferAttribute(shore, 1));
  geometry.setIndex(faces);
  geometry.computeVertexNormals();
  return geometry;
}

/** A sheet of water, a little bigger than the hollow it lies in so that the banks cover its edge. */
export function pondGeometry(set: SetDef, format: BookFormat, level: number): BufferGeometry | null {
  const { ponds = [], brook } = set.land ?? {};
  const points: number[] = [];
  const shore: number[] = [];
  const faces: number[] = [];
  const [w, d] = [format.pageWidth, format.pageDepth / 2];
  ponds.forEach(({ at, size }, n) => {
    const start = points.length / 3;
    const [cx, cz] = [at[0] * w, at[1] * d];
    points.push(cx, level, cz);
    shore.push(1);
    const [rings, spokes] = [6, 40];
    for (let r = 1; r <= rings; r += 1)
      for (let s = 0; s < spokes; s += 1) {
        const a = (s / spokes) * Math.PI * 2;
        const far = (r / rings) * pondEdge(a, n + 1) * 0.99;
        points.push(cx + Math.cos(a) * size[0] * far, level, cz + Math.sin(a) * size[1] * far);
        shore.push(1 - r / rings);
      }
    for (let s = 0; s < spokes; s += 1) {
      const next = (s + 1) % spokes;
      faces.push(start, start + 1 + next, start + 1 + s);
      for (let r = 0; r < rings - 1; r += 1) {
        const [a, b] = [start + 1 + r * spokes + s, start + 1 + r * spokes + next];
        faces.push(a, b, a + spokes, b, b + spokes, a + spokes);
      }
    }
  });
  if (brook) {
    const line = curveThrough(brook.points, 40).map(([x, z]) => [x * w, z * d] as const);
    const across = [-0.5, -0.36, -0.12, 0.12, 0.36, 0.5];
    const start = points.length / 3;
    line.forEach(([x, z], i) => {
      const [ax, az] = line[Math.max(0, i - 1)] ?? [x, z];
      const [bx, bz] = line[Math.min(line.length - 1, i + 1)] ?? [x, z];
      const long = Math.hypot(bx - ax, bz - az) || 1;
      const [nx, nz] = [-(bz - az) / long, (bx - ax) / long];
      for (const a of across) {
        const [px, pz] = [x + nx * a * brook.width, z + nz * a * brook.width];
        // A stream that runs off the edge of the land stops there.
        points.push(Math.max(-w + 0.16, Math.min(w - 0.16, px)), level, Math.max(-d + 0.16, Math.min(d - 0.16, pz)));
        shore.push(1 - Math.abs(a) * 2);
      }
    });
    for (let i = 0; i < line.length - 1; i += 1)
      for (let j = 0; j < across.length - 1; j += 1) {
        const a = start + i * across.length + j;
        faces.push(a, a + 1, a + across.length, a + 1, a + across.length + 1, a + across.length);
      }
  }
  if (!faces.length) return null;
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
  geometry.setAttribute('aShore', new BufferAttribute(new Float32Array(shore), 1));
  geometry.setAttribute('normal', new BufferAttribute(new Float32Array(points.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  geometry.setIndex(faces);
  return geometry;
}

/** Paints on the shade under the scenery, mixed the way a brush would. */
const SHADED = /* glsl */ `
float shaded = (1.0 - sampledDiffuseColor.a) * smoothstep(0.1, 0.9, uRise);
diffuseColor.rgb = pow(mix(pow(diffuseColor.rgb, vec3(1.0 / 2.2)), vec3(0.149, 0.094, 0.227), shaded), vec3(2.2));
float cut = smoothstep(0.8, 0.45, normalize(vClayFacing).y + 0.09 * sin(vClay.x * 31.0 + vClay.z * 27.0)) * uEarth.a;
diffuseColor.rgb = mix(diffuseColor.rgb, uEarth.rgb * (0.82 + 0.3 * step(0.5, fract(vClay.y * 17.0 + 0.12 * sin(vClay.x * 5.0 + vClay.z * 5.0)))), cut);`;

export const isWater = (kind: GroundKind): boolean => kind === 'sea' || kind === 'sunset-sea';

/** Felt, sand or floorboards, painted by `paintGround`. It curls with the page it is stuck to. `rise` is how far the scenery is up. */
export function groundMaterial(map: CanvasTexture, kind: GroundKind, curl: Curl, rise: IUniform<number>): MeshStandardMaterial {
  const { fuzz } = PAINTS[kind];
  const earth = new Color(EARTH[kind] ?? '#000000');
  const slice = new Vector4(earth.r, earth.g, earth.b, EARTH[kind] ? 1 : 0);
  const material = new MeshStandardMaterial({ map, roughness: kind === 'boards' ? 0.45 : 0.9 });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, toyUniforms, curlUniforms(curl), { uGrainScale: { value: 2.2 }, uRise: rise, uEarth: { value: slice } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${CURL}\nvarying vec3 vClay;\nvarying vec3 vClayFacing;`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal = curledNormal(objectNormal, position);')
      .replace('#include <begin_vertex>', 'vec3 transformed = curled(position);\nvClay = position;\nvClayFacing = normal;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${FRAGMENT_COMMON}\nuniform float uRise;\nuniform vec4 uEarth;\nvec4 vBase;\nvec4 vSurf;`)
      .replace('#include <map_fragment>', `#include <map_fragment>\n${SHADED}\nclayColour = diffuseColor.rgb;\nvBase = vec4(1.0);\nvSurf = vec4(roughness, 0.0, 0.0, ${fuzz.toFixed(2)});`)
      .replace('#include <normal_fragment_maps>', grain())
      .replace('#include <aomap_fragment>', FINISH);
  };
  material.customProgramCacheKey = () => `ground-${fuzz}`;
  return material;
}

const WATERS: Readonly<Partial<Record<GroundKind, readonly [shallow: string, deep: string]>>> = {
  'sunset-sea': ['#ffb98a', '#2f9fbc'],
  sea: ['#5cd2f2', '#1f94cc'],
  night: ['#6f9ae0', '#2c4f9c'],
  dusk: ['#8fa8e0', '#4a62a8'],
};

/** Water with slow bright ripples and a ring of foam where it meets the land. */
export function waterMaterial(kind: GroundKind, curl: Curl, open: boolean): MeshStandardMaterial {
  const [shallow, deep] = WATERS[kind] ?? ['#7fdcf0', '#3aa8d8'];
  const material = new MeshStandardMaterial({ color: deep, roughness: 0.12, metalness: 0 });
  material.onBeforeCompile = (shader) => {
    const colours = new MeshStandardMaterial({ color: shallow }).color;
    Object.assign(shader.uniforms, toyUniforms, curlUniforms(curl), { uShallow: { value: colours }, uSwell: { value: open ? 1 : 0.25 } } satisfies Record<string, IUniform>);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${CURL}\nuniform float uTime;\nuniform float uSwell;\nattribute float aShore;\nvarying float vShore;\nvarying vec3 vSea;`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal = curledNormal(objectNormal, position);')
      .replace(
        '#include <begin_vertex>',
        `vec3 lifted = position;
        float swell = sin(position.x * 2.3 + uTime * 1.1) * 0.5 + sin(position.z * 3.1 - uTime * 0.9 + position.x) * 0.5;
        lifted.y += swell * 0.022 * uSwell * smoothstep(0.02, 0.06, position.y);
        vec3 transformed = curled(lifted);
        vShore = aShore;
        vSea = position;`,
      );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uShallow;\nuniform sampler2D uGrain;\nuniform float uTime;\nuniform mat3 normalMatrix;\nvarying float vShore;\nvarying vec3 vSea;')
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
        vec2 drift = vec2(uTime * 0.012, uTime * 0.008);
        vec2 r1 = texture2D(uGrain, vSea.xz * 0.13 + drift).rg - 0.5;
        vec2 r2 = texture2D(uGrain, vSea.zx * 0.17 - drift * 1.3).rg - 0.5;
        float lace = abs(r1.x + r2.y);
        float bright = smoothstep(0.075, 0.0, lace);
        float body = smoothstep(-0.35, 0.35, r1.y + r2.x);
        diffuseColor.rgb = mix(diffuseColor.rgb, uShallow, body * 0.55 + 0.1);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0), bright * 0.34);
        ${open ? '' : `float foam = smoothstep(0.32, 0.12, vShore + r1.x * 0.35 + sin(uTime * 1.2) * 0.03);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0), foam * 0.6);`}`,
      )
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(normal - normalMatrix * vec3(r1.x + r2.y, 0.0, r1.y + r2.x) * 0.55);');
  };
  material.customProgramCacheKey = () => `water-${open ? 'open' : 'pond'}`;
  return material;
}
