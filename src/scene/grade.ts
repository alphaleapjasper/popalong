import { ShaderChunk } from 'three';

/**
 * The colour grade, used by every picture: a little more contrast and richer colour, with bright things rolling off
 * gently instead of turning grey. It has to be in place before the first material is made.
 */
const GRADE = /* glsl */ `
vec3 CustomToneMapping(vec3 color) {
  color *= toneMappingExposure;
  float light = dot(color, vec3(0.2126, 0.7152, 0.0722));
  color = max(mix(vec3(light), color, 1.14), vec3(0.0));
  color = 0.32 * pow(color / 0.32, vec3(1.13));
  // Roll off by the brightest channel, so that a bright red stays red.
  float peak = max(color.r, max(color.g, color.b));
  const float start = 0.72;
  if (peak > start) {
    float d = 1.0 - start;
    float rolled = 1.0 - d * d / (peak + d - start);
    color *= rolled / peak;
    color = mix(color, vec3(rolled), 1.0 - 1.0 / (0.1 * (peak - rolled) + 1.0));
  }
  return color;
}`;

/** Works backwards through the grade, so that a finished photograph comes out just as it went in. */
export const UNGRADE = /* glsl */ `
vec3 ungraded(vec3 c) {
  float peak = max(c.r, max(c.g, c.b));
  if (peak > 0.72) {
    float r = min(peak, 0.9); // Any brighter and white paper would start to glow.
    c *= (0.0784 / (1.0 - r) + 0.44) / peak;
  }
  c = 0.32 * pow(c / 0.32, vec3(1.0 / 1.13));
  float light = dot(c, vec3(0.2126, 0.7152, 0.0722));
  return max(mix(vec3(light), c, 1.0 / 1.14), vec3(0.0));
}`;

export function applyGrade(): void {
  const chunks = ShaderChunk as Record<string, string>;
  chunks.tonemapping_pars_fragment = (chunks.tonemapping_pars_fragment ?? '').replace('vec3 CustomToneMapping( vec3 color ) { return color; }', GRADE);
}
