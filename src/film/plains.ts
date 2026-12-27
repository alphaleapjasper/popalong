import { Color, Group, LatheGeometry, Mesh, MeshBasicMaterial, ShadowMaterial, Vector2, Vector3 } from 'three';
import { RAD } from './Film';
import { spot } from './street';

const { cos, sin } = Math;
const sunAt = (right: number, high: number): Vector3 => new Vector3(sin(right * RAD) * cos(high * RAD), sin(high * RAD), -cos(right * RAD) * cos(high * RAD));

/** The clearing where the lion lives. The same numbers are in studio/shots/savanna.py, where it grows. */
export const PLAINS = { plate: { left: -58, right: 58, bottom: -38, top: 46 }, eye: new Vector3(0, 0.78, 0) } as const;

/** One side of the clearing at one hour: where the sun is, as one sees it, and how strong it is. */
export interface Watch {
  readonly page: 1 | 2 | 3 | 4 | 5;
  readonly sun: Vector3;
  readonly power: number;
  readonly tint: readonly [number, number, number];
  readonly shade: number;
  readonly fill?: number;
}
export const WATCHES = {
  1: { page: 1, sun: sunAt(22, 58), power: 7, tint: [1, 0.93, 0.80], shade: 0.50, fill: 1.25 },
  2: { page: 2, sun: sunAt(-62, 30), power: 10.5, tint: [1, 0.86, 0.66], shade: 0.66, fill: 1.3 },
  3: { page: 3, sun: sunAt(58, 36), power: 10.5, tint: [1, 0.90, 0.74], shade: 0.66, fill: 1.3 },
  4: { page: 4, sun: sunAt(-70, 22), power: 9, tint: [1, 0.78, 0.56], shade: 0.62, fill: 1.3 },
  5: { page: 5, sun: sunAt(13, 8), power: 11, tint: [1, 0.60, 0.32], shade: 0.60, fill: 1.7 },
} as const satisfies Record<number, Watch>;
/** On top of the hill that the termites have built. */
export const HILLS = { 1: spot(1.12, 2.95, 0.34), 2: spot(-1.18, 3.05, 0.30), 3: spot(1.20, 3.00, 0.32), 4: spot(-1.20, 3.05, 0.34), 5: spot(-1.16, 3.00, 0.32) } as const;

/** The hill is only in the picture, but it hides whoever is behind it, and catches their shadows. */
export function hill(page: Watch['page'], dark: number): Group {
  const all = new Group();
  const { x, y, z } = HILLS[page];
  const line = ([[0.34, -0.02], [0.235, 0.22], [0.175, 0.58], [0.140, 0.90], [0.115, 0.985], [0.070, 1.0], [0.001, 1.0]] as const).map(([r, h]) => new Vector2(r, h * y));
  for (const [material, k] of [[new MeshBasicMaterial({ colorWrite: false }), 0.96], [new ShadowMaterial({ color: new Color(0.05, 0.022, 0.014), opacity: dark, depthWrite: false }), 1.0]] as const) {
    const mesh = new Mesh(new LatheGeometry(line.map((p) => new Vector2(p.x * k, p.y)), 48), material);
    mesh.position.set(x, 0, z);
    mesh.receiveShadow = k === 1;
    mesh.renderOrder = k === 1 ? -2 : -3;
    all.add(mesh);
  }
  return all;
}
