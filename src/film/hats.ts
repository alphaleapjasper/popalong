import { BufferGeometry, Color, Float32BufferAttribute, Group, Mesh, MeshStandardMaterial, SphereGeometry } from 'three';
import { tame } from './look';

const { cos, max, PI, sin, sqrt } = Math;

interface Rim {
  /** Half as wide and half as long as the head that it goes round, and how far it stands out in front. */
  readonly wide: number;
  readonly long: number;
  readonly out: number;
}

/** The brim of a hard hat: wide in front, and hardly there at the back. */
export function brim(material: MeshStandardMaterial, { wide, long, out }: Rim): Mesh {
  const [n, thick] = [56, out * 0.10];
  const [at, faces]: [number[], number[]] = [[], []];
  for (let i = 0; i < n; i += 1) {
    const a = (i / n) * PI * 2;
    const front = max(0, cos(a));
    const w = out * (0.16 + 0.84 * front ** 1.6);
    const [x, z] = [sin(a) * wide, cos(a) * long];
    const l = 1 / sqrt((sin(a) / wide) ** 2 + (cos(a) / long) ** 2);
    const [ox, oz] = [(sin(a) / wide) * l, (cos(a) / long) * l];
    // It hangs down a little towards its edge, and the edge is round.
    const section: readonly (readonly [number, number])[] = [[-0.12, thick], [0.55, thick * 0.6 - w * 0.06], [0.93, -w * 0.16 + thick * 0.4], [1, -w * 0.20], [0.93, -w * 0.20 - thick * 0.6], [0.5, -w * 0.08 - thick * 0.6], [-0.12, -thick * 0.6]];
    for (const [u, y] of section) at.push(x + ox * w * u, y, z + oz * w * u);
  }
  for (let i = 0; i < n; i += 1) for (let k = 0; k < 6; k += 1) { const [a, b] = [i * 7 + k, ((i + 1) % n) * 7 + k]; faces.push(a, a + 1, b, b, a + 1, b + 1); }
  const shape = new BufferGeometry().setAttribute('position', new Float32BufferAttribute(at, 3));
  shape.setIndex(faces);
  shape.computeVertexNormals();
  const mesh = new Mesh(shape, material);
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}

/** A hard hat for somebody whose ears need the room at its sides. */
export function hardHat(): Group {
  const all = new Group();
  const yellow = Object.assign(new MeshStandardMaterial(), { name: 'hard-hat', color: new Color(0.80, 0.42, 0.012), roughness: 0.32, metalness: 0 });
  tame(yellow, 6);
  const [wide, long, tall] = [0.036, 0.050, 0.036];
  const dome = new Mesh(new SphereGeometry(1, 36, 18, 0, PI * 2, 0, PI / 2), yellow);
  dome.scale.set(wide, tall, long);
  const ridge = new Mesh(new SphereGeometry(1, 20, 14, 0, PI * 2, 0, PI / 2), yellow);
  ridge.scale.set(wide * 0.22, tall * 1.09, long * 1.01);
  for (const part of [dome, ridge]) part.castShadow = part.receiveShadow = true;
  all.add(dome, ridge, brim(yellow, { wide, long, out: 0.020 }));
  return all;
}
