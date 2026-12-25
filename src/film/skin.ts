import { CustomBlending, MeshPhysicalMaterial, OneFactor, OneMinusSrcAlphaFactor, ShaderChunk, type MeshStandardMaterial } from 'three';

/**
 * Light goes into skin and comes out again a few millimetres further on, red more so than green, and green more so than blue. So red light
 * creeps round into the shade and does not see the pores, while blue light shows every one of them.
 */
const SCATTER = /* glsl */ `
  /** How open the place is. Shadows are too coarse for a nostril, or for the edge of her cap. */
  float open = 1.0;
  vec3 scattered(vec3 fine, vec3 toLight) {
    vec3 smoothly = normalize(vNormal);
    float a = dot(smoothly, toLight), b = dot(fine, toLight);
    vec3 facing = vec3(mix(a, b, 0.42), mix(a, b, 0.72), mix(a, b, 0.92));
    const vec3 round = vec3(0.25, 0.12, 0.08);
    vec3 lit = clamp((facing + round) / (1.0 + round), 0.0, 1.0);
    return lit * lit * (3.0 - 2.0 * lit) * 0.35 + lit * 0.65;
  }
`;

export function skin(from: MeshStandardMaterial): MeshPhysicalMaterial {
  const material = Object.assign(new MeshPhysicalMaterial(), {
    name: 'skin', map: from.map, normalMap: from.normalMap, roughnessMap: from.roughnessMap, aoMap: from.aoMap ?? from.roughnessMap, aoMapIntensity: 1, roughness: 0.84, metalness: 0,
    ior: 1.42, specularIntensity: 1, sheen: 0.35, sheenRoughness: 0.42, normalScale: from.normalScale.clone().multiplyScalar(0.8),
  });
  // The down on her cheeks, that one only sees against the light.
  material.sheenColor.setRGB(0.42, 0.26, 0.18);
  // The photograph was taken in warm light, and there is enough of that here.
  material.color.setRGB(0.98, 1.13, 1.32);
  material.onBeforeCompile = (shader) => {
    const swap = (text: string, from: string, to: string): string => {
      if (!text.includes(from)) throw new Error(`three.js does not light a surface the way it used to: ${from}`);
      return text.replace(from, to);
    };
    let lights = swap(ShaderChunk.lights_physical_pars_fragment, 'void RE_Direct_Physical', `${SCATTER}\nvoid RE_Direct_Physical`);
    lights = swap(lights, 'vec3 irradiance = dotNL * directLight.color;', 'vec3 irradiance = open * dotNL * directLight.color;');
    lights = swap(lights, 'reflectedLight.directDiffuse += irradiance * diffuseBRDF', 'reflectedLight.directDiffuse += open * scattered( geometryNormal, directLight.direction ) * directLight.color * diffuseBRDF');
    shader.fragmentShader = swap(shader.fragmentShader, '#include <lights_physical_pars_fragment>', lights);
    shader.fragmentShader = swap(shader.fragmentShader, '#include <lights_fragment_begin>', 'open = smoothstep(0.2, 0.7, texture2D(aoMap, vAoMapUv).r);\n#include <lights_fragment_begin>');
  };
  return material;
}

/** The film of water on her eyes: nothing but what it reflects, and the shade of her lids. */
export function wet(): MeshPhysicalMaterial {
  const material = Object.assign(new MeshPhysicalMaterial(), { name: 'wet', roughness: 0.05, metalness: 0, ior: 1.38, envMapIntensity: 0.55, transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, blendSrcAlpha: OneFactor, blendDstAlpha: OneMinusSrcAlphaFactor });
  material.color.setRGB(0, 0, 0);
  material.onBeforeCompile = (shader) => {
    // How much light gets in between her lids was measured, and is kept where a picture would have its place.
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying float vOpen;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOpen = uv.x;');
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vOpen;').replace('#include <opaque_fragment>', 'float shade = 1.0 - clamp(vOpen, 0.0, 1.0);\ngl_FragColor = vec4(outgoingLight * (1.0 - shade * 0.8), shade * 0.86);');
  };
  return material;
}
