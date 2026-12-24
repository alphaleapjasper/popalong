import {
  BufferAttribute,
  Color,
  DataTexture,
  DoubleSide,
  LinearFilter,
  LinearMipmapLinearFilter,
  MeshDepthMaterial,
  MeshStandardMaterial,
  RGFormat,
  RepeatWrapping,
  UnsignedByteType,
  Vector4,
  type BufferGeometry,
  type IUniform,
  type Material,
  type MeshStandardMaterialParameters,
  type WebGLProgramParametersWithUniforms,
} from 'three';
import { surfaceNumber, SURFACE_LOOKUP, surfaceUniforms, type SurfaceName } from './surfaces';

/** Shared by every toy on screen, so changing one of these changes them all at once. */
export interface ToyUniforms {
  /** Seconds, for anything that sways. */
  readonly uTime: IUniform<number>;
  /** Strength of anything that shines by itself. */
  readonly uGlow: IUniform<number>;
  /** 0 by day, 1 by night. Windows and lanterns only light up after dark. */
  readonly uNight: IUniform<number>;
  /** The light that catches the edges of things from behind. */
  readonly uRim: IUniform<Color>;
  readonly uBreeze: IUniform<number>;
  /** Where the page was last touched (x, z), how long ago, and how hard. */
  readonly uTouch: IUniform<Vector4>;
  readonly uGrain: IUniform<DataTexture>;
}

/** Set once, before anything is made. */
export const drawing = {
  /** This computer has to draw without a graphics chip. Everything is then smooth, without surfaces, fur or reflections. */
  byHand: false,
  /** Whether the graphics chip has already learned how to draw a material. */
  knows: (_: Material): boolean => false,
};

const GRAIN_SIZE = 128;

/** Repeating soft bumps, stored as slopes, so that nothing looks like perfect computer plastic. */
function makeGrain(): DataTexture {
  const size = GRAIN_SIZE;
  const height = new Float32Array(size * size);
  let seed = 7;
  const random = (): number => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;
  for (const [cells, power] of [[8, 1], [17, 0.65], [37, 0.42], [64, 0.24]] as const) {
    const grid = Float32Array.from({ length: cells * cells }, random);
    const at = (x: number, y: number): number => grid[(y % cells) * cells + (x % cells)] ?? 0;
    for (let y = 0; y < size; y += 1)
      for (let x = 0; x < size; x += 1) {
        const [u, v] = [(x / size) * cells, (y / size) * cells];
        const [i, j] = [Math.floor(u), Math.floor(v)];
        const [a, b] = [u - i, v - j].map((t) => t * t * (3 - 2 * t)) as [number, number];
        const top = at(i, j) * (1 - a) + at(i + 1, j) * a;
        const low = at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a;
        const k = y * size + x;
        height[k] = (height[k] ?? 0) + (top * (1 - b) + low * b) * power;
      }
  }
  const data = new Uint8Array(size * size * 2);
  const h = (x: number, y: number): number => height[((y + size) % size) * size + ((x + size) % size)] ?? 0;
  for (let y = 0; y < size; y += 1)
    for (let x = 0; x < size; x += 1) {
      const k = (y * size + x) * 2;
      data[k] = Math.max(0, Math.min(255, 127.5 + (h(x + 1, y) - h(x - 1, y)) * 190));
      data[k + 1] = Math.max(0, Math.min(255, 127.5 + (h(x, y + 1) - h(x, y - 1)) * 190));
    }
  const texture = new DataTexture(data, size, size, RGFormat, UnsignedByteType);
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

export const toyUniforms: ToyUniforms = {
  uTime: { value: 0 },
  uGlow: { value: 1 },
  uNight: { value: 0 },
  uRim: { value: new Color('#ffffff') },
  uBreeze: { value: 1 },
  uTouch: { value: new Vector4(0, 0, 99, 0) },
  uGrain: { value: makeGrain() },
};

const VERTEX_HEAD = /* glsl */ `
#include <common>
attribute vec4 _base;
attribute vec4 _over;
attribute vec4 _surf;
attribute vec4 _kind;
attribute vec4 _hair;
varying vec4 vBase;
varying vec4 vOver;
varying vec4 vSurf;
flat varying vec4 vKind;
varying vec3 vClay;
varying vec3 vClayFacing;
`;

const VERTEX_BODY = /* glsl */ `
#include <begin_vertex>
vBase = _base;
vOver = _over;
vSurf = _surf;
vKind = _kind;
vClay = position;
vClayFacing = normal;
// Cloud is mostly puffs of mist. What is left in the middle is a little smaller, so that it never shows.
if (abs(mod(_kind.x, 64.0) - ${surfaceNumber('vapour')}.0) < 0.5) transformed -= normal * _hair.w * ${(0.25 * 0.3).toFixed(4)};
`;

/** What a surface and its finish need, whether the paint comes from a model or from the page. */
export const FRAGMENT_COMMON = /* glsl */ `
uniform float uGlow;
uniform float uNight;
uniform vec3 uRim;
uniform sampler2D uGrain;
uniform float uGrainScale;
uniform mat3 normalMatrix;
varying vec3 vClay;
varying vec3 vClayFacing;
vec3 clayColour;
${SURFACE_LOOKUP}
Hide hide;
/** Light that soaks through leaves, ears and wool, and its colour. */
float through = 0.0;
`;

const FRAGMENT_HEAD = /* glsl */ `
#include <common>
${FRAGMENT_COMMON}
varying vec4 vBase;
varying vec4 vOver;
varying vec4 vSurf;
flat varying vec4 vKind;
`;

export const TO_LINEAR = /* glsl */ `
vec3 unpainted(vec3 paint) { return paint * (paint * (paint * 0.305306011 + 0.682171111) + 0.012522878); }
`;

/** Dark hollows in a surface have deeper colour than the high spots, where it is worn and dusty. */
const WEATHERED = /* glsl */ `
{
  float grey = dot(clayColour, vec3(0.2126, 0.7152, 0.0722));
  clayColour = max(mix(vec3(grey), clayColour, 1.0 + (1.0 - hide.tone) * 0.5), vec3(0.0)) * hide.tone;
  clayColour *= 1.0 + hide.more.y * 6.0 * (hide.high - 0.5) * vec3(1.0, 0.2, -0.8);
  through = hide.more.x;
}
`;

/** The line between two paints is worked out for every pixel. Paint has a sharp edge; fur, bark and moss have a ragged one. */
const PAINT = /* glsl */ `
#include <color_fragment>
{
  float past = vOver.a * 2.0 - 1.0;
  #ifdef BY_HAND
    hide = Hide(vec3(0.0), 1.0, 0.5, 0.0, uKindsMore[int(mod(vKind.x, 64.0) + 0.5)]);
  #else
    vec3 at = vClay * uGrainScale;
    vec3 stepX = dFdx(at), stepY = dFdy(at), out_ = normalize(vClayFacing);
    hide = hideOf(vKind.x, at, out_, stepX, stepY);
    float ragged = hide.more.z;
    past += (hide.high - 0.5) * 1.1 * ragged * smoothstep(1.0, 0.4, abs(past));
  #endif
  float blur = max(fwidth(past) * 0.8, 1e-4 + 0.16 * hide.more.z);
  float beyond = smoothstep(-blur, blur, past);
  // On a triangle smaller than a pixel, paint is guessed from outside it, and can come out brighter than the sun.
  vec3 paint = clamp(mix(vBase.rgb, vOver.rgb, beyond), 0.0, 1.0);
  #ifndef BY_HAND
    if (beyond > 0.5 && vKind.y != vKind.x) hide = hideOf(vKind.y, at, out_, stepX, stepY);
  #endif
  clayColour = unpainted(paint);
  ${WEATHERED}
  // Things that shine by themselves would look washed out if they were lit as well.
  diffuseColor.rgb *= clayColour * (1.0 - 0.7 * vSurf.b * step(0.5, vSurf.b));
  // By day you cannot see into a window. It is only a dark pane with the sky in it.
  if (vSurf.b > 0.4 && vSurf.b < 0.5) diffuseColor.rgb *= 0.07 + 0.93 * uNight;
}
`;

const RELIEF = /* glsl */ `
#include <normal_fragment_maps>
normal = normalize(normal - normalMatrix * hide.slope);
diffuseColor.a = 1.0;
if (hide.more.x > 0.8) normal = normalize(normalize(vNormal) * (gl_FrontFacing ? 1.0 : -1.0) + 0.7 * normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz));
`;

/** The bumps of a surface, if there is a chip to draw them. */
export const relief = (): string => (drawing.byHand ? '#include <normal_fragment_maps>' : RELIEF);

/** Thin things let light through, and skin, wool and leaves soften the line between light and shade. */
const LIVING_LIGHT = /* glsl */ `
#include <lights_physical_pars_fragment>
void RE_Direct_Living(const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight) {
  RE_Direct_Physical(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
  float facing = dot(geometryNormal, directLight.direction);
  vec3 bled = pow(max(clayColour, vec3(0.0)), vec3(0.8, 0.86, 1.1));
  float wrap = saturate((facing + 0.4) / 1.4) - saturate(facing);
  reflectedLight.directDiffuse += directLight.color * bled * RECIPROCAL_PI * (saturate(-facing) * through * 1.15 + wrap * min(1.0, through * 2.2 + 0.12));
}
#undef RE_Direct
#define RE_Direct RE_Direct_Living
`;

export const FINISH = /* glsl */ `
#include <aomap_fragment>
{
  float open = saturate(vBase.a) * mix(1.0, smoothstep(-0.15, 0.62, hide.high), 0.55);
  // Light bouncing in a crease picks up the colour of what it bounces off, instead of going grey.
  vec3 a = 2.0404 * clayColour - 0.3324;
  vec3 b = -4.7951 * clayColour + 0.6417;
  vec3 c = 2.7552 * clayColour + 0.6903;
  vec3 crease = max(vec3(open), ((open * a + b) * open + c) * open);
  reflectedLight.indirectDiffuse *= crease;
  reflectedLight.indirectSpecular *= open * open;
  reflectedLight.directDiffuse *= mix(vec3(1.0), crease, 0.35);
  // A rivet in the sun may glint, but not twinkle like a star.
  reflectedLight.directSpecular = min(reflectedLight.directSpecular, vec3(1.5));
  // The down on fur, felt and moss catches the light round the edges.
  float edge = pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), 3.0);
  reflectedLight.indirectDiffuse += uRim * clayColour * edge * saturate(normal.y * 0.5 + 0.6) * open * vSurf.a * 0.55;
}
`;

/** Everything the two halves of a shader need to draw a real surface. */
export function applyMatter(shader: WebGLProgramParametersWithUniforms, paint: string, common: string): void {
  Object.assign(shader.uniforms, toyUniforms, surfaceUniforms);
  shader.fragmentShader = `${drawing.byHand ? '#define BY_HAND\n' : ''}${shader.fragmentShader}`
    .replace('#include <common>', `${common}\n${TO_LINEAR}`)
    .replace('#include <color_fragment>', paint)
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(vSurf.r + (0.5 - hide.high) * hide.spread * 1.6, 0.045, 1.0);')
    .replace('#include <normal_fragment_maps>', relief())
    .replace('#include <lights_physical_pars_fragment>', LIVING_LIGHT)
    .replace('#include <aomap_fragment>', FINISH);
}

/** How far off the page plants and flags lean in the breeze, and how things near a touch jump. */
export const SWAY = /* glsl */ `
uniform float uTime;
uniform float uBreeze;
uniform vec4 uTouch;
vec3 swayed(vec3 p, vec3 at, float bend, float phase) {
  float high = max(p.y, 0.0);
  float w = sin(uTime * 1.35 + phase + at.x * 1.7) * 0.6 + sin(uTime * 2.3 + phase * 1.7 + at.z * 2.1) * 0.4;
  p.x += w * bend * high * high * uBreeze;
  p.z += w * bend * high * high * 0.35 * uBreeze;
  vec2 away = at.xz - uTouch.xy;
  float far = length(away);
  float wave = uTouch.w * exp(-uTouch.z * 3.2) * sin(uTouch.z * 15.0 - far * 5.0) * smoothstep(1.5, 0.0, far);
  p.xz += normalize(away + 1e-4) * wave * 0.2 * high * step(1e-4, bend);
  p.y *= 1.0 + wave * 0.22;
  return p;
}
`;

/** How a page is curling, shared by the paper and whatever is printed on it. */
export interface Curl {
  readonly bend: IUniform<number>;
  /** How much more it curls towards the reader than away from them. This is what makes one corner lead. */
  readonly twist: IUniform<number>;
  /** Width of the page. */
  readonly width: IUniform<number>;
}

export const flatPage = (width: number): Curl => ({ bend: { value: 0 }, twist: { value: 0 }, width: { value: width } });

export const curlUniforms = ({ bend, twist, width }: Curl): Record<string, IUniform> => ({ uBend: bend, uTwist: twist, uPageWidth: width });

/** Curls a page without stretching it: how far it leans grows with the square of the distance from the spine. */
export const CURL = /* glsl */ `
uniform float uBend;
uniform float uTwist;
uniform float uPageWidth;
vec3 curled(vec3 p) {
  float s = p.x / uPageWidth;
  float a = abs(s);
  float b = uBend + uTwist * p.z;
  float along = a - b * b * a * a * a * a * a * 0.1;
  float down = -b * a * a * a / 3.0 + b * b * b * pow(a, 7.0) / 42.0;
  float lean = b * a * a;
  vec2 up = vec2(sin(lean), cos(lean));
  return vec3(sign(s) * (along * uPageWidth + up.x * p.y), down * uPageWidth + up.y * p.y, p.z);
}
vec3 curledNormal(vec3 n, vec3 p) {
  float s = p.x / uPageWidth;
  float lean = (uBend + uTwist * p.z) * s * s * sign(s);
  float slope = uTwist * abs(s * s * s) / 3.0 * uPageWidth;
  return normalize(vec3(n.x * cos(lean) + n.y * sin(lean), -n.x * sin(lean) + n.y * cos(lean), n.z + n.y * slope));
}
`;

export interface ToyOptions extends MeshStandardMaterialParameters {
  /** How finely its surface repeats, as a share of the usual. */
  readonly grain?: number;
  /** For props drawn many times at once: they sway, and grow out of the page one after another. */
  readonly instanced?: boolean;
  /** How far the page has risen, for instanced props. */
  readonly rise?: IUniform<number>;
}

const INSTANCE_HEAD = /* glsl */ `
#include <common>
${SWAY}
uniform float uRise;
attribute vec4 aLife;
attribute vec4 aTint;
varying vec3 vTint;
/** Springs up a little too far, then settles. */
float sprung(float t) {
  if (t <= 0.0) return 0.0;
  return 1.0 - exp(-5.5 * t) * cos(9.5 * t);
}
vec3 alive(vec3 p) {
  vec3 at = instanceMatrix[3].xyz;
  float size = length(instanceMatrix[1].xyz);
  float up = sprung(uRise * 2.6 - aLife.x);
  float turned = uTime * aTint.a;
  p.xy = mat2(cos(turned), sin(turned), -sin(turned), cos(turned)) * p.xy;
  p = swayed(p, at, aLife.y, aLife.z);
  p.y *= up;
  p.xz *= mix(up, 1.0, 0.25) * step(0.001, up);
  p.y += sin(uTime * 0.7 + aLife.z) * aLife.w / size * up;
  return p;
}
`;

function applyLife(shader: WebGLProgramParametersWithUniforms, rise: IUniform<number>): void {
  Object.assign(shader.uniforms, { uRise: rise, uTime: toyUniforms.uTime, uBreeze: toyUniforms.uBreeze, uTouch: toyUniforms.uTouch });
  shader.vertexShader = shader.vertexShader.replace('#include <common>', INSTANCE_HEAD);
}

/** The one material everything is made of. What it looks like is written on the points of each model by the sculptor. */
export function toyMaterial({ grain: size = 1, instanced = false, rise = { value: 1 }, ...options }: ToyOptions = {}): MeshStandardMaterial {
  // Nothing here may be see-through or `discard` anything. Then the graphics chip can leave out whatever is hidden behind something else.
  const material = new MeshStandardMaterial({ side: DoubleSide, ...options });
  material.onBeforeCompile = (shader) => {
    const head = VERTEX_HEAD.replace('#include <common>', '');
    applyMatter(shader, instanced ? PAINT.replace(WEATHERED, `clayColour *= vTint;\n${WEATHERED}`) : PAINT, instanced ? `${FRAGMENT_HEAD}\nvarying vec3 vTint;\nflat varying vec2 vYaw;` : FRAGMENT_HEAD);
    Object.assign(shader.uniforms, { uGrainScale: { value: size } });
    if (instanced) {
      applyLife(shader, rise);
      shader.fragmentShader = shader.fragmentShader.replace('normalMatrix * hide.slope', 'normalMatrix * vec3(vYaw.x * hide.slope.x + vYaw.y * hide.slope.z, hide.slope.y, vYaw.x * hide.slope.z - vYaw.y * hide.slope.x)');
    }
    const body = instanced ? `${VERTEX_BODY}\nvTint = aTint.rgb;\nvYaw = normalize(vec2(instanceMatrix[0].x, -instanceMatrix[0].z) + 1e-5);\ntransformed = alive(transformed);` : VERTEX_BODY;
    shader.vertexShader = `${head}\n${instanced ? 'flat varying vec2 vYaw;' : ''}\n${shader.vertexShader}`.replace('#include <begin_vertex>', body);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <metalnessmap_fragment>', `float metalnessFactor = vSurf.g * ${drawing.byHand ? '0.2' : '1.0'};`)
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += clayColour * vSurf.b * uGlow * (vSurf.b < 0.5 ? 3.2 * uNight * vSurf.b : 1.25) * step(0.02, vSurf.b);');
  };
  material.customProgramCacheKey = () => `toy-${instanced ? 'many' : 'one'}`;
  return material;
}

export interface Finish {
  readonly colour: string;
  readonly surface: SurfaceName;
  readonly rough?: number;
  readonly metal?: number;
  /** Which way the grain runs. */
  readonly along?: 'x' | 'y' | 'z';
  /** 0 smooth, 1 downy. */
  readonly fuzz?: number;
}

/** Makes a plain shape out of a real material, so that `toyMaterial` can draw it. */
export function madeOf<G extends BufferGeometry>(geometry: G, { colour, surface, rough = 0.6, metal = 0, along = 'y', fuzz = 0 }: Finish): G {
  const { count } = geometry.getAttribute('position');
  const { r, g, b } = new Color(colour).convertLinearToSRGB();
  const kind = surfaceNumber(surface) + 64 * 'yxz'.indexOf(along);
  const fill = (values: readonly number[]): Float32Array => Float32Array.from({ length: count * 4 }, (_, i) => values[i % 4] ?? 0);
  geometry.setAttribute('_base', new BufferAttribute(fill([r, g, b, 1]), 4));
  geometry.setAttribute('_over', new BufferAttribute(fill([r, g, b, 0]), 4));
  geometry.setAttribute('_surf', new BufferAttribute(fill([rough, metal, 0, fuzz]), 4));
  geometry.setAttribute('_kind', new BufferAttribute(fill([kind, kind, 0, 0]), 4));
  return geometry;
}

const keepsakes = new Map<string, Material>();

/** Throws a material away, but holds on to the last one of its kind. Otherwise the graphics chip forgets how to draw it, and the next book has to teach it again. */
export function retire(material: Material): void {
  const kind = `${material.type} ${material.customProgramCacheKey()}`;
  const before = keepsakes.get(kind);
  if (before === material) return;
  if (!drawing.knows(material)) return material.dispose();
  if ('map' in material) material.map = null;
  keepsakes.set(kind, material);
  before?.dispose();
}

/** Casts the shadow of an instanced prop, moving exactly as the prop does. */
export function propShadow(rise: IUniform<number>): MeshDepthMaterial {
  const material = new MeshDepthMaterial();
  material.onBeforeCompile = (shader) => {
    applyLife(shader, rise);
    shader.vertexShader = shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvTint = aTint.rgb;\ntransformed = alive(transformed);');
  };
  material.customProgramCacheKey = () => 'toy-many-shadow';
  return material;
}
