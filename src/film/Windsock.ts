import { BufferGeometry, Color, CylinderGeometry, DoubleSide, Float32BufferAttribute, Group, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { ease } from '../core/spring';
import { tame } from './look';

const { cos, PI, sin } = Math;
const [RINGS, ROUND, LONG] = [15, 14, 2.7];

/** Shows whoever wants to fly where the wind comes from. Every ring of it follows the one before, a moment later. */
export class Windsock {
  readonly root = new Group();
  private readonly sock: Mesh<BufferGeometry, MeshStandardMaterial>;
  private readonly at = new Float32Array(RINGS * ROUND * 3);
  /** How strongly it blows, from 0 to 1. */
  private wind = 0.6;
  gust = 0;

  constructor(private readonly high: number) {
    const steel = Object.assign(new MeshStandardMaterial(), { name: 'pole', color: new Color(0.62, 0.60, 0.56), roughness: 0.45, metalness: 0.1 });
    const pole = new Mesh(new CylinderGeometry(0.035, 0.055, high, 12).translate(0, high / 2, 0), steel);
    const [uv, colours, faces]: [number[], number[], number[]] = [[], [], []];
    for (let j = 0; j < RINGS; j += 1) for (let i = 0; i < ROUND; i += 1) { uv.push(i / ROUND, j / RINGS); colours.push(...(Math.floor(j / 3) % 2 ? [0.80, 0.74, 0.62] : [0.80, 0.16, 0.012])); }
    for (let j = 0; j < RINGS - 1; j += 1) for (let i = 0; i < ROUND; i += 1) { const [a, b] = [j * ROUND + i, j * ROUND + ((i + 1) % ROUND)]; faces.push(a, b, a + ROUND, a + ROUND, b, b + ROUND); }
    const shape = new BufferGeometry().setAttribute('position', new Float32BufferAttribute(this.at, 3)).setAttribute('uv', new Float32BufferAttribute(uv, 2)).setAttribute('color', new Float32BufferAttribute(colours, 3));
    shape.setIndex(faces);
    this.sock = new Mesh(shape, Object.assign(new MeshStandardMaterial(), { name: 'sock', vertexColors: true, roughness: 0.75, side: DoubleSide, emissive: new Color(0.10, 0.035, 0.008) }));
    this.sock.frustumCulled = false;
    for (const part of [pole, this.sock]) { part.castShadow = part.receiveShadow = true; tame(part.material, 6); }
    this.root.add(pole, this.sock);
  }

  update(dt: number, time: number): void {
    this.wind = ease(this.wind, 0.52 + 0.16 * sin(time * 0.37) + 0.09 * sin(time * 1.13 + 1) + this.gust, 1.6, dt);
    const { wind, at, high } = this;
    const p = new Vector3(0.05, high - 0.24, 0);
    const [side, up, way] = [new Vector3(), new Vector3(), new Vector3()];
    for (let j = 0; j < RINGS; j += 1) {
      const t = j / (RINGS - 1);
      // What hangs furthest out is held up least.
      const drop = (1 - wind) * 1.45 * (0.25 + 0.85 * t) + 0.12 * sin(time * 5.1 - t * 5.5) * t * wind;
      const yaw = -0.16 + 0.14 * sin(time * 0.61 - t * 0.8) + 0.20 * sin(time * 4.3 - t * 6.2) * t;
      way.set(cos(yaw) * cos(drop), -sin(drop), sin(yaw) * cos(drop));
      side.set(-sin(yaw), 0, cos(yaw));
      up.crossVectors(side, way);
      const r = 0.235 - 0.115 * t + 0.010 * sin(time * 9 - t * 12) * t;
      for (let i = 0; i < ROUND; i += 1) {
        const a = (i / ROUND) * PI * 2;
        const k = (j * ROUND + i) * 3;
        at[k] = p.x + (side.x * cos(a) + up.x * sin(a)) * r;
        at[k + 1] = p.y + (side.y * cos(a) + up.y * sin(a)) * r;
        at[k + 2] = p.z + (side.z * cos(a) + up.z * sin(a)) * r;
      }
      p.addScaledVector(way, LONG / RINGS);
    }
    const place = this.sock.geometry.getAttribute('position');
    (place.array as Float32Array).set(at);
    place.needsUpdate = true;
    this.sock.geometry.computeVertexNormals();
  }
}
