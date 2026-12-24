import { BufferAttribute, BufferGeometry, CanvasTexture, Color, MeshStandardMaterial, Vector4, type IUniform } from 'three';
import type { BookFormat } from '../core/layout';
import { curveThrough, PAGE_MARGIN, pondEdge, type Terrain } from '../core/terrain';
import type { GroundKind, SetDef } from '../data/scenery';
import { applyMatter, CURL, curlUniforms, FRAGMENT_COMMON, toyUniforms, type Curl } from './matter';
import { surfaceNumber, surfaceUniforms, type SurfaceName } from './surfaces';

/** What one stretch of ground is made of: two colours that come and go across it, and its surface. */
interface Stuff {
  readonly colours: readonly [string, string];
  readonly surface: SurfaceName;
  /** How finely it repeats, as a share of the usual. */
  readonly fine?: number;
  readonly along?: 'x' | 'y' | 'z';
  readonly rough?: number;
}

interface Paint {
  readonly ground: Stuff;
  readonly path: Stuff;
  /** Down the side, where the land has been cut like a slice of cake: the top layer, and what is under it. */
  readonly cut: readonly [string, string];
  readonly fuzz: number;
}

const stuff = (surface: SurfaceName, first: string, second: string, more: Partial<Stuff> = {}): Stuff => ({ surface, colours: [first, second], ...more });
const SOIL: readonly [string, string] = ['#4a3423', '#8a6a48'];
const TRACK = stuff('gravel', '#a58d6c', '#8c7456', { fine: 0.9 });
const LAWN = stuff('turf', '#5d7034', '#7a6a42');
const paint = (ground: Stuff, path: Stuff = TRACK, cut: readonly [string, string] = SOIL, fuzz = 0.4): Paint => ({ ground, path, cut, fuzz });

const PAINTS: Readonly<Record<GroundKind, Paint>> = {
  grass: paint(LAWN),
  meadow: paint(stuff('turf', '#67783a', '#7d7046')),
  jungle: paint(stuff('litter', '#5c4a2c', '#4f5a2a'), stuff('soil', '#6a4a30', '#54391f')),
  dusk: paint(LAWN),
  night: paint(LAWN),
  autumn: paint(stuff('litter', '#9a6428', '#8a7a34'), TRACK),
  savannah: paint(stuff('soil', '#b08850', '#a07644'), stuff('sand', '#c09a62', '#a87e4a'), ['#8a5a34', '#b07c4a']),
  dino: paint(stuff('litter', '#5e5a30', '#6a5232'), stuff('soil', '#8a6a48', '#6e5236')),
  sand: paint(stuff('sand', '#d8bd8c', '#c9ab78'), stuff('sand', '#e2cba0', '#d2b585'), ['#c4a472', '#a88656'], 0.1),
  soil: paint(stuff('soil', '#5c4028', '#6e5034'), stuff('gravel', '#8a6e50', '#75583a'), SOIL, 0.1),
  moon: paint(stuff('regolith', '#8c8a86', '#74726f'), stuff('regolith', '#9a9894', '#86847f'), ['#6c6a67', '#565452'], 0),
  space: paint(stuff('plain', '#0c1024', '#141a38'), TRACK, ['#0a0c1a', '#0a0c1a'], 0),
  nebula: paint(stuff('plain', '#1c1030', '#2a1640'), TRACK, ['#120a20', '#120a20'], 0),
  sea: paint(stuff('sand', '#c9ab78', '#a88656'), TRACK, ['#1c4a5c', '#123440'], 0),
  'sunset-sea': paint(stuff('sand', '#c9ab78', '#a88656'), TRACK, ['#2c4a5c', '#1a3440'], 0),
  seabed: paint(stuff('sand', '#cdb488', '#b89c6c'), stuff('sand', '#dcc79e', '#c9ad7c'), ['#b0946a', '#8c7250'], 0.1),
  deep: paint(stuff('sand', '#6c6a5c', '#565848'), stuff('sand', '#7c7a68', '#666452'), ['#4c4c44', '#383a36'], 0.1),
  street: paint(LAWN, stuff('asphalt', '#5c5c5e', '#4c4c50', { fine: 1.4 })),
  cobbles: paint(stuff('masonry', '#9a8f80', '#857a6c', { fine: 1.7 }), stuff('masonry', '#a89c8a', '#90857a', { fine: 1.7 }), ['#6c6258', '#544c44'], 0),
  yard: paint(stuff('gravel', '#b09a78', '#9c8462'), stuff('gravel', '#a48c68', '#8c7452'), ['#7c6448', '#a08460'], 0.05),
  boards: paint(stuff('planks', '#a8784a', '#946640', { along: 'x', rough: 0.42 }), TRACK, ['#7c5634', '#6a4628'], 0),
  carpet: paint(stuff('knit', '#4c5c84', '#44527a', { fine: 1.6 }), TRACK, ['#3c4868', '#3c4868'], 1),
  rainy: paint(stuff('turf', '#4c6034', '#5c5636'), stuff('soil', '#5a4836', '#4a3a2a')),
};

const PIXELS_PER_UNIT = 150;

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

/**
 * A plan of one spread, for the shader to follow. Red is where the path goes, green is the shade under the scenery, and
 * blue is whatever is painted on top: lines on a road, the pattern of a rug, or stars.
 */
export function planGround(set: SetDef, format: BookFormat, seed: number, shades: readonly Shade[], detail: number): CanvasTexture {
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
  pen.fillStyle = '#000000';
  pen.fillRect(-w, -d, w * 2, d * 2);
  pen.globalCompositeOperation = 'lighter';
  if (set.path) road(pen, set, format);
  if (set.ground === 'carpet') rug(pen);
  if (set.ground === 'space' || set.ground === 'nebula') heavens(pen, w, d, random);
  for (const { x, z, r } of shades) {
    const shade = pen.createRadialGradient(x, z, r * 0.2, x, z, r * 1.5);
    shade.addColorStop(0, 'rgb(0, 120, 0)');
    shade.addColorStop(0.55, 'rgb(0, 48, 0)');
    shade.addColorStop(1, 'rgb(0, 0, 0)');
    pen.fillStyle = shade;
    pen.fillRect(x - r * 1.5, z - r * 1.5, r * 3, r * 3);
  }
  const texture = new CanvasTexture(canvas);
  texture.anisotropy = 4;
  return texture;
}

function road(pen: CanvasRenderingContext2D, set: SetDef, format: BookFormat): void {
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
  // Fades out at the sides, and the ground decides where exactly it stops.
  for (let i = 0; i < 5; i += 1) stroke('rgb(51, 0, 0)', width * (1.3 - i * 0.13));
  if (set.ground === 'street') stroke('rgb(0, 0, 255)', width * 0.04, [0.2, 0.15]);
}

function heavens(pen: CanvasRenderingContext2D, w: number, d: number, random: () => number): void {
  for (let i = 0; i < 700; i += 1) {
    pen.fillStyle = `rgb(0, 0, ${Math.round(70 + random() * 185)})`;
    pen.beginPath();
    pen.arc((random() * 2 - 1) * w, (random() * 2 - 1) * d, 0.003 + random() ** 6 * 0.014, 0, Math.PI * 2);
    pen.fill();
  }
}

function rug(pen: CanvasRenderingContext2D): void {
  pen.globalCompositeOperation = 'source-over';
  [255, 0, 200, 0, 255, 0].forEach((light, i) => {
    pen.fillStyle = `rgb(0, 0, ${light})`;
    pen.beginPath();
    pen.ellipse(0, 0.42, 1.75 - i * 0.28, 0.95 - i * 0.152, 0, 0, Math.PI * 2);
    pen.fill();
  });
  pen.globalCompositeOperation = 'lighter';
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

export const isWater = (kind: GroundKind): boolean => kind === 'sea' || kind === 'sunset-sea';

/** Lays the ground: grass or sand, a path worn through it, wet banks, and layers of earth where it has been cut. */
const LAY = /* glsl */ `
vec3 plan = texture2D(uPlan, vPlace).rgb;
float broad = 0.5, patches = 0.5;
vec3 out_ = normalize(vClayFacing);
#ifndef BY_HAND
  broad = textureGrad(uSurfaces, vec3(vClay.xz * 0.09 + 0.3, uLayers.w), dFdx(vClay.xz) * 0.09, dFdy(vClay.xz) * 0.09).b;
  patches = textureGrad(uSurfaces, vec3(vClay.zx * 0.31 + 0.7, uLayers.w), dFdx(vClay.zx) * 0.31, dFdy(vClay.zx) * 0.31).b;
  vec3 stepX = dFdx(vClay), stepY = dFdy(vClay);
  hide = hideOf(uLayers.x, vClay * uFine.x, out_, stepX * uFine.x, stepY * uFine.x);
#else
  hide = Hide(vec3(0.0), 1.0, 0.5, 0.0, vec3(0.0));
#endif
float drift = smoothstep(0.42, 0.58, broad * 0.55 + patches * 0.45);
clayColour = mix(uGroundA, uGroundB, drift);
float worn = plan.r + (hide.high - 0.5) * 0.55 + (patches - 0.5) * 0.9 * step(0.02, plan.r);
float path = smoothstep(uFine.z, uFine.z + 0.12, worn);
#ifndef BY_HAND
  if (path > 0.01) {
    Hide trodden = hideOf(uLayers.y, vClay * uFine.y, out_, stepX * uFine.y, stepY * uFine.y);
    hide.slope = mix(hide.slope, trodden.slope, path);
    hide.tone = mix(hide.tone, trodden.tone, path);
    hide.high = mix(hide.high, trodden.high, path);
    hide.more = mix(hide.more, trodden.more, path);
  }
#endif
clayColour = mix(clayColour, mix(uPathA, uPathB, drift), path);
clayColour = mix(clayColour, uMarks, plan.b * uMarksOn * (0.72 + 0.28 * hide.high));
// Down the side: turf, then dark earth, then the paler ground under it.
float cut = smoothstep(0.86, 0.5, out_.y + (hide.high - 0.5) * 0.34);
if (cut > 0.0) {
  #ifndef BY_HAND
    Hide earth = hideOf(uLayers.z, vClay * 1.5, out_, stepX * 1.5, stepY * 1.5);
    hide.slope = mix(hide.slope, earth.slope * 1.3, cut);
    hide.tone = mix(hide.tone, earth.tone, cut);
    hide.high = mix(hide.high, earth.high, cut);
    hide.more = mix(hide.more, earth.more, cut);
  #endif
  float deep = smoothstep(0.1, 0.03, vClay.y + (hide.high - 0.5) * 0.05 + 0.012 * sin(vClay.x * 5.0 + vClay.z * 3.0));
  clayColour = mix(clayColour, mix(uCutA, uCutB, deep), cut);
}
// The banks of a pond are dark and wet.
float wet = smoothstep(0.02, 0.35, vWet);
clayColour *= mix(1.0, 0.42, wet);
clayColour *= hide.tone;
through = hide.more.x * 0.4;
float shaded = plan.g * smoothstep(0.1, 0.9, uRise);
vBase = vec4(1.0 - shaded * 0.9);
vSurf = vec4(mix(roughness, 0.32, wet), 0.0, 0.0, uFuzz * (1.0 - path) * (1.0 - cut));
diffuseColor.rgb = clayColour * (1.0 - shaded * 0.55);`;

/** The ground of one page. It curls with the paper it is stuck to. `rise` is how far the scenery is up. */
export function groundMaterial(plan: CanvasTexture, kind: GroundKind, curl: Curl, rise: IUniform<number>): MeshStandardMaterial {
  const { ground, path, cut, fuzz } = PAINTS[kind];
  const layer = ({ surface, along = 'y' }: Stuff): number => surfaceNumber(surface) + 64 * 'yxz'.indexOf(along);
  const marked = kind === 'carpet' || kind === 'street' || kind === 'space' || kind === 'nebula';
  const material = new MeshStandardMaterial({ roughness: ground.rough ?? 0.92 });
  const own: Record<string, IUniform> = {
    uPlan: { value: plan },
    uLayers: { value: new Vector4(layer(ground), layer(path), surfaceNumber(kind === 'boards' ? 'wood' : kind === 'moon' ? 'rock' : 'soil'), surfaceNumber('soil')) },
    // How finely each repeats, and how much of the worn edge belongs to the path.
    uFine: { value: new Vector4(ground.fine ?? 1, path.fine ?? 1, 0.42, 0) },
    uGroundA: { value: new Color(ground.colours[0]) },
    uGroundB: { value: new Color(ground.colours[1]) },
    uPathA: { value: new Color(path.colours[0]) },
    uPathB: { value: new Color(path.colours[1]) },
    uCutA: { value: new Color(cut[0]) },
    uCutB: { value: new Color(cut[1]) },
    uMarks: { value: new Color(kind === 'space' || kind === 'nebula' ? '#ffffff' : '#d8cfbc').multiplyScalar(kind === 'space' || kind === 'nebula' ? 3 : 1) },
    uMarksOn: { value: marked ? 0.92 : 0 },
    uFuzz: { value: fuzz },
    uRise: rise,
    uGrainScale: { value: 1 },
  };
  material.onBeforeCompile = (shader) => {
    applyMatter(
      shader,
      LAY,
      `#include <common>\n${FRAGMENT_COMMON}\nuniform float uRise;\nuniform sampler2D uPlan;\nuniform vec4 uLayers;\nuniform vec4 uFine;\nuniform vec3 uGroundA, uGroundB, uPathA, uPathB, uCutA, uCutB, uMarks;\nuniform float uMarksOn;\nuniform float uFuzz;\nvarying vec2 vPlace;\nvarying float vWet;\nvec4 vBase;\nvec4 vSurf;`,
    );
    Object.assign(shader.uniforms, curlUniforms(curl), own);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${CURL}\nattribute float aShore;\nvarying vec2 vPlace;\nvarying float vWet;\nvarying vec3 vClay;\nvarying vec3 vClayFacing;`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal = curledNormal(objectNormal, position);')
      .replace('#include <begin_vertex>', 'vec3 transformed = curled(position);\nvClay = position;\nvClayFacing = normal;\nvPlace = uv;\nvWet = aShore;');
  };
  material.customProgramCacheKey = () => 'ground';
  return material;
}

/** The colour of deep water, and of the light that comes back out of it near the shore. */
const WATERS: Readonly<Partial<Record<GroundKind, readonly [deep: string, shallow: string]>>> = {
  sea: ['#0b3a4c', '#2a7f8c'],
  'sunset-sea': ['#12303f', '#3c6470'],
  jungle: ['#1c2c1c', '#4a5a34'],
  autumn: ['#22281c', '#5c5434'],
};

/** Water: dark where it is deep, clear at the edge, with small waves that break up the reflection of the sky. */
export function waterMaterial(kind: GroundKind, curl: Curl, open: boolean): MeshStandardMaterial {
  const [deep, shallow] = WATERS[kind] ?? ['#182a26', '#4c5c44'];
  const material = new MeshStandardMaterial({ color: '#ffffff', roughness: 0.06, metalness: 0, transparent: !open });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, toyUniforms, surfaceUniforms, curlUniforms(curl), { uDeep: { value: new Color(deep) }, uShallow: { value: new Color(shallow) }, uSwell: { value: open ? 1 : 0.2 } } satisfies Record<string, IUniform>);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${CURL}\nuniform float uTime;\nuniform float uSwell;\nattribute float aShore;\nvarying float vShore;\nvarying vec3 vSea;\nvarying float vCrest;`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal = curledNormal(objectNormal, position);')
      .replace(
        '#include <begin_vertex>',
        `vec3 lifted = position;
        float swell = sin(position.x * 2.3 + uTime * 1.1) * 0.5 + sin(position.z * 3.1 - uTime * 0.9 + position.x) * 0.5;
        lifted.y += swell * 0.03 * uSwell * smoothstep(0.02, 0.06, position.y);
        vCrest = swell;
        vec3 transformed = curled(lifted);
        vShore = aShore;
        vSea = position;`,
      );
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uDeep;\nuniform vec3 uShallow;\nuniform sampler2D uGrain;\nuniform float uTime;\nuniform float uSwell;\nuniform mat3 normalMatrix;\nvarying float vShore;\nvarying vec3 vSea;\nvarying float vCrest;')
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
        vec2 drift = vec2(uTime * 0.021, uTime * 0.013);
        vec2 r1 = texture2D(uGrain, vSea.xz * 0.21 + drift).rg - 0.5;
        vec2 r2 = texture2D(uGrain, vSea.zx * 0.34 - drift * 1.4).rg - 0.5;
        vec2 r3 = texture2D(uGrain, vSea.xz * 1.3 + drift * 3.1).rg - 0.5;
        vec2 r4 = texture2D(uGrain, vSea.zx * 2.9 - drift * 4.7).rg - 0.5;
        vec2 waves = (r1 + r2.yx) * 0.55 + (r3 + r4.yx) * 0.42;
        float murk = ${open ? '0.9' : 'smoothstep(0.0, 0.6, vShore)'};
        diffuseColor.rgb = mix(uShallow, uDeep, murk);
        // Light passes through the thin tops of waves and turns them green.
        diffuseColor.rgb += uShallow * smoothstep(0.35, 1.0, vCrest * 0.5 + 0.5 + waves.x) * 0.5 * uSwell;
        ${open
          ? `float lace = smoothstep(0.055, 0.0, abs(r1.x + r2.y + (r3.x + r4.y) * 0.4)) * smoothstep(0.4, 0.95, vCrest * 0.5 + 0.5 + r2.x);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.82), lace * 0.7);`
          : 'diffuseColor.a = mix(0.18, 0.9, murk);'}`,
      )
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(normal - normalMatrix * vec3(waves.x, 0.0, waves.y) * mix(0.34, 0.8, uSwell));')
      .replace('#include <opaque_fragment>', `${open ? '' : 'diffuseColor.a = min(1.0, diffuseColor.a + dot(totalSpecular, vec3(0.6)));'}\n#include <opaque_fragment>`);
  };
  material.customProgramCacheKey = () => `water-${open ? 'open' : 'pond'}`;
  return material;
}
