import { CapsuleGeometry, CatmullRomCurve3, Color, DoubleSide, Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, PlaneGeometry, Quaternion, TubeGeometry, Vector3 } from 'three';
import { over, type Script } from '../core/script';
import { tame } from './look';

const { cos, PI, sin, sqrt } = Math;

/** A dandelion, which a tortoise can not walk past. */
export class Dandelion {
  readonly root = new Group();
  private readonly flower = new Group();
  private bent = 0;
  constructor(readonly high = 0.13, wide = 0.030) {
    const green = new MeshStandardMaterial({ color: new Color(0.13, 0.23, 0.045), roughness: 0.6, side: DoubleSide });
    const gold = new MeshStandardMaterial({ color: new Color(0.95, 0.52, 0.012), roughness: 0.7, side: DoubleSide });
    gold.emissive = new Color(0.12, 0.055, 0);
    tame(green, 2); tame(gold, 2);
    const stalk = new Mesh(new TubeGeometry(new CatmullRomCurve3([new Vector3(0, -0.02, 0), new Vector3(0.006, high * 0.5, 0.004), new Vector3(0, high, 0)]), 14, 0.0028, 8), green);
    const cup = new Mesh(new CapsuleGeometry(wide * 0.28, wide * 0.25, 4, 12), green);
    cup.position.y = -wide * 0.18;
    // A petal is a narrow strap, a little hollow, and there are far more of them than one thinks.
    const strap = new PlaneGeometry(1, 1, 2, 4).translate(0, 0.5, 0);
    const at = strap.attributes.position!;
    for (let i = 0; i < at.count; i += 1) { const [x, y] = [at.getX(i), at.getY(i)]; at.setXYZ(i, x * 0.15 * (1 - 0.35 * (1 - y) ** 2), y, -0.10 * y * y + Math.abs(x) * 0.06); }
    strap.computeVertexNormals();
    const petals = new InstancedMesh(strap, gold, 190);
    const [m, q, up] = [new Matrix4(), new Quaternion(), new Quaternion()];
    for (let i = 0; i < 190; i += 1) {
      const u = sqrt((i + 0.5) / 190);
      const a = i * 2.39996;
      up.setFromAxisAngle(new Vector3(1, 0, 0), 0.10 + 1.30 * u ** 1.2);
      q.setFromAxisAngle(new Vector3(0, 1, 0), a).multiply(up);
      const long = wide * (0.45 + 0.55 * u) * (0.92 + 0.16 * ((i * 0.618) % 1));
      petals.setMatrixAt(i, m.compose(new Vector3(sin(a) * u * wide * 0.12, 0, cos(a) * u * wide * 0.12), q, new Vector3(wide, long, wide)));
      petals.setColorAt(i, new Color(1, 0.80 + 0.2 * u, 0.6 + 0.4 * u));
    }
    this.flower.add(cup, petals);
    this.flower.position.y = high;
    this.flower.rotation.set(0.35, 0, -0.12);
    // Its leaves lie flat on the ground, with teeth like a lion's.
    for (let i = 0; i < 9; i += 1) {
      const leaf = new PlaneGeometry(1, 1, 6, 16).translate(0, 0.5, 0).rotateX(PI / 2);
      const p = leaf.attributes.position!;
      for (let k = 0; k < p.count; k += 1) {
        const [x, z] = [p.getX(k), p.getZ(k)];
        const tooth = 0.45 + 0.55 * ((z * 5.5) % 1);
        p.setXYZ(k, x * 0.036 * sin(PI * (0.08 + 0.90 * z)) ** 0.6 * tooth, 0.004 + 0.035 * sin(PI * z * 0.85) + Math.abs(x) * 0.010, z * (0.085 + 0.012 * (i % 3)));
      }
      leaf.computeVertexNormals();
      const mesh = new Mesh(leaf, green);
      mesh.rotation.y = i * 2.4;
      this.root.add(mesh);
    }
    this.root.add(stalk, this.flower);
    this.root.traverse((part) => { part.castShadow = part.receiveShadow = true; part.frustumCulled = false; });
  }
  get top(): Vector3 { return this.root.position.clone().add(new Vector3(0, this.high, 0)); }
  /** Yum. */
  eaten(): void { this.flower.scale.setScalar(0.0001); this.bent = 0.5; }
  /** There is always another one. */
  *grows(seconds = 1.2): Script { yield* over(seconds, (t) => { this.flower.scale.setScalar(Math.max(0.0001, t)); }); }
  update(dt: number, time: number): void {
    this.bent *= Math.exp(-3 * dt);
    this.root.rotation.z = 0.035 * sin(time * 1.4) + this.bent * sin(time * 18) * 0.4;
  }
}
