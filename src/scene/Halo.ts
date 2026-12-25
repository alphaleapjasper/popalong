import { CustomBlending, Mesh, OneFactor, OneMinusSrcAlphaFactor, PlaneGeometry, ShaderMaterial, type Vector3Tuple } from 'three';
import { drawing, toyUniforms } from './matter';

/** What a model says about its glow: where its middle is, how big it is, and how hot. */
export interface Glow {
  readonly at: Vector3Tuple;
  readonly wide: number;
  /** 0 is a star that is hardly awake, 1 is the middle of the day. */
  readonly hot: number;
}

/** How far the glow reaches, counted in stars. */
const REACH = 3.4;

const VERTEX = /* glsl */ `
varying vec2 vSpot;
void main() {
  vSpot = position.xy * ${REACH.toFixed(1)};
  // It always faces the reader, however the star turns.
  vec4 middle = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0);
  middle.xy += position.xy * length(modelMatrix[0].xyz);
  gl_Position = projectionMatrix * middle;
}`;

const FRAGMENT = /* glsl */ `
uniform float uTime;
uniform float uHot;
varying vec2 vSpot;
float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
  vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
void main() {
  float d = length(vSpot);
  if (d > ${REACH.toFixed(1)} || d < 0.9) discard;
  vec2 way = vSpot / d;
  float out_ = max(0.0, d - 1.0);
  float t = uTime * 0.12;
  // Gas streams outwards in long threads, finer near the star.
  float threads = noise(vec3(way * 5.0, out_ * 0.8 - t)) * 0.6 + noise(vec3(way * 14.0, out_ * 1.3 - t * 1.6)) * 0.4;
  // Close to the edge it burns, and leaps up in arcs.
  float reach = 0.022 + 0.42 * pow(noise(vec3(way * 3.6, t * 1.4)), 4.0) + 0.06 * noise(vec3(way * 24.0, t * 3.0 - out_ * 6.0));
  float fire = smoothstep(reach, reach * 0.12, out_) * (0.55 + 0.6 * noise(vec3(vSpot * 11.0, t * 4.0)));
  float air = exp(-out_ * 2.1) * 0.34 + exp(-out_ * 7.0) * 0.5;
  float corona = air * (0.35 + 1.1 * threads * threads);
  float edge = smoothstep(${REACH.toFixed(1)}, ${(REACH * 0.5).toFixed(1)}, d);
  vec3 ember = mix(vec3(1.0, 0.16, 0.02), vec3(1.0, 0.5, 0.12), uHot);
  vec3 white = mix(vec3(1.0, 0.42, 0.1), vec3(1.0, 0.86, 0.55), uHot);
  vec3 light = (ember * corona * mix(1.0, 1.7, uHot) + white * exp(-out_ * 9.0) * 0.5 * uHot) * edge + mix(ember, white, 0.45) * fire * mix(1.7, 2.6, uHot);
  gl_FragColor = vec4(light, fire * 0.75);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

const plane = new PlaneGeometry(2, 2);

/** The glow round a star: flames at its edge, threads of gas further out, and light in the air. One picture, facing the reader. */
export function haloFor(glow: unknown): Mesh<PlaneGeometry, ShaderMaterial> | null {
  if (!glow || drawing.byHand) return null;
  const { at, wide, hot } = glow as Glow;
  const material = new ShaderMaterial({
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    uniforms: { uTime: toyUniforms.uTime, uHot: { value: hot } },
    transparent: true,
    depthWrite: false,
    blending: CustomBlending,
    blendSrc: OneFactor,
    blendDst: OneMinusSrcAlphaFactor,
  });
  const halo = new Mesh(plane, material);
  halo.position.set(...at);
  halo.scale.setScalar(wide * REACH);
  halo.renderOrder = 2;
  halo.frustumCulled = false;
  return halo;
}
