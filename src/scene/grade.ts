import { ShaderChunk } from 'three';

/**
 * How film answers to light, used by every picture: deep but open shadows, a straight middle, and highlights that roll
 * off into white instead of clipping. It has to be in place before the first material is made.
 */
const FILM = /* glsl */ `
const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);
const float BLEND = 0.09;
const float RICH = 1.13;
`;

const GRADE = /* glsl */ `
${FILM}
vec3 CustomToneMapping(vec3 color) {
  color *= toneMappingExposure;
  // Strong colours spill into the other layers of the film, which is why bright things go pale.
  color = max(mix(color, vec3(dot(color, LUMA)), BLEND), vec3(0.0));
  color = (color * (2.51 * color + 0.03)) / (color * (2.43 * color + 0.59) + 0.14);
  color = mix(vec3(dot(color, LUMA)), color, RICH);
  return clamp(color, 0.0, 1.0);
}`;

/** Works backwards through the film, so that a finished photograph comes out just as it went in. */
export const UNGRADE = /* glsl */ `
vec3 ungraded(vec3 c) {
  c = clamp(mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, 1.0 / 1.13), 0.0, 0.965);
  vec3 a = 2.43 * c - 2.51, b = 0.59 * c - 0.03;
  c = (-b - sqrt(max(b * b - 0.56 * a * c, 0.0))) / (2.0 * a);
  float grey = dot(c, vec3(0.2126, 0.7152, 0.0722));
  return max((c - grey * 0.09) / 0.91, vec3(0.0));
}`;

export function applyGrade(): void {
  const chunks = ShaderChunk as Record<string, string>;
  chunks.tonemapping_pars_fragment = (chunks.tonemapping_pars_fragment ?? '').replace('vec3 CustomToneMapping( vec3 color ) { return color; }', GRADE);
}
