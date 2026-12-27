import { Color, CylinderGeometry, Group, LatheGeometry, Mesh, MeshStandardMaterial, Quaternion, TorusGeometry, Vector2, Vector3 } from 'three';
import { tame } from './look';

const Z = new Vector3(0, 0, 1);

/** The brass end of a hose, that somebody holds: `at` is its middle, and water leaves it along `way`. */
export class Nozzle {
  readonly root = new Group();
  readonly at = new Vector3();
  readonly way = new Vector3(0, 0, 1);

  constructor() {
    const metal = (name: string, color: Color, roughness: number, metalness = 1): MeshStandardMaterial => { const m = Object.assign(new MeshStandardMaterial(), { name, color, roughness, metalness }); tame(m, 9); return m; };
    const [brass, black, red] = [metal('brass', new Color(0.76, 0.52, 0.20), 0.22), metal('grip', new Color(0.02, 0.02, 0.022), 0.55, 0), metal('ring', new Color(0.45, 0.015, 0.01), 0.35, 0)];
    const line: readonly (readonly [number, number])[] = [[0, -0.20], [0.040, -0.20], [0.042, -0.15], [0.033, -0.14], [0.033, -0.02], [0.030, 0.0], [0.026, 0.13], [0.030, 0.14], [0.038, 0.16], [0.041, 0.21], [0.030, 0.212], [0.018, 0.17], [0, 0.17]];
    const body = new Mesh(new LatheGeometry(line.map(([r, z]) => new Vector2(r, z)), 32), brass);
    const sleeve = new Mesh(new CylinderGeometry(0.037, 0.037, 0.11, 28), black);
    sleeve.position.y = -0.08;
    const front = new Mesh(new CylinderGeometry(0.036, 0.034, 0.09, 28), black);
    front.position.y = 0.075;
    const ring = new Mesh(new TorusGeometry(0.041, 0.008, 10, 32), red);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.150;
    const all = new Group();
    all.add(body, sleeve, front, ring);
    all.rotation.x = Math.PI / 2;
    this.root.add(all);
    this.root.traverse((o) => { if (o instanceof Mesh) o.castShadow = o.receiveShadow = true; });
  }

  point(at: Vector3, way: Vector3): void {
    this.at.copy(at);
    this.way.copy(way).normalize();
    this.root.position.copy(at);
    this.root.quaternion.copy(new Quaternion().setFromUnitVectors(Z, this.way));
  }

  /** A place along it: 0.21 is its mouth, and -0.2 is where the hose begins. */
  along(far: number): Vector3 {
    return this.at.clone().addScaledVector(this.way, far);
  }
}
