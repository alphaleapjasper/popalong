import { BufferAttribute, BufferGeometry, Color, InstancedBufferAttribute, InstancedMesh, Matrix4, Quaternion, Vector3, type MeshStandardMaterial } from 'three';
import type { GroundKind } from '../data/scenery';
import type { Terrain } from '../core/terrain';
import { dice } from './ground';

/** Colours of the blades from root to tip, how tall they grow, and how thickly. */
interface Lawn {
  readonly root: string;
  readonly tips: readonly string[];
  readonly tall: number;
  readonly thick: number;
}

const LAWNS: Readonly<Partial<Record<GroundKind, Lawn>>> = {
  grass: { root: '#3f9440', tips: ['#8fdc55', '#79cf49', '#a6e667', '#6cc447'], tall: 0.13, thick: 1 },
  meadow: { root: '#4a9c40', tips: ['#a2e45f', '#8bd851', '#b9ee77', '#78cc4a'], tall: 0.14, thick: 1 },
  jungle: { root: '#22743f', tips: ['#5ccb58', '#45b84e', '#79dc68', '#37a748'], tall: 0.16, thick: 1 },
  dusk: { root: '#35645f', tips: ['#7bb8a4', '#68a797', '#93cbb4', '#5b978c'], tall: 0.13, thick: 1 },
  night: { root: '#234f6b', tips: ['#5fa0b4', '#4a8aa3', '#7cbac8', '#3e7a96'], tall: 0.13, thick: 1 },
  autumn: { root: '#8a6c22', tips: ['#e2c258', '#cfa93f', '#efd577', '#bb9636'], tall: 0.13, thick: 0.9 },
  savannah: { root: '#a87a28', tips: ['#f3cb68', '#e2b34c', '#fbdd8c', '#d3a03f'], tall: 0.12, thick: 0.75 },
  dino: { root: '#3c8038', tips: ['#8fd35c', '#79c34f', '#a9e172', '#66b144'], tall: 0.15, thick: 1 },
  street: { root: '#3f9440', tips: ['#8fdc55', '#79cf49', '#a6e667', '#6cc447'], tall: 0.1, thick: 1 },
  rainy: { root: '#3a7a4c', tips: ['#78c07c', '#66b06e', '#90d192', '#569f62'], tall: 0.12, thick: 1 },
};

/** Tufts in a square one unit across, at the best. */
const TUFTS = 250;
const BLADES = 5;

/** A handful of blades, each a tapering strip with a bend in it. */
function tuft(root: Color, seed: number): BufferGeometry {
  const random = dice(seed);
  const points: number[] = [];
  const normals: number[] = [];
  const base: number[] = [];
  const over: number[] = [];
  const surf: number[] = [];
  const faces: number[] = [];
  const raw = root.clone().convertLinearToSRGB();
  for (let b = 0; b < BLADES; b += 1) {
    const turn = (b / BLADES) * Math.PI * 2 + random();
    const [sx, sz] = [Math.cos(turn) * 0.3 * random(), Math.sin(turn) * 0.3 * random()];
    const face = random() * Math.PI;
    const [wx, wz] = [Math.cos(face) * 0.1, Math.sin(face) * 0.1];
    const lean = 0.2 + random() * 0.45;
    const tall = 0.7 + random() * 0.45;
    const first = points.length / 3;
    [[0, 1], [0.55, 0.78], [1, 0]].forEach(([up = 0, wide = 0]) => {
      const out = lean * up * up;
      for (const s of up === 1 ? [0] : [-1, 1]) {
        points.push(sx + Math.cos(turn) * out + wx * wide * s, up * tall, sz + Math.sin(turn) * out + wz * wide * s);
        // Lit as if they were one soft carpet.
        normals.push(Math.cos(turn) * 0.32 + wx * s * 2, 0.92, Math.sin(turn) * 0.32 + wz * s * 2);
        // White at the tip, where each tuft's own colour shows, and dark down among the roots.
        const mix = up ** 0.8;
        base.push(raw.r + (1 - raw.r) * mix, raw.g + (1 - raw.g) * mix, raw.b + (1 - raw.b) * mix, 0.5 + 0.5 * up);
        over.push(1, 1, 1, 0);
        surf.push(0.75, 0, 0, 0.8);
      }
    });
    faces.push(first, first + 1, first + 2, first + 1, first + 3, first + 2, first + 2, first + 3, first + 4);
  }
  const geometry = new BufferGeometry();
  for (const [name, list, size] of [['position', points, 3], ['normal', normals, 3], ['_base', base, 4], ['_over', over, 4], ['_surf', surf, 4]] as const)
    geometry.setAttribute(name, new BufferAttribute(new Float32Array(list), size));
  geometry.setIndex(faces);
  return geometry;
}

/** Grass and flowers along the edge of a shelf. `width`, `front` and `back` are in world units, and `size` is the height of a book. */
export function sowLedge(colour: string, width: number, front: number, back: number, size: number, seed: number, paint: MeshStandardMaterial, density: number): InstancedMesh {
  const random = dice(seed);
  const tip = new Color(colour);
  const geometry = tuft(tip.clone().multiplyScalar(0.36), seed + 5);
  const count = Math.round((width / size) * 420 * density);
  const mesh = new InstancedMesh(geometry, paint, count);
  const life = new Float32Array(count * 4);
  const tints = new Float32Array(count * 4);
  const matrix = new Matrix4();
  const shade = new Color();
  const across = new Vector3(1, 0, 0);
  for (let i = 0; i < count; i += 1) {
    // Thickest along the front, where it tumbles over the edge.
    const over = random() < 0.42;
    const z = over ? front + random() * size * 0.012 : back + (front - back) * Math.sqrt(random());
    const tall = size * (0.045 + random() * 0.05);
    const turn = new Quaternion().setFromAxisAngle(across, over ? 0.7 + random() * 1.5 : (random() - 0.3) * 0.5).multiply(new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), random() * 6.3));
    matrix.compose(new Vector3((random() - 0.5) * width, over ? -random() * size * 0.012 : 0, z), turn, new Vector3(size * 0.06, tall, size * 0.06));
    mesh.setMatrixAt(i, matrix);
    life.set([0, 0.0, random() * 6.3, 0], i * 4);
    shade.copy(tip).multiplyScalar(0.85 + random() * 0.5).toArray(tints, i * 4);
  }
  geometry.setAttribute('aLife', new InstancedBufferAttribute(life, 4));
  geometry.setAttribute('aTint', new InstancedBufferAttribute(tints, 4));
  mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  return mesh;
}

export interface LawnPlan {
  readonly kind: GroundKind;
  readonly terrain: Terrain;
  readonly side: 'left' | 'right';
  readonly seed: number;
  /** 0 to 1. */
  readonly density: number;
  readonly paint: MeshStandardMaterial;
  /** How much room there is for grass at a point: 0 on a path, 1 out in the open. */
  readonly room: (x: number, z: number) => number;
}

/** A carpet of grass over one page. It comes up with everything else. */
export function sowGrass({ kind, terrain, side, seed, density, paint, room }: LawnPlan): InstancedMesh | null {
  const lawn = LAWNS[kind];
  if (!lawn || density <= 0) return null;
  const random = dice(seed);
  const { halfWidth, halfDepth, height, wetness } = terrain;
  const wanted = Math.round(halfWidth * halfDepth * 2 * TUFTS * density * lawn.thick);
  const spots: { x: number; z: number; size: number }[] = [];
  for (let i = 0; i < wanted; i += 1) {
    const x = (side === 'left' ? -1 : 1) * (0.012 + random() * (halfWidth - 0.03));
    const z = (random() * 2 - 1) * (halfDepth - 0.045);
    // Page corners are round.
    const [cx, cz] = [Math.abs(x) - (halfWidth - 0.22), Math.abs(z) - (halfDepth - 0.22)];
    if (cx > 0 && cz > 0 && Math.hypot(cx, cz) > 0.19) continue;
    if (wetness(x, z) > 0.12) continue;
    const space = room(x, z);
    if (space < 0.15) continue;
    // Patches grow taller than others, the way real grass does.
    const patch = 0.8 + 0.3 * Math.sin(x * 2.7 + seed) * Math.cos(z * 3.3 + seed * 0.7);
    spots.push({ x, z, size: lawn.tall * space * patch * (0.7 + random() * 0.55) });
  }
  if (!spots.length) return null;
  const geometry = tuft(new Color(lawn.root), seed + 5);
  const mesh = new InstancedMesh(geometry, paint, spots.length);
  const life = new Float32Array(spots.length * 4);
  const tints = new Float32Array(spots.length * 4);
  const matrix = new Matrix4();
  const colour = new Color();
  const up = new Vector3(0, 1, 0);
  spots.forEach(({ x, z, size }, i) => {
    matrix.compose(new Vector3(x, height(x, z) - 0.008, z), new Quaternion().setFromAxisAngle(up, random() * 6.3), new Vector3(0.16, size, 0.16).multiplyScalar(1));
    mesh.setMatrixAt(i, matrix);
    // It comes up as a wave from the spine outwards.
    life.set([0.05 + Math.abs(x) * 0.16 + random() * 0.18, 0.3, x * 1.3 + z + random() * 0.8, 0], i * 4);
    colour.set(lawn.tips[Math.floor(random() * lawn.tips.length)] ?? '#8fdc55').toArray(tints, i * 4);
  });
  geometry.setAttribute('aLife', new InstancedBufferAttribute(life, 4));
  geometry.setAttribute('aTint', new InstancedBufferAttribute(tints, 4));
  mesh.receiveShadow = true;
  mesh.castShadow = false;
  mesh.frustumCulled = false;
  return mesh;
}
