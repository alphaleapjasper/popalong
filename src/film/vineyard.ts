import { CatmullRomCurve3, CylinderGeometry, Color, Group, Mesh, MeshBasicMaterial, ShadowMaterial, Vector3 } from 'three';
import { RAD } from './Film';
import { spot } from './street';

const { cos, sin } = Math;
const sunAt = (right: number, high: number): Vector3 => new Vector3(sin(right * RAD) * cos(high * RAD), sin(high * RAD), -cos(right * RAD) * cos(high * RAD));

/** The hill with the old arbour. The same numbers are in studio/shots/vineyard.py, where it grows. */
export const VINE = { plate: { left: -58, right: 58, bottom: -38, top: 46 }, eye: new Vector3(0, 0.60, 0), half: 1.75, deep: 1.55, high: 1.78, bunch: [0.42, -0.05] as const, hangs: 1.62 } as const;

/** One hour of the day, and one place to stand: which way one looks (to the right of north), and where the sun is, as one sees it. */
export interface View {
  readonly at: readonly [number, number];
  readonly way: number;
  readonly sun: Vector3;
  readonly power: number;
  readonly tint: readonly [number, number, number];
  /** The old post that the crow likes: right, ahead, high. */
  readonly post?: Vector3;
  /** How dark a shadow is on the ground. */
  readonly shade: number;
  /** How much light comes from everywhere else, beside what the picture says. */
  readonly fill?: number;
}
export const VIEWS = {
  1: { at: [0.10, -2.75], way: 0, sun: sunAt(-126, 30), power: 11, tint: [1, 0.86, 0.68], shade: 0.74 },
  2: { at: [-0.45, -2.70], way: 9, sun: sunAt(142, 50), power: 11.5, tint: [1, 0.94, 0.86], post: spot(0.66, 2.25, 0.46), shade: 0.76 },
  3: { at: [0.95, -2.80], way: -13, sun: sunAt(112, 34), power: 11, tint: [1, 0.87, 0.70], post: spot(0.72, 2.15, 0.46), shade: 0.74 },
  4: { at: [2.75, -1.95], way: -50, sun: sunAt(70, 50), power: 3.6, tint: [1, 0.98, 0.95], post: spot(0.72, 2.35, 0.46), shade: 0.34 },
  5: { at: [-0.66, -2.45], way: 16, sun: sunAt(47, 13), power: 12.5, tint: [1, 0.64, 0.37], post: spot(-0.76, 2.65, 0.46), shade: 0.70, fill: 1.45 },
} as const satisfies Record<number, View>;

/** From a place on the hill to where one sees it. */
export function seen({ at, way }: View, x: number, y: number, high = 0): Vector3 {
  const [a, b, c, s] = [x - at[0], y - at[1], cos(way * RAD), sin(way * RAD)];
  return spot(a * c - b * s, a * s + b * c, high);
}
/** Where the bunch hangs that everybody wants. */
export const hook = (view: View): Vector3 => seen(view, ...VINE.bunch, VINE.hangs);
/** On the last page an arm of the vine has come down under its own weight: x, y, high, and how thick it is. */
const SAG = [[-1.72, -0.06, 1.42, 0.034], [-0.9, -0.14, 1.17, 0.029], [0.1, -0.15, 1.075, 0.026], [0.9, -0.12, 1.16, 0.028], [1.80, -0.10, 1.42, 0.036]] as const;
const LINE = new CatmullRomCurve3(SAG.map(([x, y, high]) => new Vector3(x, high, y)));
/** On top of it, so far along: 0 is at its left end, and 1 at its right one. */
export function onArm(view: View, t: number): Vector3 {
  const at = LINE.getPoint(t);
  const [a, b] = [SAG[Math.floor(t * 3.999)]!, SAG[Math.floor(t * 3.999) + 1]!];
  const k = t * 4 - Math.floor(t * 3.999);
  return seen(view, at.x, at.z, at.y + (a[3] + (b[3] - a[3]) * k) * 0.95);
}

/** What is only in the picture, but hides whoever goes behind it, and catches their shadows: the posts in front, and the one of the crow. */
export function timber(view: View): Group {
  const all = new Group();
  const nothing = new MeshBasicMaterial({ colorWrite: false });
  const shade = new ShadowMaterial({ color: new Color(0.03, 0.025, 0.022), opacity: view.shade, depthWrite: false });
  const add = (at: Vector3, thick: number, high: number): void => {
    for (const material of [nothing, shade]) {
      const mesh = new Mesh(new CylinderGeometry(thick * (material === shade ? 1.012 : 0.99), thick * (material === shade ? 1.03 : 1), high, 28, 1), material);
      mesh.position.copy(at).setY(high / 2 + (material === shade ? 0.002 : 0));
      mesh.receiveShadow = material === shade;
      mesh.renderOrder = material === shade ? -2 : -3;
      all.add(mesh);
    }
  };
  for (const x of [-VINE.half, VINE.half]) add(seen(view, x, 0), 0.055, VINE.high);
  if (view.post) add(view.post, 0.066, view.post.y);
  return all;
}
