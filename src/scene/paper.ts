import {
  BackSide,
  BufferAttribute,
  BufferGeometry,
  Color,
  DoubleSide,
  ExtrudeGeometry,
  FrontSide,
  MeshLambertMaterial,
  PlaneGeometry,
  Shape,
  ShapeGeometry,
  Texture,
} from 'three';

export const PAPER = '#fbf5e8';
const PAPER_BACK = '#efe6d3';
const CUT_EDGE = 0.45;

/** Printed face of a cut-out. Edges are smoothed by the multisampled framebuffer. */
export function cutoutFront(map: Texture): MeshLambertMaterial {
  // Paper is so thin that its lit side has to cast the shadow.
  return new MeshLambertMaterial({ map, alphaTest: CUT_EDGE, alphaToCoverage: true, side: FrontSide, shadowSide: DoubleSide });
}

/** The plain, unprinted back of the same cut-out. */
export function cutoutBack(map: Texture): MeshLambertMaterial {
  const material = new MeshLambertMaterial({ map, alphaTest: CUT_EDGE, alphaToCoverage: true, side: BackSide });
  const colour = new Color(PAPER_BACK);
  material.onBeforeCompile = (shader) => {
    shader.uniforms.paperBack = { value: colour };
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 paperBack;')
      .replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb = paperBack;');
  };
  material.customProgramCacheKey = () => 'paper-back';
  return material;
}

/** A unit-square sheet standing on its bottom edge, with enough rows to curl. */
export function sheetGeometry(): PlaneGeometry {
  const sheet = new PlaneGeometry(1, 1, 4, 8);
  sheet.translate(0, 0.5, 0);
  return sheet;
}

/** Curls a sheet towards the reader, more towards the top. */
export function curlSheet(sheet: BufferGeometry, bend: number): void {
  const position = sheet.getAttribute('position') as BufferAttribute;
  for (let i = 0; i < position.count; i += 1) {
    const up = position.getY(i);
    position.setZ(i, bend * up * up);
  }
  position.needsUpdate = true;
}

export interface PageGeometry {
  readonly front: BufferGeometry;
  readonly back: BufferGeometry;
  readonly edge: BufferGeometry;
}

/**
 * A stiff page hinged at x = 0. The front faces up when it lies on the right, and carries the right
 * half of a spread; the back carries the left half of the next one.
 */
export function pageGeometry(width: number, depth: number, thickness: number, corner = 0.16): PageGeometry {
  const half = depth / 2;
  const outline = new Shape();
  outline.moveTo(0, -half);
  outline.lineTo(width - corner, -half);
  outline.quadraticCurveTo(width, -half, width, -half + corner);
  outline.lineTo(width, half - corner);
  outline.quadraticCurveTo(width, half, width - corner, half);
  outline.lineTo(0, half);
  outline.closePath();

  const front = new ShapeGeometry(outline, 6);
  front.rotateX(-Math.PI / 2);
  front.translate(0, thickness / 2 + 0.001, 0);
  const back = new ShapeGeometry(outline, 6);
  back.rotateX(Math.PI / 2);
  back.translate(0, -thickness / 2 - 0.001, 0);
  layOutPrint(front, width, depth, 1);
  layOutPrint(back, width, depth, -1);

  const edge = new ExtrudeGeometry(outline, { depth: thickness, bevelEnabled: false, curveSegments: 6 });
  edge.rotateX(-Math.PI / 2);
  edge.translate(0, -thickness / 2, 0);
  return { front, back, edge };
}

function layOutPrint(face: BufferGeometry, width: number, depth: number, side: 1 | -1): void {
  const position = face.getAttribute('position') as BufferAttribute;
  const uv = face.getAttribute('uv') as BufferAttribute;
  for (let i = 0; i < position.count; i += 1) {
    uv.setXY(i, 0.5 + (side * position.getX(i)) / (2 * width), 0.5 - position.getZ(i) / depth);
  }
}

/** Remaps a page face so it shows a whole picture (a cover) instead of half a spread. */
export function showWholePicture(face: BufferGeometry, width: number, depth: number, pictureAspect: number): void {
  const position = face.getAttribute('position') as BufferAttribute;
  const uv = face.getAttribute('uv') as BufferAttribute;
  const crop = Math.min(1, width / depth / pictureAspect);
  for (let i = 0; i < position.count; i += 1) {
    uv.setXY(i, 0.5 + (position.getX(i) / width - 0.5) * crop, 0.5 - position.getZ(i) / depth);
  }
  uv.needsUpdate = true; // The book may have been on show for a while before its cover arrived.
}
