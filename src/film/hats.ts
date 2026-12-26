import { BufferGeometry, Color, CylinderGeometry, ExtrudeGeometry, Float32BufferAttribute, Group, Mesh, MeshStandardMaterial, Shape, SphereGeometry } from 'three';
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

const paint = (name: string, color: Color, roughness: number, metalness = 0): MeshStandardMaterial => { const m = Object.assign(new MeshStandardMaterial(), { name, color, roughness, metalness }); tame(m, 6); return m; };
const shaded = <T extends Mesh>(part: T): T => { part.castShadow = part.receiveShadow = true; return part; };

/** The red of a fire helmet. */
export const fireRed = (): MeshStandardMaterial => paint('fire-helmet', new Color(0.50, 0.010, 0.008), 0.26);

/** The brass shield on the front of a fire helmet. */
export function shield(tall: number): Mesh {
  const [w, h] = [tall * 0.40, tall * 0.5];
  const line = new Shape().moveTo(0, -h).bezierCurveTo(w * 0.7, -h * 0.6, w, -h * 0.1, w, h * 0.7).quadraticCurveTo(w * 0.5, h * 0.75, 0, h).quadraticCurveTo(-w * 0.5, h * 0.75, -w, h * 0.7).bezierCurveTo(-w, -h * 0.1, -w * 0.7, -h * 0.6, 0, -h);
  return shaded(new Mesh(new ExtrudeGeometry(line, { depth: tall * 0.06, bevelThickness: tall * 0.03, bevelSize: tall * 0.03, bevelSegments: 2, curveSegments: 8 }), paint('brass', new Color(0.72, 0.42, 0.10), 0.24, 1)));
}

/** A small fire helmet: a dome with a comb on it, and a brim that keeps the water off its neck. */
export function fireHat(): Group {
  const [all, red] = [new Group(), fireRed()];
  const [wide, long, tall] = [0.036, 0.050, 0.038];
  const dome = shaded(new Mesh(new SphereGeometry(1, 36, 18, 0, PI * 2, 0, PI / 2), red));
  dome.scale.set(wide, tall, long);
  const comb = shaded(new Mesh(new SphereGeometry(1, 20, 14, 0, PI * 2, 0, PI / 2), red));
  comb.scale.set(wide * 0.10, tall * 1.20, long * 1.02);
  const across = shaded(new Mesh(new SphereGeometry(1, 20, 14, 0, PI * 2, 0, PI / 2), red));
  across.scale.set(wide * 1.03, tall * 1.04, long * 0.09);
  const [back, front] = [brim(red, { wide, long, out: 0.026 }), brim(red, { wide, long, out: 0.010 })];
  back.rotation.y = PI;
  const badge = shield(0.026);
  badge.position.set(0, 0.021, long * 0.93);
  badge.rotation.x = -0.45;
  all.add(dome, comb, across, back, front, badge);
  return all;
}

/** The cap of somebody from the police: a band, a wide flat top that is higher in front, a shiny peak and a silver star. */
export function policeCap(): Group {
  const all = new Group();
  const cloth = paint('cap', new Color(0.010, 0.014, 0.034), 0.86);
  const [wide, long] = [0.037, 0.046];
  const band = shaded(new Mesh(new CylinderGeometry(1, 1, 0.016, 36), cloth));
  band.scale.set(wide, 1, long);
  band.position.y = 0.006;
  const top = new Group();
  const upper = shaded(new Mesh(new SphereGeometry(1, 36, 14, 0, PI * 2, 0, PI / 2), cloth));
  upper.scale.set(wide * 1.36, 0.010, long * 1.28);
  const under = shaded(new Mesh(new CylinderGeometry(1, 0.76, 0.012, 36, 1, true), cloth));
  under.scale.set(wide * 1.36, 1, long * 1.28);
  under.position.y = -0.006;
  top.add(upper, under);
  top.position.set(0, 0.024, 0.002);
  top.rotation.x = -0.16;
  const peak = brim(paint('peak', new Color(0.006, 0.006, 0.007), 0.10), { wide: wide * 0.99, long: long * 0.99, out: 0.017 });
  peak.rotation.x = 0.20;
  const points = new Shape();
  for (let i = 0; i < 16; i += 1) { const [a, r] = [(i / 16) * PI * 2 + PI / 2, i % 2 ? 0.0045 : 0.0085]; if (i) points.lineTo(cos(a) * r, sin(a) * r); else points.moveTo(cos(a) * r, sin(a) * r); }
  const star = shaded(new Mesh(new ExtrudeGeometry(points, { depth: 0.0012, bevelThickness: 0.0006, bevelSize: 0.0006, bevelSegments: 1 }), paint('silver', new Color(0.82, 0.83, 0.85), 0.18, 1)));
  star.position.set(0, 0.017, long * 1.04);
  star.rotation.x = -0.12;
  all.add(band, top, peak, star);
  return all;
}
