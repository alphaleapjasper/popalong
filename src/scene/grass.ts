import { BufferAttribute, BufferGeometry, Color, InstancedBufferAttribute, InstancedMesh, Matrix4, Quaternion, Vector3, type MeshStandardMaterial } from 'three';
import type { GroundKind } from '../data/scenery';
import type { Terrain } from '../core/terrain';
import { dice } from './ground';
import { surfaceNumber } from './surfaces';

/** Colours of the blades from root to tip, how tall they grow, and how thickly. */
interface Lawn {
  readonly root: string;
  readonly tips: readonly string[];
  readonly tall: number;
  readonly thick: number;
}

const LAWNS: Readonly<Partial<Record<GroundKind, Lawn>>> = {
  grass: { root: '#36451c', tips: ['#7d9a45', '#6b8a38', '#8fa552', '#5d7c30', '#b3a868'], tall: 0.15, thick: 1 },
  meadow: { root: '#3a481d', tips: ['#8ba44c', '#76933f', '#9dae5a', '#b8ab6c', '#688636'], tall: 0.17, thick: 1 },
  jungle: { root: '#1f3a18', tips: ['#4d7a34', '#3f6b2c', '#5f8c40', '#356026'], tall: 0.17, thick: 0.85 },
  dusk: { root: '#33421f', tips: ['#73904a', '#64833f', '#849a56', '#9c9562'], tall: 0.15, thick: 1 },
  night: { root: '#2c3c22', tips: ['#668a4e', '#587c44', '#769658', '#8a8a5c'], tall: 0.15, thick: 1 },
  autumn: { root: '#5a4420', tips: ['#a8924c', '#b89a50', '#8c8a40', '#c4a862'], tall: 0.14, thick: 0.62 },
  savannah: { root: '#7a5a2c', tips: ['#cfae6a', '#bf9a56', '#dcc080', '#a88448'], tall: 0.17, thick: 0.72 },
  dino: { root: '#33421c', tips: ['#6f9040', '#5e8036', '#829a4c', '#4d702e'], tall: 0.15, thick: 0.7 },
  street: { root: '#36451c', tips: ['#7d9a45', '#6b8a38', '#8aa04e', '#5d7c30'], tall: 0.09, thick: 1.15 },
  rainy: { root: '#2e4020', tips: ['#5f8240', '#527438', '#70904a', '#84864e'], tall: 0.15, thick: 1 },
};

/** Tufts in a square one unit across, at the best. */
const TUFTS = 460;
const BLADES = 6;

/** Constant for every blade: grass is a thin leaf, so light shines through it. */
const LEAF = surfaceNumber('leaf');

/** A handful of blades, each a narrow strip that bends over under its own weight. */
function tuft(root: Color, seed: number): BufferGeometry {
  const random = dice(seed);
  const points: number[] = [];
  const normals: number[] = [];
  const base: number[] = [];
  const over: number[] = [];
  const surf: number[] = [];
  const kind: number[] = [];
  const faces: number[] = [];
  const raw = root.clone().convertLinearToSRGB();
  for (let b = 0; b < BLADES; b += 1) {
    const turn = (b / BLADES) * Math.PI * 2 + random();
    const [sx, sz] = [Math.cos(turn) * 0.34 * random(), Math.sin(turn) * 0.34 * random()];
    const face = turn + Math.PI / 2 + (random() - 0.5) * 1.2;
    const [wx, wz] = [Math.cos(face) * 0.036, Math.sin(face) * 0.036];
    const lean = 0.12 + random() ** 2 * 0.75;
    const tall = 0.5 + random() * 0.6;
    const pale = 0.85 + random() * 0.3;
    const first = points.length / 3;
    [[0, 0.8], [0.4, 1], [0.75, 0.62], [1, 0]].forEach(([up = 0, wide = 0]) => {
      const out = lean * up * up;
      for (const s of up === 1 ? [0] : [-1, 1]) {
        points.push(sx + Math.cos(turn) * out + wx * wide * s, (up - lean * up * up * 0.32) * tall, sz + Math.sin(turn) * out + wz * wide * s);
        // Partly lit as one soft carpet, so that a lawn does not glitter.
        normals.push(Math.cos(turn) * 0.5 + wx * s * 6, 0.85, Math.sin(turn) * 0.5 + wz * s * 6);
        // White at the tip, where each tuft's own colour shows, and dark down among the roots.
        const mix = up ** 0.7;
        base.push(...[raw.r, raw.g, raw.b].map((c) => Math.min(1, (c + (1 - c) * mix) * (1 - mix + mix * pale))), 0.34 + 0.66 * up);
        over.push(1, 1, 1, 0);
        surf.push(0.5, 0, 0, 0.1);
        kind.push(LEAF, LEAF, 1, 0);
      }
    });
    faces.push(first, first + 1, first + 2, first + 1, first + 3, first + 2, first + 2, first + 3, first + 4, first + 3, first + 5, first + 4, first + 4, first + 5, first + 6);
  }
  const geometry = new BufferGeometry();
  for (const [name, list, size] of [['position', points, 3], ['normal', normals, 3], ['_base', base, 4], ['_over', over, 4], ['_surf', surf, 4], ['_kind', kind, 4]] as const)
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
    spots.push({ x, z, size: lawn.tall * space * patch * (0.6 + random() * 0.75) });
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
    matrix.compose(new Vector3(x, height(x, z) - 0.008, z), new Quaternion().setFromAxisAngle(up, random() * 6.3), new Vector3(0.19, size, 0.19));
    mesh.setMatrixAt(i, matrix);
    // It comes up as a wave from the spine outwards.
    life.set([0.05 + Math.abs(x) * 0.16 + random() * 0.18, 0.3, x * 1.3 + z + random() * 0.8, 0], i * 4);
    colour.set(lawn.tips[Math.floor(random() * lawn.tips.length)] ?? '#7d9a45').multiplyScalar(0.8 + random() * 0.4).toArray(tints, i * 4);
  });
  geometry.setAttribute('aLife', new InstancedBufferAttribute(life, 4));
  geometry.setAttribute('aTint', new InstancedBufferAttribute(tints, 4));
  mesh.receiveShadow = true;
  mesh.castShadow = false;
  mesh.frustumCulled = false;
  return mesh;
}
