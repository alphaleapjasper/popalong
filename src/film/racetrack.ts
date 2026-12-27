import { Color, CylinderGeometry, Group, LatheGeometry, Mesh, MeshBasicMaterial, ShadowMaterial, Vector2, Vector3 } from 'three';
import { RAD } from './Film';
import { spot } from './street';

const { cos, exp, hypot, sin } = Math;
const sunAt = (right: number, high: number): Vector3 => new Vector3(sin(right * RAD) * cos(high * RAD), sin(high * RAD), -cos(right * RAD) * cos(high * RAD));

/** The meadow where the race is. The same numbers are in studio/shots/racetrack.py, where it grows. */
export const TRACK = { plate: { left: -58, right: 58, bottom: -38, top: 46 }, eye: new Vector3(0, 0.50, 0), half: 0.62 } as const;

/** One place beside the path, at one hour: where one stands, which way one looks (to the right of north), and where the sun is, as one sees it. */
export interface Stage {
  readonly page: 1 | 2 | 3 | 4 | 5;
  readonly at: readonly [number, number];
  readonly way: number;
  readonly sun: Vector3;
  readonly power: number;
  readonly tint: readonly [number, number, number];
  /** How dark a shadow is on the ground, and how much light comes from everywhere else, beside what the picture says. */
  readonly shade: number;
  readonly fill?: number;
}
export const STAGES = {
  1: { page: 1, at: [0.35, -2.12], way: 6, sun: sunAt(-52, 24), power: 11, tint: [1, 0.84, 0.62], shade: 0.64, fill: 1.5 },
  2: { page: 2, at: [8.0, -0.55], way: 64, sun: sunAt(128, 38), power: 11.5, tint: [1, 0.93, 0.82], shade: 0.60 },
  3: { page: 3, at: [30.0, -0.98], way: 0, sun: sunAt(38, 58), power: 5.2, tint: [1, 0.95, 0.86], shade: 0.45, fill: 1.2 },
  4: { page: 4, at: [30.35, -0.92], way: -7, sun: sunAt(-66, 30), power: 10, tint: [1, 0.84, 0.62], shade: 0.66, fill: 1.2 },
  5: { page: 5, at: [55.0, -4.30], way: 4, sun: sunAt(-34, 11), power: 12.5, tint: [1, 0.66, 0.40], shade: 0.66, fill: 1.5 },
} as const satisfies Record<number, Stage>;
/** The post of the robin, the hill of the mole, and the flat stones, as one sees them. */
export const POSTS = { 1: spot(0.98, 2.30, 0.405), 5: spot(1.02, 2.45, 0.405) } as const;
export const MOUNDS = { 3: spot(-0.82, 2.16), 4: spot(-0.86, 2.30) } as const;
export const STONES = { 2: spot(0.88, 1.62, 0.086), 3: spot(-0.24, 1.40, 0.056), 4: spot(0.62, 1.42, 0.061) } as const;

const middle = (x: number): number => 2.2 * sin(x * 0.085);
/** A place on the path, as one sees it: so far along it from where one stands, and so far to its left. */
export function along(stage: Stage, far: number, left = 0, high = 0): Vector3 {
  const { at: [px, py], way } = stage;
  const x = px + far;
  const slope = 2.2 * 0.085 * cos(x * 0.085);
  const k = 1 / hypot(1, slope);
  const [a, b] = [x - slope * k * left - px, middle(x) + k * left - py];
  return spot(a * cos(way * RAD) - b * sin(way * RAD), a * sin(way * RAD) + b * cos(way * RAD), high);
}
/** Which way somebody looks who runs along the path there. */
export function onward(stage: Stage, far: number): number {
  const [a, b] = [along(stage, far), along(stage, far + 0.1)];
  return Math.atan2(b.x - a.x, b.z - a.z);
}

/** What is only in the picture, but hides whoever is behind it, and catches their shadows. */
export function solids(page: number, dark: number): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const shade = new ShadowMaterial({ color: new Color(0.03, 0.025, 0.022), opacity: dark, depthWrite: false });
  const add = (make: (k: number) => Mesh): void => {
    for (const material of [nothing, shade]) {
      const mesh = make(material === shade ? 1.012 : 0.985);
      mesh.material = material;
      mesh.receiveShadow = material === shade;
      mesh.renderOrder = material === shade ? -2 : -3;
      all.add(mesh);
    }
  };
  if (page === 1 || page === 5) { const { x, y, z } = POSTS[page]; add((k) => { const m = new Mesh(new CylinderGeometry(0.060 * k, 0.066 * k, y, 28)); m.position.set(x, y / 2, z); return m; }); }
  if (page === 2 || page === 3 || page === 4) {
    const { x, y, z } = STONES[page];
    const wide = { 2: 0.20, 3: 0.12, 4: 0.13 }[page];
    add((k) => { const m = new Mesh(new CylinderGeometry(wide * 0.86 * k, wide * 0.96 * k, y, 36)); m.position.set(x, y / 2 - 0.001, z); m.scale.x = 1.12; return m; });
  }
  if (page === 3 || page === 4) {
    const at = MOUNDS[page];
    // Nobody sees the mole while it is in its hill.
    const line = Array.from({ length: 24 }, (_, i) => { const r = 0.125 + (0.275 * i) / 23; return new Vector2(r, 0.150 * exp(-(((Math.max(r, 0.155) - 0.155) / 0.085) ** 2))); });
    add((k) => { const m = new Mesh(new LatheGeometry([new Vector2(0.118, -0.4), new Vector2(0.122, 0.10), ...line].map(({ x, y }) => new Vector2(x, y * k)), 48)); m.position.copy(at); return m; });
  }
  return all;
}
