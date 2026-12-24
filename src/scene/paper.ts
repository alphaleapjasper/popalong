import { BufferAttribute, BufferGeometry, DoubleSide, ExtrudeGeometry, MeshDepthMaterial, MeshStandardMaterial, Shape, type Texture } from 'three';
import { CURL, curlUniforms, type Curl } from './matter';

export const PAPER = '#e9e0cb';

type Outline = readonly (readonly [x: number, z: number])[];

/** Half a rounded rectangle: from the gutter, round the outside, and back to the gutter. */
function pageOutline(width: number, depth: number, corner: number, steps: number): Outline {
  const half = depth / 2;
  const run = Array.from({ length: steps }, (_, i) => (i / steps) * (width - corner));
  const bend = Array.from({ length: 7 }, (_, i) => (i / 6) * (Math.PI / 2));
  const far = [...run.map((x) => [x, -half] as const), ...bend.map((a) => [width - corner + Math.sin(a) * corner, -half + corner - Math.cos(a) * corner] as const)];
  return [...far, ...far.map(([x, z]) => [x, -z] as const).reverse()];
}

/** A sheet of paper with enough creases across it to curl smoothly. `up` says which way its printed side faces. */
function face(width: number, depth: number, corner: number, height: number, up: 1 | -1): BufferGeometry {
  const steps = 26;
  const half = depth / 2;
  const points: number[] = [];
  const uvs: number[] = [];
  const faces: number[] = [];
  for (let i = 0; i <= steps; i += 1) {
    // Finer towards the outside, where the corners are.
    const x = width * (1 - (1 - i / steps) ** 1.5);
    const over = Math.max(0, x - (width - corner));
    const reach = half - (corner - Math.sqrt(Math.max(0, corner * corner - over * over)));
    for (const z of [-reach, reach]) {
      points.push(x, height, z);
      uvs.push(x / width, 0.5 - z / depth);
    }
    if (i < steps) {
      const a = i * 2;
      faces.push(...(up > 0 ? [a, a + 1, a + 2, a + 1, a + 3, a + 2] : [a, a + 2, a + 1, a + 1, a + 2, a + 3]));
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
  geometry.setAttribute('uv', new BufferAttribute(new Float32Array(uvs), 2));
  geometry.setAttribute('normal', new BufferAttribute(new Float32Array(points.length).map((_, i) => (i % 3 === 1 ? up : 0)), 3));
  geometry.setIndex(faces);
  return geometry;
}

function rim(outline: Outline, thickness: number): BufferGeometry {
  const points: number[] = [];
  const normals: number[] = [];
  const faces: number[] = [];
  outline.forEach(([x, z], i) => {
    const [ax, az] = outline[Math.max(0, i - 1)] ?? [x, z];
    const [bx, bz] = outline[Math.min(outline.length - 1, i + 1)] ?? [x, z];
    const long = Math.hypot(bx - ax, bz - az) || 1;
    for (const y of [thickness / 2, -thickness / 2]) {
      points.push(x, y, z);
      normals.push((bz - az) / long, 0, -(bx - ax) / long);
    }
    if (i < outline.length - 1) faces.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
  });
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
  geometry.setAttribute('normal', new BufferAttribute(new Float32Array(normals), 3));
  geometry.setIndex(faces);
  return geometry;
}

export interface PageGeometry {
  readonly front: BufferGeometry;
  readonly back: BufferGeometry;
  readonly edge: BufferGeometry;
}

/** A page hinged at x = 0. The front faces up when it lies on the right. */
export function pageGeometry(width: number, depth: number, thickness: number, corner = 0.16): PageGeometry {
  return {
    front: face(width, depth, corner, thickness / 2, 1),
    back: face(width, depth, corner, -thickness / 2, -1),
    edge: rim(pageOutline(width, depth, corner, 26), thickness),
  };
}

/** A stiff cover board with soft edges. */
export function boardGeometry(width: number, depth: number, thickness: number, corner = 0.2): BufferGeometry {
  const half = depth / 2;
  const soft = thickness * 0.36;
  const [w, h] = [width - soft, half - soft];
  const outline = new Shape();
  outline.moveTo(0, -h);
  outline.lineTo(w - corner, -h);
  outline.quadraticCurveTo(w, -h, w, -h + corner);
  outline.lineTo(w, h - corner);
  outline.quadraticCurveTo(w, h, w - corner, h);
  outline.lineTo(0, h);
  outline.closePath();
  const board = new ExtrudeGeometry(outline, { depth: thickness - soft * 2, bevelEnabled: true, bevelThickness: soft, bevelSize: soft, bevelSegments: 4, curveSegments: 10 });
  board.rotateX(-Math.PI / 2);
  board.translate(0, -thickness / 2 + soft, 0);
  return board;
}

/** Makes a page face show the middle of a picture that may be wider than it is. */
export function showWholePicture(picture: BufferGeometry, width: number, depth: number, pictureAspect: number): void {
  const uv = picture.getAttribute('uv') as BufferAttribute;
  const position = picture.getAttribute('position') as BufferAttribute;
  const crop = Math.min(1, width / depth / pictureAspect);
  for (let i = 0; i < uv.count; i += 1) uv.setXY(i, 0.5 + (position.getX(i) / width - 0.5) * crop, 0.5 - position.getZ(i) / depth);
  uv.needsUpdate = true; // The book may have been on show for a while before its cover arrived.
}

/** Paper that curls as it is turned. Seen from the side, a stiff page is many thin sheets pressed together. */
export function pageMaterial(curl: Curl, map?: Texture, side = false): MeshStandardMaterial {
  const material = new MeshStandardMaterial({ color: PAPER, roughness: 0.92, shadowSide: DoubleSide, ...(map ? { map } : {}) });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, curlUniforms(curl));
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${CURL}`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal = curledNormal(objectNormal, position);')
      .replace('#include <begin_vertex>', 'vec3 transformed = curled(position);');
    if (!side) return;
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSheet;').replace('vec3 transformed = curled(position);', 'vec3 transformed = curled(position);\nvSheet = position;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vSheet;')
      .replace('#include <color_fragment>', 'float sheet = vSheet.y * 330.0 + 0.5 * sin(vSheet.x * 9.0 + vSheet.z * 7.0);\ndiffuseColor.rgb *= vec3(0.86, 0.82, 0.74) * (0.9 + 0.16 * sin(sheet * 1.7) * sin(sheet) + 0.05 * sin((vSheet.x + vSheet.z) * 310.0 + sheet * 4.0));');
  };
  material.customProgramCacheKey = () => (side ? 'curling-page-side' : 'curling-page');
  return material;
}

/** The shadow of a curling page. */
export function pageShadow(curl: Curl): MeshDepthMaterial {
  const material = new MeshDepthMaterial();
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, curlUniforms(curl));
    shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${CURL}`).replace('#include <begin_vertex>', 'vec3 transformed = curled(position);');
  };
  material.customProgramCacheKey = () => 'curling-page-shadow';
  return material;
}
