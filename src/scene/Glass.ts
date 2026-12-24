import { BufferGeometry, Color, MeshStandardMaterial, SkinnedMesh, type BufferAttribute } from 'three';
import { drawing } from './matter';
import type { Model } from './models';

let pane: MeshStandardMaterial | null = null;

/** Window glass: you see in from the front, and the street in it from the side. */
function glassMaterial(): MeshStandardMaterial {
  const material = new MeshStandardMaterial({ color: new Color('#0b1110'), roughness: 0.03, metalness: 0, transparent: true, depthWrite: false, premultipliedAlpha: true, envMapIntensity: 1.25 });
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <opaque_fragment>', 'float glancing = pow(1.0 - saturate(abs(dot(normal, normalize(vViewPosition)))), 3.0);\ndiffuseColor.a = mix(0.34, 0.96, glancing);\n#include <opaque_fragment>')
      // What it reflects is not dimmed by how clear it is.
      .replace('#include <premultiplied_alpha_fragment>', '');
  };
  material.customProgramCacheKey = () => 'glass';
  return material;
}

/** The windows of a model, if it has any. They move with the same bones as the rest of it. */
export function glassFor({ mesh: { geometry } }: Model, body: SkinnedMesh): SkinnedMesh | null {
  const faces = geometry.userData.glass as BufferAttribute | undefined;
  if (drawing.byHand || !faces) return null;
  let panes = geometry.userData.panes as BufferGeometry | undefined;
  if (!panes) {
    panes = new BufferGeometry();
    for (const name of ['position', 'normal', 'skinIndex', 'skinWeight']) panes.setAttribute(name, geometry.getAttribute(name));
    panes.setIndex(faces);
    geometry.userData.panes = panes;
  }
  pane ??= glassMaterial();
  const glass = new SkinnedMesh(panes, pane);
  glass.bind(body.skeleton, body.bindMatrix);
  glass.frustumCulled = false;
  glass.renderOrder = 2;
  return glass;
}
