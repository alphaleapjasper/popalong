import { BufferAttribute, BufferGeometry, Color, Mesh, type MeshStandardMaterial } from 'three';
import type { BookFormat } from '../core/layout';
import { clamp, smoothstep } from '../core/spring';
import type { Terrain } from '../core/terrain';
import type { Ridge, SetDef } from '../data/scenery';
import type { LightMood } from '../data/types';
import { surfaceNumber, type SurfaceName } from './surfaces';

/** What a hillside is made of, and how much of it is wooded. */
export interface Land {
  readonly surface: SurfaceName;
  readonly colours: readonly [string, string];
  readonly woods: number;
  readonly wood: string;
  readonly craggy: number;
}

const GRASSY: Land = { surface: 'turf', colours: ['#66743c', '#7c7c48'], woods: 1, wood: '#3c4c28', craggy: 0.35 };
const DRY: Land = { surface: 'turf', colours: ['#a08a54', '#8c7440'], woods: 0.3, wood: '#5c5c30', craggy: 0.5 };
const ROCKY: Land = { surface: 'rock', colours: ['#7c7468', '#94887a'], woods: 0, wood: '#5c6438', craggy: 1 };
const LANDS: Readonly<Partial<Record<SetDef['ground'], Land>>> = {
  savannah: DRY,
  autumn: { ...GRASSY, colours: ['#7c7038', '#8c7844'], wood: '#8c5424' },
  dino: { ...GRASSY, colours: ['#5c6434', '#746c44'], woods: 0.8, craggy: 1 },
  jungle: { ...GRASSY, colours: ['#4c5c2c', '#5c6834'], woods: 1.8, wood: '#34482a', craggy: 0.5 },
  sand: { surface: 'sand', colours: ['#c0a878', '#ac9468'], woods: 0, wood: '#5c6438', craggy: 0.3 },
  seabed: { surface: 'coral', colours: ['#5c7478', '#6c7c74'], woods: 0, wood: '#4c6460', craggy: 1 },
  deep: { surface: 'rock', colours: ['#3c5460', '#4c6068'], woods: 0, wood: '#4c6460', craggy: 1 },
  moon: { surface: 'regolith', colours: ['#8c8a86', '#a4a09a'], woods: 0, wood: '#8c8a86', craggy: 0.7 },
  space: ROCKY,
  nebula: ROCKY,
};

/** Smooth noise along a line and across it, from -1 to 1. */
function rough(x: number, y: number, seed: number): number {
  const hash = (i: number, j: number): number => {
    const s = Math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453;
    return (s - Math.floor(s)) * 2 - 1;
  };
  const [i, j] = [Math.floor(x), Math.floor(y)];
  const ease = (t: number): number => t * t * (3 - 2 * t);
  const [u, v] = [ease(x - i), ease(y - j)];
  const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
  return mix(mix(hash(i, j), hash(i + 1, j), u), mix(hash(i, j + 1), hash(i + 1, j + 1), u), v);
}

const layered = (x: number, y: number, seed: number): number => rough(x, y, seed) * 0.55 + rough(x * 2.3, y * 2.3, seed + 5) * 0.28 + rough(x * 5.1, y * 5.1, seed + 9) * 0.17;

interface Sheet {
  readonly place: number[];
  readonly paint: number[];
  readonly over: number[];
  readonly surf: number[];
  readonly kind: number[];
  readonly faces: number[];
}

const painted = (hex: string): Color => new Color(hex).convertLinearToSRGB();

export interface Range {
  readonly land: Land;
  /** Half its length, the height of its highest hill, and how far it reaches forwards and back. */
  readonly halfWidth: number;
  readonly tall: number;
  readonly thick: number;
  /** Middle of it, in depth. */
  readonly at: number;
  readonly seed: number;
  /** How many hills there are in one unit. */
  readonly rolls: number;
  /** Height of an ordinary tree. */
  readonly tree: number;
  /** Colour of the air, and how much of it there is in between. */
  readonly air: string;
  readonly haze: number;
  /** The light there, if it is not the same as everywhere else. */
  readonly light?: string;
  readonly detail: number;
}

export const landOf = (ground: SetDef['ground']): Land => LANDS[ground] ?? GRASSY;

/** A line of hills: worn slopes with woods on them, fading into the air the further off they are. */
export function hillRange({ land, halfWidth, tall, thick, at, seed, rolls, tree, air: airColour, haze, light = '#ffffff', detail }: Range): BufferGeometry {
  const width = halfWidth;
  const air = painted(airColour);
  const glow = painted(light);
  const [low, high, wood] = [painted(land.colours[0]), painted(land.colours[1]), painted(land.wood)];

  const top = (x: number): number => {
    const u = x * rolls;
    const swell = 0.6 + 0.24 * Math.sin(u * 4.1 + seed) + 0.15 * Math.sin(u * 9.3 + seed * 2.1);
    return tall * Math.max(0.1, swell + 0.16 * land.craggy * layered(u * 7, 0.5, seed)) * Math.sqrt(clamp((width - Math.abs(x)) / 0.35));
  };
  /** A place on the slope. `t` runs from the foot in front, over the top, to the foot behind. */
  const slope = (x: number, t: number): readonly [number, number, number] => {
    const crest = top(x);
    const a = t * Math.PI;
    const fold = layered(x * 5 + 3, t * 5, seed + 2) * land.craggy * 0.235 * thick * Math.sin(a);
    return [x, crest * Math.sin(a) ** 0.85 * (1 + (fold / thick) * 0.26), at + Math.cos(a) * thick * (0.5 + 0.5 * Math.min(1, crest / tall)) + fold];
  };

  const sheet: Sheet = { place: [], paint: [], over: [], surf: [], kind: [], faces: [] };
  const code = surfaceNumber(land.surface);
  const colour = new Color();
  const point = (p: readonly [number, number, number], open: number, stuff: number, soft: number): number => {
    const far = haze * (0.75 + 0.25 * clamp(p[1] / tall));
    colour.multiply(glow).lerp(air, far);
    sheet.place.push(...p);
    sheet.paint.push(colour.r, colour.g, colour.b, open);
    sheet.over.push(colour.r, colour.g, colour.b, 0);
    sheet.surf.push(0.95, 0, 0, soft);
    sheet.kind.push(stuff, stuff, 0, 0);
    return sheet.place.length / 3 - 1;
  };

  const [along, around] = detail > 0.8 ? [132, 20] : [84, 12];
  for (let i = 0; i <= along; i += 1)
    for (let j = 0; j <= around; j += 1) {
      const x = ((i / along) * 2 - 1) * width;
      const p = slope(x, j / around);
      const patch = clamp(0.5 + 0.9 * layered(x * 3.2, j * 0.24, seed + 4));
      colour.copy(low).lerp(high, patch);
      const hollow = 0.5 + 0.5 * Math.sin((j / around) * Math.PI);
      const k = point(p, 0.4 + 0.6 * hollow, code, 0.4);
      if (i < along && j < around) sheet.faces.push(k, k + around + 1, k + 1, k + 1, k + around + 1, k + around + 2);
    }

  // Woods and hedges, each tree only a tuft, because they are a long way off.
  const count = Math.round(((width * 12) / tree) * land.woods * (detail > 0.8 ? 1 : 0.45));
  const moss = surfaceNumber('moss');
  const [rows, seg] = [3, 5];
  for (let n = 0; n < count; n += 1) {
    const luck = (k: number): number => (rough(n * 1.37 + 0.5, k * 3.1 + 0.5, seed + 20) + 1) / 2;
    const x = ((n + luck(1)) / count) * 2 * width - width;
    const t = 0.1 + 0.42 * luck(2);
    // They keep together in woods, with a few on their own.
    if (layered(x * 1.9 * rolls * 2, t * 3.4, seed + 11) < (luck(6) < 0.05 ? -0.6 : 0.1)) continue;
    const root = slope(x, t);
    const size = tree * (0.42 + 0.42 * luck(3)) * smoothstep(0, tree * 2.6, top(x));
    if (size < tree * 0.28) continue;
    const pointed = luck(4) < 0.22;
    const first = sheet.place.length / 3;
    const shade = 0.75 + 0.5 * luck(5);
    for (let i = 0; i <= rows; i += 1)
      for (let j = 0; j <= seg; j += 1) {
        const [a, b] = [(i / rows) * Math.PI, (j / seg) * 2 * Math.PI + n];
        const lump = 1 + 0.28 * rough(n * 7.7 + i * 1.3, (j % seg) * 1.9, seed + 30);
        const wide = Math.sin(a) * size * lump * (pointed ? 0.55 * (0.35 + 0.65 * (i / rows)) * 1.4 : 1);
        colour.copy(wood).multiplyScalar(shade * (0.7 + 0.5 * (1 - i / rows)));
        point([root[0] + Math.sin(b) * wide, root[1] + size * (pointed ? 1.5 : 0.7) + Math.cos(a) * size * (pointed ? 1.7 : 0.95) * lump, root[2] + Math.cos(b) * wide], 0.4 + 0.6 * (1 - i / rows), moss, 0.6);
        if (i < rows && j < seg) {
          const k = first + i * (seg + 1) + j;
          sheet.faces.push(k, k + seg + 1, k + 1, k + 1, k + seg + 1, k + seg + 2);
        }
      }
  }

  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(sheet.place), 3));
  for (const [name, list] of [['_base', sheet.paint], ['_over', sheet.over], ['_surf', sheet.surf], ['_kind', sheet.kind]] as const) geometry.setAttribute(name, new BufferAttribute(new Float32Array(list), 4));
  geometry.setIndex(sheet.faces);
  geometry.computeVertexNormals();
  return geometry;
}

/** The hills at the back of a page. */
export function makeHills({ z, height, seed }: Ridge, ground: SetDef['ground'], mood: LightMood, format: BookFormat, terrain: Terrain, paint: MeshStandardMaterial, keep: <T extends { dispose(): void }>(thing: T) => T, detail: number): Mesh {
  const mesh = new Mesh(
    keep(
      hillRange({
        land: landOf(ground),
        halfWidth: terrain.halfWidth - 0.06,
        tall: height * (format.sceneryHeight / 2.55),
        thick: 0.32,
        at: z * (format.pageDepth / 2),
        seed,
        rolls: 1 / format.pageWidth,
        tree: 0.044 * (0.7 + (0.3 * format.sceneryHeight) / 2.55),
        air: mood.room,
        // Air is not quite clear: it lays the colour of the sky over whatever is far away.
        haze: 0.24 + 0.32 * clamp((-z - 0.72) / 0.2),
        detail,
      }),
    ),
    paint,
  );
  mesh.receiveShadow = true;
  mesh.castShadow = true;
  return mesh;
}
