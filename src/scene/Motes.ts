import { AdditiveBlending, BufferAttribute, BufferGeometry, Color, NormalBlending, Points, ShaderMaterial, type IUniform } from 'three';
import type { Air } from '../data/scenery';
import { retire, toyUniforms } from './matter';
import { dice } from './ground';

/** 0 soft dot, 1 bubble, 2 streak of rain, 3 petal or leaf, 4 twinkling star. */
type Shape = 0 | 1 | 2 | 3 | 4;

interface Recipe {
  readonly shape: Shape;
  readonly count: number;
  readonly size: number;
  readonly colours: readonly string[];
  /** How far each one travels before it starts again. */
  readonly drift: readonly [x: number, y: number, z: number];
  /** Seconds that takes. */
  readonly period: number;
  readonly wander: number;
  readonly shines: boolean;
  readonly alpha: number;
}

const RECIPES: Readonly<Record<Air, Recipe>> = {
  pollen: { shape: 0, count: 46, size: 0.05, colours: ['#fffbe0', '#fff0b0'], drift: [0.6, 0.5, 0], period: 12, wander: 0.12, shines: true, alpha: 0.55 },
  fireflies: { shape: 0, count: 40, size: 0.13, colours: ['#d8ff8a', '#fff3a0'], drift: [0.2, 0.25, 0.1], period: 9, wander: 0.26, shines: true, alpha: 1 },
  bubbles: { shape: 1, count: 46, size: 0.1, colours: ['#ffffff', '#d8f6ff'], drift: [0, 2.2, 0], period: 7, wander: 0.07, shines: false, alpha: 0.8 },
  stars: { shape: 4, count: 80, size: 0.13, colours: ['#ffffff', '#ffe9a8', '#bfe0ff'], drift: [0, 0, 0], period: 5, wander: 0, shines: true, alpha: 0.95 },
  rain: { shape: 2, count: 150, size: 0.26, colours: ['#cfeaff', '#ffffff'], drift: [-0.25, -2.6, 0], period: 0.85, wander: 0, shines: false, alpha: 0.6 },
  petals: { shape: 3, count: 40, size: 0.075, colours: ['#ffc2d8', '#ffe3ee', '#ff9fc2'], drift: [0.9, -2.1, 0.2], period: 9, wander: 0.22, shines: false, alpha: 1 },
  leaves: { shape: 3, count: 40, size: 0.09, colours: ['#a8d86a', '#7fc04c', '#f0c85a'], drift: [-3.2, -0.7, 0], period: 3.2, wander: 0.3, shines: false, alpha: 1 },
  dust: { shape: 0, count: 40, size: 0.06, colours: ['#fff0cc', '#ffe2a8'], drift: [0.5, 0.3, 0], period: 10, wander: 0.1, shines: true, alpha: 0.5 },
  embers: { shape: 0, count: 34, size: 0.06, colours: ['#ffb04a', '#ff7a3a'], drift: [0.2, 1.7, 0], period: 4, wander: 0.12, shines: true, alpha: 0.95 },
  mist: { shape: 0, count: 16, size: 1.1, colours: ['#dfe8ff', '#c8d8f8'], drift: [0.9, 0, 0], period: 16, wander: 0.1, shines: false, alpha: 0.13 },
};

const VERTEX = /* glsl */ `
attribute vec4 aSeed;
attribute vec3 aColour;
uniform float uTime;
uniform float uRise;
uniform float uScale;
uniform vec3 uDrift;
uniform float uPeriod;
uniform float uWander;
uniform float uSize;
uniform int uShape;
varying vec3 vColour;
varying float vLife;
varying float vSpin;
void main() {
  float t = uTime / uPeriod + aSeed.x;
  float life = uShape == 4 ? 0.5 : fract(t);
  float round = floor(t);
  vec3 p = position;
  // Start somewhere new each time round.
  p.x += (fract(sin(round * 12.9 + aSeed.y * 78.2) * 437.5) - 0.5) * (uShape == 4 ? 0.0 : 0.6);
  p += uDrift * (life - 0.5);
  float w = uTime * (0.8 + aSeed.z);
  p += vec3(sin(w + aSeed.y * 40.0), sin(w * 0.8 + aSeed.z * 30.0) * 0.6, cos(w * 0.7 + aSeed.w * 20.0)) * uWander;
  vColour = aColour;
  float show = smoothstep(0.0, 0.18, life) * smoothstep(1.0, 0.8, life);
  if (uShape == 0) show *= 0.55 + 0.45 * sin(uTime * (1.4 + aSeed.w * 2.0) + aSeed.y * 40.0);
  if (uShape == 4) show = 0.45 + 0.55 * pow(abs(sin(uTime * (0.4 + aSeed.w * 0.7) + aSeed.y * 40.0)), 2.0);
  vLife = show * smoothstep(0.35, 1.0, uRise) * step(0.0, p.y);
  vSpin = uTime * (1.0 + aSeed.w * 2.0) + aSeed.y * 30.0;
  vec4 seen = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * seen;
  gl_PointSize = uSize * (0.55 + aSeed.w * 0.9) * uScale / -seen.z;
}
`;

const FRAGMENT = /* glsl */ `
uniform int uShape;
uniform float uAlpha;
varying vec3 vColour;
varying float vLife;
varying float vSpin;
void main() {
  vec2 q = gl_PointCoord * 2.0 - 1.0;
  float r = length(q);
  float a = 0.0;
  vec3 c = vColour;
  if (uShape == 0) a = exp(-r * r * 4.5) * smoothstep(1.0, 0.7, r);
  else if (uShape == 1) {
    a = smoothstep(1.0, 0.92, r) * (0.16 + 0.84 * smoothstep(0.62, 0.95, r));
    a = max(a, smoothstep(0.24, 0.12, length(q - vec2(-0.38, -0.42))));
  } else if (uShape == 2) a = smoothstep(0.1, 0.03, abs(q.x + q.y * 0.1)) * smoothstep(1.0, 0.2, abs(q.y));
  else if (uShape == 3) {
    float s = sin(vSpin), k = cos(vSpin);
    vec2 u = mat2(k, -s, s, k) * q;
    u.y /= max(0.25, abs(sin(vSpin * 0.7)));
    a = smoothstep(1.0, 0.9, length(vec2(u.x * 1.05, u.y * 2.0)) + abs(u.x) * 0.1);
    c *= 0.82 + 0.18 * u.y;
  } else {
    float beam = max(0.0, 1.0 - abs(q.x) * 9.0 * (0.3 + r)) * max(0.0, 1.0 - abs(q.y)) + max(0.0, 1.0 - abs(q.y) * 9.0 * (0.3 + r)) * max(0.0, 1.0 - abs(q.x));
    a = min(1.0, exp(-r * r * 26.0) * 1.4 + beam * 0.6) * smoothstep(1.0, 0.6, r);
  }
  gl_FragColor = vec4(c, a * vLife * uAlpha);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

/** Whatever is floating in the air: pollen, bubbles, rain or fireflies. */
export class Motes {
  readonly points: Points<BufferGeometry, ShaderMaterial>;
  private readonly scale: IUniform<number> = { value: 800 };

  constructor(air: Air, size: { readonly width: number; readonly height: number; readonly depth: number }, seed: number, rise: IUniform<number>) {
    const { shape, count, size: big, colours, drift, period, wander, shines, alpha } = RECIPES[air];
    const random = dice(seed + shape * 17 + count);
    const at = new Float32Array(count * 3);
    const seeds = new Float32Array(count * 4);
    const paint = new Float32Array(count * 3);
    const colour = new Color();
    for (let i = 0; i < count; i += 1) {
      const high = air === 'mist' ? 0.25 + random() * 0.3 : 0.15 + random() * size.height;
      // Stars keep to the back, behind everybody.
      const deep = shape === 4 ? -size.depth * (0.55 + random() * 0.45) : (random() * 2 - 1) * size.depth;
      at.set([(random() * 2 - 1) * size.width, shape === 4 ? size.height * (0.35 + random() * 0.75) : high, deep], i * 3);
      seeds.set([random(), random(), random(), random()], i * 4);
      colour.set(colours[i % colours.length] ?? '#ffffff').toArray(paint, i * 3);
    }
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(at, 3));
    geometry.setAttribute('aSeed', new BufferAttribute(seeds, 4));
    geometry.setAttribute('aColour', new BufferAttribute(paint, 3));
    const material = new ShaderMaterial({
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      transparent: true,
      depthWrite: false,
      blending: shines ? AdditiveBlending : NormalBlending,
      uniforms: {
        uTime: toyUniforms.uTime,
        uRise: rise,
        uScale: this.scale,
        uDrift: { value: drift },
        uPeriod: { value: period },
        uWander: { value: wander },
        uSize: { value: big },
        uShape: { value: shape },
        uAlpha: { value: alpha },
      },
    });
    this.points = new Points(geometry, material);
    this.points.frustumCulled = false;
    this.points.renderOrder = 5;
  }

  /** `pixels` is how tall something one unit high would be, one unit away. */
  setScale(pixels: number): void {
    this.scale.value = pixels;
  }

  dispose(): void {
    this.points.geometry.dispose();
    retire(this.points.material);
    this.points.removeFromParent();
  }
}
