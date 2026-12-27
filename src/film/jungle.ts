import { CatmullRomCurve3, Color, Group, Mesh, MeshBasicMaterial, ShadowMaterial, TubeGeometry, Vector3 } from 'three';
import type { Bough } from './Coco';
import { RAD } from './Film';
import { spot } from './street';

const { cos, sin } = Math;
const sunAt = (right: number, high: number): Vector3 => new Vector3(sin(right * RAD) * cos(high * RAD), sin(high * RAD), -cos(right * RAD) * cos(high * RAD));

/** The jungle. The same numbers are in studio/shots/jungle.py, where it grows. */
export const JUNGLE = { plate: { left: -58, right: 58, bottom: -38, top: 46 }, eye: new Vector3(0, 1.20, 0) } as const;

/** Where the bough is on each page: right, ahead, how high its middle is, and how thick it is. */
const BOUGHS: Readonly<Record<number, readonly (readonly [number, number, number, number])[]>> = {
  1: [[-1.884, 1.385, 0.815, 0.055], [-1.66, 1.318, 0.851, 0.051], [-1.454, 1.26, 0.881, 0.048], [-1.263, 1.211, 0.904, 0.045], [-1.085, 1.169, 0.922, 0.043], [-0.916, 1.134, 0.936, 0.041], [-0.754, 1.105, 0.946, 0.039], [-0.595, 1.082, 0.952, 0.038], [-0.437, 1.063, 0.956, 0.037], [-0.278, 1.048, 0.959, 0.036], [-0.119, 1.038, 0.96, 0.035], [0.037, 1.031, 0.962, 0.035], [0.19, 1.029, 0.964, 0.034], [0.339, 1.032, 0.967, 0.034], [0.485, 1.041, 0.972, 0.033], [0.635, 1.057, 0.98, 0.032], [0.793, 1.083, 0.992, 0.031], [0.964, 1.121, 1.006, 0.03], [1.153, 1.172, 1.026, 0.029], [1.367, 1.239, 1.05, 0.028], [1.609, 1.322, 1.08, 0.026], [1.885, 1.426, 1.117, 0.024]],
  2: [[-1.83, 1.295, 0.987, 0.051], [-1.585, 1.25, 0.974, 0.048], [-1.363, 1.209, 0.963, 0.046], [-1.161, 1.173, 0.953, 0.044], [-0.976, 1.141, 0.946, 0.042], [-0.804, 1.113, 0.941, 0.04], [-0.643, 1.09, 0.937, 0.039], [-0.49, 1.07, 0.935, 0.038], [-0.341, 1.054, 0.935, 0.037], [-0.195, 1.042, 0.936, 0.036], [-0.05, 1.034, 0.938, 0.036], [0.095, 1.029, 0.94, 0.035], [0.241, 1.029, 0.94, 0.035], [0.39, 1.033, 0.939, 0.035], [0.543, 1.042, 0.935, 0.034], [0.704, 1.057, 0.929, 0.034], [0.876, 1.081, 0.92, 0.033], [1.061, 1.112, 0.908, 0.032], [1.263, 1.155, 0.893, 0.031], [1.485, 1.208, 0.875, 0.03], [1.73, 1.274, 0.853, 0.029]],
  3: [[-1.85, 1.44, 1.093, 0.026], [-1.593, 1.343, 1.057, 0.028], [-1.363, 1.263, 1.028, 0.029], [-1.158, 1.197, 1.006, 0.031], [-0.971, 1.145, 0.988, 0.032], [-0.798, 1.105, 0.975, 0.033], [-0.635, 1.075, 0.966, 0.034], [-0.475, 1.054, 0.959, 0.034], [-0.316, 1.041, 0.955, 0.035], [-0.153, 1.034, 0.953, 0.035], [0.015, 1.033, 0.951, 0.036], [0.183, 1.037, 0.949, 0.036], [0.351, 1.047, 0.947, 0.036], [0.516, 1.062, 0.945, 0.037], [0.678, 1.082, 0.941, 0.038], [0.839, 1.109, 0.934, 0.04], [1.003, 1.143, 0.925, 0.042], [1.174, 1.185, 0.912, 0.044], [1.356, 1.236, 0.894, 0.047], [1.551, 1.297, 0.872, 0.05], [1.765, 1.369, 0.843, 0.052]],
  4: [[-1.886, 1.154, 0.786, 0.055], [-1.621, 1.133, 0.807, 0.052], [-1.379, 1.114, 0.826, 0.05], [-1.157, 1.097, 0.843, 0.048], [-0.952, 1.081, 0.859, 0.045], [-0.76, 1.067, 0.872, 0.043], [-0.578, 1.055, 0.883, 0.041], [-0.403, 1.045, 0.891, 0.04], [-0.232, 1.037, 0.897, 0.039], [-0.062, 1.031, 0.901, 0.038], [0.106, 1.027, 0.902, 0.037], [0.272, 1.026, 0.904, 0.037], [0.435, 1.028, 0.904, 0.036], [0.596, 1.034, 0.906, 0.036], [0.756, 1.043, 0.909, 0.035], [0.918, 1.059, 0.913, 0.034], [1.086, 1.081, 0.919, 0.033], [1.263, 1.113, 0.928, 0.031], [1.453, 1.154, 0.939, 0.03], [1.658, 1.207, 0.954, 0.028], [1.882, 1.273, 0.972, 0.027]],
  5: [[-1.83, 1.337, 0.858, 0.052], [-1.585, 1.272, 0.88, 0.049], [-1.363, 1.217, 0.898, 0.047], [-1.161, 1.171, 0.913, 0.045], [-0.976, 1.134, 0.924, 0.042], [-0.804, 1.103, 0.933, 0.04], [-0.643, 1.078, 0.939, 0.039], [-0.49, 1.059, 0.943, 0.038], [-0.341, 1.045, 0.946, 0.037], [-0.195, 1.034, 0.947, 0.036], [-0.05, 1.027, 0.948, 0.036], [0.095, 1.025, 0.947, 0.036], [0.241, 1.028, 0.946, 0.036], [0.39, 1.035, 0.944, 0.036], [0.543, 1.048, 0.94, 0.037], [0.704, 1.067, 0.935, 0.037], [0.876, 1.095, 0.928, 0.038], [1.061, 1.131, 0.917, 0.04], [1.263, 1.179, 0.904, 0.041], [1.485, 1.238, 0.886, 0.044], [1.73, 1.311, 0.863, 0.046]],
};

/** One hour of the day: where the sun is, as one sees it, and what colour it has. */
export interface Hour {
  readonly page: 1 | 2 | 3 | 4 | 5;
  readonly sun: Vector3;
  readonly power: number;
  readonly tint: readonly [number, number, number];
  readonly fill?: number;
}
export const HOURS = {
  1: { page: 1, sun: sunAt(-38, 42), power: 10.5, tint: [1, 0.88, 0.66], fill: 1.3 },
  2: { page: 2, sun: sunAt(48, 46), power: 10.0, tint: [1, 0.93, 0.78] },
  3: { page: 3, sun: sunAt(-62, 38), power: 10.0, tint: [1, 0.86, 0.62], fill: 1.5 },
  4: { page: 4, sun: sunAt(64, 36), power: 10.5, tint: [1, 0.87, 0.66] },
  5: { page: 5, sun: sunAt(-152, 15), power: 10.0, tint: [1, 0.72, 0.46] },
} as const satisfies Record<number, Hour>;

/** Where fruit hangs, on which page, and where the blue bird likes to sit. */
export const HOOKS = {
  2: { strawberry: spot(-0.35, 1.12, 1.65), blueberries: spot(0.36, 1.10, 1.62) },
  3: { orange: spot(-0.35, 1.12, 1.66), pear: spot(0.03, 1.30, 1.74), grapes: spot(0.37, 1.14, 1.66) },
  4: { bluebird: spot(0.33, 1.16, 1.354) },
  5: { strawberry: spot(-0.35, 1.14, 1.64), blueberries: spot(0.36, 1.12, 1.62) },
} as const;
/** Mushrooms that grow out of the bough like shelves. The frog likes them. */
export const SHELVES = { 1: spot(-0.45, 1.01, 1.006), 4: spot(0.45, 0.985, 0.948), 5: spot(-0.44, 1.01, 0.990) } as const;

/** And one on the thinner bough below. An upright screen shows that one. */
export const LOW_SHELF = spot(-0.17, 0.945, 0.773);

/** The upper side of the bough, so far to the right. */
export function boughOf(page: number): Bough {
  const line = BOUGHS[page]!;
  return (right) => {
    let i = 0;
    while (i < line.length - 2 && line[i + 1]![0] < right) i += 1;
    const [a, b] = [line[i]!, line[i + 1]!];
    const t = (right - a[0]) / (b[0] - a[0]);
    const at = (k: 1 | 2 | 3): number => a[k] + (b[k] - a[k]) * t;
    return spot(right, at(1), at(2) + at(3) * 0.93);
  };
}

/** The bough itself is in the picture. This one only hides whoever is behind it, and catches the shadows of whoever sits on it. */
export function boughShade(page: number, dark: number): Group {
  const all = new Group();
  const line = new CatmullRomCurve3(BOUGHS[page]!.map(([right, ahead, high]) => spot(right, ahead, high)));
  const thick = BOUGHS[page]!.map((p) => p[3]);
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const shade = new ShadowMaterial({ color: new Color(0.012, 0.016, 0.008), opacity: dark, depthWrite: false });
  for (const material of [nothing, shade]) {
    const shape = new TubeGeometry(line, 90, 1, 22);
    const { position, normal } = shape.attributes as unknown as Record<'position' | 'normal', { getX(i: number): number; getY(i: number): number; getZ(i: number): number; setXYZ(i: number, x: number, y: number, z: number): void }>;
    // A tube is as thick as it is everywhere. A bough is not.
    for (let i = 0; i <= 90; i += 1) for (let j = 0; j <= 22; j += 1) {
      const k = i * 23 + j;
      const t = (i / 90) * (thick.length - 1);
      const n = Math.min(thick.length - 2, Math.floor(t));
      const w = (thick[n]! + (thick[n + 1]! - thick[n]!) * (t - n)) * (material === shade ? 1.01 : 0.94);
      position.setXYZ(k, position.getX(k) + normal.getX(k) * (w - 1), position.getY(k) + normal.getY(k) * (w - 1), position.getZ(k) + normal.getZ(k) * (w - 1));
    }
    const mesh = new Mesh(shape, material);
    mesh.receiveShadow = material === shade;
    mesh.renderOrder = material === shade ? -2 : -3;
    all.add(mesh);
  }
  return all;
}
