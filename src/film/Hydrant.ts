import { CylinderGeometry, Group, LatheGeometry, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, TorusGeometry, Vector2, Vector3, type BufferGeometry, type Material } from 'three';

const { cos, PI, sin } = Math;

/** A water hydrant on its slab, with a hose on its side. */
export class Hydrant {
  readonly root = new Group();
  /** Where the hose comes out, and which way. */
  readonly spout = new Vector3(0.235, 0.46, 0);

  constructor() {
    const paint = new MeshPhysicalMaterial({ color: '#a80f0c', roughness: 0.42, clearcoat: 0.6, clearcoatRoughness: 0.25 });
    const brass = new MeshStandardMaterial({ color: '#c8963c', roughness: 0.32, metalness: 1 });
    const stone = new MeshStandardMaterial({ color: '#7d7a73', roughness: 0.92 });
    const turned = (points: readonly (readonly [number, number])[], material: Material): Mesh => this.part(new LatheGeometry(points.map(([r, y]) => new Vector2(r, y)), 36), material);
    turned([[0.0001, 0.05], [0.33, 0.05], [0.345, 0.035], [0.345, 0]], stone);
    turned([[0.19, 0.05], [0.19, 0.085], [0.18, 0.095], [0.128, 0.10], [0.118, 0.12], [0.115, 0.36], [0.135, 0.375], [0.140, 0.39], [0.140, 0.53], [0.135, 0.545], [0.120, 0.56], [0.118, 0.60], [0.160, 0.61], [0.165, 0.62], [0.165, 0.645], [0.158, 0.655], [0.142, 0.66], [0.132, 0.70], [0.108, 0.745], [0.072, 0.775], [0.040, 0.785], [0.036, 0.79], [0.036, 0.83], [0.030, 0.836], [0.0001, 0.836]], paint);
    for (const [ring, y, n] of [[0.163, 0.098, 8], [0.150, 0.658, 8]] as const) for (let i = 0; i < n; i += 1) {
      const bolt = this.part(new CylinderGeometry(0.012, 0.012, 0.018, 6), brass);
      bolt.position.set(sin((i / n) * PI * 2) * ring, y, cos((i / n) * PI * 2) * ring);
    }
    // One outlet on each side, and the big one at the front.
    for (const [yaw, wide, long] of [[PI / 2, 0.052, 0.235], [-PI / 2, 0.052, 0.215], [0, 0.072, 0.225]] as const) {
      const pipe = this.part(new CylinderGeometry(wide, wide * 1.1, long, 28), paint);
      const cap = this.part(new CylinderGeometry(wide * 1.22, wide * 1.22, 0.045, 8), brass);
      const lip = this.part(new TorusGeometry(wide * 1.12, 0.008, 8, 28), brass);
      for (const [one, far] of [[pipe, long / 2], [cap, long], [lip, long - 0.035]] as const) {
        one.position.set(sin(yaw) * far, 0.46, cos(yaw) * far);
        one.rotation.set(one === lip ? 0 : PI / 2, one === lip ? yaw : 0, one === lip ? 0 : -yaw);
      }
    }
  }

  private part(shape: BufferGeometry, material: Material): Mesh {
    const mesh = new Mesh(shape, material);
    mesh.castShadow = mesh.receiveShadow = true;
    this.root.add(mesh);
    return mesh;
  }

  /** The end of the hose, in the world. */
  get outlet(): Vector3 { return this.root.localToWorld(this.spout.clone()); }
}
