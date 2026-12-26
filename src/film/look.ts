import { ShaderChunk, type Material } from 'three';
/**
 * How light becomes a picture. studio/shots/lab.py does the same to whatever was drawn beforehand, so that nobody can tell what is
 * alive and what is not. Everything until the very last step is light, not colour.
 */

/** Light is kept in pictures as a logarithm, because a lamp can be a thousand times as bright as the ground. */
export const UNLOG = /* glsl */ `
  uniform vec2 uLog;
  vec3 unlogged(vec3 v) { return (exp2(v * uLog.x) - 1.0) / uLog.y; }
`;
/** By day, and by night, when most of the picture is dark and needs the finer steps. */
export const LOGS = { day: [9.5868, 16], night: [14.2289, 400] } as const;

/** After the curve of AgX by Troy Sobotka, fitted by Benjamin Wrensch, with a little more punch. */
export const FILM = /* glsl */ `
  vec3 film(vec3 light, float contrast) {
    const mat3 into = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
    const mat3 back = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
    vec3 x = into * max(light, 0.0);
    x = clamp((log2(max(x, 1e-10)) + 12.47393) / 16.5, 0.0, 1.0);
    vec3 x2 = x * x, x4 = x2 * x2;
    x = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232;
    float luma = pow(max(dot(x, vec3(0.2126, 0.7152, 0.0722)), 0.0), 1.22 * contrast);
    x = pow(max(x, 0.0), vec3(1.22 * contrast));
    return clamp(back * (luma + (x - luma) * 1.28), 0.0, 1.0);
  }
`;

/** Air between the camera and something far away. */
export const HAZE = /* glsl */ `
  uniform vec3 uHaze;
  uniform float uHazeFar;
  vec3 hazed(vec3 light, float far) { return mix(light, uHaze, min(1.0 - exp(-far / uHazeFar), 0.93)); }
`;

/** The whole text of a shader, with everything that it only mentions written out. */
const writtenOut = (text: string): string => text.replace(/^[ \t]*#include +<([\w\d./]+)>/gm, (_, name: keyof typeof ShaderChunk) => writtenOut(ShaderChunk[name]));

/** Keeps the sun on a thin edge from being so bright that the edge breaks up into white dots. Chain it after anything else a material does to its shader. */
export function tame(material: Material, most: number): void {
  const before = material.onBeforeCompile.bind(material);
  material.onBeforeCompile = (shader, renderer) => {
    before(shader, renderer);
    shader.fragmentShader = writtenOut(shader.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>\ngl_FragColor.rgb *= min(1.0, ${most.toFixed(2)} / max(0.001, max(gl_FragColor.r, max(gl_FragColor.g, gl_FragColor.b))));`)).replace(/^(\s*)varying /gm, '$1centroid varying ');
    // At the edge of something, a pixel is only half covered. Without this it would be coloured as if the surface went on outside its edge.
    shader.vertexShader = writtenOut(shader.vertexShader).replace(/^(\s*)varying /gm, '$1centroid varying ');
  };
  material.customProgramCacheKey = () => `${material.name}-${most}`;
}
